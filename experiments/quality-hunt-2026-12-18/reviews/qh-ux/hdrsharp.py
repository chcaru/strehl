"""Second look, qh-ux-16: HDR sharpening threshold, one constant against a per-pixel conversion.

python -I hdrsharp.py RENDER_DIR [RENDER_DIR ...]

Input: each render's `result.tiff` (the SDR photograph at the default recipe, sRGB-coded, 16 bit).
Its luminance, linearised and resized to the Web long edge 2546 (PIL bicubic, not the product's
Mitchell), stands in for the HDR rendition below the highlight shoulder: nits = Y x 203 (reference
white). Above the shoulder the HDR rendition extends where the SDR one rolls off; those pixels (SDR
Y over 0.8) are reported apart and are not a valid HDR stand-in.

Sharpening: a line-for-line mirror of `sharpen.rs` on luminance (the gain is one multiplier per pixel,
so luminance carries the whole effect): Gaussian sigma 0.8, amount 0.5, coring `threshold`, gain
clamped 0.5..2. qh-review-code's numpy mirror of the same function reproduced the product's HDR output
(median relative difference 0).

Arms: SDR (sRGB coding of Y, 0.016); HDR today (PQ of nits, 0.016); HDR 0.009; HDR per pixel (PQ,
threshold 0.016 x slope_PQ / slope_sRGB at the pixel's local mean level, levels above white held at
white's value).
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import binary_dilation, uniform_filter

WHITE = 203.0
LONG = 2546


def srgb_dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def srgb_enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def pq_enc(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def pq_dec(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def blur(a, sigma=0.8):
    r = int(np.ceil(3 * sigma))
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma))
    k /= k.sum()
    h, w = a.shape
    t = sum(kv * a[:, np.clip(np.arange(w) + i - r, 0, w - 1)] for i, kv in enumerate(k))
    return sum(kv * t[np.clip(np.arange(h) + i - r, 0, h - 1), :] for i, kv in enumerate(k))


def sharpen(y, enc, dec, threshold, amount=0.5):
    l = enc(np.maximum(y, 0))
    b = blur(l)
    d = l - b
    t = threshold(b) if callable(threshold) else threshold
    cored = np.sign(d) * np.maximum(np.abs(d) - t, 0)
    target = dec(l + amount * cored)
    gain = np.where((cored != 0) & (y > 1e-6), np.clip(target / np.maximum(y, 1e-12), 0.5, 2.0), 1.0)
    return y * gain


def slope(f, x, eps=1e-4):
    return (f(x * (1 + eps)) - f(x * (1 - eps))) / (2 * eps * x)


def per_pixel_threshold(b_pq):
    nits = np.clip(pq_dec(b_pq), 0.05, WHITE)
    s_pq = slope(pq_enc, nits)
    s_srgb = slope(lambda n: srgb_enc(n / WHITE), nits)
    return 0.016 * s_pq / s_srgb


for d in map(pathlib.Path, sys.argv[1:]):
    rgb = tifffile.imread(d / "result.tiff")[::1, ::1].astype(np.float32) / 65535.0
    y_full = srgb_dec(rgb) @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    del rgb
    h, w = y_full.shape
    size = (LONG, round(LONG * h / w)) if w >= h else (round(LONG * w / h), LONG)
    y = np.asarray(Image.fromarray(y_full.astype(np.float32), "F").resize(size, Image.BICUBIC), np.float64)
    y = np.clip(y, 0, 1)
    del y_full
    vis = y > 1 / 256
    valid = vis & (y < 0.8)
    nits = y * WHITE
    arms = {
        "SDR, sRGB, 0.016": sharpen(y, srgb_enc, srgb_dec, 0.016) * WHITE,
        "HDR today, PQ, 0.016": sharpen(nits, pq_enc, pq_dec, 0.016),
        "HDR, PQ, 0.009": sharpen(nits, pq_enc, pq_dec, 0.009),
        "HDR, PQ, per pixel": sharpen(nits, pq_enc, pq_dec, per_pixel_threshold),
    }
    q = np.percentile(nits[vis], [10, 25, 50, 75, 90, 99])
    print(f"== {d.name}: {size[0]}x{size[1]}, visible {100 * vis.mean():.1f} %, of it under the shoulder "
          f"{100 * valid.sum() / vis.sum():.1f} %")
    print("   visible tones, cd/m2 at p10 p25 p50 p75 p90 p99:", " ".join(f"{v:.1f}" for v in q))
    tq = per_pixel_threshold(pq_enc(q.clip(0.05, WHITE)))
    print("   equivalent PQ threshold at those tones:", " ".join(f"{v:.4f}" for v in tq))
    lp = np.log(np.maximum(nits, 1e-6))
    g = np.hypot(np.diff(lp, axis=1)[:-1, :], np.diff(lp, axis=0)[:, :-1])
    lg = uniform_filter(g, 5)
    v2 = valid[:-1, :-1] & (y[:-1, :-1] > 0.02)
    flat = v2 & (lg <= np.percentile(lg[v2], 10))
    core = y > 0.75
    ring = binary_dilation(core, np.ones((3, 3), bool)) & ~core & valid
    bands = [(0, 5), (5, 20), (20, 60), (60, 162)]
    base = None
    for name, out in arms.items():
        dl = np.log(np.maximum(out, 1e-9)) - np.log(np.maximum(nits, 1e-9))
        ge = lambda v: (np.diff(np.log(np.maximum(v, 1e-6)), axis=1)[:-1, :] ** 2
                        + np.diff(np.log(np.maximum(v, 1e-6)), axis=0)[:, :-1] ** 2)
        fe = ge(out)[flat].sum() / ge(nits)[flat].sum()
        r = out[ring] / nits[ring]
        band = []
        for lo, hi in bands:
            m = valid & (nits >= lo) & (nits < hi)
            band.append(np.sqrt(np.mean(dl[m] ** 2)) if m.any() else float("nan"))
        if base is None:
            base = band
        rel = " ".join(f"{b / s:.2f}" for b, s in zip(band, base))
        print(f"   {name:22} moved>0.5%: {100 * np.mean(np.abs(dl[valid]) > 0.005):5.1f} %  rms dlnY "
              f"{np.sqrt(np.mean(dl[valid] ** 2)):.4f}  flat x{fe:.3f}  ring<0.8: {100 * np.mean(r < 0.8):4.1f} %"
              f"  rms vs SDR by band 0-5/5-20/20-60/60-162 cd/m2: {rel}")
    a, b = arms["HDR, PQ, 0.009"], arms["HDR, PQ, per pixel"]
    dd = np.log(np.maximum(b, 1e-9)) - np.log(np.maximum(a, 1e-9))
    ds = np.log(np.maximum(arms["SDR, sRGB, 0.016"], 1e-9)) - np.log(np.maximum(arms["HDR today, PQ, 0.016"], 1e-9))
    print(f"   per pixel against 0.009: pixels differing by over 0.5 %: {100 * np.mean(np.abs(dd[valid]) > 0.005):.1f} %, "
          f"rms {np.sqrt(np.mean(dd[valid] ** 2)):.4f}, p99 {np.percentile(np.abs(dd[valid]), 99):.4f}; "
          f"for scale, SDR against HDR today: {100 * np.mean(np.abs(ds[valid]) > 0.005):.1f} %, rms "
          f"{np.sqrt(np.mean(ds[valid] ** 2)):.4f}")

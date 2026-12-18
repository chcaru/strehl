"""Q5/Q3: the site's derivatives against the same size made from Strehl's
uncoded renditions in linear light.

    python site_compare.py <full-renditions-dir> <site-dir> <out-dir> [crops.json]

Reference for an SDR derivative: Strehl's SDR rendition (sdr.f32, the desktop's
picture, sRGB-coded), decoded to linear light, resized with Mitchell (the
port of resample.rs, checked against it on the synthetic chart) to the
derivative's exact size, sRGB-coded, 16-bit PNG. Reference for an HDR
derivative: hdr.f32 (nits, Rec.2020) resized the same way; both are shown
through the fixed view `hdr_to_sdr_view` (BT.709, 203 nits = white, clip) for
the metrics, and compared in PQ codes as well.

Every derivative is decoded with libavif (imagecodecs), as a browser's AVIF
path decodes. Before any metric, the registration of each pair is measured by
phase correlation (a shift of 0.3 px or more is reported; a 1 px shift
scores ssimulacra2 -16 on these pictures, ctl/ in scratch).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from qhx import (  # noqa: E402
    Y709, avif_decode, butteraugli, hdr_to_sdr_view, pq_decode, pq_encode, read_f32, resize,
    srgb_decode, srgb_encode, ssimulacra2, write_png16,
)

W, H = 9504, 6336
CROPS = {  # normalised centres (orientation from the overview)
    "scales-green": (0.589, 0.379),
    "hairs-body": (0.842, 0.783),
    "scales-orange": (0.2525, 0.505),
    "falloff-dark": (0.2525, 0.90),
}


def shift(a, b):
    """Sub-pixel shift of b against a (phase correlation on a central 512 px window)."""
    h, w = a.shape
    s = min(512, h, w)
    y0, x0 = (h - s) // 2, (w - s) // 2
    A = np.fft.fft2(a[y0:y0 + s, x0:x0 + s] - a[y0:y0 + s, x0:x0 + s].mean())
    B = np.fft.fft2(b[y0:y0 + s, x0:x0 + s] - b[y0:y0 + s, x0:x0 + s].mean())
    R = A * np.conj(B)
    r = np.fft.ifft2(R / (np.abs(R) + 1e-12)).real
    iy, ix = np.unravel_index(np.argmax(r), r.shape)

    def sub(v, n, axis):
        m1 = r[(iy - 1) % s, ix] if axis == 0 else r[iy, (ix - 1) % s]
        p1 = r[(iy + 1) % s, ix] if axis == 0 else r[iy, (ix + 1) % s]
        c = r[iy, ix]
        d = (m1 - p1) / (2 * (m1 - 2 * c + p1) + 1e-12)
        v = v + d
        return v - n if v > n / 2 else v

    return float(sub(iy, s, 0)), float(sub(ix, s, 1))


def crop_box(name, w, h, size=400):
    cx, cy = CROPS[name]
    s = min(size, w, h)
    x0 = int(np.clip(cx * w - s / 2, 0, w - s))
    y0 = int(np.clip(cy * h - s / 2, 0, h - s))
    return x0, y0, s


def scores(ref, dist, out, tag):
    rp, dp = out / f"{tag}-ref.png", out / f"{tag}-dist.png"
    write_png16(rp, ref)
    write_png16(dp, dist)
    s2 = ssimulacra2(rp, dp)
    b = butteraugli(rp, dp)
    rp.unlink()
    dp.unlink()
    return {"ssimulacra2": round(s2, 2), "butteraugli": round(b["score"], 3), "pnorm3": round(b["pnorm_3"], 3)}


def tone_stats(ref, dist):
    """Linear-light luminance ratio dist/ref in bands of the reference's
    luminance, on pixels not black in the reference."""
    yr = srgb_decode(ref) @ Y709
    yd = srgb_decode(dist) @ Y709
    out = {}
    for lo, hi in ((0.0005, 0.005), (0.005, 0.02), (0.02, 0.08), (0.08, 0.3), (0.3, 1.01)):
        m = (yr >= lo) & (yr < hi)
        if m.sum() > 100:
            out[f"{lo}-{hi}"] = {"ratio": round(float(yd[m].mean() / yr[m].mean()), 3), "share": round(float(m.mean()), 4)}
    return out


def main():
    full, site, out = (Path(a) for a in sys.argv[1:4])
    if len(sys.argv) > 4:
        CROPS.clear()
        CROPS.update({k: tuple(v) for k, v in json.loads(Path(sys.argv[4]).read_text()).items()})
    out.mkdir(parents=True, exist_ok=True)
    table = {}
    sdr_lin = srgb_decode(np.asarray(read_f32(full / "sdr.f32", W, H))).astype(np.float32)
    for kind in ("main", "branch"):
        for size in ("large", "medium", "thumb"):
            p = site / f"{kind}-{size}.avif"
            if not p.exists():
                continue
            dec = avif_decode(p).astype(np.float64) / 255.0
            h, w = dec.shape[:2]
            ref = srgb_encode(resize(sdr_lin, (w, h), "mitchell"))
            pre_p = site / f"{kind}-pre-{size}.png"
            row = {"size": [w, h], "bytes": p.stat().st_size, "shift_px": shift(ref @ Y709, dec @ Y709)}
            row["whole"] = scores(ref, dec, out, f"{kind}-{size}")
            row["tone"] = tone_stats(ref, dec)
            if pre_p.exists():
                from PIL import Image
                pre = np.asarray(Image.open(pre_p).convert("RGB"), dtype=np.float64) / 255.0
                row["pre_whole"] = scores(ref, pre, out, f"{kind}-{size}-pre")
                row["encode_only"] = scores(pre, dec, out, f"{kind}-{size}-enc")
            if size == "large":
                for c in CROPS:
                    x0, y0, s = crop_box(c, w, h)
                    sl = np.s_[y0:y0 + s, x0:x0 + s]
                    row[c] = scores(ref[sl], dec[sl], out, f"{kind}-{c}")
                    row[c]["origin"] = [x0, y0, s]
            table[f"{kind}-{size}"] = row
            print(f"{kind}-{size}", json.dumps(row), flush=True)
    del sdr_lin
    hdr = np.asarray(read_f32(full / "hdr.f32", W, H)).astype(np.float32)
    for size in ("large", "medium", "thumb"):
        p = site / f"hdr-{size}.avif"
        if not p.exists():
            continue
        dec = pq_decode(avif_decode(p).astype(np.float64) / 1023.0)  # nits, Rec.2020
        h, w = dec.shape[:2]
        ref = resize(hdr, (w, h), "mitchell")
        rv, dv = hdr_to_sdr_view(ref), hdr_to_sdr_view(dec)
        row = {"size": [w, h], "bytes": p.stat().st_size, "shift_px": shift(rv @ Y709, dv @ Y709)}
        row["whole_view203"] = scores(rv, dv, out, f"hdr-{size}")
        pr, pd = pq_encode(ref), pq_encode(dec)
        row["pq_code_err_p99_10bit"] = round(float(np.percentile(np.abs(pr - pd), 99) * 1023), 2)
        bright = ref.max(axis=2) > 203
        if bright.sum():
            row["over203_mean_ratio"] = round(float(dec.max(axis=2)[bright].mean() / ref.max(axis=2)[bright].mean()), 3)
        if size == "large":
            for c in CROPS:
                x0, y0, s = crop_box(c, w, h)
                sl = np.s_[y0:y0 + s, x0:x0 + s]
                row[c] = scores(rv[sl], dv[sl], out, f"hdr-{c}")
                row[c]["origin"] = [x0, y0, s]
        table[f"hdr-{size}"] = row
        print(f"hdr-{size}", json.dumps(row), flush=True)
    (out / "site-compare.json").write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()

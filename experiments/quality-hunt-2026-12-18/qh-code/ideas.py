"""Second pass: settle the first pass's untested ideas on full-size renditions of master crops.

    python -I ideas.py <dir written by qh_code_dump_full_size_renditions> <label>

Reads `full-sdr-WxH.f32` (sRGB-coded SDR base, 0..1), `full-hdr-WxH.f32` (HDR light, Rec.2020 nits, after
`hdr_gamut`), `crop-straight-*.f32` and `crop-turned-*.f32` (sRGB-coded, the central 80 % unturned and turned).

1. PQ 10-bit without dither (`avif.rs:263-274`): where would the coded luminance tread? A pixel is at risk when
   its float code changes by under 1/8 code per pixel (a tread of 8 px or more) and its local noise is under
   0.3 code (too clean to dither itself). Share of visible pixels at risk, and the luminance step of one code
   there; the same for the SDR 8-bit sRGB export without dither, for scale.
2. YCbCr against identity coding at 10 bit (the AVIF colour pass rounds Y, Cb, Cr): round trip of the HDR
   rendition through the product's YCbCr rounding (BT.2020 NCL, full range) and through identity (GBR)
   rounding; dE ITP (BT.2124, x720 scale) against the unrounded light.
3. HDR view against HDR export for light over the peak: the view scales a pixel by min(1, peak / max channel)
   (`hdr-display.wgsl:60-66`); the export blends toward the grey of the same luminance (`hdr_gamut`). The
   export's values are already blended; the view's are recomputed from them only where no channel exceeds the
   peak, so this part reports the share of pixels over the peak and, for those, the luminance the view would
   give against the export (the view's max-channel scaling darkens).
4. A straightened crop's second resample (`export-pipeline.rs:104-129`): the radial power spectrum of the
   turned crop's luminance against the unturned one's, by frequency band; a rotation of 0.5 degree leaves the
   content's spectrum but resamples it once more with Catmull-Rom.
"""
import pathlib
import sys

import numpy as np

src, label = pathlib.Path(sys.argv[1]), sys.argv[2]


def load(prefix):
    f = next(src.glob(prefix + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3)


def pq_enc(n):
    l = (np.clip(n, 0, 1e4) / 1e4) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def pq_dec(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 1e4 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def srgb_dec(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def box(a, r):
    k = 2 * r + 1
    p = np.pad(a, ((r, r), (r, r)), mode='edge')
    c = np.pad(p.cumsum(0).cumsum(1), ((1, 0), (1, 0)))
    return (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)


KR, KB = 0.2627, 0.0593
hdr = load('full-hdr')
sdr = load('full-sdr')
Y2020 = hdr @ np.array([KR, 1 - KR - KB, KB])
vis = Y2020 > 203 / 256
print(f'{label}: {hdr.shape[1]}x{hdr.shape[0]}, visible (over 1/256 of reference white) {vis.mean():.3f}')

# 1. treads
def treads(code, visible):
    gy, gx = np.gradient(code)
    slope = np.hypot(gx, gy)
    hp = code - box(code, 2)
    noise = np.sqrt(np.maximum(box(hp * hp, 3), 0))
    risk = visible & (slope < 0.125) & (noise < 0.3)
    return risk, slope, noise


pq = pq_enc(hdr)
ycode = 1023 * (pq @ np.array([KR, 1 - KR - KB, KB]))
risk, slope, noise = treads(ycode, vis)
step = (pq_dec((ycode + 0.5) / 1023) / np.maximum(pq_dec((ycode - 0.5) / 1023), 1e-6) - 1)
print(f'1. PQ 10 bit: pixels at risk of a tread {100 * risk.mean() / max(vis.mean(), 1e-9):.2f} % of visible; '
      f'one code there is {100 * np.median(step[risk]) if risk.any() else float("nan"):.2f} % of luminance '
      f'(median), light {np.median(Y2020[risk]) if risk.any() else float("nan"):.1f} nits (median)')
s8 = 255 * (sdr @ np.array([0.2126, 0.7152, 0.0722]))
vis8 = (srgb_dec(sdr) @ np.array([0.2126, 0.7152, 0.0722])) > 1 / 256
r8, _, _ = treads(s8, vis8)
print(f'   SDR 8 bit sRGB, for scale: at risk {100 * r8.mean() / max(vis8.mean(), 1e-9):.2f} % of visible')

# 2. YCbCr against identity
def ictcp(n):
    lms = n @ np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]).T / 4096
    lp = pq_enc(np.maximum(lms, 0))
    return lp @ np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]).T / 4096


def de_itp(a, b):
    p, q = ictcp(a), ictcp(b)
    return 720 * np.sqrt((p[..., 0] - q[..., 0]) ** 2 + (0.5 * (p[..., 1] - q[..., 1])) ** 2 + (p[..., 2] - q[..., 2]) ** 2)


yy = pq @ np.array([KR, 1 - KR - KB, KB])
cb = np.round((pq[..., 2] - yy) / (2 * (1 - KB)) * 1023)
cr = np.round((pq[..., 0] - yy) / (2 * (1 - KR)) * 1023)
yq = np.round(yy * 1023) / 1023
r_ = yq + cr / 1023 * 2 * (1 - KR)
b_ = yq + cb / 1023 * 2 * (1 - KB)
g_ = (yq - KR * r_ - KB * b_) / (1 - KR - KB)
ycc = pq_dec(np.clip(np.stack([r_, g_, b_], -1), 0, 1))
ident = pq_dec(np.round(pq * 1023) / 1023)
d1, d2 = de_itp(hdr, ycc)[vis], de_itp(hdr, ident)[vis]
print(f'2. dE ITP against the unrounded light, visible pixels: YCbCr median {np.median(d1):.3f} p99 '
      f'{np.percentile(d1, 99):.3f} max {d1.max():.3f}; identity median {np.median(d2):.3f} p99 '
      f'{np.percentile(d2, 99):.3f} max {d2.max():.3f} (1.0 is about one just-noticeable difference)')

# 3. over the peak
peak = 1000.0
over = hdr.max(-1) > peak - 1e-3
print(f'3. pixels with a channel at the export peak ({peak:.0f} nits): {100 * over.mean():.4f} % of the crop')

# 4. straightened crop
def spectrum(img):
    y = srgb_dec(img) @ np.array([0.2126, 0.7152, 0.0722])
    n = min(y.shape) // 2 * 2
    y = y[:n, :n] - y[:n, :n].mean()
    win = np.outer(np.hanning(n), np.hanning(n))
    f = np.abs(np.fft.fftshift(np.fft.fft2(y * win))) ** 2
    yy_, xx_ = np.indices(f.shape) - n // 2
    r = np.hypot(xx_, yy_) / n
    return f, r


fs, rs = spectrum(load('crop-straight'))
ft, rt = spectrum(load('crop-turned'))
bands = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.45), (0.45, 0.5)]
ratios = [ft[(rt >= a) & (rt < b)].sum() / fs[(rs >= a) & (rs < b)].sum() for a, b in bands]
print('4. turned / straight luminance power by band (cycles/px): ' +
      '  '.join(f'{a:.2f}-{b:.2f}: {q:.3f}' for (a, b), q in zip(bands, ratios)))


def cr_transfer(f, nu):
    w = np.array([-0.5 * f ** 3 + f * f - 0.5 * f, 1.5 * f ** 3 - 2.5 * f * f + 1, -1.5 * f ** 3 + 2 * f * f + 0.5 * f,
                  0.5 * f ** 3 - 0.5 * f * f])
    pos = np.array([-1, 0, 1, 2]) - f
    return abs(np.sum(w * np.exp(-2j * np.pi * nu * pos)))


fr = np.linspace(0, 1, 64, endpoint=False)
print('   DERIVED: Catmull-Rom power transfer averaged over fractional offsets in both axes, by band centre: ' +
      '  '.join(f'{nu:.2f}: {np.mean([cr_transfer(f, nu) ** 2 for f in fr]) ** 2:.3f}' for nu in (0.1, 0.2, 0.3, 0.4, 0.475)))

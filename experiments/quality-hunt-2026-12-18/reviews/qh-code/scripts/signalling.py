"""Negative check: AVIF signalling. The owner's delivered Web file, decoded by libavif (which applies the
file's own nclx matrix and range), against the export's HDR rendition from the harness (hdr-sharp, clipped
to the 1000-nit peak). A wrong Kr/Kb or range would show as a colour error on saturated pixels. Made to
fail first: the same decoded file taken back to Y'CbCr with BT.2020 and decoded again with BT.709's
coefficients.

    python -I signalling.py <buffer dir> <owner avif>
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src, owner = pathlib.Path(sys.argv[1]), sys.argv[2]
f = next(src.glob('hdr-sharp-*.f32'))
w, h = map(int, f.stem.split('-')[-1].split('x'))
ref = np.clip(np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64), 0, 1000)


def pq_dec(c):
    e = np.clip(c, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_enc(n):
    l = (np.clip(n, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def ictcp(n):
    m = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    t = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    return pq_enc(n @ m.T) @ t.T


def ycc(rgb, kr, kb):
    kg = 1 - kr - kb
    y = kr * rgb[..., 0] + kg * rgb[..., 1] + kb * rgb[..., 2]
    return np.stack([y, (rgb[..., 2] - y) / (2 * (1 - kb)), (rgb[..., 0] - y) / (2 * (1 - kr))], -1)


def rgb(ycbcr, kr, kb):
    kg = 1 - kr - kb
    y, cb, cr = ycbcr[..., 0], ycbcr[..., 1], ycbcr[..., 2]
    r = y + 2 * (1 - kr) * cr
    b = y + 2 * (1 - kb) * cb
    g = (y - kr * r - kb * b) / kg
    return np.stack([r, g, b], -1)


code = imagecodecs.avif_decode(open(owner, 'rb').read()).astype(np.float64) / 1023
wrong = rgb(ycc(code, 0.2627, 0.0593), 0.2126, 0.0722)
Y = ref @ np.array([0.2627, 0.6780, 0.0593])
p = ictcp(ref)
sat = np.hypot(p[..., 1], p[..., 2])
vis = Y > 1
top = vis & (sat >= np.percentile(sat[vis], 90))
for name, c in (('as signalled', code), ('wrong matrix (BT.709)', wrong)):
    d = ictcp(pq_dec(c)) - p
    de = 720 * np.sqrt(d[..., 0] ** 2 + 0.25 * d[..., 1] ** 2 + d[..., 2] ** 2)
    print(f'{name:22}: dE ITP over visible p50 {np.median(de[vis]):.2f} p95 {np.percentile(de[vis], 95):.2f}; '
          f'most saturated decile p50 {np.median(de[top]):.2f} p95 {np.percentile(de[top], 95):.2f}; '
          f'mean Ct, Cp offset x720 {720 * d[..., 1][vis].mean():+.3f} {720 * d[..., 2][vis].mean():+.3f}')

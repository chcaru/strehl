"""Decode two HDR AVIFs (PQ, Rec.2020) and compare: dE ITP (BT.2124) over a mask or all pixels; crops.

    python -I avif_pair.py <a.avif> <b.avif> <out prefix> [mask.npy] [ev]

One display transform for both panels: nits / 203 (reference white -> 1.0), Rec.2020 to linear sRGB,
times 2^-ev (ev stops down, default 2, so light to 4 x white stays unclipped), clipped, sRGB-coded.
"""
import sys

import imagecodecs
import numpy as np

M = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])


def pq_dec(code):
    e = np.clip(code, 0, 1) ** (32 / 2523)
    return 10000 * (np.maximum(e - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * e)) ** (16384 / 2610)


def pq_enc(nits):
    l = (np.clip(nits, 0, 10000) / 10000) ** (2610 / 16384)
    return ((3424 / 4096 + 2413 / 128 * l) / (1 + 2392 / 128 * l)) ** (2523 / 32)


def ictcp(nits):
    m = np.array([[1688, 2146, 262], [683, 2951, 462], [99, 309, 3688]]) / 4096
    t = np.array([[2048, 2048, 0], [6610, -13613, 7003], [17933, -17390, -543]]) / 4096
    return pq_enc(nits @ m.T) @ t.T


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


a = pq_dec(imagecodecs.avif_decode(open(sys.argv[1], 'rb').read()) / 1023.0)
b = pq_dec(imagecodecs.avif_decode(open(sys.argv[2], 'rb').read()) / 1023.0)
mask = np.load(sys.argv[4]) if len(sys.argv) > 4 and sys.argv[4] != '-' else np.ones(a.shape[:2], bool)
ev = float(sys.argv[5]) if len(sys.argv) > 5 else 2.0
d = 720 * np.sqrt(((ictcp(a) - ictcp(b)) ** 2 * np.array([1, 0.25, 1])).sum(-1))
y = lambda v: v @ np.array([0.2627, 0.6780, 0.0593])
print(f'{sys.argv[1]} vs {sys.argv[2]}: peak nits {y(a).max():.0f} / {y(b).max():.0f}')
for name, m in (('mask', mask), ('all', np.ones_like(mask))):
    x = d[m]
    print(f'  dE ITP over {name} ({m.sum()} px): p50 {np.median(x):.2f} p95 {np.percentile(x, 95):.2f} '
          f'p99 {np.percentile(x, 99):.2f} max {x.max():.2f}; over 1: {np.mean(x > 1) * 100:.2f} %, over 3: {np.mean(x > 3) * 100:.2f} %')
v = lambda n: (enc((n / 203.0) @ M.T * 2 ** -ev) * 255 + 0.5).astype(np.uint8)
gut = np.zeros((a.shape[0], 4, 3), np.uint8)
imagecodecs.imwrite(sys.argv[3] + f'-pair-ev{ev:g}.png', np.concatenate([v(a), gut, v(b)], 1))
heat = np.clip(d / 5, 0, 1)
imagecodecs.imwrite(sys.argv[3] + '-deitp-x5.png', (heat * 255 + 0.5).astype(np.uint8))

"""Reviewer qf-review-hdrneg: crops from the harness windows (uncoded export
light, Rec.2020 nits, no codec).

usage: crops.py <dump name> <window k> <x> <y> <size> <out png> [divisor nits]

Top row: today (pass) | odd | refY (the same tone curve on luminance, hue and
chroma of the developed colour kept). Bottom row: dE ITP to refY of today,
of odd, and dE ITP odd against today, grey 0 to 40 (white = 40 or more).
Display transform for the top row, identical on all panels: light / divisor
(default 500 nits), Rec.2020 to BT.709 primaries, channels clipped to 0..1,
sRGB encoding, native pixels (no resampling).
"""
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import D, M2020_709, de, itp  # noqa: E402

name, k = sys.argv[1], int(sys.argv[2])
x, y, s = map(int, sys.argv[3:6])
out = sys.argv[6]
div = float(sys.argv[7]) if len(sys.argv) > 7 else 500.0
a = np.fromfile(f'{D}{name}-win{k}.f32', dtype=np.float32).reshape(s, s, 12).astype(np.float64)
lp, lo, ly, lg = a[..., 0:3], a[..., 3:6], a[..., 6:9], a[..., 9:12]


def show(L):
    v = np.clip((L / div) @ M2020_709.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def heat(d):
    g = (np.clip(d / 40.0, 0, 1) * 255 + 0.5).astype(np.uint8)
    return np.repeat(g[..., None], 3, axis=2)


f = lambda L: itp(L.reshape(-1, 3))
dp = de(f(lp), f(ly)).reshape(s, s)
do = de(f(lo), f(ly)).reshape(s, s)
dpo = de(f(lo), f(lp)).reshape(s, s)
gap = 6
W = 3 * s + 2 * gap
img = np.full((2 * s + gap, W, 3), 64, np.uint8)
for j, p in enumerate((show(lp), show(lo), show(ly))):
    img[:s, j * (s + gap):j * (s + gap) + s] = p
for j, p in enumerate((heat(dp), heat(do), heat(dpo))):
    img[s + gap:, j * (s + gap):j * (s + gap) + s] = p
Image.fromarray(img).save(out)
print(f'{out}: origin x{x} y{y} size {s}; dE ITP to refY p50/p95 today {np.median(dp):.2f}/{np.percentile(dp, 95):.2f} '
      f'odd {np.median(do):.2f}/{np.percentile(do, 95):.2f}; odd vs today p50/p95 {np.median(dpo):.2f}/{np.percentile(dpo, 95):.2f}')

"""Reviewer qf-review-hdrneg: an intensity-free check of hue and saturation.

For each arm (today, odd, gain form, refY) the CIE 1976 u'v' chromaticity of
the export's light is compared with the chromaticity of the developed colour
before the curve (`pre`: what the master and the recipe hold) and of the
master after placement only (`placed`, no recipe). Saturation = distance from
D65 in u'v'; hue = angle around D65. A hue-keeping tone curve reads ratio 1,
turn 0 against `pre` by construction (refY, until the 1000-nit peak's gamut
map touches it).

usage: uv.py <name> [x0 y0 w h]   (region optional; bands by refY light)
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-review-hdrneg/scripts')
from analyse import load  # noqa: E402

M709_XYZ = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
M2020_XYZ = np.array([[0.6370, 0.1446, 0.1689], [0.2627, 0.6780, 0.0593], [0.0000, 0.0281, 1.0610]])
WP = np.array([0.19784, 0.46832])


def uv(rgb, m):
    xyz = rgb @ m.T
    d = xyz[:, 0] + 15 * xyz[:, 1] + 3 * xyz[:, 2]
    d = np.where(np.abs(d) < 1e-12, 1e-12, d)
    return np.stack([4 * xyz[:, 0] / d, 9 * xyz[:, 1] / d], axis=1) - WP


def sat(c):
    return np.hypot(c[:, 0], c[:, 1])


def turn(a, b):
    d = np.degrees(np.arctan2(a[:, 1], a[:, 0]) - np.arctan2(b[:, 1], b[:, 0]))
    return (d + 180) % 360 - 180


name = sys.argv[1]
idx, rec, meta = load(name)
W = meta['width']
neg = (idx & 0x80000000) != 0
i = (idx & 0x7FFFFFFF).astype(np.int64)
x, y = i % W, i // W
placed, pre, lp, lo, ly, lm, lg = [rec[:, 3 * k:3 * k + 3] for k in range(7)]
yl = ly @ np.array([0.2627, 0.6780, 0.0593])
sel = np.ones(len(idx), bool)
tag = 'whole frame'
if len(sys.argv) > 5:
    x0, y0, w, h = map(int, sys.argv[2:6])
    sel = (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + h)
    tag = f'region {x0},{y0} {w}x{h}'
peak = 0.999 * meta['peak']
clean = (np.maximum.reduce([lp.max(1), lo.max(1), ly.max(1), lg.max(1)]) < peak)
import os
if os.environ.get('UV_ONLY_PEAK'):
    clean = ~clean
print(f'{name} {tag}: u\'v\' against pre (developed, before the curve); saturation ratio arm/pre p50, '
      f'|hue turn| p50 deg, du\'v\' p50 x1000; pixels where no arm reaches the peak')
up, upl = uv(pre, M709_XYZ), uv(placed, M709_XYZ)
arms = (('today', lp), ('odd', lo), ('gain', lg), ('refY', ly))
for b0, b1 in ((0.5, 20), (20, 100), (100, 203), (203, 1e9)):
    for lab, m0 in (('negative', neg), ('in-gamut', ~neg)):
        m = sel & m0 & (yl >= b0) & (yl < b1) & clean & (sat(up) > 0.01)
        if m.sum() < 30:
            continue
        cells = []
        for an, L in arms:
            c = uv(L[m], M2020_XYZ)
            cells.append(f'{an} {np.median(sat(c) / sat(up[m])):.3f} {np.median(np.abs(turn(c, up[m]))):.2f} '
                         f'{1000 * np.median(np.hypot(*(c - up[m]).T)):.1f}')
        cm = uv(L[m], M2020_XYZ)
        print(f'  [{b0},{b1}) nits {lab:8s} n={m.sum():>8}: ' + ' | '.join(cells))
    m = sel & neg & (yl >= b0) & (yl < b1) & clean & (sat(upl) > 0.01)
    if m.sum() >= 30:
        cells = []
        for an, L in arms[:3] + (('pre', None),):
            c = up[m] if L is None else uv(L[m], M2020_XYZ)
            cells.append(f'{an} {np.median(sat(c) / sat(upl[m])):.3f} {np.median(np.abs(turn(c, upl[m]))):.2f}')
        print(f'      against the master (placed, no recipe), negative: ' + ' | '.join(cells))
    hit = sel & neg & (yl >= b0) & (yl < b1) & ~clean
    if hit.sum():
        print(f'      negative pixels where an arm reaches the peak (excluded above): {hit.sum()}')

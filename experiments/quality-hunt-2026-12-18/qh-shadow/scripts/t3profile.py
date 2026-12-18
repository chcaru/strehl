"""Lane qh-shadow, test 3: profiles across the eye / pronotum edge in the finished master and in single planes.

    python t3profile.py <out.json> <y0,y1,x0,x1> <name=master[@regy,regx]> ...

Rows y0..y1 of the box; the edge per row is placed on the FIRST master (the largest step of its green, smoothed
1.5 px, at least 60 px from the box's left), and the same columns are read in the other masters after registering
them onto the first (phase correlation on a 256 px block at @regy,regx, default the box corner). The profile:
green level at signed distance d from the edge (negative: into the left, dark, nearer surface), the median over
rows, d = -60..+30. Reported in linear units and as the excess over the same panel's level at d = -60..-40.
"""
import json
import sys

import numpy as np
from scipy.ndimage import gaussian_filter1d

import shadow as S

out = sys.argv[1]
y0, y1, x0, x1 = (int(v) for v in sys.argv[2].split(','))
specs = sys.argv[3:]
P = 16
crops = {}
order = []
ref = None
for sp in specs:
    name, rest = sp.split('=', 1)
    path, rp = (rest.split('@') + [None])[:2]
    ry, rx = (int(v) for v in rp.split(',')) if rp else (y0, x0)
    m = S.master(path)
    if ref is None:
        ref = m
        c = S.crop(m, y0, x0, y1 - y0, x1 - x0)[..., 1]
    else:
        dy, dx = S.phase_corr(S.lum(S.crop(ref, ry, rx, 256)), S.lum(S.crop(m, ry, rx, 256)), up=10)
        iy, ix = int(np.floor(dy)), int(np.floor(dx))
        raw = S.crop(m, y0 - iy - P, x0 - ix - P, y1 - y0 + 2 * P, x1 - x0 + 2 * P)[..., 1]
        c = S.fshift(raw, dy - iy, dx - ix)[P:-P, P:-P]
    crops[name] = c
    order.append(name)
g = gaussian_filter1d(crops[order[0]], 1.5, axis=1)
D = np.arange(-60, 31)
prof = {n: [] for n in order}
for r in range(g.shape[0]):
    row = g[r]
    gr = np.abs(np.convolve(row, [1, 0, 0, 0, -1], mode='same'))
    gr[:62] = 0
    gr[-32:] = 0
    e = int(np.argmax(gr))
    if row[e + 5:e + 15].mean() < 2 * row[e - 30:e - 10].mean():
        continue
    for n in order:
        prof[n].append(crops[n][r, e + D])
res = dict(rows=len(prof[order[0]]), d=D.tolist())
for n in order:
    p = np.median(np.array(prof[n]), axis=0)
    base = p[:21].mean()
    res[n] = dict(level=[round(float(v), 5) for v in p], excess_over_far_dark=[round(float(v - base), 5) for v in p])
    print(n, 'rows', res['rows'], 'level at d -60..-40 %.4f' % base, 'excess at d = -24 -16 -12 -8 -4 -2 0 +4 +8 +16:',
          ' '.join('%+.4f' % (p[list(D).index(d)] - base) for d in (-24, -16, -12, -8, -4, -2, 0, 4, 8, 16)))
json.dump(res, open(out, 'w'), indent=1)

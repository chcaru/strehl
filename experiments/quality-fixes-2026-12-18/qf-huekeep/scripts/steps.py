"""Lane qf-huekeep: hue steps between neighbouring above-white pixels, for `pre`, today and the switch,
in the uncoded whole-frame light of a QFK_FULL dump. Separates a step the scene has (in `pre`) from
one the curve makes.

usage: python steps.py <full dump name>
Pairs: right and down neighbours, both pixels above white (so `pre` is known for both), both over 20
nits in both arms, saturation over 0.01 in all three. Subsets: the gamut boundary (hdr_gamut acted on
either pixel in either arm) and the white boundary (largest channel of pre 1 to 1.5).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import D, Y2020, hue, load, sat, uv709, uv2020  # noqa: E402

name = sys.argv[1]
idx, pre, light, flg, meta = load(name)
W, H = meta['width'], meta['height']
ab = (idx & 0x80000000) != 0
lin = np.int64(idx[ab] & 0x7FFFFFFF)
p = pre[ab]
t0 = np.fromfile(D + name + '-full-today.f32', dtype=np.float32).reshape(-1, 3)[lin].astype(np.float64)
t1 = np.fromfile(D + name + '-full-prod.f32', dtype=np.float32).reshape(-1, 3)[lin].astype(np.float64)
g = ((flg[ab] & 1) | ((flg[ab] >> 6) & 1)) == 1
pos = {int(v): k for k, v in enumerate(lin)}
cp, c0, c1 = uv709(p), uv2020(t0), uv2020(t1)
hp, h0, h1 = hue(cp), hue(c0), hue(c1)
ok = (sat(cp) > 0.01) & (sat(c0) > 0.01) & (sat(c1) > 0.01) & (t0 @ Y2020 > 20) & (t1 @ Y2020 > 20)
a_list, b_list = [], []
for off in (1, W):
    nb = lin + off
    k = np.array([pos.get(int(v), -1) for v in nb])
    valid = k >= 0
    if off == 1:
        valid &= (lin % W) != W - 1
    a_list.append(np.nonzero(valid)[0])
    b_list.append(k[valid])
a = np.concatenate(a_list)
b = np.concatenate(b_list)
keep = ok[a] & ok[b]
a, b = a[keep], b[keep]


def rate(h, m):
    d = np.abs((h[a][m] - h[b][m] + 180) % 360 - 180)
    return 100 * np.mean(d > 10), np.median(d)


wb = p.max(1) <= 1.5
for lab, m in (('all above-white pairs', np.ones(len(a), bool)), ('gamut boundary', g[a] | g[b]),
               ('white boundary', wb[a] | wb[b])):
    rp, rt, rh = rate(hp, m), rate(h0, m), rate(h1, m)
    print(f'{name} {lab}: pairs {m.sum()}; share with a hue step over 10 deg (median step): pre {rp[0]:.2f} % '
          f'({rp[1]:.2f}), today {rt[0]:.2f} % ({rt[1]:.2f}), hue {rh[0]:.2f} % ({rh[1]:.2f})')

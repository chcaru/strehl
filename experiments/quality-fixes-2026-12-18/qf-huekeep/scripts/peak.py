"""Lane qf-huekeep: the 1000-nit peak's gamut map on the cyan glint cores, by brightness, and an
offline alternative (scale to the peak, chromaticity kept) that is not built.

usage: python peak.py <dump name>
Light recomputed from `pre` with the numpy copies in curves.py (checked against the dump first).
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
import curves as C  # noqa: E402
from hk import ARMS, Y709, Y2020, load, pc, sat, turn, uv709, uv2020  # noqa: E402

idx, pre, light, flg, meta = load(sys.argv[1])
ab = (idx & 0x80000000) != 0
p = pre[ab]
forms = (('today', 0, C.today), ('hue', 2, lambda v: C.hue_form(v)),
         ('hue-lum', 4, lambda v: C.hue_form(v, lum=True)))
print(f'{sys.argv[1]}: check of the numpy copies against the dump (above-white pixels)')
for nm, k, f in forms:
    lin = C.to_light(f(p))
    err = np.abs(C.gamut_blend(lin) - light[k][ab]).max()
    print(f'  {nm:7s} max |numpy - dump| {err:.4f} nits; over the peak before the map {np.sum(lin.max(1) > 1000)}; '
          f'a negative Rec.2020 channel {np.sum(lin.min(1) < 0)} of {len(p)}')
y = p @ Y709
cyan = (p[:, 0] < 0) & (p[:, 1] > 0) & (p[:, 2] > 0)
up = uv709(p)
print('cyan glint pixels by Y of pre: saturation / pre p50, whitened (saturation under half of pre), '
      '|turn| p50, Y of the light p50, over the peak before the map')
for lab, m in (('cores Y>=2', cyan & (y >= 2)), ('Y 2..4', cyan & (y >= 2) & (y < 4)),
               ('Y 4..8', cyan & (y >= 4) & (y < 8)), ('Y>=8', cyan & (y >= 8))):
    print(f'{lab}: n={m.sum()}')
    for nm, k, f in forms:
        lin = C.to_light(f(p[m]))
        for gn, g in (('blend (product)', C.gamut_blend), ('scale (not built)', C.gamut_scale)):
            L = g(lin)
            c = uv2020(L)
            s = sat(c) / sat(up[m])
            t = np.abs(turn(c, up[m]))
            print(f'  {nm:7s} {gn:17s} sat {np.median(s):.3f} whitened {100 * np.mean(s < 0.5):5.1f} % '
                  f'|turn| {np.median(t):5.2f}  Y {np.median(L @ Y2020):5.0f} nits  over peak '
                  f'{100 * np.mean(lin.max(1) > 1000):5.1f} %')

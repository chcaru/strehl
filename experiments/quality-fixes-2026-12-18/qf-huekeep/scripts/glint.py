"""Lane qf-huekeep: hue and saturation of each arm against `pre`, by set (P1 and the report).

usage: python glint.py <dump name> [arm,arm,...]
Sets: the cyan glint cores of P1 (R < 0 < G, 0 < B, Y709 >= 2), the cyan glints from Y 1 to 2,
in-gamut highlights (no channel under 0, Y709 >= 1, i.e. over 203 nits before the curve), and all
above-white pixels. Per arm: median |turn| and signed median turn (u'v' about D65, degrees),
saturation ratio arm / pre (u'v' distance from D65), luminance ratio arm / today, share of the set
where hdr_gamut acted.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import ARMS, Y709, Y2020, load, pc, sat, turn, uv709, uv2020  # noqa: E402

name = sys.argv[1]
idx, pre, light, flg, meta = load(name)
arms = sys.argv[2].split(',') if len(sys.argv) > 2 else ARMS[:6]
above = (idx & 0x80000000) != 0
y = pre @ Y709
cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
sets = [
    ('P1 cyan glint cores (Y>=2)', cyan & (y >= 2)),
    ('cyan glints Y 1..2', cyan & (y >= 1) & (y < 2)),
    ('in-gamut highlights Y>=1', (pre.min(1) >= 0) & (y >= 1)),
    ('all above white', above),
]
up = uv709(pre)
today_y = light[0] @ Y2020
print(f'{name}: {meta}')
print('per arm: |turn| p50, signed turn p50 (deg, u\'v\' about D65); saturation arm/pre p50; '
      'luminance arm/today p50; gamut map acted %')
for lab, m in sets:
    m = m & (sat(up) > 0.005)
    print(f'{lab}: n={m.sum()}')
    if m.sum() < 10:
        continue
    for a in arms:
        k = ARMS.index(a)
        c = uv2020(light[k][m])
        t = turn(c, up[m])
        s = sat(c) / sat(up[m])
        lr = (light[k][m] @ Y2020) / np.maximum(today_y[m], 1e-9)
        acted = 100 * np.mean((flg[m] >> k) & 1)
        print(f'  {a:6s} |turn| {np.median(np.abs(t)):6.2f}  signed {np.median(t):+6.2f}  '
              f'p5/50/95 |turn| {pc(np.abs(t))}  sat {np.median(s):.3f}  lum {np.median(lr):.3f}  '
              f'gamut {acted:5.1f} %')

"""Lane qf-huekeep: the candidate forms against today on the above-white pixels of a dump.

usage: python forms.py <dump name> [arm,arm,...]
Per arm: luminance (Rec.2020 Y of the light) arm/today p5/p50/p95; the largest Rec.2020 channel
arm/today p50/p99/max; share of pixels whose largest channel rises over today's by more than 1 %;
largest rise of any channel in nits; gamut map acted (share); hue |turn| and saturation against pre
(p50, p95), by band of today's luminance.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import ARMS, Y2020, load, pc, sat, turn, uv709, uv2020  # noqa: E402

name = sys.argv[1]
idx, pre, light, flg, meta = load(name)
arms = sys.argv[2].split(',') if len(sys.argv) > 2 else ARMS[:6]
above = (idx & 0x80000000) != 0
up = uv709(pre)
t0 = light[0][above]
y0 = t0 @ Y2020
m0 = t0.max(1)
print(f'{name}: above-white pixels {above.sum()} ({100 * above.sum() / meta["pixels"]:.3f} % of the frame)')
for a in arms:
    k = ARMS.index(a)
    L = light[k][above]
    yl = (L @ Y2020) / np.maximum(y0, 1e-9)
    ml = L.max(1) / np.maximum(m0, 1e-9)
    rise = (L - t0).max(1)
    print(f'  {a:6s} lum/today {pc(yl)}  max ch/today p50/p99/max {np.median(ml):.3f}/{np.percentile(ml, 99):.3f}/'
          f'{ml.max():.3f}  max ch +1 %: {100 * np.mean(ml > 1.01):.2f} %  largest rise {rise.max():.1f} nits  '
          f'gamut {100 * np.mean((flg[above] >> k) & 1):.1f} %')
print('by today\'s light: |turn| p50/p95 and saturation/pre p50 per arm')
for b0, b1 in ((203, 300), (300, 450), (450, 700), (700, 1001)):
    m = (y0 >= b0) & (y0 < b1) & (sat(up[above]) > 0.005)
    if m.sum() < 30:
        continue
    cells = []
    for a in arms:
        k = ARMS.index(a)
        c = uv2020(light[k][above][m])
        t = np.abs(turn(c, up[above][m]))
        cells.append(f'{a} {np.median(t):.2f}/{np.percentile(t, 95):.1f} s{np.median(sat(c) / sat(up[above][m])):.2f}')
    print(f'  today Y [{b0},{b1}) n={m.sum():>7}: ' + ' | '.join(cells))

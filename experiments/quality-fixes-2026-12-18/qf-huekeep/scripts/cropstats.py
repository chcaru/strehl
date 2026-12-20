"""Lane qf-huekeep: numbers for an owner crop: above-white pixels in the window, P1 cores, today's and
the switch's turn and saturation against pre, luminance ratio, cores whitened, from a dump.

usage: python cropstats.py <dump> <x0> <y0> <w> <h>
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import Y709, Y2020, load, sat, turn, uv709, uv2020  # noqa: E402

name = sys.argv[1]
x0, y0, w, h = map(int, sys.argv[2:6])
idx, pre, light, flg, meta = load(name)
W = meta['width']
i = np.int64(idx & 0x7FFFFFFF)
x, y = i % W, i // W
ab = (idx & 0x80000000) != 0
m = ab & (x >= x0) & (x < x0 + w) & (y >= y0) & (y < y0 + h) & (sat(uv709(pre)) > 0.005)
yy = pre @ Y709
cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
up = uv709(pre)
print(f'{name} window {x0},{y0} {w}x{h}: above-white pixels {m.sum()} ({100 * m.sum() / (w * h):.1f} %), '
      f'cyan cores Y>=2 {np.sum(m & cyan & (yy >= 2))}, Y>=8 {np.sum(m & cyan & (yy >= 8))}, '
      f'in-gamut over 203 nits {np.sum(m & (pre.min(1) >= 0) & (yy >= 1))}')
for lab, k in (('today', 0), ('switch', 6)):
    c = uv2020(light[k][m])
    t = turn(c, up[m])
    s = sat(c) / sat(up[m])
    lum = (light[k][m] @ Y2020) / np.maximum(light[0][m] @ Y2020, 1e-9)
    print(f'  {lab:6s}: |turn| p50 {np.median(np.abs(t)):.2f} deg (signed {np.median(t):+.2f}); saturation/pre p50 '
          f'{np.median(s):.2f}; whitened (sat under half of pre) {100 * np.mean(s < 0.5):.1f} %; '
          f'luminance/today p50 {np.median(lum):.2f}, p5 {np.percentile(lum, 5):.2f}')

"""Lane qf-huekeep: windows for the cost pairs (each cost named in the record gets a pair).

usage: python pick2.py <dump> <cost> [size=384]
cost: white  - cyan cores whitened by the peak's map with `hue` but not today (saturation of the light
               under half of `pre`'s);
      dim    - above-white pixels whose luminance with `hue` is under 0.8 of today's, weighted by the
               shortfall;
      steps  - above-white neighbour pairs with a hue step over 10 degrees in `hue` and not in `pre`
               (white boundary: `pre` max 1 to 1.5).
Prints the best windows on a grid of size/2 with the count inside and the window's median figures.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import Y709, Y2020, hue, load, sat, uv709, uv2020  # noqa: E402

name, cost = sys.argv[1], sys.argv[2]
S = int(sys.argv[3]) if len(sys.argv) > 3 else 384
idx, pre, light, flg, meta = load(name)
W, H = meta['width'], meta['height']
ab = (idx & 0x80000000) != 0
i = np.int64(idx & 0x7FFFFFFF)
x, y = i % W, i // W
L0, L1 = light[0], light[6]
up, u0, u1 = uv709(pre), uv2020(L0), uv2020(L1)
s0, s1 = sat(u0) / np.maximum(sat(up), 1e-9), sat(u1) / np.maximum(sat(up), 1e-9)
r = (L1 @ Y2020) / np.maximum(L0 @ Y2020, 1e-9)
yy = pre @ Y709
cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
if cost == 'white':
    wgt = (ab & cyan & (yy >= 2) & (s1 < 0.5) & (s0 >= 0.5)).astype(float)
elif cost == 'dim':
    wgt = np.where(ab & (r < 0.8) & (L0 @ Y2020 > 20), 0.8 - r, 0.0)
elif cost == 'steps':
    order = np.argsort(i)
    si = i[order]
    hp, h1 = hue(up), hue(u1)
    ok = ab & (sat(up) > 0.01) & (sat(u1) > 0.01) & (L1 @ Y2020 > 20) & (pre.max(1) <= 1.5)
    wgt = np.zeros(len(i))
    for off in (1, W):
        pos = np.minimum(np.searchsorted(si, i + off), len(si) - 1)
        j = order[pos]
        found = (si[pos] == i + off) & ok & ok[j]
        dh1 = np.abs((h1 - h1[j] + 180) % 360 - 180)
        dhp = np.abs((hp - hp[j] + 180) % 360 - 180)
        wgt += (found & (dh1 > 10) & (dhp <= 10)).astype(float)
else:
    raise SystemExit('cost: white, dim or steps')
step = S // 2
gx, gy = x // step, y // step
acc = np.zeros(((H // step) + 1, (W // step) + 1))
np.add.at(acc, (gy, gx), wgt)
win = acc[:-1, :-1] + acc[1:, :-1] + acc[:-1, 1:] + acc[1:, 1:]
print(f'{name} {cost}: total weight {wgt.sum():.1f}')
for k in np.argsort(win.ravel())[::-1][:6]:
    ty, tx = divmod(k, win.shape[1])
    x0, y0 = tx * step, ty * step
    m = ab & (x >= x0) & (x < x0 + S) & (y >= y0) & (y < y0 + S)
    print(f'   x {x0} y {y0} size {S}: weight {win[ty, tx]:.1f}; above-white px {m.sum()}; luminance hue/today '
          f'p50 {np.median(r[m]):.3f} p5 {np.percentile(r[m], 5):.3f}; whitened (sat < half of pre) today '
          f'{100 * np.mean(s0[m] < 0.5):.1f} % hue {100 * np.mean(s1[m] < 0.5):.1f} %')

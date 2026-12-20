"""Lane qf-huekeep: windows for the owner's crops, from a dump (today against the switch's form).

usage: python pick.py <dump> [size=384] [arm=6]
Ranks windows on a grid of size/2 steps by the sum of dE ITP (today against the arm) over above-white
pixels; also the windows with the most cyan glint cores at Y >= 8 (where the peak whitens) and the
most in-gamut highlights.
"""
import sys

import numpy as np

sys.path.insert(0, 'C:/strehl-scratch/impl/qf-huekeep/scripts')
from hk import Y709, de_itp, itp, load  # noqa: E402

name = sys.argv[1]
S = int(sys.argv[2]) if len(sys.argv) > 2 else 384
arm = int(sys.argv[3]) if len(sys.argv) > 3 else 6
idx, pre, light, flg, meta = load(name)
W, H = meta['width'], meta['height']
ab = (idx & 0x80000000) != 0
i = np.int64(idx & 0x7FFFFFFF)
x, y = i % W, i // W
d = de_itp(itp(light[0]), itp(light[arm]))
yy = pre @ Y709
cyan = (pre[:, 0] < 0) & (pre[:, 1] > 0) & (pre[:, 2] > 0)
step = S // 2


def rank(weight, label, n=6):
    gx, gy = x // step, y // step
    acc = np.zeros(((H // step) + 1, (W // step) + 1))
    np.add.at(acc, (gy, gx), weight)
    win = acc[:-1, :-1] + acc[1:, :-1] + acc[:-1, 1:] + acc[1:, 1:]
    o = np.argsort(win.ravel())[::-1][:n]
    print(label)
    for k in o:
        ty, tx = divmod(k, win.shape[1])
        print(f'   x {tx * step} y {ty * step} size {S}: {win[ty, tx]:.1f}')


rank(np.where(ab, d, 0), 'most change (sum dE ITP over above-white pixels)')
rank((ab & cyan & (yy >= 2)).astype(float), 'most cyan glint cores (Y >= 2)')
rank((ab & cyan & (yy >= 8)).astype(float), 'most bright cyan cores (Y >= 8)')
rank((ab & (pre.min(1) >= 0) & (yy >= 1)).astype(float) * d, 'in-gamut highlights over 203 nits, weighted by dE')

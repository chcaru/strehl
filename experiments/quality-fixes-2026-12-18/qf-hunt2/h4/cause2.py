"""Second half of cause.py, from the squares it kept: python cause2.py <subject>
a) in how many planes is any px of the net locked to the lattice at that plane's own light (+3 stops)?
b) the four sites of green in the fold, as mean and slopes: how far the sites stand from what the mean's own slope says, in the
   net, for the quads with no site on the clamp's floor and for those with one to three sites on it; and the same in the planes."""
import sys

import lines as L
from lines import mat
import numpy as np

mat.guard()
s = sys.argv[1]
C = np.load(mat.G / f'qf-hunt2/h4/cubes-{s}.npz')
X, Y = mat.corner(s)
W = mat._window(s).whole
M = np.array(mat.MATRIX[s], 'f4').T
R = 32


def parts(v):
    """[row of quads, column of quads]: LH and HL of the sites less the slope of their mean."""
    a, b, c, d = v[0::2, 0::2], v[0::2, 1::2], v[1::2, 0::2], v[1::2, 1::2]
    m = (a + b + c + d) / 4
    g = np.pad(m, 1, mode='edge')
    return (b + d - a - c) / 4 - (g[1:-1, 2:] - g[1:-1, :-2]) / 8, (c + d - a - b) / 4 - (g[2:, 1:-1] - g[:-2, 1:-1]) / 8, m


for key in C.files:
    x, y = map(int, key.split(','))
    p = C[key]
    sl = np.s_[y - Y - R:y - Y + R, x - X - R:x - X + R]
    w = np.array(W[sl], 'f4')
    f = lambda a: L.codes((a / mat.WHITE) @ M * 8)
    on = L.locked(f(w), x - R, y - R)[0] >= 2
    on[:6] = on[-6:] = on[:, :6] = on[:, -6:] = False
    if on.sum() < 30:
        print(key, 'no net in the fold itself'); continue
    n = [int((L.locked(f(q.astype('f4')), x - R, y - R)[0][on] >= 2).sum()) for q in p]
    lo = p[..., 1].min(0)
    pin = (w[..., 1] <= lo + np.maximum(.002 * w[..., 1], .5)).reshape(R, 2, R, 2).sum((1, 3))
    net = on.reshape(R, 2, R, 2).sum((1, 3)) >= 3
    lh, hl, m = parts(w[..., 1])
    res = np.hypot(lh, hl)
    one = [np.median(np.hypot(*parts(q[..., 1].astype('f4'))[:2])[net]) for q in p]
    t = lambda k: f'{int(k.sum())} quads, {np.median(res[k]):.1f} DN' if k.sum() > 5 else f'{int(k.sum())} quads'
    print(key, f'net {on.sum()} px; planes with any of it locked: {sum(v > 0 for v in n)} of {len(n)}, the most {max(n)} px (plane {int(np.argmax(n))}) | site residual in the net:'
          f' free of the clamp {t(net & (pin == 0))}; half on it {t(net & (pin > 0) & (pin < 4))}; whole on it {t(net & (pin == 4))}; the planes, middle {np.median(one):.1f} DN, sharpest {one[mat.sharp(s, x, y)]:.1f} DN')

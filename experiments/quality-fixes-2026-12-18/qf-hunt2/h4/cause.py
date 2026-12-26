"""Who makes the net? python cause.py <subject> <x,y> [<x,y> ...]   (master px; a square of 64 round each)
Reads that square of every placed plane once. In the px where the finished merge is locked to the lattice it gives: how much of
the merge's own alternation each plane carries (least squares; 1 = all of it), the share of px where the merge (before
the glint layer and the finish) lies ON the lowest or the highest of all planes (the last clamp), and on even and odd rows
and columns apart; and what the same figures are in the rest of the square."""
import sys

import lines as L
from lines import mat
import numpy as np

mat.guard()
s = sys.argv[1]
at = [tuple(int(v) for v in q.split(',')) for q in sys.argv[2:]]
X, Y = mat.corner(s)
R = 32
sl = [np.s_[y - Y - R:y - Y + R, x - X - R:x - X + R] for x, y in at]
P = [np.stack(q) for q in zip(*([np.array(p[c]) for c in sl] for p in (mat.plane(s, k) for k in range(mat.count(s)))))]
np.savez_compressed(mat.G / f'qf-hunt2/h4/cubes-{s}.npz', **{f'{x},{y}': p for (x, y), p in zip(at, P)})
W = mat._window(s).whole
B = L.codes
bright = 3.
for (x, y), c, p in zip(at, sl, P):
    m = np.array(W[c], 'f4')
    fin = np.array(mat.finished(s)[c], 'f4')
    lit = B(fin * 2**bright)
    u, d, what = L.locked(lit, x - R, y - R)
    on = u >= 2
    on[:6] = on[-6:] = False
    on[:, :6] = on[:, -6:] = False
    print(f'{s} {x},{y}: net px {on.sum()} (at +3 stops), the most {u[on].max() if on.any() else 0:.1f} codes')
    if on.sum() < 12:
        continue
    for ch in range(3):
        dm = L.modes(np.ascontiguousarray(m[..., ch]))
        name = max(('dx', 'dy'), key=lambda n: np.abs(dm[n][on]).mean())
        t = dm[name][on]
        coef = np.array([(L.modes(np.ascontiguousarray(q[..., ch].astype('f4')))[name][on] * t).sum() / max((t * t).sum(), 1e-9) for q in p])
        lo, hi = p[..., ch].min(0), p[..., ch].max(0)
        tol = np.maximum(.002 * np.abs(m[..., ch]), .5)
        pin = (m[..., ch] <= lo + tol), (m[..., ch] >= hi - tol)
        yy, xx = np.mgrid[:2 * R, :2 * R]
        par = (yy if name == 'dy' else xx) & 1
        f = lambda q, w: '%3.0f %%' % (100 * q[w].mean()) if w.any() else '-'
        print('   ', 'RGB'[ch], name, 'rms of the net %.1f DN on a level of %.0f' % (np.sqrt((t * t).mean()), m[..., ch][on].mean()),
              '| planes carry: most %+.2f (plane %d), least %+.2f, middle %+.2f' % (coef.max(), coef.argmax(), coef.min(), np.median(coef)),
              '| on lowest: even', f(pin[0], on & (par == 0)), 'odd', f(pin[0], on & (par == 1)), 'outside', f(pin[0], ~on),
              '| on highest: even', f(pin[1], on & (par == 0)), 'odd', f(pin[1], on & (par == 1)), 'outside', f(pin[1], ~on))

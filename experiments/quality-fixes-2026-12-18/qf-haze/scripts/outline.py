"""The glint lane's outline figure (qf-flakeline/line.py, read where it lies) on this lane's finished crops, before the restoration.

    python outline.py <name=file.f32> [...]          files of r0
Camera green of the four sites at picture resolution, over the pin (15872 DN). Printed: the share of the flakes' outline with a dark line, the light 6 to 12 px
inside over the 0.6 s raws, and the light at (3085, 4922) (7 x 7 px) over plane 74's 0.6 s and 6 s raws where those windows reach it.
The restoration is not in the crop, so the dark-line share does not compare with the glint lane's 20.8 %; the light inside does (0.824 with the restoration off).
"""
import os
import sys

import numpy as np

sys.dont_write_bytecode = True
P = 'C:/strehl-scratch/impl/wt/qf-review-flakeline/experiments/quality-fixes-2026-12-18/qf-flakeline'
sys.path[:0] = [P]
here = os.getcwd()
import line as L  # noqa: E402
import rawpic  # noqa: E402

import fold as F  # noqa: E402

x0, y0, w, h = F.RECTS[0]


def green(p):
    s = np.fromfile(p, np.float32).reshape(12, h, w)[F.SLOTS['g']] / 15872
    g = np.zeros((2 * h, 2 * w), np.float32)
    for i, (a, b) in enumerate(((0, 0), (1, 0), (0, 1), (1, 1))):
        g[b::2, a::2] = s[i]
    return g


cut = lambda g, x, y, n, m: g[y - 2 * y0:y - 2 * y0 + m, x - 2 * x0:x - 2 * x0 + n].astype(float)  # noqa: E731
short = rawpic.gather('flakes', 'short', 74, L.X, L.Y, L.W, L.H)[0][..., 1] * 9.94
long_ = rawpic.gather('flakes', 'base', 74, L.X, L.Y, L.W, L.H)[0][..., 1]
near = {}
for n, t, k in (('0.6 s', 'short', 9.94), ('6 s', 'base', 1)):
    v = rawpic.gather('flakes', t, 74, 3082, 4919, 7, 7)[0][..., 1] * k
    near[n] = float(v.mean())
print('(3085,4922): raws %s (windows of 280 px round the flakes: a value from outside them is not valid)' % near)
for n, g in [('0.6 s raws', short), ('6 s raws', long_)] + [(a.split('=')[0], green(a.split('=')[1])) for a in sys.argv[1:]]:
    at = float(cut(g, 3082, 4919, 7, 7).mean()) if g.shape[0] > 1000 else float('nan')
    g = cut(g, L.X, L.Y, L.W, L.H) if g.shape[0] > 1000 else g
    _, dip = L.lines(g)
    print('%-16s dark line on %5.1f %% of the outline; light inside over the 0.6 s raws %.3f; green at (3085,4922) %.4f' % (
        n, 100 * dip.mean(), np.median(g[L.inside] / short[L.inside]), at), flush=True)

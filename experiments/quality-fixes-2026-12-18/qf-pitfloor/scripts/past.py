"""Is the grain that a form holds grain, or foreign light?    python -B past.py      (light; after choice.py two and three)

The test is the review's (its ground5.py), asked of every form. A px has foreign light when it is over the brightest of the 17 planes round the cell's own sharp plane by 20 % and 3 DN, all smoothed
by 1.5 px. Fixed before any form was read: a cell counts as HELD only with grain over 0.7, r over 0.8 (choice.py) and foreign light in at most 2 % of its px; the count at 1 and 5 % is printed too.
Also the mirror: px under the darkest of the 17 planes by 20 % and 3 DN. Controls: a copy of plane A, and the range taken 96 px off, which must fail. Replay only, but for the engine's row."""
import sys

import numpy as np
from scipy.ndimage import gaussian_filter

import choice
import fold

choice.light_only()
G = lambda v: gaussian_filter(v.astype(np.float32), 1.5)      # noqa: E731
total = {}
for tag in sys.argv[1:] or ('cyA', 'cyB', 'beP', 'beF'):
    fold.CUT.clear()
    S = fold.opened(tag)
    z, y = (np.load('G:/strehl-work/qf-pitfloor/stage/choice-%s-%s.npz' % (tag, s)) for s in ('three', 'two'))
    inner = (lambda v: v[256:2816, 2048:]) if tag == 'beF' else (lambda v: v)
    dev = inner(fold.picture(S.device(), 1))
    J = choice.Judge(tag, inner(z['today']), dev)
    h, w = J.a.shape
    P = np.pad(np.kron(J.pair, np.ones((48, 48), int)), ((0, h - 48 * J.R), (0, w - 48 * J.K)), constant_values=-99)
    top, low = np.zeros((h, w), np.float32), np.full((h, w), 1e9, np.float32)
    for i in range(S.n):
        m = np.abs(P - i) <= 8
        if m.any():
            v = G(inner(fold.picture(S.raw(i)[:12], 1)))
            top[m], low[m] = np.maximum(top[m], v[m]), np.minimum(low[m], v[m])
    arms = {'plane A': J.a, 'engine, today': dev} | {n: inner(z[n]) for n in z.files} | {'control: 96 px off': inner(y['cf, scales sure 96 off'])}
    print('%s: %d cells, %d lost | held: at most 2 %% foreign (1 %%, 5 %%; no such test) | px with foreign light: lost cells, all cells, %% | px too dark, all cells, %%' % (tag, J.all.sum(), J.lost.sum()))
    for n, v in arms.items():
        g, r = J.score(v)[:2]
        s = G(v)
        f = J.mean((s > np.maximum(1.2 * top, top + 3)).astype(float), 0)
        d = J.mean((s < np.minimum(low / 1.2, low - 3)).astype(float), 0)
        ok = (g > .7) & (r > .8) & J.lost
        q = np.array([(ok & (f <= c)).sum() for c in (.02, .01, .05, 1)] + [J.lost.sum(), f[J.lost].sum(), f[J.all].sum(), d[J.all].sum(), J.all.sum()])
        total[n] = total.get(n, 0) + q
        print('  %-20s %3d (%3d %3d; %3d) | %5.2f %5.2f | %5.2f' % (n, *q[:4], 100 * q[5] / q[4], 100 * q[6] / q[8], 100 * q[7] / q[8]), flush=True)
print('all windows: %d lost of %d' % (total['plane A'][4], total['plane A'][8]))
for n, q in total.items():
    print('  %-20s %3d (%3d %3d; %3d) | %5.2f %5.2f | %5.2f' % (n, *q[:4], 100 * q[5] / q[4], 100 * q[6] / q[8], 100 * q[7] / q[8]))

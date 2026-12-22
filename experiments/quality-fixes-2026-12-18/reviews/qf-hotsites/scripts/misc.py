"""Question 5b: the level of each shot against the first in planes 7 and 91 of pass 1, from the whole lit picture, for comparison with the
gains the ten windows give. Question 3: the four sites the finder maps in the 0.5 s stack, against the light round them.

    python -B misc.py"""
import numpy as np
from scipy import ndimage as ndi

import rv

G = rv.groups(rv.P1)
xy, lh, _ = rv.read_map(rv.S / 'maps' / 'hs-p1.txt')
for k in (7, 91, 50):
    fr = [f for f in rv.group(rv.P1, G[k])]
    for f in fr:
        rv.repair(f, xy, lh)
    b = [ndi.uniform_filter(f.astype(np.float32) - 512, 65)[::16, ::16] for f in fr]
    m = (b[0] > 60) & (b[0] < 4000)
    for q in (1, 2, 3):
        r = b[q][m] / b[0][m]
        # 1000 draws of 32 x 32 px-block neighbourhoods are not independent; the halves of the frame show the spread
        h = np.nonzero(m)[1] < m.shape[1] / 2
        print('plane %d shot %d over shot 1: median %.5f, sum ratio %.5f; left half %.5f right half %.5f (%d places)' % (
            k, q + 1, np.median(r), b[q][m].sum() / b[0][m].sum(), np.median(r[h]), np.median(r[~h]), m.sum()))
S = [(243, 159), (6717, 3007), (2118, 5558), (9044, 5900)]
x, y = np.array(S).T
rx, ry = rv.ring_xy(x, y)
g5 = rv.groups(rv.S05)
rows = []
for k in range(0, len(g5), 4):
    f = rv.decode(rv.S05, g5[k][0]).astype(np.float32) - 512
    r = f[ry, rx]
    rows.append(np.c_[f[y, x] - np.median(r, 1), np.median(r, 1), r.max(1) - r.min(1)])
rows = np.array(rows)
for i, s in enumerate(S):
    e, m, sp = rows[:, i].T
    c = np.polyfit(m, e, 1)
    print(s, 'excess median %.1f, 10/90 %% %.1f %.1f; surroundings 10/50/90 %% %.0f %.0f %.0f; excess = %.3f x surroundings + %.1f; correlation %.2f' % (
        np.median(e), *np.percentile(e, [10, 90]), *np.percentile(m, [10, 50, 90]), *c, np.corrcoef(m, e)[0, 1]))
    print('   ', ' '.join('%.0f/%.0f' % (a, b) for a, b in zip(e, m)))

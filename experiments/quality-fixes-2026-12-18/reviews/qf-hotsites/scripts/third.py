"""The author's 'a third of 351 repairs on dark ground with real light on the site lost light': whose light was it? A green's twin is
always the same photosite, so if that site is itself hot (dark frames), the witness reads its excess and not the picture's light.

    python -B third.py <the author's truth-all.npz>"""
import collections
import sys

import numpy as np

import rv

T = np.load(sys.argv[1])
dark = np.load(rv.S / 'work' / 'dark8-excess.npy', mmap_mode='r')
v, new, med = (T[k].astype(np.float64) for k in ('v', 'new', 'med'))
tw = T['twin'].astype(np.float64)
w = np.where(np.isnan(tw), (T['before'].astype(np.float64) + T['after']) / 2, tw)
var = lambda q: .404 * np.maximum(q, 0) + 1.334 ** 2                               # noqa: E731
sig = np.sqrt(var(med))
real = np.isfinite(w) & (new != v) & (w - med > 4 * sig) & (w - med > 10) & (med < 30)
s = np.sqrt(var(new) + var(w))
low = real & (w - new > 4 * s) & (w - new > .1 * np.maximum(w, 0)) & (w - new > 10)
print('real light by the author\'s rule on dark ground', real.sum(), 'lost', low.sum(), 'by a twin', (real & np.isfinite(tw)).sum())
SEQ = [(0, 0), (1, 0), (1, -1), (0, -1)]
tot, hotw = 0, 0
bys = collections.Counter()
for a, g, m in np.argwhere(real):
    bys[a] += 1
    if not np.isfinite(tw[a, g, m]):
        continue
    x, y = int(T['x'][a]), int(T['y'][a])
    qy, qx = y + SEQ[m][0], x + SEQ[m][1]
    # the other greens of the group that saw member-0 place (qy, qx)
    e = [dark[qy - SEQ[k][0], qx - SEQ[k][1]] for k in range(4) if k != m and (qx - SEQ[k][1] + qy - SEQ[k][0]) % 2 == 1]
    tot += 1
    hotw += max(e) >= 5
print('of the %d by a twin, the twin is a hot site itself (5 DN or more in the 8 s dark frames) in %d' % (tot, hotw))
print('sites', len(bys), 'the ten with the most', bys.most_common(10), 'losses DN 50/100 %', np.percentile((w - new)[low], [50, 100]).round(0) if low.any() else '')

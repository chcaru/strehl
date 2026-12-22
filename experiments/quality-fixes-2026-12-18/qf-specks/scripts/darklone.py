"""qf-specks: would the parked switch's own-frame test take the dark frames' particle events?

    python -I darklone.py <darks.npz> <out txt>

STREHL_SITE_HITS looks for a site over the largest of its eight same-colour neighbours at 2 sites (every colour, green
too) by 8 sigma and 320 electrons (129 DN at ISO 100), then looks again without the floor over the 5 x 5 round it. For
every event of 40 DN and more at a quiet site: does its brightest site pass, and what is the brightest thing left once
the found site, and every site of its 5 x 5 over 8 sigma, are repaired? Dark frames, so the witnesses are quiet."""
import sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

z = np.load(sys.argv[1])
E, C, M, names = z['exc'], z['clu'], z['meta'], z['names']
key = E[:, 2].astype(np.int64) * sp.W + E[:, 1].astype(np.int64)
u, cnt = np.unique(key, return_counts=True)
k = C[:, 2].astype(np.int64) * sp.W + C[:, 1].astype(np.int64)
once = cnt[np.searchsorted(u, k)] == 1
C = C[once & (C[:, 3] >= 40) & (M[C[:, 0].astype(int), 1] == 100)]
by = {}
for c in C:
    by.setdefault(int(c[0]), []).append(c)


def one(f):
    d, n = str(names[f]).rsplit('\\', 1)
    a = sp.decode(d, n)
    o = []
    for c in by[f]:
        x, y = int(c[1]), int(c[2])
        if not (6 < x < sp.W - 6 and 6 < y < sp.H - 6):
            continue
        nb = max(int(a[y + dy, x + dx]) for dy, dx in sp.RB)
        ok = a[y, x] - nb > max(8 * sp.sigma(max(nb, 0)), 320 * sp.GAIN100)
        w = a[y - 5:y + 6, x - 5:x + 6].astype(int).copy()
        if ok:
            q = w[3:8, 3:8]
            q[q > 8 * sp.sigma(0.0)] = 0
        o.append((c[3], c[4], c[5], ok, w.max()))
    return o


with ThreadPoolExecutor(4) as ex:
    R = np.array([r for o in ex.map(one, by) for r in o])
L = []
for lo, hi in ((40, 129), (129, 200), (200, 400), (400, 1000), (1000, 1e5)):
    q = (R[:, 0] >= lo) & (R[:, 0] < hi)
    t = q & (R[:, 3] == 1)
    L.append('brightest site %5d to %6d DN: %3d events, taken %3d; brightest left within 5 sites of the taken: median %.0f, most %.0f DN' % (
        lo, hi, q.sum(), t.sum(), np.median(R[t, 4]) if t.any() else 0, R[t, 4].max() if t.any() else 0))
print('\n'.join(L))
open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')

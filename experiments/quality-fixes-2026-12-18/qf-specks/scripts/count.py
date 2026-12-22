"""qf-specks: one-shot specks per frame and per second in a scan of four-shot groups.

    python -I count.py <scan npz> [<scan npz> ...]

Only sites on dark ground for the rate (the group's median under 10 DN), over 60 DN, against the area of such ground:
the scan's own dark share. Recurrence: the same sensor site again in another group of the same scan."""
import sys
import numpy as np
from scipy.stats import chi2
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

for f in sys.argv[1:]:
    z = np.load(f)
    R, M = z['rows'], z['meta']
    print(f.rsplit('/', 1)[-1], 'groups', len(M), 'meta columns', M.shape[1])
    print('  first meta rows', M[:3].round(3).tolist())
    # rows: ordinal, member, x, y, value, excess, median, witness share, shutter, ISO, group
    for sh in sorted(set(R[:, 8])):
        g = np.array(sorted(set(R[R[:, 8] == sh, 10].astype(int))))
        q = (R[:, 8] == sh)
        dk = q & (R[:, 6] < 10)
        share = M[g][:, -1].mean() if M.shape[1] else np.nan
        for T in (60, 100, 129, 200, 400, 1000):
            n = int((dk & (R[:, 5] >= T)).sum())
            a = int((q & (R[:, 5] >= T)).sum())
            lo, hi = (chi2.ppf(.025, 2 * n) / 2 if n else 0), chi2.ppf(.975, 2 * n + 2) / 2
            print('  %.4g s, %d groups, over %4d DN: %4d in all, %4d on dark ground [%.1f, %.1f], a shot %.3f in all' % (sh, len(g), T, a, n, lo, hi, a / 4 / len(g)))
    q = R[:, 5] >= 129
    k = R[q, 3].astype(np.int64) * sp.W + R[q, 2].astype(np.int64)
    u, c = np.unique(k, return_counts=True)
    print('  over 129 DN: %d specks at %d sites, %d sites seen again in another group' % (q.sum(), len(u), (c > 1).sum()))

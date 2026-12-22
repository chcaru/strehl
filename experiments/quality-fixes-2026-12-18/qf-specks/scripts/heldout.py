"""qf-specks: the lit-background condition on captures it was not chosen on: does the count fall to the hits' own rate?

    python -I heldout.py <scan npz> [...]

Hits fall evenly on the sensor. The dark ground's count over its share of the sensor says how many the whole frame
should hold; what stands beyond that is something else. Over 129 DN (the switch's floor), longest exposure only.
Dark ground: median of the eight under 10 DN. Repeats: the same sensor site in another plane, which a hit cannot do."""
import sys
import numpy as np
from scipy.stats import chi2
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import sp

for f in sys.argv[1:]:
    z = np.load(f)
    R, M = z['rows'], z['meta']
    s = M[:, 1].max()
    share = M[M[:, 1] == s, 4].mean()
    R = R[(R[:, 8] == s) & (R[:, 5] >= 129.3)]
    n = int((R[:, 6] < 10).sum())
    lo, hi = chi2.ppf(.025, 2 * n) / 2 / share, chi2.ppf(.975, 2 * n + 2) / 2 / share
    print('%s, %.3g s, dark share %.2f: expected on the whole frame %.0f [%.0f, %.0f]' % (f.rsplit('/', 1)[-1], s, share, n / share, lo, hi))
    k = R[:, 3].astype(np.int64) * sp.W + R[:, 2].astype(np.int64)
    u, c = np.unique(k, return_counts=True)
    rep = np.isin(k, u[c > 1])
    for name, w in (('as parked', R[:, 5] > 0), ('background under 1 x excess', R[:, 6] < R[:, 5]), ('background under 0.5 x excess', R[:, 6] < .5 * R[:, 5]),
                    ('  and the other shots under 0.1', (R[:, 6] < .5 * R[:, 5]) & (R[:, 7] < .1))):
        print('   %-30s %4d taken, %3d of them on repeated sites' % (name, w.sum(), (w & rep).sum()))

"""qf-review-specks: the review's detector on inputs that must and must not be called a strike.

    python -I recall.py <planted detector npz> <strikes npy> <pool npy>

Must: planted strikes. Must not: the 200 real points of the pool (seen by the other shots) and the empty places."""
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import cap
z = np.load(sys.argv[1])
R, P = z['rows'], z['plants']
rise = R[:, 4] - R[:, 9]
share = (np.nanmax(R[:, 5:8], 1) - R[:, 9]) / np.maximum(rise, 1)
na = 4 * cap.sigma(np.maximum(R[:, 9] / R[:, 12], 0)) * R[:, 12] / np.maximum(rise, 1)
ok = (rise > 40) & (share < .2) & (R[:, 10] == 0) & ~(np.isfinite(R[:, 11]) & (R[:, 11] / np.maximum(rise, 1) >= np.maximum(.35, na)))
have = {tuple(r) for r in R[ok][:, :4].astype(int).tolist()}
got = np.array([any((int(p[0]), int(p[1]), int(p[2]) + a, int(p[3]) + b) in have for a in (-1, 0, 1) for b in (-1, 0, 1)) for p in P])
print('planted sites %d; share called a strike, by strength planted and the light at the place' % len(P))
A = sorted(set(P[:, 4]))
print('%16s ' % 'DN' + ' '.join('%6d' % a for a in A))
for lo, hi in ((-1000, 10), (10, 60), (60, 300), (300, 1500), (1500, 20000)):
    q = (P[:, 5] >= lo) & (P[:, 5] < hi)
    print('%6d to %6d ' % (lo, hi) + ' '.join('%6.2f' % got[q & (P[:, 4] == a)].mean() if (q & (P[:, 4] == a)).any() else '     -' for a in A), ' n', q.sum())
K, L = np.load(sys.argv[2]), np.load(sys.argv[3])
near = lambda s: ((K[:, 0] == s[0]) & (K[:, 1] == s[1]) & (abs(K[:, 2] - s[2]) <= 1) & (abs(K[:, 3] - s[3]) <= 1)).any()
for k, n in ((3, 'real points'), (4, 'empty places')):
    print('%s in the list of strikes: %d of %d' % (n, sum(near(s) for s in L[L[:, 4] == k]), (L[:, 4] == k).sum()))

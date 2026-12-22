"""qf-fringes: is a patch's leftover offset the same in two measurements? python -I same.py <a.npy> <b.npy> ...pairs
One shift and scale is taken out of each table on the patches both count; then the correlation of the two leftovers, the
slope, and what is left of a after b is taken away. Placebo: b's leftovers dealt to other patches (largest of 200)."""
import sys, numpy as np
def lsq(A, v):
    w = np.ones(len(v))
    for _ in range(15): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / .1))
    return v - A @ h
N = sys.argv[1:]; rng = np.random.default_rng(4); nm = lambda f: f.replace('\\', '/').split('/')[-1][:-4]
for fa, fb in zip(N[::2], N[1::2]):
    a, b = ({(r[0], r[1]): r for r in np.load(f)} for f in (fa, fb))
    for c, k in ((4, 'red'), (8, 'blue')):
        K = [q for q in a if q in b and a[q][c + 3] > 0 and b[q][c + 3] > 0]; n = len(K)
        if n < 10: print(nm(fa), nm(fb), k, n, 'patches: too few'); continue
        p = (np.array(K) - [4752, 3168]) / 1000; o, z = np.ones(n), np.zeros(n); A = np.r_[np.c_[p[:, 0], o, z], np.c_[p[:, 1], z, o]]
        u, v = (lsq(A, np.r_[[t[q][c] for q in K], [t[q][c + 1] for q in K]]) for t in (a, b)); m = lambda e: np.median(np.hypot(e[:n], e[n:])); r = np.corrcoef(u, v)[0, 1]
        P = [np.corrcoef(u, np.r_[v[:n][i], v[n:][i]])[0, 1] for i in (rng.permutation(n) for _ in range(200))]
        print('%s and %s, %s: %d patches; leftovers %.2f and %.2f px; correlation %+.2f (placebo at most %+.2f); a less b %.2f px' % (nm(fa), nm(fb), k, n, m(u), m(v), r, max(P), m(u - v)))

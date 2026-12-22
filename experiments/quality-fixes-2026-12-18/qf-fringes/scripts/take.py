"""qf-fringes: how much of the lens's error each patch takes, by the patch's colour.
python -I take.py <master npy> <red ppm, tx, ty applied> <blue ppm, tx, ty>
Each patch's whole displacement (leftover + correction applied) along the line from the fitted centre, over its distance:
a scale of its own, in ppm. Grouped by thirds of green over the colour (white-balanced light); patches nearer than 1500 px
are left out (little to read). Spread between groups against spread within, and 2000 deals of the colours to other patches.
Then models left out by blocks of the picture: the scale may go with one or two colour ratios."""
import sys, numpy as np
rng = np.random.default_rng(9); t = np.load(sys.argv[1]); U = list(map(float, sys.argv[2:8])); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]


def lsq(A, v, c=.1):
    w = np.ones(len(v))
    for _ in range(15): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / c))
    return h


for c, m, k, (s, tx, ty) in ((4, 12, 'red', U[:3]), (8, 13, 'blue', U[3:])):
    q = t[t[:, c + 3] > 0]; p = (q[:, :2] - [4752, 3168]) / 1000; n = len(q); L = q[:, c:c + 2] + [tx, ty] + s * 1e-3 * p; o, z = np.ones(n), np.zeros(n)
    A = np.r_[np.c_[p[:, 0], o, z], np.c_[p[:, 1], z, o]]; h = lsq(A, np.r_[L[:, 0], L[:, 1]]); r = p + h[1:] / h[0]; R = np.hypot(*r.T); own = ((L) * r).sum(1) / R ** 2 * 1e3
    far = R > 1.5; g = np.log(q[:, 2] / q[:, m]); b = np.log(q[:, 13 if c == 4 else 12] / q[:, m])
    for nm, a in (('green over ' + k, g), (('blue' if c == 4 else 'red') + ' over ' + k, b)):
        x, y = a[far], own[far]; Q = np.digitize(x, np.percentile(x, [33, 67])); M = [np.median(y[Q == i]) for i in range(3)]; D = [abs(np.median(y[j == 2]) - np.median(y[j == 0])) for j in (rng.permutation(Q) for _ in range(2000))]
        print('%-5s by %-15s ' % (k, nm) + '; '.join('%.1f to %.1f: %+.0f ppm (middle half %+.0f to %+.0f, n %d)' % (np.exp(x[Q == i].min()), np.exp(x[Q == i].max()), M[i], *np.percentile(y[Q == i], [25, 75]), (Q == i).sum()) for i in range(3)) + '; first to last third %.0f ppm, as large in %.1f %% of deals' % (M[2] - M[0], 100 * np.mean(np.array(D) >= abs(M[2] - M[0]))))
    blk = (q[:, 0] // 1584).astype(int) + 6 * (q[:, 1] // 1584).astype(int); ff = np.r_[blk, blk]; v = np.r_[L[:, 0], L[:, 1]]
    def cv(X):
        e = np.zeros(2 * n)
        for i in np.unique(blk): e[ff == i] = v[ff == i] - X[ff == i] @ lsq(X[ff != i], v[ff != i])
        e = np.hypot(e[:n], e[n:]); return np.median(e), np.percentile(e, 90)
    st = lambda a: (a - a.mean()) / a.std(); f = lambda *w: np.c_[(A, *(np.r_[p[:, 0] * st(a), p[:, 1] * st(a)][:, None] for a in w))]
    P = [cv(f(g[i], b[i])) for i in (rng.permutation(n) for _ in range(20))]
    print('      left out: one scale %.2f / %.2f px; scale goes with green ratio %.2f / %.2f; with both ratios %.2f / %.2f (placebo %.2f to %.2f / %.2f to %.2f)' % (*cv(A), *cv(f(g)), *cv(f(g, b)), min(x[0] for x in P), max(x[0] for x in P), min(x[1] for x in P), max(x[1] for x in P)))

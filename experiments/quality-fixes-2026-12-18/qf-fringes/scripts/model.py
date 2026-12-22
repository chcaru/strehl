"""qf-fringes: which description of the tiles' offsets holds. python -I model.py <npy> [<npy> ...] (fr.tiles tables)
Red (blue) against green, fitted four ways and scored on tiles left out (five folds, median size of what is left):
nothing; one shift and one scale (what the engine's refinement can do); the same with a scale that depends on how much of
the colour could be green's light (green over red, raw light); placebo: the same ratio dealt to the wrong tiles."""
import sys, numpy as np
W, H = 9504, 6336
for f in sys.argv[1:]:
    t = np.load(f); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]; rng = np.random.default_rng(3)
    for c, m, k in ((4, 12, 'red'), (8, 13, 'blue')):
        q = t[t[:, c + 3] > 0]; n = len(q)
        if n < 25: print(f, k, n, 'tiles: too few'); continue
        p = (q[:, :2] - [W / 2, H / 2]) / 1000; d = q[:, c:c + 2]; a = q[:, 2] / np.maximum(q[:, m], 1e-9); a = np.minimum(a, np.percentile(a, 98)); a = (a - a.mean()) / a.std(); b = rng.permutation(a)
        o, z = np.ones(n), np.zeros(n)
        X = lambda s: np.r_[np.c_[p[:, 0], o, z, *([p[:, 0] * s, s, z] if s is not None else [])], np.c_[p[:, 1], z, o, *([p[:, 1] * s, z, s] if s is not None else [])]]
        fold = rng.permutation(n) % 5; v = np.r_[d[:, 0], d[:, 1]]; ff = np.r_[fold, fold]
        def cv(A):
            e = np.zeros(2 * n)
            for i in range(5):
                w = np.ones((ff != i).sum())
                for _ in range(10): b_ = np.linalg.lstsq(A[ff != i] * w[:, None], v[ff != i] * w, rcond=None)[0]; r = np.abs(v[ff != i] - A[ff != i] @ b_); w = np.sqrt(1 / np.maximum(1, r / .1))
                e[ff == i] = v[ff == i] - A[ff == i] @ b_
            e = np.hypot(e[:n], e[n:]); return np.median(e), np.percentile(e, 90), b_
        r = [np.hypot(*d.T)]; s1, s2, s3 = cv(X(None)), cv(X(a)), cv(X(b))
        print('%-14s %-4s %3d tiles: left, median / 90 %%: as it is %.2f / %.2f; one shift and scale %.2f / %.2f; with the ratio %.2f / %.2f (scale %+.0f ppm, %+.0f ppm per s.d. of green over %s); placebo %.2f / %.2f'
              % (f.replace('\\', '/').split('/')[-1][:-4], k, n, np.median(r[0]), np.percentile(r[0], 90), *s1[:2], *s2[:2], s2[2][0] * 1e3, s2[2][3] * 1e3, k, *s3[:2]))

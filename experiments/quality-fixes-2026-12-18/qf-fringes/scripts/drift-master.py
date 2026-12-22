"""qf-fringes stage 2: drift.py's slides (raw frames) against the offsets in a master of the same capture.
python -I drift-master.py <drift npy> <master npy> [<master npy> ...]
A patch's slide is taken at its sharpest measured plane. Patches are kept where the slide of k-1 to k and of k to k+1 agree
within 0.35 px, so a wrong slide is left out by its own evidence. Scored on blocks left out; placebo: slides dealt to other
patches. The two inputs share no computation: the slide is green against green in raw frames."""
import sys, numpy as np
a = np.load(sys.argv[1]); B = {}
for r in a:
    q = (r[1], r[2]); u = r[-8:]
    if u[3] > 0 and u[7] > 0 and np.hypot(u[0] + u[4], u[1] + u[5]) < .35 and (q not in B or r[4] > B[q][0]): B[q] = (r[4], (u[0] - u[4]) / 2, (u[1] - u[5]) / 2, r[0])


def lsq(A, v):
    w = np.ones(len(v))
    for _ in range(15): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / .1))
    return h


for f in sys.argv[2:]:
    t = np.load(f); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]; rng = np.random.default_rng(1)
    for c, k in ((4, 'red'), (8, 'blue')):
        q = np.array([r for r in t if r[c + 3] > 0 and (r[0], r[1]) in B]); s = np.array([B[(r[0], r[1])] for r in q]); n = len(q)
        if n < 20: print(f, k, n, 'too few'); continue
        p = (q[:, :2] - [4752, 3168]) / 1000; o, z = np.ones(n), np.zeros(n); A = np.r_[np.c_[p[:, 0], o, z], np.c_[p[:, 1], z, o]]; v = np.r_[q[:, c], q[:, c + 1]]; sl = np.r_[s[:, 1], s[:, 2]]; sl = sl - A @ lsq(A, sl)
        blk = (q[:, 0] // 1584).astype(int) + 6 * (q[:, 1] // 1584).astype(int); ff = np.r_[blk, blk]; mag = lambda e: np.median(np.hypot(e[:n], e[n:]))
        def cv(x):
            M = A if x is None else np.c_[A, x]; e = np.zeros(2 * n)
            for b in np.unique(blk): e[ff == b] = v[ff == b] - M[ff == b] @ lsq(M[ff != b], v[ff != b])
            return mag(e)
        P = [cv(np.r_[sl[:n][i], sl[n:][i]]) for i in (rng.permutation(n) for _ in range(40))]; h = lsq(np.c_[A, sl], v); rr = v - A @ lsq(A, v)
        print('%-10s %-4s %3d patches: slide %.3f px a plane; offset %.3f px, one shift and scale %.3f, with the slide %.3f (placebo %.3f to %.3f); distance %+.2f planes; correlation %+.2f' % (f.replace('\\', '/').split('/')[-1][:-4], k, n, mag(sl), mag(v), cv(None), cv(sl), min(P), max(P), h[3], np.corrcoef(rr, sl)[0, 1]))

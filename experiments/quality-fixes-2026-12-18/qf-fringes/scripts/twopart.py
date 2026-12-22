"""qf-fringes: the engine's two-part model (colour-components.rs) against the offsets in a finished master.
python -I twopart.py <name.npy> <red ppm applied> <red tx> <red ty> <blue ppm> <blue tx> <blue ty>
What the lens did to a patch = what the master still shows + the correction the render applied (profile and refinement).
The model: a share phi = a G / C of the colour's raw light is green's and stays with green; the rest moves by t + e r, so
the patch moves by (1 - phi) (t + e r). a = 0 is one shift and scale. Scored on blocks left out; placebo: the shares dealt
to other patches. White balance 1.784 / 2.573 turns the master's balanced light back into raw light."""
import sys, numpy as np
t = np.load(sys.argv[1]); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]; V = list(map(float, sys.argv[2:8])); rng = np.random.default_rng(2)
for c, m, k, wb, a0, (s, tx, ty) in ((4, 12, 'red', 1.784, .18, V[:3]), (8, 13, 'blue', 2.573, .17, V[3:])):
    q = t[t[:, c + 3] > 0]; n = len(q); p = (q[:, :2] - [4752, 3168]) / 1000; o, z = np.ones(n), np.zeros(n)
    v = np.r_[q[:, c] + tx + s * 1e-3 * p[:, 0], q[:, c + 1] + ty + s * 1e-3 * p[:, 1]]; g = q[:, 2] / np.maximum(q[:, m], 1e-9) * wb
    blk = (q[:, 0] // 1584).astype(int) + 6 * (q[:, 1] // 1584).astype(int); ff = np.r_[blk, blk]
    def fit(A, v):
        w = np.ones(len(v))
        for _ in range(15): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / .1))
        return h
    def go(a, g=g):
        w = 1 - np.minimum(a * g, .95); A = np.r_[np.c_[p[:, 0] * w, w, z], np.c_[p[:, 1] * w, z, w]]; e = np.zeros(2 * n)
        for b in np.unique(blk): e[ff == b] = v[ff == b] - A[ff == b] @ fit(A[ff != b], v[ff != b])
        e = np.hypot(e[:n], e[n:]); return np.median(e), np.percentile(e, 90), fit(A, v)[0] * 1e3, np.median(1 - w)
    r = {a: go(a) for a in (0, .06, .12, a0, .24, .3)}; P = [go(a0, g[rng.permutation(n)])[0] for _ in range(20)]
    print(sys.argv[1].replace('\\', '/').split('/')[-1][:-4], k, n, 'patches; left at median / 90 %, own scale, green part:', '; '.join('a %.2f: %.2f / %.2f px, %+.0f ppm, %.0f %%' % (a, *x[:3], 100 * x[3]) for a, x in r.items()), '; placebo at %.2f: %.2f to %.2f' % (a0, min(P), max(P)))

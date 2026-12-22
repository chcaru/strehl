"""qf-fringes: the engine's own two-part model (colour-components.rs) against raw frames. python -I share.py <pooled raw npy> ...
A raw red (blue) site holds its own band plus a share a of green's light (a = 0.18 red, 0.17 blue, raw units). In a tile the
green part is phi = a G / C of the colour. If the lens displaces only the own band, the tile's offset is (1 - phi) (t + e r).
Prints what is left of the tiles' offsets for a = 0 (one scale), the record's a, and the best a, and the own band's scale e."""
import sys, numpy as np
for f in sys.argv[1:]:
    t = np.load(f); t = t[t[:, 3] >= np.percentile(t[:, 3], 40)]
    for c, m, a0, k in ((4, 12, .18, 'red'), (8, 13, .17, 'blue')):
        q = t[(t[:, c + 2] > .65) & (np.hypot(t[:, c], t[:, c + 1]) < 3.4)]; p = (q[:, :2] - [4752, 3168]) / 1000; v = np.r_[q[:, c], q[:, c + 1]]; o = np.ones(len(q))
        def fit(a):
            w = 1 - np.minimum(a * q[:, 2] / np.maximum(q[:, m], 1e-9), .98); A = np.r_[np.c_[p[:, 0] * w, w, 0 * o], np.c_[p[:, 1] * w, 0 * o, w]]; u = np.ones(len(v))
            for _ in range(20): b = np.linalg.lstsq(A * u[:, None], v * u, rcond=None)[0]; r = np.abs(v - A @ b); u = np.sqrt(1 / np.maximum(1, r / .15))
            e = (v - A @ b).reshape(2, -1); return np.median(np.hypot(*e)), np.percentile(np.hypot(*e), 90), b, np.median(1 - w)
        S = np.arange(0, .3, .02); best = min(S, key=lambda a: fit(a)[0])
        print('%-22s %-4s %3d tiles, green over %s in raw light %.1f median; ' % (f[:-4], k, len(q), k, np.median(q[:, 2] / q[:, m])) + '; '.join('a %.2f: left %.2f / %.2f px, own scale %+.0f ppm, shift (%+.2f, %+.2f), green part %.0f %%' % (a, *r[:2], r[2][0] * 1e3, *r[2][1:], 100 * r[3]) for a, r in ((a, fit(a)) for a in (0, a0, best))))

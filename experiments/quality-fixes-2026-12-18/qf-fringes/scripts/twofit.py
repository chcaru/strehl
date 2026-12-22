"""qf-fringes: can the two-part red be fitted from the finished colour, and would the picture itself say whether it needs it?
python -I twofit.py <name.npy> <red ppm, tx, ty applied> [...more pictures, five words each]
On one-scale masters: patches move by (1 - a G/R) (t + e r). Share a, scale e and shift t fitted on half the picture's blocks
and scored on the other half, both ways, 50 deals of the blocks; a = 0 is one scale. Printed: the fitted a and e, what is
left, and in how many deals the two-part fit wins on the half it has not seen."""
import sys, numpy as np
def lsq(A, v):
    w = np.ones(len(v))
    for _ in range(12): h = np.linalg.lstsq(A * w[:, None], v * w, rcond=None)[0]; w = np.sqrt(1 / np.maximum(1, np.abs(v - A @ h) / .1))
    return h
S = np.arange(0, .29, .02); rng = np.random.default_rng(6)
for i in range(1, len(sys.argv), 4):
    t = np.load(sys.argv[i]); s, tx, ty = map(float, sys.argv[i + 1:i + 4]); t = t[t[:, 3] >= np.percentile(t[:, 3], 50)]; q = t[t[:, 7] > 0]; n = len(q); p = (q[:, :2] - [4752, 3168]) / 1000; z = np.zeros(n)
    v = np.r_[q[:, 4] + tx + s * 1e-3 * p[:, 0], q[:, 5] + ty + s * 1e-3 * p[:, 1]]; g = q[:, 2] / q[:, 12] * 1.784; blk = (q[:, 0] // 1056).astype(int) + 9 * (q[:, 1] // 1056).astype(int); U = np.unique(blk)
    A = {}
    for a in S: w = 1 - np.minimum(a * g, .95); A[a] = np.r_[np.c_[p[:, 0] * w, w, z], np.c_[p[:, 1] * w, z, w]]
    lo = lambda e: np.minimum(np.abs(e), .5).sum(); R = []
    for _ in range(50):
        k = np.isin(blk, rng.choice(U, len(U) // 2, replace=False))
        for tr in (k, ~k):
            f = np.r_[tr, tr]; H = {a: lsq(A[a][f], v[f]) for a in S}; b = min(S, key=lambda a: lo(v[f] - A[a][f] @ H[a])); m = lambda a: (lambda e: np.hypot(e[:len(e) // 2], e[len(e) // 2:]))(v[~f] - A[a][~f] @ H[a]); e0, e1 = m(0), m(b)
            R.append([b, H[b][0] * 1e3, np.median(e0), np.median(e1), np.percentile(e0, 90), np.percentile(e1, 90), np.sqrt((np.minimum(e1, 1.5) ** 2).mean()) < np.sqrt((np.minimum(e0, 1.5) ** 2).mean())])
    R = np.array(R); print('%-10s %3d patches: share %.2f (middle 80 %% %.2f to %.2f), own scale %+.0f ppm; unseen half: one scale %.2f / %.2f px, two-part %.2f / %.2f px; two-part wins %.0f %% of deals' % (sys.argv[i].replace('\\', '/').split('/')[-1][:-4], n, np.median(R[:, 0]), *np.percentile(R[:, 0], [10, 90]), np.median(R[:, 1]), *np.median(R[:, [2, 4]], 0), *np.median(R[:, [3, 5]], 0), 100 * R[:, 6].mean()))

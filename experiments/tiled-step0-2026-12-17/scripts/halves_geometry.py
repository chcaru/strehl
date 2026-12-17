"""Lane step0-analysis: the geometry between two half-stack masters (separate renders).

    python -I halves_geometry.py <odd master> <even master> [tile=512]

Per 512 px tile on a grid (textured tiles only), the shift between the halves by the same estimator detail.py uses;
then a least-squares similarity (scale, rotation, translation) over the tiles, and the residual. A scale term means
a translation per tile cannot align the halves inside a tile: the shift then changes by scale x tile size across it.
"""
import sys

import numpy as np

import detail as D

a, b = D.luma(sys.argv[1]), D.luma(sys.argv[2])
T = int(sys.argv[3]) if len(sys.argv) > 3 else 512
H, W = a.shape
rows = []
for cy in range(T // 2, H - T // 2 + 1, T):
    for cx in range(T // 2, W - T // 2 + 1, T):
        ta = a[cy - T // 2:cy + T // 2, cx - T // 2:cx + T // 2]
        tb = b[cy - T // 2:cy + T // 2, cx - T // 2:cx + T // 2]
        if ta.mean() <= 0 or ta.std() / ta.mean() < 0.15:
            continue
        _, _, (dx, dy), _ = D.tile_spectra(ta, tb, 1.0, True)
        rows.append((cx, cy, dx, dy))
r = np.array(rows)
x, y = r[:, 0] - W / 2, r[:, 1] - H / 2
# ta(p) = tb(p - d): model d = (s-1) p_rot + t, small angle: dx = k x - q y + tx, dy = q x + k y + ty
A = np.zeros((2 * len(r), 4))
A[0::2] = np.c_[x, -y, np.ones_like(x), np.zeros_like(x)]
A[1::2] = np.c_[y, x, np.zeros_like(x), np.ones_like(x)]
bb = r[:, 2:4].reshape(-1)
keep = np.hypot(r[:, 2], r[:, 3]) < 20
for _ in range(6):
    rows2 = np.repeat(keep, 2)
    sol, *_ = np.linalg.lstsq(A[rows2], bb[rows2], rcond=None)
    rr = np.hypot(*(A @ sol - bb).reshape(-1, 2).T)
    keep = rr < max(3 * np.median(rr[keep]), 0.2)
print('robust fit on %d of %d tiles' % (keep.sum(), len(keep)))
res = (A @ sol - bb).reshape(-1, 2)[keep]
print('tiles %d; shift |d| median %.3f px, p90 %.3f px' % (len(r), np.median(np.hypot(r[:, 2], r[:, 3])),
                                                           np.percentile(np.hypot(r[:, 2], r[:, 3]), 90)))
print('similarity between halves: scale - 1 = %.2e (%.0f ppm), rotation %.2e rad, translation (%.3f, %.3f) px' % (
    sol[0], sol[0] * 1e6, sol[1], sol[2], sol[3]))
print('  shift change across one %d px tile from the scale: %.3f px' % (T, abs(sol[0]) * T))
print('residual after the similarity: rms %.3f px, p90 %.3f px' % (np.sqrt(np.mean((res ** 2).sum(1))),
                                                                 np.percentile(np.hypot(res[:, 0], res[:, 1]), 90)))

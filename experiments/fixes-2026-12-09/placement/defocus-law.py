"""Is the tile residual a law of defocus? (placement lane, fix round 2026-12-09)

  python defocus-law.py <report dir> <render log.txt> [<out.npz>]

Per tile (tx, ty), the kept rows' residuals r_ij = d - pred against the chosen map are integrated into
per-frame offsets u_k (least squares on u_j - u_i, plain weights, a 1e-6 ridge), gauge: u = 0 at the
tile's focus f (median of the rows' pair midpoints; linear interpolation between frames). Then the
offsets of all tiles are binned by defocus k - f. A law of defocus shared by the tiles shows as a tight
curve (small spread across tiles in each bin, compared with the spread of u itself); a field that is
local in space but not in defocus does not collapse.
"""
import csv
import sys
from collections import defaultdict

import numpy as np

rep, logp = sys.argv[1:3]
log = open(logp, errors='replace').read()
use_ladder = 'in-focus map chosen' not in log
tr = list(csv.DictReader(open(f'{rep}/infocus-tracks.csv')))
pre = 'ladder_' if use_ladder else ''
A = np.array([complex(1 + float(r[pre + 'g']), float(r[pre + 'rot'])) for r in tr])
B = np.array([complex(float(r[pre + 'tx']), float(r[pre + 'ty'])) for r in tr])
tiles = defaultdict(list)
for r in csv.DictReader(open(f'{rep}/infocus-tiles.csv')):
    if r['kept'] != '1':
        continue
    i, j = int(r['i']), int(r['j'])
    p = complex(float(r['px']), float(r['py']))
    d = complex(float(r['dx']), float(r['dy']))
    x = (p - B[i]) / A[i]
    tiles[(int(r['tx']), int(r['ty']))].append((i, j, d - (A[j] * x + B[j] - p), p))

out = []  # (tx, ty, px, py, f, k, u)
fit_rms = []
for (tx, ty), rows in tiles.items():
    if len(rows) < 6:
        continue
    ks = sorted({k for i, j, _, _ in rows for k in (i, j)})
    ix = {k: n for n, k in enumerate(ks)}
    M = np.zeros((len(rows), len(ks)))
    rhs = np.array([r for _, _, r, _ in rows])
    for n, (i, j, _, _) in enumerate(rows):
        M[n, ix[j]] += 1
        M[n, ix[i]] -= 1
    N = M.T @ M + 1e-6 * np.eye(len(ks))
    u = np.linalg.solve(N, M.T @ rhs.real) + 1j * np.linalg.solve(N, M.T @ rhs.imag)
    fit_rms.append(np.sqrt(np.mean(np.abs(rhs - M @ u) ** 2)))
    f = float(np.median([0.5 * (i + j) for i, j, _, _ in rows]))
    u0 = np.interp(f, ks, u.real) + 1j * np.interp(f, ks, u.imag)
    u = u - u0
    p = rows[0][3]
    for k, v in zip(ks, u):
        out.append((tx, ty, p.real, p.imag, f, k, v))
print('tiles', len({(o[0], o[1]) for o in out}), 'per-tile integration fit rms %.3f px (closure)' % np.median(fit_rms))
arr = np.array([(o[4], o[5], o[6].real, o[6].imag, o[2], o[3]) for o in out])
dk = arr[:, 1] - arr[:, 0]
print(' defocus   n     mean dx  sd dx    mean dy  sd dy   (plane px)')
for lo in range(-24, 25, 2):
    s = (dk >= lo) & (dk < lo + 2)
    if s.sum() < 20:
        continue
    print('  %+3d..%+3d %5d  %+.3f  %.3f   %+.3f  %.3f' % (lo, lo + 2, s.sum(), arr[s, 2].mean(), arr[s, 2].std(),
                                                           arr[s, 3].mean(), arr[s, 3].std()))
# How much of u (|dk| <= 3, where the fold takes content) a shared law explains
near = np.abs(dk) <= 3
law_y = np.zeros(len(arr)); law_x = np.zeros(len(arr))
for lo in np.arange(-3.0, 3.01, 0.5):
    s = near & (dk >= lo - 0.25) & (dk < lo + 0.25)
    if s.sum():
        law_x[s] = arr[s, 2].mean(); law_y[s] = arr[s, 3].mean()
print('near focus (|k - f| <= 3): u rms x %.3f y %.3f; after a shared law of defocus x %.3f y %.3f' % (
    np.sqrt(np.mean(arr[near, 2] ** 2)), np.sqrt(np.mean(arr[near, 3] ** 2)),
    np.sqrt(np.mean((arr[near, 2] - law_x[near]) ** 2)), np.sqrt(np.mean((arr[near, 3] - law_y[near]) ** 2))))
if len(sys.argv) > 3:
    np.savez(sys.argv[3], arr=arr)

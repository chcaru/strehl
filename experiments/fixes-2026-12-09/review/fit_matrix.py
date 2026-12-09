"""Fit the 3x3 colour map from the camera-linear measurement output to the BT.709 linear master.

  python fit_matrix.py <cam.tiff (quad resolution)> <master.tiff (full resolution)> <out .npy>

Both from renders of the same capture and arm. The master is box-averaged 2x2 onto the quad grid; a
3x3 matrix M (master = M cam, no offset) is fitted by least squares on unclipped mid-level pixels
(every channel between 2 % and 60 % of the camera output's 99.9th percentile). Saved: M and its
inverse; the fit residual (relative rms) is printed. fold_rawref.py uses row 1 of inv(M) to turn the
master back into camera green (white-balanced), so its contrast is the RAW green's.
"""
import sys

import numpy as np
import tifffile

cam = tifffile.imread(sys.argv[1]).astype(np.float64)
m = tifffile.memmap(sys.argv[2])
h, w = cam.shape[:2]
rng = np.random.default_rng(0)
ys = rng.integers(0, h, 400000)
xs = rng.integers(0, w, 400000)
C = cam[ys, xs]
Mv = np.zeros_like(C)
for dy in (0, 1):
    for dx in (0, 1):
        Mv += np.asarray(m[2 * ys + dy, 2 * xs + dx], np.float64)
Mv /= 4
hi = np.percentile(C, 99.9, axis=0)
ok = ((C > 0.02 * hi) & (C < 0.6 * hi)).all(1)
X, Y = C[ok], Mv[ok]
M = np.linalg.lstsq(X, Y, rcond=None)[0].T
res = Y - X @ M.T
print('pixels', ok.sum(), 'M =\n', M, '\nrelative rms residual per channel', np.sqrt((res ** 2).mean(0)) / Y.mean(0))
print('inverse row 1 (camera green from master RGB):', np.linalg.inv(M)[1])
np.save(sys.argv[3], np.stack([M, np.linalg.inv(M)]))

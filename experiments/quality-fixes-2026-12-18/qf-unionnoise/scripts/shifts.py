"""qf-unionnoise: where one picture lies against another, by depth and by place, from noise.py's 128 px tiles.

    python -B shifts.py <..-shifts.npz> <u result.depth.tif> <u lum.npy>

Tiles of the animal only (light over three times the open ground's). Pixels of the full-size picture."""
import sys

import cv2
import numpy as np
import tifffile

s = np.load(sys.argv[1])
z = tifffile.TiffFile(sys.argv[2]).pages[0].asarray()
y = np.load(sys.argv[3])
H, W = s[s.files[0]].shape
z = cv2.resize(z, (W, H), interpolation=cv2.INTER_AREA)
m = np.median(y[:H * 128, :W * 128].reshape(H, 128, W, 128).transpose(0, 2, 1, 3).reshape(H, W, -1), 2)
k = m > 3 * np.percentile(m, 10)
k[:2] = k[-2:] = False
k[:, :2] = k[:, -2:] = False
xx, yy = np.meshgrid((np.arange(W) + .5) * 128 - 4752, (np.arange(H) + .5) * 128 - 3168)
for n in sorted({f[:-3] for f in s.files}):
    dx, dy = s[n + '_dx'], s[n + '_dy']
    print('\n%s: %d tiles, median length %.3f px, 90th %.3f' % (n, k.sum(), np.median(np.hypot(dx, dy)[k]), np.percentile(np.hypot(dx, dy)[k], 90)))
    for lo in range(0, 321, 30):
        q = k & (z >= lo) & (z < lo + 30)
        if q.sum() > 15:
            A = np.c_[np.ones(q.sum()), xx[q] / 1000, yy[q] / 1000]
            fx, fy = (np.linalg.lstsq(A, d[q], rcond=None)[0] for d in (dx, dy))
            left = np.median(np.hypot(dx[q] - A @ fx, dy[q] - A @ fy))
            print('  planes %3d to %3d: %4d tiles, shift %+.3f %+.3f px, left over after a plane fit %.3f px' % (lo, lo + 30, q.sum(), np.median(dx[q]), np.median(dy[q]), left))

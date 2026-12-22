"""The crop as each block's own sharp plane shows it, twelve site planes: no fold, no clamp. For show.py; seams between blocks are to be expected.

    python sharp12.py <rect> <out.f32> [plane]      plane: that one plane everywhere
"""
import sys

import numpy as np
from scipy.ndimage import distance_transform_edt

import blocks as B
import fold as F

r = int(sys.argv[1])
R = B.Rect(r)
rx, ry, w, h = F.RECTS[r]
ix = distance_transform_edt(~B.use_[R.s], return_distances=False, return_indices=True)
k = np.repeat(np.repeat(B.k_[R.s][tuple(ix)].astype(np.int64), 16, 0), 16, 1)
if len(sys.argv) > 3:
    k[:] = int(sys.argv[3])
pas = F.last()[0]
out = np.zeros((12, h, w), np.float32)
for j in np.unique(k):
    m = k == j
    out[:, m] = F.raw('p%d-f%03d' % (pas, j), r, 13)[:12].numpy()[:, m]
out.tofile(sys.argv[2])

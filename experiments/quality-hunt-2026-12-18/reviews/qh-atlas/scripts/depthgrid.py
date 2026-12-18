"""Print a render's depth map (result.depth.tif, plane 0 = focus index, plane 1 = confidence) as a coarse grid.

  python -I depthgrid.py <result.depth.tif> [rows cols]
Each cell: median focus index of the cells whose confidence is above its median (orientation only; 8 px plane
cells = 16 px picture).
"""
import sys

import numpy as np
import tifffile

a = tifffile.imread(sys.argv[1]).astype(np.float32)
rows, cols = (int(sys.argv[2]), int(sys.argv[3])) if len(sys.argv) > 3 else (8, 12)
idx, conf = a[0], a[1]
h, w = idx.shape
print('shape', idx.shape, 'index range', float(idx.min()), float(idx.max()), 'conf median', float(np.median(conf)))
thr = np.median(conf)
for r in range(rows):
    line = []
    for c in range(cols):
        ys, xs = slice(r * h // rows, (r + 1) * h // rows), slice(c * w // cols, (c + 1) * w // cols)
        m = conf[ys, xs] > thr
        line.append('%5.1f' % float(np.median(idx[ys, xs][m])) if m.sum() > 10 else '   - ')
    print(' '.join(line))

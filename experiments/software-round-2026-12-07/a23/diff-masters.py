"""Where two linear masters differ: python diff-masters.py <a.tiff> <b.tiff>

Prints the number of differing pixels, the largest absolute and relative difference, and the
bounding box and row histogram (16 bands) of the differing pixels.
"""
import sys

import numpy as np
import tifffile

a = tifffile.memmap(sys.argv[1])
b = tifffile.memmap(sys.argv[2])
h = a.shape[0]
rows, cols, n, mx, rel = [], [], 0, 0.0, 0.0
for y0 in range(0, h, 512):
    x = np.asarray(a[y0:y0 + 512], dtype=np.float32)
    y = np.asarray(b[y0:y0 + 512], dtype=np.float32)
    d = np.abs(x - y)
    m = (d > 0).any(-1)
    if m.any():
        r, c = np.nonzero(m)
        rows.append(r + y0)
        cols.append(c)
        n += int(m.sum())
        mx = max(mx, float(d.max()))
        rel = max(rel, float((d / np.maximum(np.abs(x), 1e-3)).max()))
print('pixels differing', n, 'of', a.shape[0] * a.shape[1], 'max abs', mx, 'max rel', rel)
if n:
    r, c = np.concatenate(rows), np.concatenate(cols)
    print('bbox rows', r.min(), r.max(), 'cols', c.min(), c.max())
    print('row bands', np.histogram(r, bins=16, range=(0, h))[0].tolist())
    print('col bands', np.histogram(c, bins=16, range=(0, a.shape[1]))[0].tolist())

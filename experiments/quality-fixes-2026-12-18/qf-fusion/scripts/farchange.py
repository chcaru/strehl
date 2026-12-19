"""qf-fusion: how much a fix changes a master far from highlights.

    python -I farchange.py <base.tiff> <fix.tiff> [far_px]

Far: more than far_px (default 64) from any base pixel whose largest channel is over 1.0 (white), on a 1/8 grid.
Printed: the absolute change of the largest channel there (median, p99, p99.99, max), the share over 1e-3, and the
four 512 px tiles holding most of those pixels (where the far changes are).
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

b = tifffile.memmap(sys.argv[1], mode='r')
f = tifffile.memmap(sys.argv[2], mode='r')
far_px = int(sys.argv[3]) if len(sys.argv) > 3 else 64
H, W = b.shape[:2]
s = 8
bright = np.zeros((H // s + 1, W // s + 1), bool)
for y in range(0, H, 512):
    a = np.asarray(b[y:y + 512]).astype(np.float32)
    yy, xx = np.nonzero(a.max(-1) > 1.0)
    bright[(y + yy) // s, xx // s] = True
near = ndi.binary_dilation(bright, iterations=far_px // s + 1)
ds, counts = [], {}
for y in range(0, H, 512):
    a = np.asarray(b[y:y + 512]).astype(np.float32)
    c = np.asarray(f[y:y + 512]).astype(np.float32)
    yy, xx = np.mgrid[y:y + a.shape[0], 0:W]
    far = ~near[yy // s, xx // s]
    d = np.abs(c - a).max(-1)
    ds.append(d[far])
    big = far & (d > 1e-3)
    for x0 in range(0, W, 512):
        n = int(big[:, x0:x0 + 512].sum())
        if n:
            counts[(x0, y)] = n
d = np.concatenate(ds)
print('%s vs %s: far px %d; |change| p50 %.2e p99 %.2e p99.99 %.2e max %.2e; share over 1e-3 %.4f' % (
    sys.argv[1], sys.argv[2], d.size, np.percentile(d, 50), np.percentile(d, 99), np.percentile(d, 99.99), d.max(),
    (d > 1e-3).mean()))
print('  tiles with most far changes over 1e-3:', sorted(counts.items(), key=lambda kv: -kv[1])[:4])

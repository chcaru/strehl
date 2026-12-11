"""What moved between two renders: pixel counts of the sRGB result, and in the linear master which pixels have a
negative channel (D1 changes only how those are developed).

    python -I compare_tiff.py <dir a> <dir b>
"""
import sys

import numpy as np
import tifffile

a, b = sys.argv[1], sys.argv[2]
ra = tifffile.imread(a + '/result.tiff')
rb = tifffile.imread(b + '/result.tiff')
ma = tifffile.imread(a + '/master.tiff')
mb = tifffile.imread(b + '/master.tiff')
print('result', ra.shape, ra.dtype, 'master', ma.shape, ma.dtype)
print('masters equal:', np.array_equal(ma, mb))
diff = np.any(ra != rb, axis=-1)
n = int(diff.sum())
print('result pixels changed: %d of %d (%.1f per million)' % (n, diff.size, 1e6 * n / diff.size))
if n:
    d = np.abs(ra.astype(np.int64) - rb.astype(np.int64)).max(axis=-1)[diff]
    print('largest channel change (codes): %d; median %d' % (d.max(), int(np.median(d))))
    neg = np.any(ma < 0, axis=-1)
    print('changed pixels with a negative channel in the master: %d of %d' % (int((diff & neg).sum()), n))
    print('pixels with a negative channel in the master: %d' % int(neg.sum()))
    black_a = np.all(ra == 0, axis=-1)
    black_b = np.all(rb == 0, axis=-1)
    print('pure black result pixels: %d -> %d; of the changed: %d -> %d' % (
        int(black_a.sum()), int(black_b.sum()), int((black_a & diff).sum()), int((black_b & diff).sum())))
    ys, xs = np.nonzero(diff)
    print('changed region: x %d..%d, y %d..%d' % (xs.min(), xs.max(), ys.min(), ys.max()))

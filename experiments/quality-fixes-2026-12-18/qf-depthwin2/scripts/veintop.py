"""qf-depthwin2: the brightest band-energy pixels of a tile, today and arm (RGB, luma), read only.

    python -I veintop.py <today master.tiff> <arm master.tiff> x y size [n]
"""
import sys

import numpy as np
import scipy.ndimage as ndi
import tifffile

x, y, s = (int(v) for v in sys.argv[3:6])
n = int(sys.argv[6]) if len(sys.argv) > 6 else 12
M = 16
c = [np.asarray(tifffile.memmap(p)[y - M:y + s + M, x - M:x + s + M, :3], dtype=np.float64) for p in sys.argv[1:3]]
lum = [a[..., 0] * 0.2126 + a[..., 1] * 0.7152 + a[..., 2] * 0.0722 for a in c]
b = ndi.gaussian_filter(lum[0], 0.7) - ndi.gaussian_filter(lum[0], 1.4)
inner = b[M:M + s, M:M + s] ** 2
idx = np.argsort(inner.ravel())[::-1][:n]
print('tile (%d, %d) %d px: today luma max %.3f p99 %.4f; arm max %.3f p99 %.4f' % (
    x, y, s, lum[0][M:M + s, M:M + s].max(), np.percentile(lum[0][M:M + s, M:M + s], 99),
    lum[1][M:M + s, M:M + s].max(), np.percentile(lum[1][M:M + s, M:M + s], 99)))
for i in idx:
    yy, xx = divmod(int(i), s)
    t, a = c[0][M + yy, M + xx], c[1][M + yy, M + xx]
    print('  (%d, %d) today RGB %.3f %.3f %.3f | arm %.3f %.3f %.3f' % (x + xx, y + yy, *t, *a))

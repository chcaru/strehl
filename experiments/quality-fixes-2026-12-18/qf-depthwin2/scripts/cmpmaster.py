"""qf-depthwin2: how two linear masters differ, in strips (float TIFF, RGB; read only).

    python -I cmpmaster.py <a master.tiff> <b master.tiff>

Prints: equal bytes or not; the share of samples that differ; the largest absolute difference; the largest
relative difference over samples above 1e-3 of white; the 99.99th percentile of the relative difference there;
and where the largest absolute difference lies. A rounding-only difference (a division against a multiplication
by the reciprocal) reads a relative difference near 1e-6 and under 1e-4 everywhere.
"""
import sys

import numpy as np
import tifffile

a, b = (tifffile.memmap(p, mode='r') for p in sys.argv[1:3])
assert a.shape == b.shape, (a.shape, b.shape)
H = a.shape[0]
ndiff, n, amax, rmax, where = 0, 0, 0.0, 0.0, None
rels = []
for y0 in range(0, H, 256):
    x, z = np.asarray(a[y0:y0 + 256], np.float64), np.asarray(b[y0:y0 + 256], np.float64)
    d = np.abs(x - z)
    ndiff += int((d > 0).sum())
    n += d.size
    if d.max() > amax:
        amax = float(d.max())
        i = np.unravel_index(int(np.argmax(d)), d.shape)
        where = (int(i[1]), y0 + int(i[0]), int(i[2]), float(x[i]), float(z[i]))
    m = np.maximum(np.abs(x), np.abs(z)) > 1e-3
    if m.any():
        r = d[m] / np.maximum(np.abs(x[m]), np.abs(z[m]))
        rmax = max(rmax, float(r.max()))
        rels.append(r[r > 0][::16] if (r > 0).any() else np.zeros(0))
rel = np.concatenate(rels) if rels else np.zeros(0)
print('shape %s; samples differing %d of %d (%.2e)' % (a.shape, ndiff, n, ndiff / n))
print('largest absolute difference %.3e at (x %s, y %s, channel %s: %.6f vs %.6f)' % ((amax,) + (where or (None,) * 5)))
print('relative difference over samples above 1e-3: max %.3e; of differing ones (1 in 16 kept) p50 %.3e p99.99 %.3e'
      % (rmax, np.median(rel) if rel.size else 0, np.percentile(rel, 99.99) if rel.size else 0))

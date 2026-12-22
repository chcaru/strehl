"""Two masters of one stack that should be the same: how far apart, where, and in which planes.

    python -B again.py <master a> <master b> <depth.tif of one>"""
import sys

import numpy as np
import tifffile

a, b = (tifffile.imread(p).astype(np.float32) for p in sys.argv[1:3])
z = tifffile.imread(sys.argv[3]).astype(np.float32)
print('depth file', z.shape, [('%.2f %.2f' % (np.nanmin(p), np.nanmax(p))) for p in z])
z = z[0]
print('depth map', z.shape, 'values %.2f to %.2f' % (np.nanmin(z), np.nanmax(z)))
d = np.abs(a - b).max(-1)
l = np.maximum(a.max(-1), b.max(-1))
print('pixels that differ %d of %d (%.2f %%)' % ((d > 0).sum(), d.size, 100 * (d > 0).mean()))
for t in (1e-7, 1e-6, 1e-5, 1e-4, 1e-3):
    q = d > t
    print('  over %g of white: %d; of them by over 1 %% of their own light %d, over 5 %% %d' % (t, q.sum(), (q & (d > .01 * l)).sum(), (q & (d > .05 * l)).sum()))
j = np.unravel_index(d.argmax(), d.shape)
print('largest %.6f of white at x %d y %d, light there %.6f' % (d[j], j[1], j[0], l[j]))
s = d.reshape(396, 16, 594, 16).max((1, 3)) if d.shape == (6336, 9504) else None
if s is not None and z.shape == s.shape:
    for t in (1e-7, 1e-6, 1e-5, 1e-4):
        q = (s > t) & np.isfinite(z)
        n = np.bincount(np.clip(np.rint(z[q]), 0, 200).astype(int), minlength=120)
        w = np.bincount(np.clip(np.rint(z[np.isfinite(z)]), 0, 200).astype(int), minlength=120)
        o = np.argsort(-n / np.maximum(w, 20))[:12]
        print('cells over %g: %d; planes with the largest share of their cells changed: %s' % (t, q.sum(), ', '.join('%d (%d of %d)' % (k, n[k], w[k]) for k in o if n[k])))
        for nm, use in (('0, 56, 88 or 96 (refused groups of the preview)', [0, 56, 88, 96]),
                        ('the 17 whose highlight shift or ratio changed in the fix', [1, 9, 17, 25, 26, 33, 41, 42, 49, 50, 57, 58, 73, 74, 81, 82, 97])):
            far, every = (np.abs(v[:, None] - np.array(use)).min(1) for v in (z[q], z[np.isfinite(z)]))
            print('  within 1 plane of %s: %.1f %% of the changed cells, %.1f %% of all cells' % (nm, 100 * (far <= 1).mean() if q.any() else 0, 100 * (every <= 1).mean()))

"""Master values around a highlight patch: the plateau, the rim, and how green behaves where it is low.

  python -I patchvals.py <master.tiff> <cx> <cy> <r>

Prints, over the (2r+1)^2 box: the histogram of green among pixels with max(R,B) > 1 (is green capped at one
value, as a clipped channel would be, or spread?), the share of rim pixels (max channel > 1, not the neutral
plateau) whose green is under 0.85 of mean(R,B), and those pixels' median R, G, B; then one row of values
through the centre.
"""
import sys

import numpy as np
import tifffile

p = sys.argv[1]
cx, cy, r = (int(v) for v in sys.argv[2:5])
a = np.asarray(tifffile.memmap(p)[cy - r:cy + r + 1, cx - r:cx + r + 1]).astype(np.float64)
R, G, B = a[..., 0], a[..., 1], a[..., 2]
mx = a.max(-1)
plateau = (np.abs(R - G) < 1e-3) & (np.abs(B - G) < 1e-3) & (mx > 1)
bright = (mx > 1) & ~plateau
mag = bright & (G < 0.85 * (R + B) / 2)
print('%s box (%d,%d) r %d: max %.3f; neutral plateau px %d (value %s); bright non-plateau px %d; magenta px %d' % (
    p, cx, cy, r, mx.max(), int(plateau.sum()),
    ('%.3f' % float(np.median(G[plateau]))) if plateau.any() else '-', int(bright.sum()), int(mag.sum())))
if mag.any():
    print('magenta px median R %.3f G %.3f B %.3f; green p10/p50/p90 %.3f %.3f %.3f' % (
        np.median(R[mag]), np.median(G[mag]), np.median(B[mag]), *np.percentile(G[mag], [10, 50, 90])))
    h, e = np.histogram(G[mag], bins=12)
    print('green histogram among magenta px:', ' '.join('%.2f:%d' % (e[i], h[i]) for i in range(len(h))))
row = a[r]
print('row y=%d:' % cy)
for i in range(0, 2 * r + 1, max(1, (2 * r + 1) // 24)):
    print('  x %d  R %.3f G %.3f B %.3f' % (cx - r + i, *row[i]))

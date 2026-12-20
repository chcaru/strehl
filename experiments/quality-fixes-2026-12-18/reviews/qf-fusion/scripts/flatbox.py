"""qf-review-fusion: choose flat dim control boxes in a linear master (read only).

    python -I flatbox.py <master.tiff> <ref x y w h> [n]

Candidates: 80 x 230 boxes on a 40 px grid whose median green is within 25 % of the reference box's, whose
nearest pixel over 4 x white (luma) is over 600 px away, and whose fine texture (the median absolute difference
of green from its 7 x 7 median, over the median green) is lowest. Prints the best n.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
m = tifffile.memmap(sys.argv[1], mode='r')
rx, ry, rw, rh = (int(v) for v in sys.argv[2:6])
n = int(sys.argv[6]) if len(sys.argv) > 6 else 5
ref = np.median(np.asarray(m[ry:ry + rh, rx:rx + rw, 1]))
s = 8
small = np.asarray(m[::s, ::s]).astype(np.float32) @ LUMA
dist = ndi.distance_transform_edt(~(ndi.maximum_filter(small, 3) > 4.0)) * s
g = np.asarray(m[::2, ::2, 1]).astype(np.float32)
res = []
H, W = m.shape[:2]
for y in range(0, H - 230, 40):
    for x in range(0, W - 80, 40):
        if dist[min((y + 115) // s, dist.shape[0] - 1), min((x + 40) // s, dist.shape[1] - 1)] < 600:
            continue
        b = g[y // 2:(y + 230) // 2, x // 2:(x + 80) // 2]
        med = np.median(b)
        if not (0.75 * ref <= med <= 1.25 * ref):
            continue
        res.append((float(np.median(np.abs(b - ndi.median_filter(b, 3)))) / med, x, y, float(med)))
res.sort()
print('reference box median green %.4f; candidates %d' % (ref, len(res)))
for t, x, y, med in res[:n]:
    print('  box (%d, %d, 80 x 230): median green %.4f, texture %.3f' % (x, y, med, t))

"""qf-review-pinned after the fix round: exact counts of master pixels moved beyond 512 and 1024 px of the core
change (pixels whose largest channel moved by 0.01 of white or more), as glow.py defines the rings.

    python -I farcount.py <off master> <other master>
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

mo = tifffile.memmap(sys.argv[1], mode='r')
mw = tifffile.memmap(sys.argv[2], mode='r')
H, W = mo.shape[:2]
h4, w4 = H // 4, W // 4
big = np.zeros((h4, w4), np.float32)
for y0 in range(0, H, 512):
    d = np.abs(np.asarray(mo[y0:y0 + 512], np.float32) - np.asarray(mw[y0:y0 + 512], np.float32)).max(axis=2)
    hh = d.shape[0] // 4
    big[y0 // 4:y0 // 4 + hh] = d[:hh * 4].reshape(hh, 4, w4, 4).max(axis=(1, 3))
dist = ndi.distance_transform_edt(~(big >= 0.01)) * 4.0
counts = {k: [0, 0, 0, 0.0] for k in ('512-1024', '1024+')}
for y0 in range(0, H, 512):
    d = np.abs(np.asarray(mo[y0:y0 + 512], np.float32) - np.asarray(mw[y0:y0 + 512], np.float32)).max(axis=2)
    dd = np.repeat(np.repeat(dist[y0 // 4:(y0 + d.shape[0] + 3) // 4], 4, 0), 4, 1)[:d.shape[0], :W]
    for k, s in (('512-1024', (dd >= 512) & (dd < 1024)), ('1024+', dd >= 1024)):
        c = counts[k]
        c[0] += int(s.sum())
        c[1] += int((s & (d >= 1e-4)).sum())
        c[2] += int((s & (d >= 1e-5)).sum())
        c[3] = max(c[3], float(d[s].max()) if s.any() else 0.0)
for k, (n, a, b, m) in counts.items():
    print('%s px: %d of the frame %.1f %%; moved >= 1e-4: %d (%.4f %%); >= 1e-5: %d (%.4f %%); largest %.2e' % (
        k, n, 100.0 * n / (H * W), a, 100.0 * a / n, b, 100.0 * b / n, m))

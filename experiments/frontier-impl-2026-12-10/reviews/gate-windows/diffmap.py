"""Where do two masters of one stack differ? Per 256 px tile: rms of B - A over the tile's mean level (luma), and
the shift of B against A on luma (a misregistration between the masters shows here, a colour shift in the colour
lines). Prints the distribution and the worst tiles' origins (for crops chosen from the difference, not the picture).

  python diffmap.py <A master> <B master> [n_worst=3]
"""
import sys

import numpy as np
import tifffile
from skimage.registration import phase_cross_correlation

A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
nw = int(sys.argv[3]) if len(sys.argv) > 3 else 3
h, w = A.shape[:2]
T = 256
la = np.asarray(A[..., :3], np.float32).mean(2)
lb = np.asarray(B[..., :3], np.float32).mean(2)
top = np.percentile(la, 99.9)
rows = []
for y in range(0, h - T, T):
    for x in range(0, w - T, T):
        a, b = la[y:y + T, x:x + T], lb[y:y + T, x:x + T]
        lvl = a.mean()
        if lvl < 0.03 * top:
            continue
        d = np.sqrt(((b - a) ** 2).mean()) / lvl
        rows.append((d, y, x, lvl / top))
rows.sort(reverse=True)
d = np.array([r[0] for r in rows])
print('tiles %d: rms(B-A)/level median %.4f, 90th %.4f, 99th %.4f, max %.4f' % (len(d), np.median(d), np.percentile(d, 90), np.percentile(d, 99), d.max()))
for r in rows[:nw]:
    y, x = r[1], r[2]
    s, _, _ = phase_cross_correlation(la[y:y + T, x:x + T], lb[y:y + T, x:x + T], upsample_factor=50, normalization=None)
    print('  worst tile (x %d, y %d): rms/level %.4f, level %.2f of top, luma shift B vs A (%+.2f, %+.2f) px' % (x, y, r[0], r[3], -s[1], -s[0]))

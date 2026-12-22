"""qf-unionnoise: light on the open ground outside the lower eye, by distance from the eye, on the common grid.

    python -B glow.py <tag> [<tag> ...]            reads one crop of runs/<tag>/master.tiff

The eye: red over 0.03 and over 1.5 times blue in the crop x 7300 to 8500, y 3400 to 4600, largest piece, from the first picture.
Only places below and right of the eye that are at least as near to the eye as to anything else lit (first picture, light over
six times the ground's, larger than 400 px). Medians in units of 1e-6 of reference white."""
import sys

import cv2
import numpy as np
import tifffile

R = 'C:/strehl-scratch/impl/qf-unionnoise/runs/'
X0, X1, Y0, Y1 = 7300, 8500, 3400, 4600
BINS = ((2, 5), (5, 10), (10, 20), (20, 40), (40, 80), (80, 150), (150, 300))
mask = None
for tag in sys.argv[1:]:
    a = np.array(tifffile.memmap(R + tag + '/master.tiff', mode='r')[Y0:Y1, X0:X1, :3], np.float32)
    if mask is None:
        def largest(m):
            n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
            return lab == 1 + np.argmax(st[1:, 4])
        s = cv2.GaussianBlur(a, (0, 0), 2)
        eye = cv2.morphologyEx(largest((s[..., 0] > .03) & (s[..., 0] > 1.5 * s[..., 2])).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)) > 0
        y = s @ np.array([.2126, .7152, .0722], np.float32)
        floor = np.percentile(y, 10)
        lit = y > 6 * floor
        n, lab, st, _ = cv2.connectedComponentsWithStats(lit.astype(np.uint8))
        far = cv2.erode(np.isin(lab, [i for i in range(1, n) if st[i, 4] > 400]).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
        d = cv2.distanceTransform((~eye).astype(np.uint8), cv2.DIST_L2, 5)
        yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
        cy, cx = np.argwhere(eye).mean(0)
        away = cv2.dilate((far & (d > 60)).astype(np.uint8), np.ones((61, 61), np.uint8)) > 0
        mask = ~eye & ~away & ((xx - cx) * .5 + (yy - cy) * .87 > 0)
        print('eye %d px, centre (%d, %d), ground floor %.0f e-6' % (eye.sum(), X0 + cx, Y0 + cy, 1e6 * floor))
    print(tag, ' '.join('%d-%d: %s' % (lo, hi, '/'.join('%.0f' % (1e6 * np.median(a[..., c][mask & (d >= lo) & (d < hi)])) for c in range(3))) for lo, hi in BINS))

"""Light across the cut outline, by distance from it.  python profile.py <second|beetle|scarab> x0,y0,w,h (master px) ...
Distance is counted from the chosen picture's pure black: negative outside, positive inside. DN of the master, strongest colour."""
import mat  # first: it sets the thread limits
import sys
import numpy as np
from scipy import ndimage as nd

mat.guard()
s = sys.argv[1]
fx, fy = mat.frame(s)
for a in sys.argv[2:]:
    x, y, w, h = map(int, a.split(','))
    f = mat.final(s, x - fx, y - fy, w, h)[..., :3]
    f = (f >> 8 if f.dtype == np.uint16 else f).max(2).astype('f4')
    m = mat.linear(s, x, y, w, h).max(2) * mat.WHITE
    lab, n = nd.label(f < 2)
    black = lab == (np.bincount(lab.ravel())[1:].argmax() + 1)
    d = np.where(black, -nd.distance_transform_edt(black), nd.distance_transform_edt(~black))
    print(s, a)
    for lo, hi in ((-24, -16), (-16, -10), (-10, -6), (-6, -3), (-3, 0), (0, 3), (3, 6), (6, 10), (10, 16), (16, 24), (24, 34)):
        q = (d > lo) & (d <= hi)
        if q.sum() > 30:
            print('   %4d to %3d px: chosen %4.0f of 255, master %5.0f DN' % (lo, hi, np.median(f[q]), np.median(m[q])))

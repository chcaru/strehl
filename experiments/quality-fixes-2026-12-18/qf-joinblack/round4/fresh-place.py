"""Where the window on a subject that nothing was tuned on is opened. The rule was written before the
picture was looked at: of all squares of 1,600 px at least 600 px inside the master, the one that has
the most separate glints. A glint: 4 to 2,000 joined px whose green is over 6 times the mean of the
64 px round it and over the 99.5th percentile of the whole picture. Prints numbers only.
    python -B fresh-place.py <an older master of the subject>"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import cv2                                                                        # noqa: E402
import numpy as np                                                                # noqa: E402
import tifffile                                                                   # noqa: E402
from scipy import ndimage as nd                                                   # noqa: E402

m = tifffile.memmap(sys.argv[1], mode='r')
g = np.rot90(np.asarray(m[..., 1])).astype('f4')                                  # upright
print('upright', g.shape[::-1])
over = (g > np.percentile(g[::4, ::4], 99.5)) & (g > 6 * cv2.blur(g, (64, 64)))
lab, k = nd.label(over, np.ones((3, 3)))
size = np.bincount(lab.ravel(), minlength=k + 1)
ok = np.flatnonzero((size >= 4) & (size <= 2000))
ok = ok[ok > 0]
at = np.array(nd.center_of_mass(over, lab, ok))                                   # y, x
print(len(ok), 'glints')
SIDE, IN, best = 1600, 600, (0, 0, 0)
for y in range(IN, g.shape[0] - IN - SIDE + 1, 100):
    for x in range(IN, g.shape[1] - IN - SIDE + 1, 100):
        n = int(((at[:, 0] >= y) & (at[:, 0] < y + SIDE) & (at[:, 1] >= x) & (at[:, 1] < x + SIDE)).sum())
        best = max(best, (n, x + SIDE // 2, y + SIDE // 2))
print('most: %d glints round %d,%d' % best)

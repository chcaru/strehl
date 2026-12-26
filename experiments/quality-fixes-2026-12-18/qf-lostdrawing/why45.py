"""The check: 34 and 13 DN here, 45 and 16 at the reviewer's. One thing changed at a time: square, side, blur, light, scale."""
import cv2
from common import *

p = Piece(opened('dragonfly'), *WING, 120).load()
k = p.numbers.index(102)
A = {'plane 102': p.planes[k], 'merge': p.whole}
g4 = lambda a: cv2.GaussianBlur(a, (0, 0), 1.) - cv2.GaussianBlur(a, (0, 0), 4.)
x0, y0 = p.where(0, 0)
for y in (3570, 3576):
    for side in (32, 48, 64, 120, 180):
        out = []
        for n, a in A.items():
            for c in range(3):
                b = g4(np.ascontiguousarray(a[..., c]))[y - y0 - side // 2:y - y0 + side // 2, 2960 - x0 - side // 2:2960 - x0 + side // 2]
                out.append('%s %s robust %.1f std %.1f' % (n, 'RGB'[c], fine(b), b.std()))
        print(y, side, ' | '.join(out))
print('noise of one px of green at 210 DN: %.1f; in the band %.1f' % (np.sqrt(NOISE2 + SLOPE * 210), noise(210)))

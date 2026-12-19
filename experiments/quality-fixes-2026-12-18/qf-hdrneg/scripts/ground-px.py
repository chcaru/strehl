"""List the open-ground pixels black in pass and not in odd: position, codes, mask, and the nearest lit pixel."""
import sys
import numpy as np
import imagecodecs
from scipy import ndimage

a = imagecodecs.avif_decode(open(sys.argv[1], 'rb').read())
o = imagecodecs.avif_decode(open(sys.argv[2], 'rb').read())
h, w, _ = a.shape
m = np.fromfile(sys.argv[3], dtype=np.uint8).reshape(h, w).astype(bool)
za, zo = np.all(a == 0, axis=2), np.all(o == 0, axis=2)
dist = ndimage.distance_transform_edt(za)
far = dist > 16
for y, x in zip(*np.nonzero(za & ~zo & far)):
    print(f'({x}, {y}): pass {a[y, x]} odd {o[y, x]}; in mask {m[y, x]}; distance to a lit pass px {dist[y, x]:.1f}; '
          f'odd non-black px within 8: {np.count_nonzero(~zo[max(0, y - 8):y + 9, max(0, x - 8):x + 9])}')

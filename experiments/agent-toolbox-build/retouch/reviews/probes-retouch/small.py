"""Makes a sheet smaller for a look: small.py IN OUT WIDTH [x y half of the native crop, in px of IN]."""
import sys

import cv2
import numpy as np

a = cv2.imdecode(np.fromfile(sys.argv[1], np.uint8), 1)
if len(sys.argv) > 4:
    x, y, r = map(int, sys.argv[4:7])
    a = a[max(y - r, 0):y + r, max(x - r, 0):x + r]
k = int(sys.argv[3]) / a.shape[1]
print(a.shape, k)
cv2.imencode('.png', cv2.resize(a, None, fx=k, fy=k, interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_NEAREST))[1].tofile(sys.argv[2])

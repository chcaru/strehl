"""peek.py file.npy|png out.png x y w h ev zoom : crop from a canvas-sized array."""
import numpy as np, cv2, sys
from look import enc, shoulder, D
a = sys.argv
x, y, w, h = map(int, a[3:7]); ev = float(a[7]); z = float(a[8])
if a[1].endswith('npy'):
    c = np.array(np.load(D + a[1], mmap_mode='r')[y:y + h, x:x + w])
    if c.ndim == 2: c = np.repeat(c[..., None], 3, 2)
    c = (enc(shoulder(np.maximum(c * 2 ** ev, 0)))[..., ::-1] * 255).astype(np.uint8)
else:
    c = cv2.imread(D + a[1])[y:y + h, x:x + w]
c = cv2.resize(c, None, fx=z, fy=z, interpolation=cv2.INTER_AREA if z < 1 else cv2.INTER_NEAREST)
cv2.imwrite(D + a[2], c)

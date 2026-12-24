"""look.py OUT.jpg row col height width EV WIDTH_OUT: a piece of the upright master with a plain shoulder, hue kept."""
import numpy as np, cv2, sys
from place import D
y, x, h, w = map(int, sys.argv[2:6]); ev = float(sys.argv[6]); o = int(sys.argv[7])
c = np.array(np.load(D + 'up.npy', mmap_mode='r')[y:y + h, x:x + w]); s = o / w
c = cv2.resize(c, (o, round(h * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_NEAREST)
c = np.maximum(c * 2 ** ev, 0); m = c.max(-1, keepdims=True) + 1e-9; c = np.clip(c / (1 + m) * (1 + m / 64), 0, 1)
cv2.imwrite(sys.argv[1], (np.where(c < .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)[..., ::-1] * 255 + .5).astype(np.uint8), [1, 92])


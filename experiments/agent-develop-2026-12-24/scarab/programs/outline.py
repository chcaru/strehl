"""outline.py: the outline drawn over the master six stops up, and the portrait's toning inside it, at eight places."""
import numpy as np, cv2
from light import *
from finals import C as p
m = np.load(D + 'up.npy', mmap_mode='r'); b = np.load(D + 'body.npy'); M = Master(light='up-clean.npy'); r = []
for y, x in [(2350, 1500), (1150, 2700), (7650, 1950), (8480, 2700), (5000, 4300), (2500, 5000), (4600, 300), (1150, 1650)]:
    s = 440; c = np.maximum(np.array(m[y:y + s, x:x + s]) * 2 ** 6, 0); c = np.clip(c / (1 + c.max(-1, keepdims=True)), 0, 1) ** .45
    e = cv2.morphologyEx(b[y:y + s, x:x + s], cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)); c[e > 0] = [1, 0, 1]
    r.append(np.hstack([show(c.astype(np.float32)), show(M.window(y, y + s, x, x + s, p))]))
cv2.imwrite(D + 'look/outline.jpg', np.vstack([np.hstack(r[i:i + 2]) for i in range(0, 8, 2)]), [1, 92])
w = cv2.resize(np.load(D + 'up3.npy'), (2112, 3168)) * 2 ** 5.5; w = np.clip(np.maximum(w, 0) / (1 + np.maximum(w, 0).max(-1, keepdims=True)), 0, 1) ** .45
a = np.load(D + 'alpha.npy')[1::3, 1::3] / 255.; q = (w * a[..., None] + (1 - a[..., None]) * (w * .5 + [.4, 0, .3])).clip(0, 1)
cv2.imwrite(D + 'look/outline-whole.jpg', cv2.resize(show(q.astype(np.float32)), (1400, 2100), interpolation=cv2.INTER_AREA), [1, 90])

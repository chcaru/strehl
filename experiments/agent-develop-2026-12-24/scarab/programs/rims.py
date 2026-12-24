"""rims.py: is the outline right? The master six stops up, the old outline (alpha-old.npy) and the new one, at full size."""
from light import *
from finals import A as pA
i = np.load(D + 'up.npy', mmap_mode='r'); A = Master(); O = Master(); O.a = np.load(D + 'alpha-old.npy', mmap_mode='r'); r = []
for y, x in ((1080, 2300), (8500, 2700), (7300, 1750), (4700, 1650), (5200, 4300), (7650, 1950)):
    s = 440; c = np.maximum(np.array(i[y:y + s, x:x + s]) * 2 ** 6, 0); c = np.clip(c / (1 + c.max(-1, keepdims=True)), 0, 1) ** .45
    r.append(np.hstack([show(c.astype(np.float32)), show(O.window(y, y + s, x, x + s, pA)), show(A.window(y, y + s, x, x + s, pA))]))
cv2.imwrite(D + 'look/rims.png', np.vstack([np.hstack(r[:2]), np.hstack(r[2:4]), np.hstack(r[4:])]))


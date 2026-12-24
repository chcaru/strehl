"""rim-look.py: what rim.py took off, on the whole animal (look/skirt.jpg), and six places before and after (look/rim.jpg)."""
import numpy as np, cv2
from light import *
from finals import A as p
S = np.load(D + 'skirt.npy'); M = Master(); O = Master(); O.a = np.load(D + 'alpha-matte.npy'); O.fields = M.fields
u = np.maximum(np.load(D + 'up3.npy'), 0) * 40; u = (u / (1 + u.max(-1, keepdims=True))) ** .45; u[cv2.dilate(S, np.ones((9, 9), np.uint8))[1::3, 1::3] > 0] = [1, 0, 1]
cv2.imwrite(D + 'look/skirt.jpg', cv2.resize(show(u.astype(np.float32)), (1100, 1650), interpolation=cv2.INTER_AREA)); r = []
for y, x in ((5200, 4400), (5300, 1800), (6300, 2050), (3300, 4500), (3300, 1600), (2050, 2100)): r.append(np.hstack([show(q.window(y, y + 300, x, x + 300, p)) for q in (O, M)]))
cv2.imwrite(D + 'look/rim.jpg', np.vstack([np.hstack(r[i:i + 2]) for i in (0, 2, 4)]), [1, 94])

"""fills.py: every filled crumb, before and after, in A's toning, at twice its size (look/fills.jpg)."""
import numpy as np, cv2
from light import *
from finals import A as p
M, N = Master(), Master(light='up-clean.npy'); N.fields = M.fields; d = np.load(D + 'drawn.npy'); n, l, st, c = cv2.connectedComponentsWithStats(d); r = []
for i in range(1, n):
    y, x = int(c[i][1]) - 60, int(c[i][0]) - 60; q = np.vstack([cv2.resize(show(m.window(y, y + 120, x, x + 120, p)), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST) for m in (M, N)])
    cv2.putText(q, '%d %d,%d' % (i, y + 60, x + 60), (4, 14), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); r.append(np.pad(q, ((0, 4), (0, 4), (0, 0)), constant_values=80))
while len(r) % 9: r.append(np.zeros_like(r[0]))
cv2.imwrite(D + 'look/fills.jpg', np.vstack([np.hstack(r[i:i + 9]) for i in range(0, len(r), 9)]), [1, 94])

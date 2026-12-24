"""vary.py NAME "k=v k=v" "k=v" ...: several settings of the whole on one sheet, and two full-size windows of each."""
import sys, numpy as np, cv2
from light import *
from crops import SPOTS
M3, F = Master(third=True), Master(); top, bot = [], []
for q in sys.argv[2:]:
    p = {**P0, **{k: float(v) for k, v in (z.split('=') for z in q.split())}}
    w = show(cv2.resize(M3.whole(p, step=256), (660, 990), interpolation=cv2.INTER_AREA)); cv2.putText(w, q, (6, 16), 0, .45, (255, 255, 255), 1, cv2.LINE_AA); top.append(w[:, 5:655])
    bot.append(np.vstack([show(F.window(y, y + 325, x, x + 650, p)) for y, x in (SPOTS['flash'], SPOTS['shield'])]))
cv2.imwrite(D + 'look/%s.jpg' % sys.argv[1], np.vstack([np.hstack(top), np.hstack(bot)]) if 1 else 0, [1, 93])


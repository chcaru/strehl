"""try.py NAME [key=value ...]: the whole at a third (shown smaller) and six windows at full size, beside the bar."""
import sys, time, ast, numpy as np, cv2, tifffile
from light import *
from crops import SPOTS, load, cut
name = sys.argv[1]; p = {**P0, **{k: float(v) for k, v in (q.split('=') for q in sys.argv[2:] if '=' in q)}}
g = None
if 'form' in sys.argv: import form; g = form.gain()
t = time.time(); w = Master(third=True).whole(p, g, step=256); print('whole at a third %.1f s' % (time.time() - t))
bar = load('bar-careful3-full.tiff')
cv2.imwrite(D + 'look/%s.jpg' % name, show(cv2.resize(w, (1100, 1650), interpolation=cv2.INTER_AREA)), [1, 93])
f = Master(light='up-clean.npy' if 'clean' in sys.argv else None); S = 400; t = time.time(); rows = []
for a, b in (('flash', 'pits'), ('head', 'dark'), ('leg', 'scut')):
    r = []
    for n in (a, b):
        y, x = SPOTS[n]; r += [cut(bar, y, x, S)[..., ::-1], show(f.window(y, y + S, x, x + S, p, g))]
    rows.append(np.hstack(r))
cv2.imwrite(D + 'look/%s-c.png' % name, np.vstack(rows)); print('six windows %.1f s' % (time.time() - t))

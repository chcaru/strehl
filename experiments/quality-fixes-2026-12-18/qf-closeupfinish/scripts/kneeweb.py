"""What else changes with the roll-off off? python kneeweb.py <sent Web> <off Web> <sent HDR> <off HDR> <desktop Web> <desktop HDR> <out txt> <map png>"""
import sys; sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/qf-closeupfinish/experiments/quality-fixes-2026-12-18/qf-closeupp0/scripts')
import cv2, numpy as np
from PIL import Image
import pairs as P
L = []
def say(s): L.append(s); print(s, flush=True)
def lv(v): return np.asarray(P.show(v)).astype(int)
def cmp(a, b, n):
    x, y = lv(a), lv(b); d = np.abs(x - y).max(-1)
    say('%s: identical as shown %.3f %% of the frame; over 5 of 255 %.4f %%, over 20 %.4f %% (%d px), over 60 %d px; largest %d; mean level per channel %s and %s' % (n, 100 * (d == 0).mean(), 100 * (d > 5).mean(), 100 * (d > 20).mean(), (d > 20).sum(), (d > 60).sum(), d.max(), np.round(x.mean((0, 1)), 3), np.round(y.mean((0, 1)), 3)))
    return d
W0, W1, H0, H1, D0, D1 = (P.load(p) for p in sys.argv[1:7])
cmp(D0, W0, 'control, Web: desktop export against the command line'); cmp(D1, H0, 'control, HDR: desktop export against the command line')
d = cmp(W0, W1, 'Web: as sent against roll-off off'); e = cmp(H0, H1, 'HDR: as sent against roll-off off')
i = np.argsort(-cv2.blur(d.astype(np.float32), (5, 5)), axis=None)[:4000]; pts = []
for j in i:
    y, x = divmod(int(j), d.shape[1])
    if all(abs(x - a) + abs(y - b) > 30 for a, b in pts): pts.append((x, y))
    if len(pts) == 10: break
say('Web: places that change most (Web px): %s' % pts)
s = Image.new('RGB', (5 * 408, 2 * 420))
for k, (x, y) in enumerate(pts):
    x0, y0 = min(max(x - 25, 0), 2546 - 50), min(max(y - 25, 0), 1697 - 50)
    for c, v in enumerate((W0, W1)): s.paste(P.show(v[y0:y0 + 50, x0:x0 + 50]).resize((200, 200), 0), (k % 5 * 408 + c * 202, k // 5 * 420))
s.save(sys.argv[8]); open(sys.argv[7], 'w', newline='\n').write('\n'.join(L) + '\n')

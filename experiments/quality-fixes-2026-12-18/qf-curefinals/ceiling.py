"""python ceiling.py beetle|scarab : the new picture's matte is held to the chosen picture's, grown by 2 px, so that the ground stays as black as the owner took it.
Free of it: things with an edge of their own that the new merge shows whole (FREE: x, y, half a side, master px)."""
from common import *
FREE = dict(beetle=[], scarab=[(4472, 6891, 45), (1886, 2444, 60)])
s = sys.argv[1]; f = 'alpha-deep.npy' if s == 'beetle' else 'alpha.npy'; N = str(Z / ('data/%s-new/' % s)) + '/'; O = np.load(Z / ('data/%s-base/%s' % (s, f))); q = N + f.replace('.npy', '-free.npy')
import shutil
if s == 'beetle' or not os.path.exists(q) or os.path.getmtime(N + f) > os.path.getmtime(q): shutil.copyfile(N + f, q)
a = np.load(q); top = cv2.dilate(O, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))); del O
for x, y, r in FREE[s]: top[y - r:y + r, x - r:x + r] = 255
over = a > np.maximum(top, 0); print(s, 'px held:', over.sum(), 'by over half:', (a.astype(np.int16) - top > 127).sum()); a = np.minimum(a, top); np.save(N + f, a)
if s == 'beetle': m = np.load(N + 'alpha-same.npy'); m &= ~over; np.save(N + 'alpha-same.npy', m)

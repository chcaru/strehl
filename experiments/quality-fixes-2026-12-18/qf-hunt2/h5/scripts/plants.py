"""Made faults for V10 and S.  python plants.py <subject> <folder>
Twelve discs of 32 px across, by lot, not flagged before: 15 of 255 added where it is dark (V10), 35 taken off where the
light is over 60 (S). Found: 100 flagged px or more in the 41 px box round the place."""
import mat  # first: it sets the thread limits
import sys
import cv2
import numpy as np

mat.guard()
s, out = sys.argv[1:3]
least, own = np.load(out + '/least2.npy'), np.load(out + '/own2.npy') >= 0
h, w = least.shape
a = mat.show(np.ascontiguousarray(mat.finished(s)))
b = lambda v: cv2.GaussianBlur(v.astype('f4').mean(2), (0, 0), 6)
v = b(a) - least
ok = np.zeros((h, w), bool)
ok[300:-300, 300:-300] = True
ok &= own
disc = cv2.GaussianBlur((np.hypot(*np.mgrid[-30:31, -30:31]) <= 16).astype('f4'), (0, 0), 1.5)[..., None]
rng = np.random.default_rng(11)
for name, free, add, hit in (('V10', ok & (least < 40) & (v < 10), 15, lambda u: u >= 10), ('S', ok & (least > 60) & (v > -25), -35, lambda u: u <= -25)):
    made, at = a.copy(), []
    yy, xx = np.nonzero(free)
    for i in rng.permutation(len(xx)):
        x, y = xx[i], yy[i]
        if len(at) == 12:
            break
        if all(np.hypot(x - p, y - q) > 120 for p, q in at):
            at.append((x, y))
            c = np.s_[y - 30:y + 31, x - 30:x + 31]
            made[c] = np.clip(made[c] + disc * add, 0, 255)
    u = b(made) - least
    n = lambda t: sum((hit(t) & ok)[y - 20:y + 21, x - 20:x + 21].sum() >= 100 for x, y in at)
    print(s, name, 'found', n(u), 'of', len(at), '; the same places untouched', n(v))

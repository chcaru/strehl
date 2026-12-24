"""The wing's pictures: whole frame before and after, the place, native crops, the marking. python wing-pictures.py"""
import numpy as np

from common import W, fit, label, marked, master, save, show
from wing import HT, P, WD, X, Y

E, wh = 'pictures/', .2
z = np.load(W / 'mend.npz')
out, share = z['out'], z['share']
M = np.array(master('dragonfly'), np.float32)
N = M.copy()
N[Y:Y + HT, X:X + WD] = out
S = np.zeros(M.shape[:2], np.float32)
S[Y:Y + HT, X:X + WD] = share
lit = (M.max(2) > .004) | (S > .5)
print('drawn px', int((S > .5).sum()), 'of the frame %.2f %%' % (100 * (S > .5).mean()))
a, b = show(M, wh), show(N, wh)
save(E + 'wing-whole-before.jpg', fit(a, 2400), 92)
save(E + 'wing-whole-after.jpg', fit(b, 2400), 92)
r = np.s_[3160:4060, 3700:5100]
save(E + 'wing-place.jpg', np.vstack([label(a[r], 'as captured   origin (3700,3160) 1400x900 px'), label(b[r], 'mended: the torn field is DRAWN, from the field two veins further along the same wing'),
                                      label(marked(b, S)[r], 'amber: drawn')]), 92)
c = [(4080, 3230), (4380, 3260), (4380, 3480)]
save(E + 'wing-native.png', np.hstack([np.vstack([label(q[y:y + 400, x:x + 400], '%s (%d,%d) 400 px' % (n, x, y)) for q, n in ((a, 'before'), (b, 'after'))]) for x, y in c]))

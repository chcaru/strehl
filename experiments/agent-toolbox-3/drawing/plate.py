"""The finished portrait: the antenna plate with the cleaned shield laid in. After antenna.py 1 ant1 and clean.py. python plate.py"""
import numpy as np

from common import W, fit, label, marked, save, show

v = np.load(W / 'plate-ant1.npy')
c = np.load(W / 'plate-ant1.npz')['cls']
q = np.load(W / 'clean.npz')
X0, T, x, y = 3450, 1300, 2500, 2200
o, s = q['out'][:, X0 - x:], q['share'][:, X0 - x:]
at = np.s_[y + T:y + T + o.shape[0], 0:o.shape[1]]
g = c[at] != 2
v[at] = np.where((s > 0)[..., None] & g[..., None], o, v[at])
S = (c == 1).astype(np.float32)
S[at] = np.maximum(S[at], s * g)
np.save(W / 'plate-clean.npy', v)
np.savez(W / 'plate-clean.npz', S=S.astype(np.float16))
lit = v.max(2) > .004
print('drawn, share of lit px: %.2f %%; antenna %.2f %%' % (100 * ((S > .5) & lit).sum() / lit.sum(), 100 * ((c == 1) & lit).sum() / lit.sum()))
full = np.rot90(show(v, .22))
E = 'pictures/'
save(E + 'portrait-finished.jpg', fit(full, 2400), 94)
save(E + 'portrait-marked.jpg', fit(marked(full, np.rot90(S)), 1600), 90)
import cv2                                                                                            # noqa: E402
from common import master                                                                              # noqa: E402
M = master('cyphogastra')
N = np.array(M[y:y + 2900, x:x + 2700], np.float32)
a, b, m = show(N, .22), show(q['out'], .22), marked(show(q['out'], .22), q['share'])
rows = []
for cx, cy in ((4240, 3930), (4330, 4330), (4640, 4330)):
    r = np.s_[cy - y:cy - y + 400, cx - x:cx - x + 400]
    rows.append(np.vstack([label(p[r], '%s (%d,%d) 400 px' % (n, cx, cy)) for p, n in ((a, 'before'), (b, 'after'), (m, 'amber = drawn'))]))
save(E + 'dust-native.png', np.hstack(rows))
r = np.s_[1100:2600, 950:2450]
save(E + 'dust-place.jpg', np.hstack([label(a[r], 'captured   origin (3450,3300) 1500 px'), label(b[r], 'dust and fibre gone: %.1f %% of this square is drawn' % (100 * (q['share'][r] > .5).mean()))]), 92)

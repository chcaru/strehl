"""The join lane's figure at the wing, on the engine's own fold of the window: greens at exactly the least of all planes, and how many of the
planes hold that least value (is it one far plane or many).   python -B joincheck.py"""
from common import *
from folds import folder
f = folder('dragonfly')
w = opened('dragonfly').wide
x0, y0, _, _ = corner(w)
m, lo = (np.load(f / (a + '.npy'), mmap_mode='r')[..., 1] for a in ('today', 'low'))
s = np.s_[3570 - y0 - 256 - 20:3570 - y0 - 256 + 20, 2960 - x0 - 256 - 20:2960 - x0 - 256 + 20]
print('greens at the least: %.3f; median merge %.0f, least %.0f DN' % ((m[s] == lo[s]).mean(), np.median(m[s]), np.median(lo[s])))
t = np.s_[3570 - y0 - 20:3570 - y0 + 20, 2960 - x0 - 20:2960 - x0 + 20]
v = np.array([np.asarray(w.planes[k])[..., 1][t].copy() for k in range(len(w.frames))])
k, c = np.unique(v.argmin(0), return_counts=True)
o = np.argsort(-c)[:8]
print('the plane that holds the least:', ' '.join('%d:%.2f' % (w.numbers[k[i]], c[i] / c.sum()) for i in o))

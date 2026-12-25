"""Both rules in one replay: round 4's own sizes (my form of it, last6.py) and the glint form's (mine, shape.py) laid over them near glints; the last clamp once. python joint.py <window> -> out/<window>-{r4,joint}{,-sum}.npy (12 planes)
order 'over': the glint form's levels win where its mask stands. 'today' is what the lane did for its form alone."""
import sys, numpy as np, last6 as l, shape as h
W = sys.argv[1]; s = l.St(W); O = l.H / 'out'; Z = O / (W + '-shape'); new = {k: np.load(Z / f'new{k}.npy') for k in range(8)}; one = np.load(Z / 'one.npy'); m = np.load(Z / 'mask.npy')
r4, mr, L = l.make(s, noise=(1.334 ** 2, .404)); np.save(O / f'{W}-r4.npy', r4); np.save(O / f'{W}-r4-sum.npy', l.total(L).astype('f4')); np.save(O / f'{W}-r4-mask.npy', mr)
J = h.lay(L, new, one, m); t = h.total(J); np.save(O / f'{W}-joint-sum.npy', t.astype('f4')); np.save(O / f'{W}-joint.npy', np.clip(t, s.low, s.high).astype('f4')); print(W, 'joint kept; round 4 acts on %.3f, the glint form on %.3f, both %.3f' % ((mr > .5).mean(), (m > .5).mean(), ((mr > .5) & (m > .5)).mean()))

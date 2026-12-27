import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'scripts')
from bench import *
import numpy as np
from try_sets import *
O_ = r'G:/strehl-work/tb-review-arms/newcomer/out'
w = window(W, at=(1700, 2960), size=800)
S = {'today': {}, 'A': A, 'D': D, 'B without pits': B1, 'B without whole': B2}
a = arms(w, S, filled_by=F)
n = price(w, a['A'], a['today']).net
at = [(1320+40*int(j), 2580+40*int(i), int(n['cells'][i, j])) for i, j in np.argwhere(n['cells'])]
print('net squares today', n['before'], n['after'], at)
# my own: today minus A is what the switch took: its one-on-one-off part, in % of the light, where flat enough
d = a['today'].light[..., 1] - a['A'].light[..., 1]; g = a['A'].light[..., 1]
q = (d[:-1, :-1] - d[1:, :-1] - d[:-1, 1:] + d[1:, 1:]) / 4; r = np.abs(q) / np.maximum(g[:-1, :-1], 20)
print('pixels where the mesh that A took is over 1, 2, 4 % of the light:', [int((r > t).sum()) for t in (.01, .02, .04)])
c = r[:760, :760].reshape(19, 40, 19, 40); s = (c > .01).sum((1, 3))
best = np.argsort(-s.ravel())[:8]; print([(1320+40*int(b % 19), 2580+40*int(b // 19), int(s.ravel()[b]), round(float(np.median(g[40*(b//19):40*(b//19)+40, 40*(b%19):40*(b%19)+40])))) for b in best])
pl = [(f'{x}, {y}: {k} squares', (x, y), 'as it is', '2 stops brighter') for x, y, k in sorted(at, key=lambda t: -t[2])[:4]]
pl += [(f'most taken {1320+40*int(b % 19)}, {2580+40*int(b // 19)}', (1320+40*int(b % 19), 2580+40*int(b // 19)), 'as it is', '2 stops darker') for b in best[:3]]
print(sheet(O_ + '/net-look.png', {'one single shot': 'sharp'} | {k: a[k] for k in S}, pl, w=w, wide=2000, size=64))

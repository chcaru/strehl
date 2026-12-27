import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'scripts')
from bench import *
import numpy as np
from try_sets import *
O_ = r'G:/strehl-work/tb-review-arms/newcomer/out'
w = window(W, at=(1700, 2960), size=800)
S = {'today': {}, 'A': A, 'D': D, 'B without pits': B1, 'B without whole': B2}
a = arms(w, S, filled_by=F)
def mesh(L, x, y, h=12):       # spread of the one-on-one-off part of green, % of the light, in 24 px round x, y
    g = L[y-2560-h:y-2560+h, x-1300-h:x-1300+h, 1].astype(float)
    q = (g[:-1, :-1] - g[1:, :-1] - g[:-1, 1:] + g[1:, 1:]) / 4
    return round(100 * float(np.median(np.abs(q)) / np.median(g)), 2)
near = [w.planes[w.numbers.index(n)] for n in range(104, 124, 2)]
for x, y in ((1976, 3288), (2004, 2850), (1992, 2870), (1620, 2990)):
    print(x, y, {k: mesh(a[k].light, x, y) for k in S}, 'shots 104..122:', [mesh(p, x, y) for p in near])
s = sheet(O_ + '/scarab-changes.png', {'one sharp shot': 'sharp', 'today': a['today'], 'A': a['A'], 'D': a['D'], 'B, pits left out': a['B without pits'], 'B, whole left out': a['B without whole']},
  [('Glints: broken today, whole in the shot', (2020, 2760)), ('The net right of the glint', (1972, 3286), 'as it is', '2 stops brighter')], w=w, wide=2400, size=64,
  head=['Green scarab: today against the proposed changes', 'B as proposed is refused by the engine, and C could not be tried here: B stands as its two halves.',
        'For a look only: another build filled the window.'],
  foot='The places were chosen by hand: where the arms part most, and where the net is counted. They are not typical.')
print(s)

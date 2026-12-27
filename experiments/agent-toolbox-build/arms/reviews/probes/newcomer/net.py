import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'scripts')
from bench import *
import numpy as np
O_ = r'G:/strehl-work/tb-review-arms/newcomer/out'
from try_sets import *
w = window(W, at=(1700, 2960), size=800)
S = {'today': {}, 'A': A, 'D': D, 'B without pits': B1, 'B without whole': B2}
a = arms(w, S, filled_by=F)
p = price(w, a['today'], {k: a[k] for k in S if k != 'today'})
help(p['A'])
for k in p:
    n = p[k].net; print(k, {q: v for q, v in n.items() if q != 'cells'}, [(1300+40*j+20, 2560+40*i+20, int(n['cells'][i, j])) for i, j in np.argwhere(n['cells'])])
# my own: checkerboard part of green in 2x2 squares, where all of a 7x7 patch agrees in sign (a mesh, not one speck)
import cv2
sg = np.fromfunction(lambda i, j: 1 - 2 * ((i + j) % 2), (800, 800))
def mesh(L):
    g = L[..., 1].astype(np.float64)
    k = np.array([[1, -2, 1], [-2, 4, -2], [1, -2, 1]]) / 16.
    h = cv2.filter2D(g, -1, k) * sg
    m = cv2.boxFilter(h, -1, (7, 7)); b = cv2.boxFilter(g, -1, (7, 7))
    return m / np.maximum(b, 20)
top = np.zeros((800, 800))
for q in range(len(w.planes)): top = np.maximum(top, np.abs(mesh(np.asarray(w.planes[q]))))
print('my mesh: pixels where merge has over t of the light and no plane has half of it')
for t in (.005, .01, .02, .04, .08):
    print(t, {k: int(((np.abs(mesh(a[k].light)) > t) & (top < np.abs(mesh(a[k].light)) / 2)).sum()) for k in S})
for k in S:
    m = np.abs(mesh(a[k].light)); m[top > m / 2] = 0; out = []
    for _ in range(6):
        i, j = np.unravel_index(m.argmax(), m.shape); out.append((1300 + int(j), 2560 + int(i), round(float(m[i, j]), 3))); m[max(0, i-30):i+30, max(0, j-30):j+30] = 0
    print(k, out)
t = drawing(w, a['today']); print(t); print('worst', t.worst)
for k in list(S)[1:]:
    x = drawing(w, a[k]); print(k, x.back(t))
s = sheet(O_ + '/first-look.png', {'one single shot': 'sharp'} | {k: a[k] for k in S},
  [('2039, 2813', (2039, 2813)), ('1760, 2620', (1760, 2620)), ('2049, 2884', (2049, 2884)), ('2020, 2760', (2020, 2760), 'as it is', '2 stops brighter'), ('1780, 2660', (1780, 2660), '2 stops brighter'), ('2032, 3292', (2032, 3292)), ('1600,2980', (1600,2980), '2 stops brighter')], w=w, wide=2000, size=80)
print(s)

import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(6)
sys.path.insert(0, 'scripts')
from bench import *
import numpy as np
from try_sets import *
w = window(W, at=(1700, 2960), size=800)
S = {'today': {}, 'A': A, 'D': D, 'B without pits': B1, 'B without whole': B2}
a = arms(w, S, filled_by=F)
print(a)
for n in S:
    d = np.abs(a[n].light - w.whole); print(n, 'against w.whole: max', d.max(), 'median', np.median(d), 'share>1', (d.max(2)>1).mean())
print('#### DRAWING'); d = drawing(w, a, sizes=True); print(d); print('withheld', d.withheld)
print('#### DRAWING no glints'); d = drawing(w, a, glints=False); print(d); print('withheld', d.withheld)
print('#### PRICE'); p = price(w, a['today'], {k: a[k] for k in S if k != 'today'}); print(p)
for k in p: print('----', k); print(p[k])
for k in p: print(k, 'net', p[k].net); print('glints', str(p[k].glints)[:1500]); print('worst', p[k].worst)

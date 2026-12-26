import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r5 import *
s = R2('dragonfly'); np.set_printoptions(linewidth=220, precision=2, suppress=True)
for p in ((1820, 5552), (2398, 4743)):
    i, j = map(int, s.l.w.site(*p)); c = np.s_[j-6:j+7, i-5:i+6]; w = s.w; print(p, 'rows run along the lying window; site', i, j)
    for nm, q in (('merge green', s.m[1]), ('layer green', s.g[1]), ('own green', w['ownc'][1]), ('own shot', w['ownk']), ('near green', w['nearc'][1]), ('near shot', w['neark']), ('today', s.pic('today', None)[0][1])): print(nm); print(q[c].astype(int))
    for nm, q in (('merge off own', dist(s.m, w['ownc']).max(0)), ('layer off own', dist(s.g, w['ownc']).max(0)), ('merge off near', dist(s.m, w['nearc']).max(0)), ('layer off near', dist(s.g, w['nearc']).max(0)), ('g1', v1(s)), ('v5', v5(s))): print(nm); print(np.minimum(q[c], 9))

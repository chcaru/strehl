import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r16 import *
def v17(s, wide=.5, **k):
    w = s.w; near = w['near'] > 0; g = v16(s, again=False, **k); return g*np.where(near, np.clip(2-over(s.m, w['nearc'])/wide, 0, 1), 0)
if __name__ == '__main__':
    score(v1)
    for kw in (dict(wide=.5), dict(wide=.3), dict(wide=1.)): print(kw, score(lambda s: v17(s, **kw)), flush=True)

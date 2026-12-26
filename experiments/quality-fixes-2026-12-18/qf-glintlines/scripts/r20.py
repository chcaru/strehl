"""The thing must stand alone: thin at 5 sites over thin at 9 sites, in the merge."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from why3 import *
def v20(s, lo=.75, hi=.85, slack=None, how='site'):
    T = C[s.n]; w = s.w; near = w['near'] > 0; r = H1[s.n][2]/np.maximum(H1[s.n][4], 1e-6)
    if how == 'mean': r = box(H1[s.n][2].astype(F), 1)/np.maximum(box(H1[s.n][4].astype(F), 1), 1e-6)
    q = (T['q']*np.clip((r-lo)/(hi-lo), 0, 1)).astype(F); ok = 1. if slack is None else np.where(near, np.clip((T['dln']-T['dmn']+slack)/.2, 0, 1), 0)
    return box((big(q, 2)*np.maximum(np.maximum(T['n1'], T['n2']*ok), q)).astype(F), 1)*np.where(near, np.clip(2-T['ov'], 0, 1), 0)
if __name__ == '__main__':
    score(v1)
    for kw in (dict(), dict(how='mean'), dict(lo=.8, hi=.9), dict(lo=.8, hi=.9, how='mean'), dict(lo=.7, hi=.9), dict(how='mean', slack=.1), dict(how='mean', slack=.2), dict(lo=.8, hi=.9, slack=.2), dict(lo=.85, hi=.95)):
        print(kw, score(lambda s: v20(s, **kw)), '| left', places(lambda s: v20(s, **kw)), flush=True)

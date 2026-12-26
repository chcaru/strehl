import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r4 import *
def v5(s, hold=.12, more=.2, core=False, soft=1, half=False):
    """grown sites: the merge holds a shot's light there, or is nearer to it than the layer is"""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'], w['nearc']; dmo, dmn, dlo, dln = (dist(a, N).max(0) for a, N in ((s.m, o), (s.m, n_), (s.g, o), (s.g, n_)))
    ho, hn = np.where(own, np.clip(2-dmo/hold, 0, 1), 0), np.where(near, np.clip(2-dmn/hold, 0, 1), 0)
    fo, fn = (np.where(a, np.clip((l-m)/more, 0, 1), 0) for a, l, m in ((own, dlo, dmo), (near, dln, dmn)))
    q = np.where((s.hm > 0) & own, (np.maximum(ho, .5*fo) if core else ho)*fo, 0).astype(F)
    h = np.maximum.reduce([ho, hn, fo, fn]); return box((big(q, 2)*h).astype(F), soft)
if __name__ == '__main__': run({'g1': v1, 'v3': v3, 'v5': v5, 'v5 core': lambda s: v5(s, core=True), 'v5 .1': lambda s: v5(s, more=.1), 'v5 .16': lambda s: v5(s, hold=.16)}, 'work/r5.png')

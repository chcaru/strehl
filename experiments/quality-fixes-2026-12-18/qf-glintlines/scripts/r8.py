import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r7 import *
def v8(s, hold=.14, more=.2, top=.12, core=1., soft=1):
    """core: the merge holds the light of the strongest shot there, in every colour, and the layer does not; and the strongest shot near shows no less than half of it.
    Grown two sites: only where the merge shows no light that the strongest shot near does not show, or is nearer to it than the layer is."""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'], w['nearc']; dmo, dmn, dlo, dln = (dist(a, N).max(0) for a, N in ((s.m, o), (s.m, n_), (s.g, o), (s.g, n_)))
    ov = over(s.m, n_); q = np.where((s.hm > 0) & own, np.clip(2-dmo/hold, 0, 1)*np.clip((dlo-dmo)/more, 0, 1)*np.clip(2-ov/core, 0, 1), 0).astype(F)
    h = np.where(near, np.maximum(np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)), 0); h = np.maximum(h, q); return box((big(q, 2)*h).astype(F), soft)
if __name__ == '__main__':
    F_ = {'g1': v1}
    for a in ((.14, .2, .12, 1.), (.16, .2, .12, 1.), (.2, .2, .12, 1.), (.16, .2, .12, .7), (.16, .2, .06, 1.), (.16, .2, .2, 1.), (.16, .1, .12, 1.), (.16, .3, .12, 1.), (.2, .3, .12, 1.)): F_[str(a)] = lambda s, a=a: v8(s, *a)
    table(F_)
    run({'g1': v1, 'v8 .14': v8, 'v8 .16': lambda s: v8(s, .16), 'v8 .2': lambda s: v8(s, .2)}, 'work/r8.png')

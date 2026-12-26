import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r12 import *
def v13(s, hold=.16, more=.2, top=.12, core=.5, a=.8, b=.4, reach=2, both=True, form='one'):
    """as v12; and no line is vouched for beside a top of the layer's that the merge has not and that is as bright as the line itself (gone from `a` to a+b of the line)"""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda v: np.abs(v-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    lack = np.maximum(HL[s.n]-np.maximum(s.hm, 0), 0); lack = big(lack.astype(F), reach); t = np.maximum(np.minimum(s.hm, w['own']), 1e-6); free = np.clip((a+b-lack/t)/b, 0, 1)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1]))/more, 0, 1)*np.clip(2-ov/core, 0, 1)*free, 0).astype(F)
    far, no = np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)
    if form == 'top': tt = HL[s.n]; no = no*np.where((tt > 0) & (tt >= .5*s.g[1]), np.clip(1-(tt-s.hm)/(.2*np.maximum(tt, 1e-6)), 0, 1), 1)
    h = np.maximum(np.where(near, np.maximum(far, no), 0), q); return box((big(q, 2)*h).astype(F), 1)
if __name__ == '__main__':
    score(v1)
    for kw in (dict(b=.2), dict(a=1., b=.2), dict(a=1.1, b=.3), dict(a=1.2, b=.4), dict(a=1.5, b=.5)): print(kw, score(lambda s: v13(s, **kw)), flush=True)

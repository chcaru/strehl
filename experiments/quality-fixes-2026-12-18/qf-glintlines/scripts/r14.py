import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r13 import *
def v14(s, hold=.16, more=.2, top=.12, core=.5, a=.8, b=.4, c=.3, d=.3, line_too=False):
    """as v13; and beside a line a top of the layer's own that the merge has not is not given away (whole while the lack is under c of it, gone at c+d)"""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda v: np.abs(v-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    tl = HL[s.n]; lk = np.maximum(tl-np.maximum(s.hm, 0), 0).astype(F); t = np.maximum(np.minimum(s.hm, w['own']), 1e-6); free = np.clip((a+b-big(lk, 2)/t)/b, 0, 1)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1]))/more, 0, 1)*np.clip(2-ov/core, 0, 1)*free, 0).astype(F)
    far, no = np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1); its = np.where((tl > 0) & (tl >= .5*s.g[1]), np.clip((c+d-lk/np.maximum(tl, 1e-6))/d, 0, 1), 1)
    h = np.where(near, np.maximum(far*(its if line_too else 1), no*its), 0); h = np.maximum(h, q); return box((big(q, 2)*h).astype(F), 1)
if __name__ == '__main__':
    score(v1)
    for kw in (dict(), dict(line_too=True), dict(c=.1, d=.3, line_too=True), dict(c=.5, d=.3), dict(more=.3), dict(a=.8, b=.2, line_too=True), dict(a=.6, b=.4, line_too=True)): print(kw, score(lambda s: v14(s, **kw)), flush=True)

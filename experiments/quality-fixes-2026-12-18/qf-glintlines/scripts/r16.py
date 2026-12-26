import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r13 import *
def v16(s, hold=.16, more=.2, top=.12, core=.5, a=1., b=.2, again=True, soft=1):
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda v: np.abs(v-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    lack = big(np.maximum(HL[s.n]-np.maximum(s.hm, 0), 0).astype(F), 2); t = np.maximum(np.minimum(s.hm, w['own']), 1e-6); free = np.clip((a+b-lack/t)/b, 0, 1)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1]))/more, 0, 1)*np.clip(2-ov/core, 0, 1)*free, 0).astype(F)
    h = np.maximum(np.where(near, np.maximum(np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)), 0), q); g = big(q, 2)
    if again == 'min': return np.minimum(box(g, soft), h)
    g = box((g*h).astype(F), soft); return g*h if again else g
if __name__ == '__main__':
    score(v1)
    for kw in (dict(again=False), dict(again=True), dict(again='min')): print(kw, score(lambda s: v16(s, **kw)), flush=True)

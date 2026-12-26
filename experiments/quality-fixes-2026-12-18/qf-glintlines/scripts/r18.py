import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r17 import *
def v18(s, give=0., hold=.16, more=.2, top=.12, core=.5, a=1., b=.2, wide=1.):
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda v: np.abs(v-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    lack = big(np.maximum(HL[s.n]-np.maximum(s.hm, 0), 0).astype(F), 2); t = np.maximum(np.minimum(s.hm, w['own']), 1e-6); free = np.clip((a+b-lack/t)/b, 0, 1)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1])+give)/more, 0, 1)*np.clip(2-ov/core, 0, 1)*free, 0).astype(F)
    h = np.maximum(np.where(near, np.maximum(np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)), 0), q); return box((big(q, 2)*h).astype(F), 1)*np.where(near, np.clip(2-ov/wide, 0, 1), 0)
if __name__ == '__main__':
    score(v1); s = S['beetle']; i, j = map(int, s.l.w.site(4925, 3714)); L = s.m[1][j-4:j+5, i-6:i+7]; on = L > .4*L.max()
    for g in (0., .1, .2): print('give', g, 'doubled line spared %.2f' % float(v18(s, g)[j-4:j+5, i-6:i+7][on].mean()), score(lambda s: v18(s, g)), flush=True)

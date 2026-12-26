import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r8 import *
def v9(s, hold=.16, more=.2, top=.12, core=1.):
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda a: np.abs(a-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1]))/more, 0, 1)*np.clip(2-ov/core, 0, 1), 0).astype(F)
    h = np.where(near, np.maximum(np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)), 0); h = np.maximum(h, q); return box((big(q, 2)*h).astype(F), 1)
if __name__ == '__main__':
    table({'g1': v1, 'v8 .16': lambda s: v8(s, .16), 'v9 .16': v9, 'v9 .14': lambda s: v9(s, .14), 'v9 .16 core.5': lambda s: v9(s, core=.5)})
    # the reviewer's false red, on real sites: the merge's red three times what it is, along the hair and the ridge
    s = R2('dragonfly'); 
    for q in ((1820, 5552), (3155, 4707), (3274, 3108)):
        i, j = map(int, s.l.w.site(*q)); c = np.s_[j-3:j+4, i-3:i+4]; m0 = s.m[0].copy(); s.m[0][c] *= 3; print('red x3 at', q, *(f'{k} spares {float(f(s)[c].mean()):.2f}' for k, f in (('g1', v1), ('v8', lambda s: v8(s, .16)), ('v9', v9)))); s.m[0] = m0

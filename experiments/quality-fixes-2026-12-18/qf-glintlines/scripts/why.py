"""At each place where the guard was worse: which term spares, and what the shots hold (sites within 6 of the place)."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
import json
from r18 import *
K = json.load(open('work/blind2-key-today.json')); worse = [1, 21, 7, 15, 19, 24, 25, 30, 36]; good = [3, 4, 10, 20, 6, 11, 12, 27, 33]
def terms(s, hold=.16, more=.2, top=.12, core=.5, a=1., b=.2, wide=1.):
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda v: np.abs(v-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    lack = big(np.maximum(HL[s.n]-np.maximum(s.hm, 0), 0).astype(F), 2); t = np.maximum(np.minimum(s.hm, w['own']), 1e-6); free = np.clip((a+b-lack/t)/b, 0, 1)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1]))/more, 0, 1)*np.clip(2-ov/core, 0, 1)*free, 0).astype(F)
    n1 = np.where(near, np.clip((dln-dmn)/more, 0, 1), 0); n2 = np.where(near, np.clip(2-ov/top, 0, 1), 0); g = box((big(q, 2)*np.maximum(np.maximum(n1, n2), q)).astype(F), 1)*np.where(near, np.clip(2-ov/wide, 0, 1), 0)
    return dict(g=g, q=q, n1=n1, n2=n2, ov=ov, dm=d1(s.m[1]), dl=d1(s.g[1]), dmn=dmn, dln=dln, m=s.m[1], l=s.g[1], own=o, nearg=n_[1], hm=s.hm, hl=HL[s.n], ho=w['own'], hn=w['near'])
if __name__ == '__main__':
    print({k: getattr(v, 'shape', v) for k, v in S['dragonfly'].w.items()}); C = {}
    for lab, L in (('WORSE', worse), ('BETTER', good)):
        for n in L:
            e = K[str(n)]; s = S[e['window']]; T = C.setdefault(e['window'], None) or C.__setitem__(e['window'], terms(s)) or C[e['window']]; i, j = map(int, s.l.w.site(e['x'], e['y'])); W_ = np.s_[j-6:j+7, i-6:i+7]; g = T['g'][W_]; ch = g*np.abs(T['m'][W_]-T['l'][W_]); at = np.unravel_index(ch.argmax(), ch.shape); R = np.abs(T['m'][W_]-T['l'][W_])*g; ws = R/R.sum()
            f = lambda k: float((T[k][W_]*ws).sum()); print(lab, n, e['window'], e['x'], e['y'], 'guard mean %.2f max %.2f |' % (g.mean(), g.max()), ' '.join('%s %.2f' % (k, f(k)) for k in ('q', 'n1', 'n2', 'ov', 'dm', 'dl', 'dmn', 'dln')), '|', ' '.join('%s %.0f' % (k, f(k)) for k in ('m', 'l', 'own', 'nearg', 'hm', 'hl', 'ho', 'hn')), flush=True)

import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r6 import *
def over(a, N): return ((a-N)/np.maximum(N, .25*N[1]+1e-6)).max(0)
def v7(s, hold=.12, more=.2, top=.12, dark=1., near_only=False, soft=1):
    """core: as v5. Grown sites: the merge shows no light, in any colour, that the shot does not show there; it may be darker down to `dark`."""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'], w['nearc']; dmo, dmn, dlo, dln = (dist(a, N).max(0) for a, N in ((s.m, o), (s.m, n_), (s.g, o), (s.g, n_)))
    ho = np.where(own, np.clip(2-dmo/hold, 0, 1), 0); fo, fn = (np.where(a, np.clip((l-m)/more, 0, 1), 0) for a, l, m in ((own, dlo, dmo), (near, dln, dmn)))
    q = np.where((s.hm > 0) & own, ho*fo, 0).astype(F)
    f = lambda a, N, d: np.where(a, np.clip(2-over(s.m, N)/top, 0, 1)*(d <= dark), 0)
    h = np.maximum.reduce([ho, fn, fo, f(near, n_, dmn)] + ([] if near_only else [f(own, o, dmo)])); return box((big(q, 2)*h).astype(F), soft)
def table(F_):
    B = None; S = {n: R2(n) for n in PL}
    for k, f in F_.items():
        o = []
        for n, D in PL.items():
            s = S[n]; t = s.__dict__.setdefault('t', s.pic('today', None)[0]); p = s.pic('today', f(s))[0]; ref, fp = fine(s.m[1]), fine(p[1])
            if n == 'dragonfly': i, j = map(int, s.l.w.site(2398, 4743)); b = np.s_[j-3:j+4, i-3:i+4]; v = float(np.maximum(p[1][b]-t[1][b], 0).mean()); B = B or v; o.append(f'blob {v/B:.2f}')
            for q in D.get('H', []): x, y = map(int, s.l.w.site(*q)); c = np.s_[y-4:y+5, x-4:x+5]; o.append(f'{q[0]} {float((fp[c]*ref[c]).sum()/(ref[c]**2).sum()):.2f}')
        print(f'{k:16s}', *o, flush=True)
if __name__ == '__main__':
    F_ = {'g1': v1}
    for hd in (.12, .14, .16, .2):
        for dk in (1., .8):
            F_[f'h{hd} d{dk}'] = lambda s, hd=hd, dk=dk: v7(s, hold=hd, dark=dk)
        F_[f'h{hd} near'] = lambda s, hd=hd: v7(s, hold=hd, near_only=True)
        F_[f'h{hd} near soft0'] = lambda s, hd=hd: v7(s, hold=hd, near_only=True, soft=0)
    table(F_)

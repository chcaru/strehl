"""drop or soften 'the layer is farther than the merge': does the doubled line come to the merge, and what do the glints' tops pay?"""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r9 import *
GT = {'scarab': [(3960, 4561), (4137, 4517), (3889, 5698), (4143, 4786), (4240, 4515), (4266, 4286), (4263, 5029), (4100, 4904), (4595, 4212), (3835, 5157)]}
def v11(s, hold=.16, more=.2, top=.12, core=.5, give=0.):
    """`give`: the layer counts as farther from this much NEARER on: with give = hold or more, a merge that holds the light is enough"""
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda a: np.abs(a-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1])+give)/more, 0, 1)*np.clip(2-ov/core, 0, 1), 0).astype(F)
    h = np.where(near, np.maximum(np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)), 0); h = np.maximum(h, q); return box((big(q, 2)*h).astype(F), 1)
if __name__ == '__main__':
    S = {n: R2(n) for n in PL}; T = {n: s.pic('today', None)[0] for n, s in S.items()}; sites = {n: [s.l.w.site(*p) for p in GT.get(n, [])] for n, s in S.items()}
    for g in (0, .05, .1, .2, .4):
        f = lambda s: v11(s, give=g); o = []
        for n, s in S.items():
            W_ = f(s); p = s.pic('today', W_)[0]; at = lambda q: tuple(map(int, s.l.w.site(*q)))
            if n == 'beetle': i, j = at((4925, 3714)); L = s.m[1][j-4:j+5, i-6:i+7]; on = L > .4*L.max(); o.append(f'doubled line spared {float(W_[j-4:j+5, i-6:i+7][on].mean()):.2f}')
            if n == 'dragonfly': i, j = at((2398, 4743)); b = np.s_[j-3:j+4, i-3:i+4]; o.append(f'blob {float(np.maximum(p[1][b]-T[n][1][b], 0).mean()/np.maximum(s.pic("today", v1(s))[0][1][b]-T[n][1][b], 0).mean()):.2f}')
            if n == 'scarab': i, j = at((4343, 5208)); o.append(f'4343 spared {float(W_[j-4:j+5, i-4:i+5].mean()):.2f}')
            r = [float(p[1][j-3:j+4, i-3:i+4].max()/T[n][1][j-3:j+4, i-3:i+4].max()) for q in GT.get(n, []) for i, j in [at(q)]]
            if r: o.append(f'named tops, least and most {min(r):.3f} {max(r):.3f}')
            # every glint top of the window: local peaks of today's picture over 8 x the median that stand on a core
            pk = (T[n][1] == nd.maximum_filter(T[n][1], 9)) & (T[n][1] > 12*np.median(T[n][1])); u = nd.maximum_filter(p[1], 7)[pk]/T[n][1][pk]; o.append(f'{n} tops {pk.sum()}: off by over 1 % {100*float((np.abs(u-1) > .01).mean()):.1f}%, median {np.median(u):.4f}, 5th {np.percentile(u, 5):.3f}, 95th {np.percentile(u, 95):.3f}')
        print(f'give {g}', *o, sep='\n   ', flush=True)

import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r11 import *
S = {n: R2(n) for n in PL}; T = {n: s.pic('today', None)[0] for n, s in S.items()}; HL = {n: hat(s.g[1]) for n, s in S.items()}; B_ = {}
def v12(s, hold=.16, more=.2, top=.12, core=.5, dark=None, form='one'):
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; o, n_ = w['ownc'][1], w['nearc']; d1 = lambda a: np.abs(a-o)/np.maximum(o, 1e-6); dmn, dln, ov = dist(s.m, n_).max(0), dist(s.g, n_).max(0), over(s.m, n_)
    q = np.where((s.hm > 0) & own, np.clip(2-d1(s.m[1])/hold, 0, 1)*np.clip((d1(s.g[1])-d1(s.m[1]))/more, 0, 1)*np.clip(2-ov/core, 0, 1), 0).astype(F)
    far, no = np.clip((dln-dmn)/more, 0, 1), np.clip(2-ov/top, 0, 1)
    if form == 'top': t = HL[s.n]; no = no*np.where((t > 0) & (t >= .5*s.g[1]), np.clip(1-(t-s.hm)/(.2*np.maximum(t, 1e-6)), 0, 1), 1)     # a top of the layer's that the merge has not is not given away
    if form == 'thin': t = HL[s.n]; no = no*np.clip(2-(t-np.maximum(s.hm, 0))/(.25*np.maximum(s.g[1], 1e-6)), 0, 1)
    if form == 'peak': pk = s.g[1] >= .8*big(s.g[1], 2); no = no*np.where(pk & (s.m[1] < .9*s.g[1]), 0, 1)
    if form == 'body': no = no*np.clip(2-dmn/top, 0, 1)
    h = np.where(near, np.maximum(far, no), 0); h = np.maximum(h, q); return box((big(q, 2)*h).astype(F), 1)
def score(f):
    o = []
    for n, s in S.items():
        W_ = f(s); p = s.pic('today', W_)[0]; at = lambda q: tuple(map(int, s.l.w.site(*q))); ref, fp = fine(s.m[1]), fine(p[1])
        for q in PL[n].get('H', []): i, j = at(q); c = np.s_[j-4:j+5, i-4:i+5]; o.append(f'{q[0]} {float((fp[c]*ref[c]).sum()/(ref[c]**2).sum()):.2f}')
        if n == 'dragonfly':
            i, j = at((2398, 4743)); b = np.s_[j-3:j+4, i-3:i+4]; v = float(np.maximum(p[1][b]-T[n][1][b], 0).mean()); B_.setdefault('b', v); o.append(f'blob {v/B_["b"]:.2f}')
        r = [float(p[1][j-3:j+4, i-3:i+4].max()/T[n][1][j-3:j+4, i-3:i+4].max()) for q in GT.get(n, []) for i, j in [at(q)]]
        if r: o.append('named '+' '.join(f'{v:.2f}' for v in r))
        med = np.median(T[n][1]); pk = (T[n][1] == nd.maximum_filter(T[n][1], 9)) & (T[n][1] > 12*med); u = nd.maximum_filter(p[1], 7)[pk]/T[n][1][pk]; o.append(f'{n[:3]} tops down 1%: {100*float((u < .99).mean()):.1f}% 1st {np.percentile(u, 1):.2f} 5th {np.percentile(u, 5):.2f}')
    return ' | '.join(o)
if __name__ == '__main__':
    print('guard 1', score(v1), flush=True)
    for k in ('one', 'top', 'thin', 'peak', 'body'): print(k, score(lambda s: v12(s, form=k)), flush=True)

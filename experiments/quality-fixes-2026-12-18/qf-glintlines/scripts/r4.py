"""r4.py: which form of the guard keeps the hair and drops the faults, at the tuning places."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r3 import *
def dist(a, N): return np.abs(a-N)/np.maximum(N, .25*N[1]+1e-6)
def v3(s, hold=.12, more=.2, both=True, thin=False):
    w = s.w; own, near = w['own'] > 0, w['near'] > 0; dmo, dmn = dist(s.m, w['ownc']).max(0), dist(s.m, w['nearc']).max(0); dlo = dist(s.g, w['ownc']).max(0)
    ho = np.where(own, np.clip(2-dmo/hold, 0, 1), 0); hn = np.where(near, np.clip(2-dmn/hold, 0, 1), 0)
    t = np.minimum(s.hm, w['own']); far = np.clip((dlo-dmo)/more, 0, 1); q = np.where(t > 0, ho*far, 0)
    if thin: q = np.maximum(q, np.where(t > 0, np.clip((t-s.hg)/np.maximum(.2*t, 1e-6), 0, 1)*ho, 0))
    h = np.maximum(ho, hn) if both else np.where(own, ho, hn); return box((big(q.astype(F), 2)*h).astype(F), 1), q
def run(forms, png, H=11):
    rows = []; T = {}
    for n, D in PL.items():
        s = R2(n); ref = fine(s.m[1]); A = {'today': s.pic('today', None)[0]}; G = {}
        for k, f in forms.items():
            g = f(s); g = g[0] if isinstance(g, tuple) else g; G[k] = g; A[k] = s.pic('today', g)[0]
        FF = {k: fine(v[1]) for k, v in A.items()}
        for t, L in D.items():
            for p in L:
                i, j = map(int, s.l.w.site(*p)); c = np.s_[j-4:j+5, i-4:i+5]; print(f'{n:9s} {t} {p[0]},{p[1]}', *(f'{k} {float((v[c]*ref[c]).sum()/(ref[c]**2).sum()):.2f}' for k, v in FF.items()), '| light back', *(f'{k} {float(g[c].mean()):.2f}' for k, g in G.items()), flush=True)
                rows.append((p, [(f'{t} {p[0]},{p[1]} merge', s.m), ('layer', s.g), ('own', s.w['ownc']), ('near', s.w['nearc'])] + list(A.items()) + [('W '+k, g) for k, g in G.items()], (i, j)))
        print(n, 'share of the frame spared', *(f'{k} {float((g > .05).mean())*100:.2f}%' for k, g in G.items()))
    show(png, rows, H, 6)
if __name__ == '__main__': run({'g1': v1, 'v3': v3, 'v3 own': lambda s: v3(s, both=False), 'v3 .2': lambda s: v3(s, hold=.2), 'v3 thin': lambda s: v3(s, thin=True)}, 'work/r4.png')

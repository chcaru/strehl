"""r3.py: the replay of round 2's guard against round 1's, at TUNING places only (all named before, spent for judging)."""
import os; os.environ.setdefault('OPENBLAS_NUM_THREADS', '4'); os.environ.setdefault('OMP_NUM_THREADS', '4')
from r2 import *
def ramp(a, lo, hi): return np.clip((a-lo)/(hi-lo), 0, 1)
def v2(s, hold=.12, more=.2, soft=1):
    w = s.w; N = w['nearc']; has = w['near'] > 0; lit = np.maximum(N, .25*N[1]+1e-6); dm = np.abs(s.m-N)/lit; dl = np.abs(s.g-N)/lit
    keep = np.clip(2-dm/hold, 0, 1).min(0)           # the merge holds that shot's light in every colour, here
    better = np.clip((dl.max(0)-dm.max(0))/more, 0, 1)   # and the layer is farther from it than the merge is
    q = np.where(has, keep*better, 0).astype(F); return box(q, soft) if soft else q
PL = {'dragonfly': dict(H=[(1820, 5552), (3155, 4707), (3274, 3108)], F=[(2398, 4743), (2778, 3551)]), 'beetle': dict(H=[(5294, 3247)], D=[(4925, 3714)], F=[(3957, 3594), (4504, 4830)]), 'scarab': dict(H=[(4869, 4976)], F=[(4343, 5208)])}
def fine(p): r = np.sqrt(np.maximum(p, 0)); return r-blur(r, 2.)
if __name__ == '__main__':
    rows = []
    for n, D in PL.items():
        s = R2(n); a, M0 = s.pic('today', None); G = {'g1': v1(s), 'v2': v2(s), 'v2 loose': v2(s, .2, .1), 'v2 raw': v2(s, .12, .1, 0)}; A = {'today': a} | {k: s.pic('today', g)[0] for k, g in G.items()}; ref = fine(s.m[1]); FF = {k: fine(v[1]) for k, v in A.items()}
        for t, L in D.items():
            for p in L:
                i, j = map(int, s.l.w.site(*p)); c = np.s_[j-4:j+5, i-4:i+5]; N = s.w['nearc']; hs = s.w['near'][c] > 0
                far = lambda v: [round(float((np.abs(v[q][c]-N[q][c])/np.maximum(N[q][c], 1))[hs].mean()), 2) for q in range(3)]
                print(n, t, p, '| fine kept', *(f'{k} {float((v[c]*ref[c]).sum()/(ref[c]**2).sum()):.2f}' for k, v in FF.items()), '| off the witness: merge', far(s.m), 'layer', far(s.g), *(f'{k} {far(v)}' for k, v in A.items()), flush=True)
                rows.append((p, [(f'{t} {p[0]},{p[1]} merge', s.m), ('layer', s.g), ('witness', N)] + list(A.items()) + [('mask', M0)] + [('W '+k, g) for k, g in G.items()], (i, j)))
        if n == 'beetle':
            i, j = map(int, s.l.w.site(4925, 3714)); L = np.load(ME/'stack/beetle-l.npy', mmap_mode='r'); c = np.s_[j-4:j+5, i-6:i+7]; m = s.m[1][c]
            d = [(float(np.abs(np.array(L[k][c])-m).mean()/m.mean()), k) for k in range(len(L))]; print('shots nearest the merge at the doubled line', [(round(a, 3), k) for a, k in sorted(d)[:8]], 'layer', round(float(np.abs(s.g[1][c]-m).mean()/m.mean()), 3)); print('merge across', s.m[1][j, i-6:i+7].astype(int), s.m[1][j-4:j+5, i].astype(int)); [print('shot', k, np.array(L[k])[j, i-6:i+7].astype(int), np.array(L[k])[j-4:j+5, i].astype(int)) for k in range(80, 94, 2)]; print('layer', s.g[1][j, i-6:i+7].astype(int), s.g[1][j-4:j+5, i].astype(int)); print('today', a[1][j, i-6:i+7].astype(int), a[1][j-4:j+5, i].astype(int))
    show('work/r3.png', rows, 11, 6)

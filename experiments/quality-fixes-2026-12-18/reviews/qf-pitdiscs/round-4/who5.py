"""Which planes the form lets in at given places, by size: each plane's share of the sum, and what light it brings.   python who5.py <window> x,y,plane,x0,y0,w,h ..."""
import sys; places = [tuple(map(int, a.split(','))) for a in sys.argv[2:]]; sys.argv = [sys.argv[0], sys.argv[1], 'base']
import numpy as np, bench; import spec3 as s; from spec3 import m, w, B, F, PAGE, W, n, sh, D; from orient import AT, grid
X, Y = AT[W]; T = {}
def boxes(k):
    """the samples of size k whose middle lies in each box (the grid lies turned)"""
    h, wd = sh[k]; out = []
    for (_, _, _, x0, y0, ww, hh) in places:
        x = np.arange(x0 - X, x0 - X + ww); y = np.arange(y0 - Y, y0 - Y + hh); j = np.unique((2 * sh[0][1] - 1 - y) // (2 << k)); i = np.unique(x // (2 << k)); out.append(np.ix_(i, j))
    return out
bx = [boxes(k) for k in range(4)]; rows = {}
for q in range(n):
    L = B.lifted(w._read(q)[:-1]); g = B.gaussian(L, 7); own = [x[4] for x in g[:6]]
    for k in range(4):
        wt = m.weights[k][q].astype(float); f = s.factor(PAGE, q, own, k); d = g[k][4] - s.ex(g[k + 1][4], sh[k])
        for p, b in enumerate(bx[k]): rows.setdefault((p, k), []).append((wt[b].ravel(), f[b].ravel(), d[b].ravel(), own[k][b].ravel() if k < 6 else 0))
for p, pl in enumerate(places):
    print('\n%d,%d, sharp plane %d' % pl[:3])
    for k in range(4):
        wt, f, d, o = (np.stack([r[i] for r in rows[p, k]]) for i in range(4)); v = wt * f; sh_ = (v / v.sum(0).clip(1e-300)).mean(1); a = np.argsort(-sh_)[:7]; t = (wt / wt.sum(0).clip(1e-300)).mean(1); c = np.argsort(-t)[:4]; near = np.abs(np.arange(n) - pl[2]) <= 6
        print('  %2d px: share of planes within 6 of it: form %.2f, today %.2f | form\'s planes %s | today\'s %s | detail summed: form %.0f, the sharp plane %.0f, rms apart %.1f of %.1f' % (2 << k, sh_[near].sum(), t[near].sum(), ' '.join('%d:%.2f' % (i, sh_[i]) for i in a if sh_[i] > .03), ' '.join('%d:%.2f' % (i, t[i]) for i in c), ((v / v.sum(0).clip(1e-300)) * d).sum(0).mean(), d[pl[2]].mean(), np.sqrt((((v / v.sum(0).clip(1e-300)) * d).sum(0) - d[pl[2]]).__pow__(2).mean()), np.sqrt((d[pl[2]] ** 2).mean())), '| light there (own, the picture\'s) %.0f %.0f' % (o[pl[2]].mean(), s.now[k][bx[k][p]].mean() if k else 0), flush=True)

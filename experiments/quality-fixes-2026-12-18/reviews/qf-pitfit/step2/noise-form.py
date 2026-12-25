"""How noisy is the form beside today? One draw of noise for every plane, by the merge's own variance of that plane, goes through both merges with all weights, factors, the gate and the mask held.
White noise per site: the gather's own smoothing is left out alike in both. No clamp.   python noise-form.py <window>"""
import sys; sys.argv = [sys.argv[0], sys.argv[1], 'base']
import numpy as np, spec3 as s; from spec3 import m, w, B, F, PAGE, W, n, sh, nb, ex, sm, red, D
page, M = s.make(s.S['page'], PAGE); rng = np.random.default_rng(5)
Z = lambda: [np.zeros((12, *sh[min(k, nb)]), F) for k in range(nb + 1)]
tn, mn = Z(), Z(); td = [np.zeros(sh[k]) for k in range(nb + 1)]; fn = [np.zeros((12, *sh[k]), F) for k in range(4)]; fd = [np.zeros(sh[k]) for k in range(4)]
print('levels with weights:', len(m.weights), 'levels', len(m.levels), flush=True)
for q in range(n):
    d = w._read(q); L = B.lifted(d[:-1]); own = [x[4] for x in B.gaussian(L, nb)[:6]]
    e = B.lifted((rng.standard_normal((12, *sh[0])).astype(F) * np.sqrt(2 * np.maximum(d[-1], 0))).astype(F)); g = B.gaussian(e, nb); dl = [g[k] - ex(g[k + 1], sh[k]) for k in range(nb)] + [g[nb]]
    for k in range(nb + 1):
        mn[k] += dl[k] / n; wt = m.weights[k][q].astype(float) if k < len(m.weights) else np.ones(sh[k]); td[k] += wt; tn[k] += (wt * dl[k]).astype(F)
        if k < 4: v = wt * s.factor(PAGE, q, own, k); fd[k] += v; fn[k] += (v * dl[k]).astype(F)
    if q % 40 == 0: print('plane', q, flush=True)
def mean_in(a, dn, k):
    c = m.chosen[k] if k < len(m.chosen) else None; some = dn > 0; t = np.where(some, a / np.where(some, dn, 1), mn[k]); return (mn[k] + (1 if c is None else c) * (t - mn[k])).astype(F)
today = [mean_in(tn[k], td[k], k) for k in range(nb + 1)]; form = []
for k in range(4): form.append(np.where(s.S['page'][k]['best'] < 1e-3, today[k], np.where(s.S['page'][k]['den'] > 0, mean_in(fn[k], fd[k], k), mn[k])).astype(F))
Ls = []; mk = M
for k in range(nb + 1):
    x = today[k].copy()
    if k < 4: x += mk * (form[k] - x); mk = red(mk)
    if k: x[D] = mn[k][D]
    else:
        r = x[D] - mn[0][D]
        for _ in range(4): r = sm(r)
        x[D] -= r
    Ls.append(x)
a, b = m.total(today), m.total(Ls)
from numpy.lib.stride_tricks import sliding_window_view as sw
def rms(x, r=4): x = np.pad((x * x).mean(0), r, mode='reflect'); return np.sqrt(sw(sw(x, 2 * r + 1, 0).mean(-1), 2 * r + 1, 1).mean(-1))
def fine(x): return np.stack([p - sm(sm(p[None]))[0] for p in x])
light = np.maximum(m.low.max(0), 0); t = s.today.mean(0); c = (slice(150, -150),) * 2
for name, f in (('all sizes', lambda x: x), ('finest, what the filter lifts', fine)):
    ra, rb = rms(f(a)), rms(f(b)); R = (rb / np.maximum(ra, 1e-3))[c]; one = np.sqrt(1.8 + .4 * np.maximum(t, 0)); mm = M[c]; dark = t[c] < np.quantile(t[c], .1)
    for what, k in (('mask 0', mm <= 0), ('mask over 0.5', mm > .5), ('mask over 0.5, darkest tenth', (mm > .5) & dark), ('mask over 0.5, light under 300 DN', (mm > .5) & (t[c] < 300))):
        if k.sum() > 50: print('%-30s %-34s share %.3f: form over today: whole %.3f; 10, 50, 90, 99 %% of the places %s; today and form over one plane\'s noise %.2f %.2f' % (name, what, k.mean(), np.sqrt((rb[c][k] ** 2).mean() / (ra[c][k] ** 2).mean()), np.round(np.quantile(R[k], (.1, .5, .9, .99)), 2), np.median((ra / one)[c][k]), np.median((rb / one)[c][k])), flush=True)

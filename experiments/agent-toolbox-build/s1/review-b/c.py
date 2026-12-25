"""(c) Dark ground inside the mask: noise between the even and the odd planes, no noise model; the page's own advice for it (two votes) beside it; how it looks."""
import sys; sys.stdout.reconfigure(line_buffering=True); sys.path.insert(0, 'G:/strehl-work/tb-review-s1b/py/new'); from common import *
import cv2
Gs = lambda v, s: cv2.GaussianBlur(v, (0, 0), s, borderType=cv2.BORDER_REPLICATE)
A = np.load(O / 'my-rule.npy'); mask = np.clip(np.load(O / 'v-c2-mask.npy'), 0, 1).astype('f4'); a = today(); mg = a._m; n = mg.n; h = a._sizes; c = cure2(h); soft = R.gaussian(mg.on_grid(w, mask), mg.bands)
one = {k: np.ones(mg.shapes[k], 'f4') for k in range(8)}; tot = [mg.weights[k].astype('f8').sum(0) for k in range(8)]
def eff(k):                      # each plane's part of today's level, averaged samples counted in
    b = 1. if mg.chosen[k] is None else mg.chosen[k]; return lambda q: np.where(tot[k] > 0, b * mg.weights[k][q] / np.maximum(tot[k], 1e-30) + (1 - b) / n, 1 / n)
def half(f, s): return lambda q: f(q) if q % 2 == s else 0 * f(q)
T, V = [], []
for s in (0, 1):
    L = mg.merged({k: half(eff(k), s) for k in range(8)}, one); L = [L[k] for k in range(8)]; F = mg.merged({k: half(lambda q, k=k: mg.lying(c[k](q)), s) for k in range(4)}, {k: one[k] for k in range(4)}); mix = [(1 - soft[k]) * L[k] + soft[k] * F[k] if k < 4 else L[k] for k in range(8)]; T.append(mg.shown(w, mg.total(L))[..., 1]); V.append(mg.shown(w, mg.total(mix))[..., 1])
def nz(p): d = (p[0] - p[1]) / 2; d = d - Gs(d, 3); return np.sqrt(Gs(d * d, 4))
def page(vote):                  # as the page says: two votes, one with the even planes and one with the odd
    return [bench.replay(w, REC, vote=lambda h, s=s: {k: (lambda q, k=k: (h.weights[k][q] if vote is None or k > 3 else c[k](q)) * (q % 2 == s)) for k in range(8)}, choose=None if vote is None else ALL, filled_by=w.build).total[..., 1].copy() for s in (0, 1)]
nt, nc, pt = nz(T), nz(V), nz(page(None)); g = Gs(A[..., 1].copy(), 6); lit = g > 12; m = mask > .5; inn = np.zeros_like(m); inn[300:-300, 300:-300] = True; bn = np.load(O / 'bench-noise.npz'); N = np.load(O / 'noise1.npy', mmap_mode='r')
hp = lambda v: v - Gs(v, 3)
C2 = np.load(O / 'v-c2.npy')[..., 1]
for word, k in (('dark, acts', ~lit & m & inn), ('dark, acts, whole place', ~lit & m), ('lit, acts', lit & m & inn), ('dark, not', ~lit & (mask < .01) & inn), ('lit, not', lit & (mask < .01) & inn)):
    if k.sum() < 50: print(word, k.sum(), 'px'); continue
    q = nc / np.maximum(nt, .02); f = lambda v: '%.2f DN' % np.median(v[k]); print('%-24s %7d px | even against odd: cure over today median %.2f, 1 in 20 over %.2f; today %s, cure %s | as the page advises, today: %s | noise_in: today %s, cure %s | light %.1f DN | spread of fine detail shown: today %.2f, cure %.2f' % (word, k.sum(), *np.quantile(q[k], (.5, .95)), f(nt), f(nc), f(pt), f(bn['today']), f(bn['now']), np.median(A[..., 1][k]), np.sqrt((hp(A[..., 1])[k] ** 2).mean()), np.sqrt((hp(C2.copy())[k] ** 2).mean())), flush=True)
r = bn['now'] / np.maximum(bn['today'], .05); k = ~lit & m
import json; from scipy import ndimage as nd
lab, q = nd.label(k); sz = nd.sum(k, lab, range(1, q + 1)); print('patches of dark ground inside the mask:', q, 'largest', np.sort(sz)[::-1][:6]); 
for i in np.argsort(-sz)[:4]: y, x = nd.center_of_mass(lab == i + 1); s = lab == i + 1; print('   at', int(x) + X0, int(y) + Y0, int(sz[i]), 'px, noise_in %.2f times today' % np.median(r[s]), 'light %.1f, cure %.1f' % (np.median(A[..., 1][s]), np.median(C2[s])))
for t in (6, 9, 12, 20, 40): kk = (g < t) & m & inn; print('ground under %d DN: %d px, noise_in %.2f, even against odd %.2f' % (t, kk.sum(), np.median(r[kk]) if kk.any() else 0, np.median((nc / np.maximum(nt, .02))[kk]) if kk.any() else 0))

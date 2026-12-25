"""The engine's folds of step 3 against MY form (spec5's reading of the page, last6), at the page's numbers by hand and at the camera's model."""
import sys, json, numpy as np, last6 as l
W = sys.argv[1]; s = l.St(W); G = 'G:/strehl-work/qf-pitfit/folds/'; I = (slice(None), slice(150, -150), slice(150, -150)); H, M = (1.8, .4), (1.334 ** 2, .404)
def eng(t):
    h = json.load(open(G + t + '/fold.json')); a, b = h['size']; return np.fromfile(G + t + '/light-processor.f32', '<f4').reshape(-1, b, a), np.fromfile(G + t + '/pits-processor.f32', '<f4').reshape(b, a), h['processor']['pits']
u = np.concatenate([(s.vlo / ((M[0] + M[1] * np.maximum(s.llo, 0)) / 2)).ravel(), (s.vhi / ((M[0] + M[1] * np.maximum(s.lhi, 0)) / 2)).ravel()]); print(W, 'noise over the model: within 1 %% %.4f, least %.4f, 99 %% %.2f, most %.0f' % ((abs(u - 1) < .01).mean(), u.min(), np.quantile(u, .99), u.max()), flush=True); del u
def tell(n, x, m, t):
    y, q, h = eng(t); d = abs(y - x)[I]; b = abs(x - s.today)[I] > .5; e = np.quantile(d, .99); print('%s %-34s vs %-18s check %-10s 99 %% %.5f DN, of the moved %.5f, 99.99 %% %.4f, over 2 DN %d of %d, farthest %.2f; mask 99 %% %.5f farthest %.4f; %s' % (W, n, t, h['check'], e, np.quantile(d[b], .99), np.quantile(d, .9999), (d > 2).sum(), d.size, d.max(), np.quantile(abs(q - m)[I[1:]], .99), abs(q - m)[I[1:]].max(), 'PASS' if e <= .01 else 'FAILS'), flush=True)
xh, mh, _ = l.make(s, noise=H); xm, mm, L = l.make(s, noise=M); T = f's3-{W}-'
tell('mine, the model', xm, mm, T + 'pits'); tell('mine, by hand', xh, mh, T + 'hand'); tell('MUST FAIL mine/model', xm, mm, f's2-{W}-pits'); tell('swapped: mine by hand', xh, mh, T + 'pits'); tell('swapped: mine/model', xm, mm, T + 'hand')
# Where the wrong pair of noises differs: which line tells it on every window
for a, b, n in ((xm, mm, 'mine/model'), (xh, mh, 'mine by hand')):
    for t in ('pits', 'hand'): y, q, h = eng(T + t); d = abs(y - a)[I]; k = abs(xm - xh)[I] > .05; print('   %-12s vs %s, only where the two noises move the light by over 0.05 DN (%.2f %% of values): half within %.4f, 99 %% %.4f' % (n, t, 100 * k.mean(), np.median(d[k]), np.quantile(d[k], .99)), flush=True)
for n, kw in (('no A', dict(A=False)), ('no B', dict(B=False)), ('C once', dict(C=1.)), ('no D', dict(D=False))): x, m, _ = l.make(s, noise=M, **kw); tell('MUST FAIL ' + n, x, m, T + ('pits' if n != 'C once' else 'pits'))
x, m, _ = l.make(s, noise=M, C=1.); tell('C once against its own check', x, m, T + 'once')
# the clamp's figure
from orient import upright, grid
lo = upright(0, s.low)[..., 1]; e = np.zeros(lo.shape, bool); e[300:-300, 300:-300] = True; mk = grid(mm) > .5; raw = upright(0, l.total(L))[..., 1]; old = upright(0, s.sum0)[..., 1]; hand = np.sqrt(1.8 + .4 * np.maximum(lo, 0)); own = np.sqrt(M[0] + M[1] * np.maximum(lo, 0)) * np.sqrt(grid(s.vlo / ((M[0] + M[1] * np.maximum(s.llo, 0)) / 2)))
for n, sp in (('spread by hand', hand), ("spread times the plane's own noise", own)): print('%s clamp, %s: inside %s, whole window %s' % (W, n, *['%.4f (today %.4f)' % tuple(((r < lo - 6 * sp) & (lo > 40))[mk & k].mean() for r in (raw, old)) for k in (e, np.ones_like(e))]), flush=True)
h = eng(T + 'pits')[2]; print(W, 'engine tells', h['written_by_clamp'], h['written_by_clamp_today'], 'as the model', h['noise_as_the_model'], h['noise_over_the_model_least'])

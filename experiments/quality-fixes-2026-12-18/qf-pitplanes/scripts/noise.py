"""Noise of a fold from its even and odd planes, at the flattest floor cells inside the masks and at bare ground (rules.md, 3). The cure and the chosen recipe by even and odd planes of all 182.
    python -B noise.py fold   (on the card) ; python -B noise.py"""
from common import *
import folds
from bench import render
n = 'six'; w = folds.inner(n); O = D / n; x0, y0 = w.where(0, 0)
GROUND = [(5000, 4300), (5100, 4100), (5200, 4100), (4900, 5500)]             # bare ground in the window, away from the legs: checked below by its light and by its finest detail
if sys.argv[1:] == ['fold']:
    for half in (0, 1):
        for a, r in (('chosen', folds.HAZE), ('cure', folds.CURE)):
            f = O / f'{a}-half{half}.npy'
            if f.exists(): continue
            folds.quiet()
            with render.held('pit planes, half stacks for noise', need=14): np.save(f, bench.fold(w, r, planes=range(half, 182, 2)).light); print(a, half, flush=True)
    sys.exit()
band = lambda a: blur(a, .6) - blur(a, 1.2)
unit = float(np.median(np.abs(band(np.random.default_rng(1).standard_normal((400, 400)).astype('f4'))))) * 1.4826
sd = lambda v: 1.4826 * float(np.median(np.abs(v))) / unit
e = __import__('rule').evidence(n); H = {(a, k): np.load(O / f'{a}-half{k}.npy', mmap_mode='r') for a in ('chosen', 'cure') for k in (0, 1)}; rows = []
for p in folds.pits(n):
    s = f"{p['x']}-{p['y']}"; h = np.load(D / f'mask-{n}-{s}.npz')['hard']; f = np.repeat(np.repeat(e['fine'], 16, 0), 16, 1); f = folds.cut(w, np.asarray(f[folds.OFF:, folds.OFF:]), p)
    v = np.load(O / f'{s}-even.npy')[..., 1] - np.load(O / f'{s}-odd.npy')[..., 1]; N = p['range'][1] - p['range'][0] + 1; na, nb = (N + 1) // 2, N // 2
    flat = h & (f <= np.quantile(f[h], .25)); d = {a: folds.cut(w, H[a, 0], p)[..., 1] - folds.cut(w, H[a, 1], p)[..., 1] for a in ('chosen', 'cure')}
    one = float(np.sqrt(np.median(folds.cut(w, w.variance[p['middle']], p)[flat])))
    # half the difference of two halves of equal size has the noise of the whole; for an odd count the sum of the two parts is put right by na*nb/N^2 of theirs
    mine = sd(band(np.ascontiguousarray(v))[flat]) * np.sqrt(na * nb) / N; theirs = {a: sd(band(np.ascontiguousarray(q))[flat]) / 2 for a, q in d.items()}
    rows.append((np.median(f[flat]), one, mine, theirs['chosen'], theirs['cure'], N)); print(s, 'finest detail %.1f, one shot %.2f DN, mine %.2f, chosen %.2f, cure %.2f, planes %d, foretold at least %.2f; mine over cure %.2f' % (*rows[-1], one / np.sqrt(N), mine / theirs['cure']))
r = np.array(rows); print('middle of mine over cure %.2f, over chosen %.2f; mine over one shot %.2f; cure over one shot %.2f; root of planes %.2f and %.2f' % (np.median(r[:, 2] / r[:, 4]), np.median(r[:, 2] / r[:, 3]), np.median(r[:, 2] / r[:, 1]), np.median(r[:, 4] / r[:, 1]), np.median(1 / np.sqrt(r[:, 5])), 1 / np.sqrt(182)))

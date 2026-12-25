"""What every form needs of one window, once: python prep.py <window>  -> <window>/ : today's weights by size, the held evidence, the gate, low, high, today's levels, the mean of all planes, each
plane's own green by size. The merge is the bench's own (bench/replay.py); it is held against the engine's fold here."""
import sys, json, importlib, numpy as np, bench
from common import OUT, window
B = importlib.import_module('bench.replay'); B.THREADS = 2; F = np.float32; W = sys.argv[1]; D = OUT / W; D.mkdir(exist_ok=True); P = None
if W in ('nine', 'eighteen', 'cross'): from plant import planted as opened
else: opened = window
w = opened(W); m = B.Merge(w, {B.HAZE: 'relative-contrast'}); n, nb, sh = m.n, m.bands, m.shapes; print(W, n, 'planes', sh, flush=True)
for k in range(nb + 1): np.save(D / f'w{k}.npy', m.weights[k]); np.save(D / f'level{k}.npy', m.levels[k]); (m.chosen[k] is not None) and np.save(D / f'chosen{k}.npy', m.chosen[k])
np.save(D / 'low.npy', m.low); np.save(D / 'high.npy', m.high); total = m.total(m.levels); np.save(D / 'sum0.npy', total); m.weights = m.levels = None
light = m.shown(m.w, np.clip(total, m.low, m.high)); np.save(D / 'today.npy', light)
f = OUT / f'ref/{W}-engine.npy'
if f.exists():
    for a, g in ((light, f), (m.shown(m.w, total), OUT / f'ref/{W}-engine-sum.npy')): d = np.abs(a - np.load(g)); print('   replay against the engine (%s): 99 %% within %.4f DN, farthest %.2f' % (g.stem, np.quantile(d, .99), d.max()), flush=True)
G = [np.lib.format.open_memmap(D / f'g{k}.npy', 'w+', F, (n, *sh[k])) for k in range(7)]; held = {k: np.lib.format.open_memmap(D / f'held{k}.npy', 'w+', F, (n, *sh[k])) for k in (2, 3, 4, 5)}; mean = [np.zeros((12, *s), F) for s in sh]
for q in range(n):
    p = m.w._read(q); be = m._beta(q); g = B.gaussian(.5 * (p[1] + p[2]), 5); v = B.gaussian(p[-1], 5); l0 = g[0] - B.expand(g[1], sh[0]); e = B._smooth(l0 * l0) / np.maximum(be[0] * np.maximum(v[0], 0), F(1))
    for k in range(1, 6):
        e = B.reduce(e)
        if k > 1: held[k][q] = m._evidence(e, be, v[k], g[k])
    L = B.lifted(p[:-1]); gs = [B.gaussian(x, nb) for x in L]
    for k in range(7): G[k][q] = gs[4][k]
    for c in range(12):
        for k, x in enumerate(B.differences(gs[c])): mean[k][c] += x / F(n)
    if q % 40 == 0: print('plane', q, flush=True)
for k in range(nb + 1): np.save(D / f'mean{k}.npy', mean[k])
print('kept', flush=True)

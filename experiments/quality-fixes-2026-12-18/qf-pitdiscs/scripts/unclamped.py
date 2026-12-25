"""The engine's own unclamped sum at the two pits, against my replica's: the figures 'before the clamp' must not rest on the replica alone."""
import numpy as np, bench, measure as M, replay as r
from bench.render import held
w = r.window()
with held('one window fold under the haze rule without the clamp', 5): a = bench.fold(w, dict(w.recipe) | {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}, without='clamp', on='processor', filled_by=w.build)
e = np.asarray(a.light, np.float64); m = r.upright(w, np.load(r.G / 'out/raw-rule.npy')).astype(np.float64); d = np.abs(e - m)
print('unclamped, engine against replica: median %.4f, 99 %% %.3f, max %.1f DN' % (np.median(d), np.quantile(d, .99), d.max()))
for p, b in M.BOX.items(): z = np.load(r.G / f'out/place-{p}.npz')['m']; print(p, 'mean green over the disc, engine %.0f, replica %.0f' % (e[..., 1][M.at(b, 0)][z].mean(), m[..., 1][M.at(b, 0)][z].mean()))
print('at 4950, 3580 the engine', e[1020, 1878], 'replica', m[1020, 1878]); np.save(r.G / 'out/engine-unclamped.npy', e.astype(np.float32))

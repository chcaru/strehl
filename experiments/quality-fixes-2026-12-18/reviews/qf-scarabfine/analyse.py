"""My reading of my own arms: python -B analyse.py <window>. Strength (my cross spectra) of merge and finished light, in cells with and without clipped
px in the sharp pair; the ring beside glints against the SHOTS and not against today's merge; cores; grain."""
from rv import *
name = sys.argv[1]; d = np.load(R / 'out' / f'pairs-{name}.npz'); g, w = Grid(name), inner(name); v = wide(name); bend = J._steady(w)
real = (d['best'] > .5) & (d['alike'] > .9) & (d['rim'] < .25); i = np.arange(g.n); filled = np.maximum(d['clip'][d['pair'], i], d['clip'][d['pair'] + 1, i]) > 0
A, B = spectra(d['p_a']), spectra(d['p_b']); ARMS = [a for a in ('today', 'cure', 'on') if (R / 'out' / f'{name}-master-{a}.npy').exists()]
back = np.load(R / 'out' / 'back-scarab.npy'); load = lambda kind, a: over(name, np.load(R / 'out' / f'{name}-merge-{a}.npy') if kind == 'merge' else np.load(R / 'out' / f'{name}-master-{a}.npy') @ back, w)
green = {(k, a): bend(np.nan_to_num(load(k, a)[..., 1])) for k in ('merge', 'done') for a in ARMS}
print('##', name, 'cells', int(real.sum()), 'with clipped px', int((real & filled).sum()), '| wave, px:', ' '.join(f'{1/F[k+1]:.1f}-{1/F[k]:.1f}' for k in range(len(F) - 1)))
for k in ('merge', 'done'):
    for a in ARMS:
        P = spectra(g.cut(green[k, a]))
        for label, use in (('clipped', real & filled), ('no clip', real & ~filled)):
            m, t, _ = strength(P, A, B, use); print(f'{k:<6}{a:<6}{label:<8} middle', ' '.join(f'{x:5.2f}' for x in m), '| together', ' '.join(f'{x:5.2f}' for x in t), flush=True)
# px by px, in squares of 40 about each cell, against the two sharp shots there
s = np.s_[:, 12:52, 12:52]; a_, b_ = d['p_a'][s][real], d['p_b'][s][real]; mean, lo, hi = (a_ + b_) / 2, np.minimum(a_, b_), np.maximum(a_, b_)
top = np.maximum(d['p_a'], d['p_b'])[real]; level = np.median(top, (1, 2))[:, None, None]; dark_, slope = (w.about.get('noise') or [[1.8, .4]] * 3)[1]
dn = lambda q: (q * np.sqrt(slope) / 2) ** 2 - dark_ / slope
glint = (dn(top) > 4 * np.maximum(dn(level), 2)).astype(np.uint8); far = np.stack([cv2.distanceTransform(1 - q, cv2.DIST_L2, 5) for q in glint])[s]
ring, core, away = (far >= 3) & (far <= 8), far == 0, far > 10; clipped = dn(mean) > 15000
print('px in rings', int(ring.sum()), 'glint', int(core.sum()), 'clipped', int(clipped.sum()))
for a in ARMS:
    q = g.cut(green['done', a])[s][real]; e = q - mean
    print(f'done {a:<6} ring: off the shots {np.sqrt((e[ring] ** 2).mean()):.2f} noises rms, middle {np.median(e[ring]):+.2f}, under half the light of both shots {(dn(q) < dn(lo) / 2)[ring].mean():.2%}, over twice both {(dn(q) > 2 * dn(hi))[ring].mean():.2%} | '
          f'away: off {np.sqrt((e[away] ** 2).mean()):.2f} | glint: off {np.sqrt((e[core] ** 2).mean()):.2f}, light over the shots {dn(q)[core].sum() / dn(mean)[core].sum():.3f} | clipped px: middle ratio {np.median(dn(q)[clipped] / dn(mean)[clipped]):.3f}, tenth {np.quantile(dn(q)[clipped] / dn(mean)[clipped], .1):.3f}', flush=True)
# colour of the clipped cores, against the mean of the two shots (all three colours), and smooth colour of the dark
rgb = {a: load('done', a) for a in ARMS}; pair = d['pair']; err = {a: [] for a in ARMS}; n = len(w.numbers); cells = np.flatnonzero(real & filled)
for k in np.unique(pair[cells]):
    p = v.planes[int(k)] / 2 + v.planes[int(k) + 1] / 2
    for c in cells[pair[cells] == k]:
        z = np.s_[g.y[c] - 20:g.y[c] + 20, g.x[c] - 20:g.x[c] + 20]; m = p[z]; on = m[..., 1] > 15000
        if on.any():
            for a in ARMS:
                q = rgb[a][z][on]; r = m[on]; err[a].append(np.log2(np.maximum(q[:, [0, 2]], 1) / np.maximum(q[:, 1:2], 1)) - np.log2(np.maximum(r[:, [0, 2]], 1) / np.maximum(r[:, 1:2], 1)))
for a in ARMS:
    e = np.concatenate(err[a]); print(f'done {a:<6} colour of clipped cores against the shots, stops, red/green and blue/green: middle {np.median(e, 0).round(3)}, off by over half a stop {(np.abs(e) > .5).mean(0).round(3)}')
# grain, in cells where no two planes share anything
flat = (d['best'] < .1) & (d['alike'] < .5); lev = np.array([np.median(q) for q in g.cut(green['done', 'today'])[s]]); flat &= dn(lev) < 60
fine = lambda q: np.stack([z - blur(z, .8) for z in q])
print('plain dark cells', int(flat.sum()), 'at', np.round(np.median(dn(lev[flat])), 1) if flat.any() else '', 'DN;  one shot', 1.48 * np.median(np.abs(fine(d['p_a'][flat]))) if flat.any() else '')
for a in ARMS if flat.any() else ():
    z = fine(g.cut(green['done', a])[flat]); each = 1.48 * np.median(np.abs(z), (1, 2)); L = np.median(dn(g.cut(green['done', a])[flat]), (1, 2)); L0 = np.median(dn(g.cut(green['done', 'today'])[flat]), (1, 2))
    print(f'done {a:<6} grain in noises: middle cell {np.median(each):.3f}, worst tenth {np.quantile(each, .9):.3f} | level less today, DN: middle {np.median(L - L0):+.3f}, highest hundredth {np.quantile(L - L0, .99):+.2f}, most {(L - L0).max():+.2f}')

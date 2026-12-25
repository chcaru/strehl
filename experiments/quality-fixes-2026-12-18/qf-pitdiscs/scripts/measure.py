"""The pass lines, fixed before a cured picture was looked at.   python measure.py choose   |   python measure.py <picture.npy> [mask.npy]
Pictures are upright [i, j, colour], DN, the merge before the clamp's successors. The baseline is the merge under the haze rule."""
import json, sys, numpy as np, replay as r
from scipy import ndimage as nd
G = r.G; X0, Y0 = 3072, 2560
BOX = {'P1': (4900, 3530, 4990, 3625), 'P2': (4560, 3775, 4615, 3840)}
g3 = lambda v: nd.gaussian_filter(v, 3); fine = lambda v: nd.gaussian_filter(v, .8) - g3(v)
def at(b, rim=24): x0, y0, x1, y1 = b; return np.s_[y0 - Y0 - rim:y1 - Y0 + rim, x0 - X0 - rim:x1 - X0 + rim]
def inside(v, m):
    """The fine detail of the disc alone: both blurs see nothing beyond its edge, so the edge itself does not count as texture."""
    n = m.astype(float); f = lambda q: nd.gaussian_filter(v * n, q) / np.maximum(nd.gaussian_filter(n, q), 1e-9); return (f(.8) - f(3))[m]
def score(v, ref, m): a, b = inside(v, m), inside(ref, m); return a.std() / b.std(), np.corrcoef(a, b)[0, 1]
def choose():
    w = r.window(); base = np.load(G / 'out/my-rule.npy')[..., 1].astype(np.float64); lo = r.upright(w, np.load(G / 'out/lo.npy'))[..., 1]; got = {}
    cuts = {p: [] for p in BOX}
    for k in range(131):
        v = w.planes[k][..., 1]
        for p, b in BOX.items(): cuts[p].append(v[at(b, 0)].astype(np.float64))
    for p, b in BOX.items():
        m = np.load(G / f'out/disc-{p}.npz')['m']; mean = np.array([c[m].mean() for c in cuts[p]]); f = [inside(c, m) for c in cuts[p]]
        cov = np.array([np.mean((f[k] - f[k].mean()) * (f[k + 1] - f[k + 1].mean())) if mean[k] < 1.3 * mean.min() else -1 for k in range(130)]); k = {'P1': 84, 'P2': 95}[p]     # by eye, and the plane that the haze rule takes at 16 px; every automatic pick took the rim of the glint's light cone
        got[p] = dict(plane=k, pixels=int(m.sum()), sharp_sd=float(f[k].std()), like_next=float(np.corrcoef(f[k], f[k + 1])[0, 1]), like_before=float(np.corrcoef(f[k], f[k - 1])[0, 1]),
                      planes_off={q: score(cuts[p][k + q], cuts[p][k], m) for q in (-10, -5, -3, 3, 5, 10)})
        np.savez(G / f'out/place-{p}.npz', m=m, ref=cuts[p][k])
    # ten calm cells of 32 px, by lot among the calmer third of the skin of the middle of the window
    hp = fine(base); c = []
    for i in range(448, 2144, 32):
        for j in range(448, 2144, 32):
            s = np.s_[i:i + 32, j:j + 32]
            if 20 < base[s].mean() < 400: c.append((hp[s].std() / np.sqrt(1.8 + .4 * base[s].mean()), i, j))
    c.sort(); c = c[:len(c) // 3]; rng = np.random.default_rng(20261224); cells = [c[q][1:] for q in rng.choice(len(c), 10, replace=False)]
    got['cells'] = [(int(i), int(j)) for i, j in cells]; got['cells_clamped'] = [float((np.abs(base - lo)[i:i + 32, j:j + 32] < 1e-3).mean()) for i, j in cells]
    lab, _ = nd.label(nd.gaussian_filter(base, 6) < 8); ground = lab == lab[5, -5]; np.save(G / 'out/ground.npy', ground); got['ground_pixels'] = int(ground.sum())
    json.dump(got, open(G / 'out/choice.json', 'w'), indent=1, default=float); print(json.dumps(got, indent=1, default=float))
def noise(v, i, j): v = v[i - 8:i + 40, j - 8:j + 40]; return (v - nd.gaussian_filter(v, 1))[8:-8, 8:-8].std()
def report(name, mask=None):
    c = json.load(open(G / 'out/choice.json')); base = np.load(G / 'out/my-rule.npy').astype(np.float64); v = np.load(name).astype(np.float64); print(name)
    ok = {}
    for p, b in BOX.items():
        z = np.load(G / f'out/place-{p}.npz'); s, q = score(v[..., 1][at(b, 0)], z['ref'], z['m']); ok['texture ' + p] = s >= .5 and q >= .5
        print('  %s texture: strength %.2f of the sharp plane %d, alike %.2f; mean light %.0f, sharp %.0f' % (p, s, c[p]['plane'], q, v[..., 1][at(b, 0)][z['m']].mean(), z['ref'][z['m']].mean()))
    n = [noise(v[..., 1], *q) / noise(base[..., 1], *q) for q in c['cells']]; ok['calm skin'] = max(n) <= 1.15
    print('  calm skin, noise against the baseline in ten cells:', np.round(n, 2))
    ground = np.load(G / 'out/ground.npy'); d = nd.distance_transform_edt(ground); d[ground & (d < 1)] = 0; diff = (v - base); worst = 0; line = []
    for a, b in ((0, 8), (8, 16), (16, 32), (32, 64), (64, 128), (128, 999)):
        m = ground & (d > a) & (d <= b); t = diff[m].mean(0); worst = max(worst, np.abs(t).max()); line.append('%d-%d: %s' % (a, b, np.round(t, 3)))
    ok['ground'] = worst <= .1; print('  ground, change of the mean in rings (R G B):', '; '.join(line))
    import foreign; a, b = foreign.count(v), foreign.count(base); ok['foreign light'] = a[0] <= b[0] and a[1] <= b[1]; print('  foreign light, all skin and judged cells: %.3f, %.3f %% (baseline %.3f, %.3f)' % (*a, *b))
    ch = np.abs(diff) > .5; print('  reach: %.1f %% of the values change by over 0.5 DN, %.1f %% by over 5, %.2f %% at all' % (100 * ch.mean(), 100 * (np.abs(diff) > 5).mean(), 100 * (np.abs(diff) > 1e-3).mean()))
    if mask:
        mk = np.load(mask); w = {}
        for p, b in BOX.items():
            s = at(b, 60); m = mk[s] > .5; inn, out = nd.distance_transform_edt(m), nd.distance_transform_edt(~m); A, B = (inn > 0) & (inn <= 3), (out > 0) & (out <= 3)
            z = r.window().planes[c[p]['plane']][..., 1][s]; near = np.where(m, inn, out); ii, jj = np.indices(m.shape); arcs = []
            for q in np.unique((ii // 16) * 100 + jj // 16):
                a, e = A & ((ii // 16) * 100 + jj // 16 == q), B & ((ii // 16) * 100 + jj // 16 == q)
                if a.sum() >= 12 and e.sum() >= 12: arcs.append([u[a].mean() - u[e].mean() for u in (v[..., 1][s], z, base[..., 1][s])])
            a = np.array(arcs); x = a[:, 0] - a[:, 1]; y = a[:, 2] - a[:, 1]; ok['seam ' + p] = abs(x.mean()) <= 10 and np.abs(x).max() <= max(30, np.abs(y).max())
            print('  %s seam, %d arcs of 16 px: step cure %.1f, sharp plane %.1f; beyond the sharp plane: mean %.1f, worst arc %.1f (baseline %.1f, %.1f)' % (p, len(a), a[:, 0].mean(), a[:, 1].mean(), x.mean(), np.abs(x).max(), y.mean(), np.abs(y).max()))
    print('  ', {k: 'PASS' if v else 'FAIL' for k, v in ok.items()})
if __name__ == '__main__':
    choose() if sys.argv[1] == 'choose' else report(*sys.argv[1:])

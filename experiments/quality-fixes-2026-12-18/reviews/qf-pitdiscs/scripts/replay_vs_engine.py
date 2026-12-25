"""C: today's merge (haze rule), the replay against the engine's own fold of the same window, before and after the clamp."""
import json, numpy as np, replay as r, blocks as b, measure as M
w = r.window(); e = np.load(r.G / 'engine-rule.npz')['light']; m = np.load(r.G / 'out/my-rule.npy'); d = np.abs(e - m); lit = e > 5
print('all values: median %.4f, 99 %% %.3f, 99.9 %% %.3f, largest %.2f DN; share off by over 5 %% of the light and 1 DN: %.6f' % (np.median(d), *np.quantile(d[::2, 1::2], (.99, .999)), d.max(), ((d > 1) & (d > .05 * e)).mean()))
eu, mu = np.load(r.G / 'engine-rule-unclamped.npz')['light'], r.upright(w, np.load(r.G / 'out/raw-rule.npy')); du = np.abs(eu - mu); print('before the clamp: median %.4f, 99 %% %.3f, largest %.2f DN' % (np.median(du), np.quantile(du[::2, 1::2], .99), du.max()))
if r.W == 'beetle':
    for p, bx in M.BOX.items():
        q = np.load(r.G / f'out/place-{p}.npz'); s = M.at(bx, 0); z = q['m']; print(p, 'texture engine %.3f %.3f, replay %.3f %.3f | largest difference in the disc %.3f DN | before the clamp engine %.0f, replay %.0f' % (*M.score(e[..., 1][s].astype(float), q['ref'], z), *M.score(m[..., 1][s].astype(float), q['ref'], z), d[..., 1][s][z].max(), eu[..., 1][s][z].mean(), mu[..., 1][s][z].mean()))
    for i, j in json.load(open(r.G / 'out/choice.json'))['cells']: print('  cell', i, j, 'largest difference %.3f DN of %.0f' % (d[i:i + 32, j:j + 32].max(), e[i:i + 32, j:j + 32].mean()))
s1, a1 = b.judge(e); s2, a2 = b.judge(m); print('texture of all blocks, engine against replay: largest difference strength %.3f, alike %.3f; over 0.02 in %.5f of the blocks' % (np.abs(s1 - s2)[12:-12, 12:-12].max(), np.abs(a1 - a2)[12:-12, 12:-12].max(), ((np.abs(s1 - s2) > .02) | (np.abs(a1 - a2) > .02))[12:-12, 12:-12].mean()))
g = np.load(r.G / 'out/gateless.npy') if (r.G / 'out/gateless.npy').exists() else None
if g is not None: q = np.abs(g - e); print('MUST FAIL, the replay without the averaging gate: 99 %% %.3f DN, share off by over 5 %% and 1 DN %.4f' % (np.quantile(q[::2, 1::2], .99), ((q > 1) & (q > .05 * e)).mean()))

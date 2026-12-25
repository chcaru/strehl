"""N2: the even planes and the odd planes merged apart, each with its own weights (today's and cure 2's), one mask, that of the whole stack. Half the difference is noise (and what a plane's step changes); the common part is scene."""
import json, sys, numpy as np, torch, replay as r, cure as c, blocks as b
W = r.W; H = r.HOME / 'run'; w = r.window(); m = c.mask(torch.from_numpy(np.load(H / W / 'out/raw-rule.npy')), 4, 8); T = {}
for s in '01':
    L, F = torch.load(H / f'{W}+{s}/out/levels-rule.pt'), torch.load(H / f'{W}+{s}/out/levels-c2.pt'); T['today', s] = r.upright(w, r.unlift(r.collapse(L)).numpy())[..., 1].copy(); T['cure 2', s] = r.upright(w, r.unlift(r.collapse(c.mix(L, F, m))).numpy())[..., 1].copy()
rng = np.random.default_rng(9); today = np.load(H / W / 'out/my-rule.npy')[..., 1]
for s in '01': T['MUST FAIL: cure 2 and noise of one and a half planes', s] = T['cure 2', s] + (rng.standard_normal(today.shape) * 1.5 * np.sqrt(1.8 + .4 * np.maximum(today, 0))).astype(np.float32)
cells = json.load(open(H / W / 'out/calm40.json')); cells = (json.load(open(H / W / 'out/choice.json'))['cells'] if W == 'beetle' else []) + cells; hp = {k: b.fine(v) for k, v in T.items()}; M = np.load(H / W / 'out/v-c2-mask.npy') > .5
def two(n, s): a, q = hp[n, '0'][s], hp[n, '1'][s]; C = np.cov(a.ravel(), q.ravel()); return np.sqrt((a - q).var() / 4), np.sqrt(max(C[0, 1], 0))
base = np.array([two('today', np.s_[i:i + 32, j:j + 32]) for i, j in cells])
for n in ('cure 2', 'MUST FAIL: cure 2 and noise of one and a half planes'):
    v = np.array([two(n, np.s_[i:i + 32, j:j + 32]) for i, j in cells]); q = v[:, 0] / base[:, 0]; k = v[:, 1] / np.maximum(base[:, 1], 1e-3); lot = slice(-40, None)
    print(W, n, '| noise over today,', *(['the ten:', np.round(q[:10], 2), 'the common part of the ten:', np.round(k[:10], 2)] if W == 'beetle' else []), '| 40 by lot: median %.3f, largest %.2f, over 1.15 in %d, over 1.5 in %d; common part: median %.2f' % (np.median(q[lot]), q[lot].max(), (q[lot] > 1.15).sum(), (q[lot] > 1.5).sum(), np.median(k[lot])), 'PASS' if np.median(q) <= 1.15 and q.max() <= 1.5 else 'FAIL')
    if n == 'cure 2': o = np.argsort(-q)[:5]; print('   worst cells: over today, noise in DN today and cure, common part in DN today and cure:', [(tuple(cells[t]), round(q[t], 2), *(round(float(x), 2) for x in (base[t, 0], v[t, 0], base[t, 1], v[t, 1]))) for t in o])
z = np.load(H / W / 'out/blocks.npz'); ok = b.usable(z) & (b.cut(M.astype(np.float32)) > .5); S = {n: [b.cut((hp[n, '0'] - hp[n, '1']) ** 2) / 4, b.cut(hp[n, '0'] * hp[n, '1']) - b.cut(hp[n, '0']) * b.cut(hp[n, '1'])] for n in ('today', 'cure 2')}
print('all blocks where it acts, %d: noise over today median %.2f; common detail over today median %.2f; of the detail shown the common share, median: today %.2f, cure %.2f' % (ok.sum(), np.sqrt(np.median((S['cure 2'][0] / S['today'][0])[ok])), np.sqrt(np.median((np.maximum(S['cure 2'][1], 0) / np.maximum(S['today'][1], 1e-6))[ok])), *(np.median((np.maximum(S[n][1], 0) / (np.maximum(S[n][1], 0) + S[n][0]))[ok]) for n in ('today', 'cure 2'))))

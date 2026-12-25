"""N1 told: cure over today, and over one sharp plane."""
import json, sys, numpy as np, cv2, replay as r, blocks as b
N = np.load(r.G / 'out/noise1.npy'); today = np.load(r.G / 'out/my-rule.npy')[..., 1]; m = np.load(r.G / 'out/v-c2-mask.npy') > .5; rms = np.sqrt(np.stack([sum(cv2.GaussianBlur(N[s, a] ** 2, (0, 0), 4) for s in range(len(N))) / len(N) for a in range(N.shape[1])]))
e = np.s_[300:-300, 300:-300]; lit = np.zeros_like(m); lit[e] = True; lit &= cv2.GaussianBlur(today, (0, 0), 6) > 12
out = {}
for n, a in (('cure 2', 1), ('cure 3', 2), ('MUST FAIL: two finest sizes x 1.5', 3)):
    q = rms[a] / np.maximum(rms[0], .05); one = rms[a] / np.maximum(rms[4], .05); k = lit & m
    print('%s, where cure 2 acts (%.1f %% of the lit skin): over today median %.3f, 90 %% %.2f, 95 %% %.2f, 99 %% %.2f | over the one sharp plane: median %.3f, 95 %% %.2f, noisier than it by over 2 %% in %.1f %% of the pixels (today: %.1f %%)' % (n, 100 * k[lit].mean(), *np.quantile(q[k][::7], (.5, .9, .95, .99)), *np.quantile(one[k][::7], (.5, .95)), 100 * (one[k] > 1.02).mean(), 100 * (rms[0] / rms[4])[k].__gt__(1.02).mean()))
    if a == 1: ii = np.argwhere(k & (q > 1.5)); print('   over 1.5 times today in %.2f %% of the pixels where it acts; %.3f %% of all lit skin' % (100 * (q[k] > 1.5).mean(), 100 * (k & (q > 1.5))[lit].mean()))
rng = np.random.default_rng(77); hp = b.fine(today); C = []
for i in range(320, m.shape[0] - 352, 32):
    for j in range(320, m.shape[1] - 352, 32):
        s = np.s_[i:i + 32, j:j + 32]; l = today[s].mean()
        if 20 < l < 400: C.append((hp[s].std() / np.sqrt(1.8 + .4 * l), i, j))
C.sort(); C = [x[1:] for x in C[:len(C) // 3]]; cells = [C[q] for q in rng.choice(len(C), 40, replace=False)]; json.dump([list(map(int, x)) for x in cells], open(r.G / 'out/calm40.json', 'w'))
if r.W == 'beetle': cells = json.load(open(r.G / 'out/choice.json'))['cells'] + cells
sd = lambda a, i, j: np.sqrt((N[:, a, i:i + 32, j:j + 32] ** 2).mean())
for n, a in (('cure 2', 1), ('MUST FAIL', 3)):
    q = np.array([sd(a, *x) / sd(0, *x) for x in cells]); o = np.array([sd(a, *x) / sd(4, *x) for x in cells]); act = np.array([m[i:i + 32, j:j + 32].mean() for i, j in cells])
    print(n, 'calm cells over today:', *(['the ten:', np.round(q[:10], 2)] if r.W == 'beetle' else []), '40 by lot: median %.3f, largest %.2f, cells over 1.15: %d of 40; of those where it acts on over a quarter (%d): median %.2f' % (np.median(q[-40:]), q[-40:].max(), (q[-40:] > 1.15).sum(), (act[-40:] > .25).sum(), np.median(q[-40:][act[-40:] > .25])), '| over one plane: largest %.2f' % o.max())
    if a == 1: w_ = np.argsort(-q)[:6]; print('   the worst cells (x, y as row, column of the window; over today; over one plane; how much of it the mask covers):', [(cells[k], round(q[k], 2), round(o[k], 2), round(act[k], 2)) for k in w_])

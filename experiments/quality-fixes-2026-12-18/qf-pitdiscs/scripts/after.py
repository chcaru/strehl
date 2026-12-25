"""After the fact: does the unclamped sum still hold the grain in the discs (the window review says so of 65 % of its flat blocks), how low is it, and how many planes a group holds."""
import json, numpy as np, torch, replay as r, cure as c, measure as M
w = r.window(); ch = json.load(open(r.G / 'out/choice.json'))
for n in ('raw-plain', 'raw-rule'):
    u = r.upright(w, np.load(r.G / f'out/{n}.npy')).astype(np.float64)
    for p, b in M.BOX.items(): z = np.load(r.G / f'out/place-{p}.npz'); v = u[..., 1][M.at(b, 0)]; print(n, p, 'the unclamped sum: strength %.2f, alike %.2f, mean %.0f DN' % (*M.score(v, z['ref'], z['m']), v[z['m']].mean()))
    print(n, 'at 4950, 3580 green %.0f' % u[3580 - 2560, 4950 - 3072, 1])
S = c.coarse_share(r.weights(True), 4); g = (S / (.5 * S.amax(0)).clamp(min=1e-30)).clamp(0, 1) ** 8; n = (g > 1e-3).sum(0).float(); m = np.rot90(np.load(r.G / 'out/c2-mask.npy'), -1)[::2, ::2]; t = torch.from_numpy(m[:1296, :1296].copy())[None]
for _ in range(4): t = r.reduce(t)
on = t[0] > .01; print('planes in a group: median %.0f, 90 %% %.0f, most %.0f; at the 32 px places under the mask (%.0f %% of them): median %.0f' % (n.median(), n.flatten().quantile(.9), n.max(), 100 * on.float().mean(), n[on].median()))
print('planes that belong to some group under the mask: %d of 131; share of all plane x place pairs needed: %.1f %%' % (((g > 1e-3) & on).flatten(1).any(1).sum(), 100 * float(((g > 1e-3) & on).float().mean())))
ctr = (S * torch.arange(131.)[:, None, None]).sum(0) / S.sum(0).clamp(min=1e-9); print('spread of the shares about their mean plane, planes: median %.1f, 90 %% %.1f' % tuple(torch.sqrt((S * (torch.arange(131.)[:, None, None] - ctr) ** 2).sum(0)).flatten().quantile(torch.tensor([.5, .9])).tolist()))

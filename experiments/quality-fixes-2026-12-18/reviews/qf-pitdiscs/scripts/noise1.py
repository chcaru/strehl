"""N1: the noise that the weights carry. The weights are held at what they were; noise of the window's own variance, new for every plane and site,
goes through today's merge and through cure 2 (before the clamp).   WIN=.. python noise1.py [seeds]"""
import sys, numpy as np, torch, replay as r, cure as c, cures as u
T = torch.from_numpy; w = r.window(); weigh = r.weights(True); n = len(w.frames); W = [r.store(f'w{k}', None, 'r') for k in range(8)]; sizes = [x.shape[1:] for x in W]
a = u.arm('c2'); g = u.groups(weigh, ['c2'])['c2']; top = u.tops(g, a, W, sizes, n); raw = T(np.load(r.G / 'out/raw-rule.npy')); m = c.mask(raw, 4, 8); B = [T(np.load(r.G / f'out/blend{k}.npy')) for k in range(8)]
won = np.stack([g[q].numpy() for q in range(n)]).argmax(0)                  # the plane that the 32 px size names
# the window's variance of the luma is 0.9 + 0.2 x light at its median from 0 to 10,000 DN, so a site has twice that
SD = lambda p: torch.sqrt(1.8 + .4 * p.clamp(min=0))
res = []
for seed in range(int(sys.argv[1]) if len(sys.argv) > 1 else 2):
    num = us = None
    for q, (_n, p, *_x) in enumerate(r.frames(w)):
        e = torch.randn(p.shape, generator=torch.Generator().manual_seed(seed * 1000 + q)) * SD(p); L, _g = r.lap(r.lift(e))
        if num is None: num, us, cn = [torch.zeros_like(l) for l in L], [torch.zeros_like(l) for l in L], [torch.zeros_like(l) for l in L[:4]]; den = [torch.zeros(l.shape[1:]) for l in L]; cd = [torch.zeros(l.shape[1:]) for l in L[:4]]; one = torch.zeros_like(p)
        for k in range(8): v = T(weigh(k, q).copy()); num[k] += v * L[k] / r.SCALE; us[k] += L[k] / n; den[k] += v
        if float(g[q].max()) >= 1e-6:
            for k in range(4): v = u.ww(g, a, W, sizes, top, k, q); cn[k] += v * L[k]; cd[k] += v
        near = T(np.kron(won, np.ones((16, 16), int))[:p.shape[1], :p.shape[2]]); one = torch.where(near == q, e, one)
    now = [torch.where(d > 0, s + b * (x / d.clamp(min=1e-38) * r.SCALE - s), s) for x, s, d, b in zip(num, us, den, B)]
    fx = [torch.where(d > 1e-6, x / d.clamp(min=1e-30), l) for x, d, l in zip(cn, cd, now)]; loud = [l * (1.5 if k < 2 else 1) for k, l in enumerate(fx)]
    res.append([r.unlift(r.collapse(v)).numpy() for v in (now, c.mix(now, fx, m), c.mix(now, fx, torch.ones_like(m)), c.mix(now, loud, m))] + [one.numpy()]); print('seed', seed, flush=True)
np.save(r.G / 'out/noise1.npy', np.stack([[r.upright(w, x)[..., 1] for x in s] for s in res]).astype(np.float32))        # [seed, (today, cure 2, cure 3, too loud, one sharp plane), i, j]

"""Line D2, first half: noise of the window's own variance (1.8 + 0.4 v a site), drawn for every plane and sent through today's merge and a form with all weights held, before the clamp; two draws. python noise.py <window> "<name>=<expression>" -> <window>/n6-today.npy, n6-<name>.npy, n6-one.npy, n6-loud.npy (the form's two finest sizes times 1.5)"""
import sys, numpy as np, torch, green as g, full, forms
from full import Full, B, TT, D
W = sys.argv[1]; s = Full(W); G = s.G; name, e = sys.argv[2].split('=', 1); f, m = eval(e, dict(vars(forms), G=G)); keep = {}; DT = torch.tensor(D); named = G.held[4].argmax(0).float(); near = G.up(named, 4, 0)[0].round()
for seed in range(2):
    z = lambda k, c, d=torch.float64: torch.zeros(*([c] if c else []), *G.sh[k], dtype=d); num = {n: [z(k, 12, torch.float32) for k in range(8)] for n in ('today', 'form')}; den = {n: [z(k, 0) for k in range(8)] for n in num}; mean = [z(k, 12, torch.float32) for k in range(8)]; whole = z(0, 9, torch.float32); even = z(0, 9, torch.float32); one = z(0, 0); single = z(0, 12, torch.float32)
    for q in range(G.n):
        p = s.w._read(q)[:-1]; x = np.random.default_rng([seed, q]).standard_normal(p.shape, np.float32) * np.sqrt(1.8 + .4 * np.maximum(p, 0)); single = torch.where(near == q, TT(x), single); a = fullx = TT(B.lifted(x))
        for k in range(8):
            if k < 7: b = g.reduce(a); lap = a - g.expand(b, G.sh[k]); a = b
            else: lap = a
            w = G.w[k][q].double(); u = f(q, k).double(); mean[k] += lap / G.n
            for n, v in (('today', w), ('form', w * u)): num[n][k] += v.to(torch.float32) * lap; den[n][k] += v
            if k == 0: whole += (w * u).to(torch.float32) * fullx[DT]; even += u.to(torch.float32) * fullx[DT]; one += u
    lv = {}
    for n in num: lv[n] = [torch.where(den[n][k] > 1e-30, mean[k] + G.b[k] * (num[n][k] / den[n][k].clamp(min=1e-30).to(torch.float32) - mean[k]), mean[k] if n == 'today' else lv['today'][k]) for k in range(8)]
    d = den['form'][0].clamp(min=1e-30).to(torch.float32); ev = even / one.clamp(min=1e-12).to(torch.float32); group = ev + G.b[0] * (whole / d - ev); group[:, den['form'][0] <= 1e-30] = 0; s.level = lv['today']
    out = {'today': TT(B.unlifted(s.collapse(lv['today']).numpy())), name: s.finish(dict(enumerate(lv['form'])), m, 'one', group)[1], 'loud': s.finish({k: x * (1.5 if k < 2 else 1) for k, x in enumerate(lv['form'])}, m, 'one', group * 1.5)[1], 'one': single}
    for n, x in out.items(): keep.setdefault(n, []).append(s.upright(x)[..., 1].astype(np.float32))
    print(W, 'seed', seed, flush=True)
for n, x in keep.items(): np.save(s.D / f'n6-{n}.npy', np.stack(x))
np.save(s.D / f'm-{name}.npy', m.numpy())

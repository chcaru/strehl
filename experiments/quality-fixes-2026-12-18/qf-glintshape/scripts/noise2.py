"""Noise of the window's own model (1.8 + 0.4 v a site), drawn for every plane and sent through today's merge and the form over it, weights and every choice held as the light made them, before the clamp.
python noise2.py <window> <name>=<form> [power]  -> n6-today.npy, n6-<name>.npy, n6-one.npy, m-<name>.npy; prints lines N1 and N2: the planes that count at 2 px, and the noise over today's, in cores, where the form acts outside them, and there in the darkest tenth."""
import cv2; from pair import *
W = sys.argv[1]; s = Full(W); G = s.G; name, e = sys.argv[2].split('=', 1); f, m = eval(e, dict(vars(forms), G=G)); P = s.D / 'pair'; keep = {}; core = G.core; mean = s.mean; near = G.up(G.held[4].argmax(0).float(), 4, 0)[0].round()
L = Pair.mix(None, s.level, torch.load(P / f'form-{name}.pt')['new'], m.float()); x0 = L[0][D] - mean[0][D]; e0 = g.smooth(x0); whole = (e0 * x0 > 0) & (2 * e0.abs() >= x0.abs()); part = (e0 * x0 > 0) & ~whole
def calmed(N, us):
    N = [x.clone() for x in N]
    for k in range(1, 8): N[k][D] = us[k][D]
    d = N[0][D] - us[0][D]; d = torch.where(whole, torch.zeros(()), torch.where(part, d - 2 * g.smooth(d), d)); N[0][D] = us[0][D] + d; return N
cnt = {n: [torch.zeros(G.sh[0], dtype=torch.float64) for _ in range(2)] for n in ('today', 'form')}
for seed in range(2):
    num = {n: [torch.zeros(12, *G.sh[k]) for k in range(8)] for n in cnt}; den = {n: [torch.zeros(G.sh[k], dtype=torch.float64) for k in range(8)] for n in cnt}; us = [torch.zeros(12, *G.sh[k]) for k in range(8)]; single = torch.zeros(12, *G.sh[0])
    for q in range(G.n):
        p = s.w._read(q)[:-1]; x = np.random.default_rng([seed, q]).standard_normal(p.shape, np.float32) * np.sqrt(1.8 + .4 * np.maximum(p, 0)); single = torch.where(near == q, TT(x), single); a = TT(B.lifted(x))
        for k in range(8):
            if k < 7: b = g.reduce(a); lap = a - g.expand(b, G.sh[k]); a = b
            else: lap = a
            us[k] += lap / G.n
            for n, v in (('today', G.w[k][q].double()), ('form', f(q, k).double())):
                num[n][k] += v.float() * lap; den[n][k] += v
                if k == 0 and seed == 0: cnt[n][0] += v; cnt[n][1] += v * v
    lv = {n: [torch.where(den[n][k] > 1e-30, us[k] + G.b[k] * (num[n][k] / den[n][k].clamp(min=1e-30).float() - us[k]), us[k] if n == 'today' else lv0[k]) for k in range(8)] for n in ('today',)}; lv0 = lv['today']
    lv['form'] = [torch.where(den['form'][k] > 1e-30, us[k] + G.b[k] * (num['form'][k] / den['form'][k].clamp(min=1e-30).float() - us[k]), lv0[k]) for k in range(8)]
    out = {'today': lv0, name: calmed(Pair.mix(None, lv0, lv['form'], m.float()), us)}
    for n, x in out.items(): keep.setdefault(n, []).append(s.upright(TT(B.unlifted(s.collapse(x).numpy())))[..., 1].astype(np.float32))
    keep.setdefault('one', []).append(s.upright(single)[..., 1].astype(np.float32)); print(W, 'seed', seed, flush=True)
for n, x in keep.items(): np.save(s.D / f'n6-{n}.npy', np.stack(x))
np.save(s.D / f'm-{name}.npy', m.numpy()); cnt = {n: (a * a / b.clamp(min=1e-300)).numpy() for n, (a, b) in cnt.items()}; act = m.numpy() > .5; c = core.numpy(); light = g.smooth(g.smooth(G.light(G.level).clamp(min=0)[None]))[0].numpy(); lit = light > 40; h = 342 if W == 'dragonfly' else 32; inn = np.zeros_like(act); inn[h:-h, h:-h] = True
rms = {n: np.sqrt(cv2.blur((x[0] ** 2 + x[1] ** 2) / 2, (9, 9))) for n, x in keep.items()}; r = np.rot90(rms[name] / rms['today'], -s.w.turn)[::2, ::2]; r1 = np.rot90(rms[name] / rms['one'], -s.w.turn)[::2, ::2]; out_ = act & (c < .05) & inn & lit; dark = np.quantile(light[out_], .1)
for w, k in (('in cores', act & (c > .5) & inn), ('acts, outside cores', out_), ('and the darkest tenth there', out_ & (light <= dark)), ('and light near noise (under 30 spreads)', out_ & (light / np.sqrt(1.8 + .4 * light) < 30))):
    if k.any(): print('  %-40s %7d sites | N1 planes that count, middle and 10 %%: today %.2f %.2f, form %.2f %.2f | N2 noise over today: middle %.3f, 1 in 20 %.3f; over one plane\'s own: middle %.3f' % (w, k.sum(), *np.quantile(cnt['today'][k], (.5, .1)), *np.quantile(cnt['form'][k], (.5, .1)), *np.quantile(r[k], (.5, .95)), np.median(r1[k])), flush=True)

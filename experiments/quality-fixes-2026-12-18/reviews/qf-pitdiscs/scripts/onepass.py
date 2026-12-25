"""H: a form that a fold could do in ONE pass. The group is named by the evidence that the haze rule already holds at the naming size (relative to the greatest there), brought down to each
fine size, not by the 32 px weight. All that is needed is sums kept apart by that ratio, as the rule's sliding slots do; here the ratio itself is used, slots are not made.   python onepass.py <naming level> ..."""
import sys, numpy as np, torch, replay as r, cure as c, cures as u
T = torch.from_numpy; G = r.G; w = r.window(); n = len(w.frames); L0 = torch.load(G / 'out/levels-rule.pt'); raw = T(np.load(G / 'out/raw-rule.npy')); m = c.mask(raw, 4, 8); W = [r.store(f'w{k}', None, 'r') for k in range(8)]; sizes = [x.shape[1:] for x in W]
for by in map(int, sys.argv[1:]):
    E = r.store(f'e{by}', None, 'r'); key = lambda q, k: c.up_to(T(np.array(E[q])), sizes, by, k); top = [torch.zeros(s) for s in sizes[:4]]; num = [torch.zeros(12, *s) for s in sizes[:4]]; den = [torch.zeros(s) for s in sizes[:4]]
    for q in range(n):
        for k in range(4): top[k] = torch.maximum(top[k], key(q, k))
    for q, (_n, p, *_x) in enumerate(r.frames(w)):
        L = None
        for k in range(4):
            v = (key(q, k) / (.5 * top[k]).clamp(min=1e-30)).clamp(0, 1) ** 8; v[top[k] <= 1 / 16] = 0
            if float(v.max()) < 1e-6: continue
            if L is None: L, _g = r.lap(r.lift(p))
            v = v * T(np.array(W[k][q])); num[k] += v * (L[k] / r.SCALE); den[k] += v
    F = [torch.where(d > 1e-20, a / d.clamp(min=1e-38) * r.SCALE, l) for a, d, l in zip(num, den, L0)]; name = f'v-one{by}'; np.save(G / f'out/{name}.npy', r.upright(w, c.finish(c.mix(L0, F, m))[1].numpy())); print(name, 'kept', flush=True)

"""Cure 2 and its neighbours, all in one pass over the planes. The arithmetic is the lane's `cure.fix_group`, line for line, with its fixed
numbers as arguments; `check` shows that at the lane's numbers it gives the lane's array.   WIN=<window> python cures.py name ..."""
import sys, numpy as np, torch, replay as r, cure as c
T = torch.from_numpy; G = r.G; NP = int(r.os.environ['NP'])
# fine: how many fine sizes are summed again; by: the size that names the planes; half, power: the group; gate: noise spreads; shift: placebo
BASE = dict(fine=4, by=4, half=.5, power=8, gate=(4, 8), grow=4, shift=0)
ARMS = {'c2': {}, 'c3': dict(gate=None), 'placebo': dict(shift=24), 'fine3': dict(fine=3), 'fine5': dict(fine=5), 'by3': dict(by=3, fine=3), 'by3f4': dict(by=3, fine=4), 'by5': dict(by=5), 'by6': dict(by=6), 'by5f5': dict(by=5, fine=5), 'by6f5': dict(by=6, fine=5), 'half25': dict(half=.25), 'half75': dict(half=.75),
        'pow4': dict(power=4), 'pow16': dict(power=16), 'gate2': dict(gate=(2, 4)), 'gate8': dict(gate=(8, 16)), 'grow2': dict(grow=2), 'grow8': dict(grow=8)}
SAME = ('gate2', 'gate8', 'grow2', 'grow8', 'c3')          # the group of c2, another gate
def arm(n): return BASE | ARMS[n]
def groups(weigh, names):
    """name -> [plane, h, w], the group's share at the size that names it."""
    out = {}
    for n in names:
        a = arm(n); f = weigh if not a['shift'] else (lambda k, q, s=a['shift']: weigh(k, (q + s) % NP))
        S = c.coarse_share(f, a['by']); g = (S / (a['half'] * S.amax(0)).clamp(min=1e-30)).clamp(0, 1) ** a['power']; out[n] = g / g.sum(0).clamp(min=1e-30)
    return out
def bring(g, sizes, by, k): return g.clamp(min=0) if k >= by and k == by else c.up_to(g, sizes, by, k)
def tops(g, a, W, sizes, n):
    top = [torch.zeros(s) for s in sizes[:a['fine']]]
    for q in range(n):
        if float(g[q].max()) < 1e-6: continue
        for k in range(a['fine']): top[k] = torch.maximum(top[k], bring(g[q], sizes, a['by'], k) * T(np.array(W[k][q])))
    return top
def ww(g, a, W, sizes, top, k, q, eps=1e-2): s = bring(g[q], sizes, a['by'], k); return s * T(np.array(W[k][q])) / top[k].clamp(min=1e-30) + eps * s
def run(names):
    w = r.window(); weigh = r.weights(True); levels = torch.load(G / 'out/levels-rule.pt'); raw = T(np.load(G / 'out/raw-rule.npy')); n = len(w.frames)
    W = [r.store(f'w{k}', None, 'r') for k in range(8)]; sizes = [x.shape[1:] for x in W]; own = [x for x in dict.fromkeys('c2' if x in SAME else x for x in names)]
    gs = groups(weigh, own); top = {x: tops(gs[x], arm(x), W, sizes, n) for x in own}
    num = {x: [torch.zeros(12, *s) for s in sizes[:arm(x)['fine']]] for x in own}; den = {x: [torch.zeros(s) for s in sizes[:arm(x)['fine']]] for x in own}
    for q, (_n, p, *_x) in enumerate(r.frames(w)):
        use = [x for x in own if float(gs[x][q].max()) >= 1e-6]
        if not use: continue
        L, _g = r.lap(r.lift(p))
        for x in use:
            for k in range(arm(x)['fine']): v = ww(gs[x], arm(x), W, sizes, top[x], k, q); num[x][k] += v * L[k]; den[x][k] += v
        if q % 40 == 0: print('cures', q, flush=True)
    fixed = {x: [torch.where(d > 1e-6, a / d.clamp(min=1e-30), l) for a, d, l in zip(num[x], den[x], levels)] for x in own}
    for x in names:
        a = arm(x); m = torch.ones(raw.shape[1:]) if a['gate'] is None else c.mask(raw, *a['gate'], grow=a['grow'])
        f = fixed['c2' if x in SAME else x]; raw2, img = c.finish(c.mix(levels, f, m)); np.save(G / f'out/v-{x}.npy', r.upright(w, img.numpy())); np.save(G / f'out/v-{x}-mask.npy', np.rot90(m.numpy(), 1).repeat(2, 0).repeat(2, 1))
        if x in ('c2', 'c3'): np.save(G / f'out/v-{x}-raw.npy', raw2.numpy())
        print(x, 'mask over .5: %.1f %%' % (100 * float((m > .5).float().mean())), flush=True)
    if 'c2' in own: torch.save(fixed['c2'], G / 'out/levels-c2.pt')
if __name__ == '__main__': run(sys.argv[1:])

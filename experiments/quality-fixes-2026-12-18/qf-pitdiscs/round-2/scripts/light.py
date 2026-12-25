"""Round 2: a plane may give its fine detail only where its own light is the light of the picture.
The picture is built from the large sizes down. Before size k is summed, the picture so far (sizes k+1 and up) says how light the place is; a plane's weight at size k is
multiplied by how near its own light at that size comes to it. A blurred glint's rim is far too light over a dark floor and drops out; a hair over a floor does not.
WIN=.. python light.py prep | name ..."""
import sys, numpy as np, torch, replay as r, cure as c
T = torch.from_numpy; G = r.G; NP = int(r.os.environ['NP']); GREEN = 4            # the mean of the four green sites, in the lifted planes
# fine: sizes summed anew; tol: tolerance in log light; ped: DN added to both, so that dark noise does not count; gate: None or noise spreads; avg: which mean the averaging gate falls back to
BASE = dict(fine=3, tol=.2, ped=5., power=2, gate=None, avg='all', top=None, name=None)
ARMS = {'L3': {}, 'L4': dict(fine=4), 'L3g': dict(gate=(4, 8)), 'L3n': dict(avg='none'), 'L3l': dict(avg='light'), 'L3t1': dict(tol=.1), 'L3t4': dict(tol=.4), 'L4l': dict(fine=4, avg='light')}
def arm(n): return BASE | ARMS[n]
def prep():
    w = r.window(); us = None; g = None
    for q, (_n, p, *_x) in enumerate(r.frames(w)):
        L, gg = r.lap(r.lift(p))
        if us is None: us = [torch.zeros_like(l) for l in L[:5]]; g = {k: r.store(f'g{k}', (NP, *gg[k].shape[1:]), 'w+') for k in range(1, 7)}
        for k in range(5): us[k] += L[k]
        for k in g: g[k][q] = gg[k][GREEN].numpy()
    torch.save([u / NP for u in us], G / 'out/means.pt'); print('prep done')
def near(a, g, R): d = (torch.log((g.clamp(min=0) + a['ped']) / (R.clamp(min=0) + a['ped'])).abs() / a['tol']) ** a['power']; return torch.exp(-d.clamp(max=60))
def picture_of(out, k):                                     # the green light of the picture from size k up
    x = out[-1][GREEN:GREEN + 1]
    for j in range(len(out) - 2, k - 1, -1): x = r.expand(x, out[j].shape[1:]) + out[j][GREEN:GREEN + 1]
    return x
def run(names, weigh=None):
    w = r.window(); weigh = weigh or r.weights(True); L0 = torch.load(G / 'out/levels-rule.pt'); us = torch.load(G / 'out/means.pt'); raw = T(np.load(G / 'out/raw-rule.npy')); B = [T(np.load(G / f'out/blend{k}.npy')) for k in range(5)]; gs = {k: r.store(f'g{k}', None, 'r') for k in range(1, 7)}
    out = {n: list(L0) for n in names}; shape = [l.shape[1:] for l in L0]
    for k in range(max(arm(n)['fine'] for n in names) - 1, -1, -1):
        use = [n for n in names if arm(n)['fine'] > k]; lo = T(np.asarray(gs[k + 1]).min(0)); hi = T(np.asarray(gs[k + 1]).max(0)); R = {n: r.expand(torch.minimum(torch.maximum(picture_of(out[n], k + 1), lo), hi), shape[k])[0] for n in use}
        num = {n: torch.zeros(12, *shape[k]) for n in use}; den = {n: torch.zeros(shape[k]) for n in use}; ph = {n: torch.zeros(shape[k]) for n in use}; mu = {n: torch.zeros(12, *shape[k]) for n in use if arm(n)['avg'] == 'light'}
        for q, (_n, p, *_x) in enumerate(r.frames(w)):
            g = r.gauss(r.lift(p), k + 1); Lk = (g[k] - r.expand(g[k + 1], shape[k])) / r.SCALE; mine = r.expand(T(np.array(gs[k + 1][q]))[None], shape[k])[0]; wt = T(np.array(weigh(k, q)))
            for n in use:
                f = near(arm(n), mine, R[n]); v = wt * f; num[n] += v * Lk; den[n] += v
                if n in mu: mu[n] += f * Lk; ph[n] += f
        for n in use:
            a = arm(n); sel = torch.where(den[n] > 1e-30, num[n] / den[n].clamp(min=1e-38) * r.SCALE, L0[k])
            m = us[k] if a['avg'] != 'light' else torch.where(ph[n] > 1e-6, mu[n] / ph[n].clamp(min=1e-30) * r.SCALE, us[k])
            out[n][k] = torch.where(den[n] > 1e-30, sel if a['avg'] == 'none' else m + B[k] * (sel - m), L0[k])
        print('size', k, flush=True)
    for n in names:
        a = arm(n); L = out[n]
        if a['gate']: L = c.mix(L0, [L[k] for k in range(a['fine'])], c.mask(raw, *a['gate']))
        raw2, img = c.finish(L); np.save(G / f'out/v-{n}.npy', r.upright(w, img.numpy())); torch.save(L[:a['fine']], G / f'out/levels-{n}.pt')
        print(n, 'outside the planes by over 2 spreads: %.2f %% (today %.2f)' % (100 * float((c.outside(raw2) > 2).float().mean()), 100 * float((c.outside(raw) > 2).float().mean())), flush=True)
if __name__ == '__main__': prep() if sys.argv[1] == 'prep' else run(sys.argv[1:])

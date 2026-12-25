"""Round 2, the forms. Each is today's merge with its sizes 2 .. 2<<(fine-1) px summed again, every plane's own weight times a factor:
  ev    [(level, half, power)]: how near the plane's held evidence at a large size (what the haze rule keeps) is to the greatest there
  tol   the plane's own light against the light of the picture built so far, from the large sizes down; cum: the misfit of every larger size up to 64 px counts too
  hair  (light tolerance, how many times the evidence): a plane outside `ev` is let in where its light fits (cum) and its own fine energy is so many times the best of the group's
The averaging gate stays as it is in the engine (avg='all').   WIN=.. NP=.. python forms.py name ..."""
import sys, json, numpy as np, torch, replay as r, cure as c, light as l
T = torch.from_numpy; G = r.G; NP = int(r.os.environ['NP']); PED = 5.
BASE = dict(fine=4, ev=(), tol=None, cum=False, gate=None, avg='all', shift=0, ramp=None, dark=None, diff=None, keys=None, ped=5., dead=0., deep=9, own=False, relief=None, rk=9, ref='own', floor=1e-30, letin=None)
e = lambda *x: x
ARMS = json.load(open('G:/strehl-work/qf-pitdiscs/r2/py/arms.json')) | {'E4': dict(ev=[(4, .5, 8)]), 'E45': dict(ev=[(4, .5, 8), (5, .5, 8)]), 'E4L': dict(ev=[(4, .5, 8)], tol=.2), 'E4C': dict(ev=[(4, .5, 8)], tol=.2, cum=True), 'E45L': dict(ev=[(4, .5, 8), (5, .5, 8)], tol=.2),
        'E45r': dict(ev=[(4, .5, 8), (5, .5, 8)], ramp=(1.4, 2.8)), 'E45s': dict(ev=[(4, .5, 8), (5, .5, 8)], ramp=(4., 16.)), 'E45Ls': dict(ev=[(4, .5, 8), (5, .5, 8)], tol=.2, ramp=(4., 16.)), 'E45g': dict(ev=[(4, .5, 8), (5, .5, 8)], gate=(4, 8)), 'E4Lr': dict(ev=[(4, .5, 8)], tol=.2, ramp=(1.4, 2.8)), 'K1s': dict(tol=.1, cum=True, ramp=(4., 16.)), 'E45t': dict(ev=[(4, .5, 8), (5, .5, 8)], fine=3, ramp=(4., 16.)),
        'K2': dict(tol=.2, cum=True), 'K1': dict(tol=.1, cum=True), 'K3': dict(tol=.3, cum=True)}
def arm(n): return BASE | ARMS[n]
def misfit(gs, R, q, j, tol, dark=None, PED=5., dead=0.):
    a = torch.log((T(np.array(gs[j][q])).clamp(min=0) + PED) / (R[j].clamp(min=0) + PED)); return torch.where(a > 0, (a - dead).clamp(min=0) / tol, a / (dark or tol)) ** 2
def high_means(w):
    f = G / 'out/means-high.pt'
    if not f.exists():
        us = None
        for q, (_n, p, *_x) in enumerate(r.frames(w)):
            L, _g = r.lap(r.lift(p)); us = [u + x for u, x in zip(us, L[5:])] if us else L[5:]
        torch.save([u / NP for u in us], f)
    return torch.load(f)
class Run:
    def __init__(s, names, noise=None):
        s.w = r.window(); s.weigh = r.weights(True); s.L0 = torch.load(G / 'out/levels-rule.pt'); s.us = torch.load(G / 'out/means.pt'); s.B = [T(np.load(G / f'out/blend{k}.npy')) for k in range(5)]; s.gs = {k: r.store(f'g{k}', None, 'r') for k in range(1, 7)}
        s.high = high_means(s.w); s.names = names; s.shape = [x.shape[1:] for x in s.L0]; s.E = {}; s.dead = {n: [] for n in names}; s.out = {n: list(s.L0) for n in names}
        for n in names:
            for j, h, p in arm(n)['ev']:
                if j not in s.E: a = T(np.array(r.store(f'e{j}', None, 'r'))); s.E[j] = a / a.amax(0).clamp(min=1 / 16)
    def picture(s, n, k):
        if arm(n)['ref'] == 'today':                          # today's finished picture, clamped: known after one pass, for all sizes at once
            if not hasattr(s, 'now'): s.now = [g[l.GREEN] for g in r.gauss(r.lift(torch.minimum(torch.maximum(T(np.load(G / 'out/raw-rule.npy')), T(np.load(G / 'out/lo.npy'))), T(np.load(G / 'out/hi.npy')))))]
            return s.now[k]
        if arm(n)['ref'] == 'min': return T(np.asarray(s.gs[k]).min(0))
        lo, hi = T(np.asarray(s.gs[k]).min(0)), T(np.asarray(s.gs[k]).max(0)); return torch.minimum(torch.maximum(l.picture_of(s.out[n], k)[0], lo), hi)
    def factor(s, n, q, k, R, mine=None):
        a = arm(n); f = torch.ones(s.shape[k]); qq = (q + a['shift']) % NP
        for j, h, p in (a['keys'][str(k)] if a['keys'] else a['ev']):
            j = max(j, k)                                     # a size larger than its key takes its own
            if j not in s.E: x = T(np.array(r.store(f'e{j}', None, 'r'))); s.E[j] = x / x.amax(0).clamp(min=1 / 16)
            f = f * (c.up_to(s.E[j][qq], s.shape, j, k) / h).clamp(0, 1) ** p
        if a['tol']:
            d = 0
            for j in range(k + 1, min(k + 1 + (a['deep'] if a['cum'] else 1), 6)):
                if a['own']:                                  # foreign light only adds: a plane that is dark at this size itself is not suspected
                    g, p = c.up_to(T(np.array(s.gs[j][qq])), s.shape, j, k), c.up_to(R[n][j].clamp(min=0), s.shape, j, k); x = torch.log((torch.minimum(g, mine.clamp(min=0)) + a['ped']) / (p + a['ped'])); d = d + ((x - a['dead']).clamp(min=0) / a['tol']) ** 2
                else: d = d + c.up_to(misfit(s.gs, R[n], qq, j, a['tol'], a['dark'], a['ped'], a['dead']), s.shape, j, k)
            if a['relief'] and k < a['rk']:                               # foreign light only adds: a plane whose own value here is darker than the picture is not suspected
                dk = -torch.log((mine.clamp(min=0) + a['ped']) / (r.expand(R[n][k + 1].clamp(min=0)[None], s.shape[k])[0] + a['ped'])); d = d * (1 - ((dk - a['relief'][0]) / (a['relief'][1] - a['relief'][0])).clamp(0, 1))
            f = f * torch.exp(-d.clamp(0, 60))
        if a['ramp']:                                         # where nothing was ever sharp (ground, haze) the merge stays as it is: the haze rule's own ramp on the greatest held evidence
            if 'M' not in s.E: s.E['M'] = T(np.load(G / 'out/M4.npy'))
            lo, hi = a['ramp']; t = c.up_to(((s.E['M'] / lo - 1) / (hi / lo - 1)).clamp(0, 1), s.shape, 4, k); f = f ** t
        return f
    def go(s):
        for k in range(max(arm(n)['fine'] for n in s.names) - 1, -1, -1):
            use = [n for n in s.names if arm(n)['fine'] > k]; R = {n: {j: s.picture(n, j) for j in range(k + 1, 6)} for n in use if arm(n)['tol']}
            mine = None; num = {n: torch.zeros(12, *s.shape[k], dtype=torch.float64 if arm(n)['letin'] else torch.float32) for n in use}; den = {n: torch.zeros(s.shape[k], dtype=num[n].dtype) for n in use}; most = {n: torch.zeros(s.shape[k]) for n in use}
            for q, (_n, p, *_x) in enumerate(r.frames(s.w)):
                g = r.gauss(r.lift(p), k + 1); Lk = (g[k] - r.expand(g[k + 1], s.shape[k])) / r.SCALE; wt = T(np.array(s.weigh(k, q)))
                for n in use:
                    f = s.factor(n, q, k, R, g[k][l.GREEN]); most[n] = torch.maximum(most[n], f); v = wt.to(num[n].dtype) * f; num[n] += v * Lk; den[n] += v
            for n in use:
                dead = most[n] < arm(n)['letin'] if arm(n)['letin'] else ~(den[n] > arm(n)['floor']); s.dead[n].append(dead)          # nobody is let in: today's level stays
                sel = torch.where(den[n] > 0, num[n] / den[n].clamp(min=1e-300 if arm(n)['letin'] else 1e-38) * r.SCALE, s.us[k].to(num[n].dtype)).float(); m = s.us[k]; s.out[n][k] = torch.where(~dead, m + s.B[k] * (sel - m), s.L0[k]) if arm(n)['avg'] == 'all' else torch.where(~dead, sel, s.L0[k])
                if arm(n)['diff'] and arm(n)['diff'][1] != 'all' and k >= arm(n)['diff'][0]:      # the nine channels that hold only the difference of a colour's four sites
                    d = [i for i in range(12) if i not in (0, 4, 5)]; s.out[n][k] = s.out[n][k].clone(); s.out[n][k][d] = (m if arm(n)['diff'][1] == 'mean' else s.L0[k])[d]
            print('size', k, flush=True)
        raw = T(np.load(G / 'out/raw-rule.npy'))
        for n in s.names:
            a = arm(n); L = s.out[n]; torch.save([x.clone() for x in L[:a['fine']]], G / f'out/pre-{n}.pt'); torch.save(s.dead[n][::-1], G / f'out/dead-{n}.pt')
            if a['gate']: L = c.mix(s.L0, L[:a['fine']], c.mask(raw, *a['gate']))
            if a['diff'] and a['diff'][1] == 'all':              # from this size up, to the largest, the differences between a colour's four sites are the average of all planes
                d = [i for i in range(12) if i not in (0, 4, 5)]; L = [x.clone() for x in L]; mu = s.us + s.high
                for k in range(a['diff'][0], 8): L[k][d] = mu[k][d]
                for k in range(a['diff'][0]):                 # below it: only what holds along more than a few px
                    g = L[k][d] - mu[k][d]
                    for _ in range(a['diff'][2] if len(a['diff']) > 2 else 0): g = r.smooth(g)
                    if len(a['diff']) > 2: L[k][d] = L[k][d] - g
            _r, img = c.finish(L); np.save(G / f'out/v-{n}.npy', r.upright(s.w, img.numpy())); torch.save(L[:a['fine']], G / f'out/levels-{n}.pt')
if __name__ == '__main__': Run(sys.argv[1:]).go()

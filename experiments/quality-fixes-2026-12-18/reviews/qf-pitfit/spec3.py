"""Q3 written by me from the page q3-spec.md alone, on the bench's own replay (not the pit lane's forms.py). In 64 bits.
Several forms at once: the page's, and forms with ONE number wrong.   python spec3.py <window> [base|all]"""
import sys, json, time, pathlib, numpy as np
import bench, importlib; B = importlib.import_module('bench.replay'); B.THREADS = 2
W, what = sys.argv[1], (sys.argv + ['base'])[2]; H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); F = np.float32
SLOT = ((0, 6, 8, 10), (4, 1, 2, 11), (5, 7, 9, 3)); D = [i for i in range(12) if i not in (0, 4, 5)]
PAGE = dict(keys={0: ((2, .7),), 1: ((2, .7), (3, .25)), 2: ((3, .5),), 3: ((4, .5),)}, power=16, ped=20., allow=.5, width=.1, excuse=.3, excused=2, lights=2, nobody=1e-3, ev=(2., 8.), rng=(6., 12.), grow=4, nn=(.5, 1.), nnr=(2., 4.), noise=(1.8, .4), blurs=4)
READ = {'page': {}, 'key 8 px 0.6': dict(keys={0: ((2, .6),), 1: ((2, .6), (3, .25)), 2: ((3, .5),), 3: ((4, .5),)}), 'key 4 px 0.20': dict(keys={0: ((2, .7),), 1: ((2, .7), (3, .2)), 2: ((3, .5),), 3: ((4, .5),)}), 'keys 0.4 at 8, 16 px': dict(keys={0: ((2, .7),), 1: ((2, .7), (3, .25)), 2: ((3, .4),), 3: ((4, .4),)}),
        'power 8': dict(power=8), 'allowance 0.45': dict(allow=.45), 'allowance 0.4': dict(allow=.4), 'width 0.15': dict(width=.15), 'pedestal 10': dict(ped=10.), 'excuse 0.4': dict(excuse=.4), 'excused 1 size': dict(excused=1), 'light of 3 sizes': dict(lights=3)}
LAST = {'nobody 1e-4': dict(nobody=1e-4), 'evidence 2 to 6': dict(ev=(2., 6.)), 'range 5 to 12': dict(rng=(5., 12.)), 'range 6 to 11': dict(rng=(6., 11.)), 'grow 3': dict(grow=3), 'no nearer 0.6 to 1.1': dict(nn=(.6, 1.1)), 'noise 1.8 + 0.5 v': dict(noise=(1.8, .5)), 'noise 1.8 + 0.44 v': dict(noise=(1.8, .44)), '3 blurs': dict(blurs=3), 'step 5 left out': dict(nnr=(1e9, 2e9))}
if what == 'base': READ = {'page': {}}; LAST = {}
sm, ex, red = B._smooth, B.expand, B.reduce; t0 = time.time()
w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; m = B.Merge(w, {B.HAZE: 'relative-contrast'}); sh = m.shapes; n = m.n; nb = m.bands
print(W, n, 'planes', sh[0], 'merge in %.0f s' % (time.time() - t0), flush=True)
def up(a, j, k):
    for q in range(j, k, -1): a = ex(a, sh[q - 1])
    return np.maximum(a, 0)
def luma(d, q):                                               # the evidence that the haze rule holds, at 8, 16, 32 px
    be = m._beta(q); g = B.gaussian(.5 * (d[1] + d[2]), 4); v = B.gaussian(d[-1], 4); l0 = g[0] - ex(g[1], sh[0]); f = sm(l0 * l0) / np.maximum(be[0] * np.maximum(v[0], 0), F(1)); out = {}
    for k in range(1, 5):
        f = red(f)
        if k > 1: out[k] = m._evidence(f, be, v[k], g[k])
    return out
held = {k: np.empty((n, *sh[k]), F) for k in (2, 3, 4)}
for q in range(n):
    for k, a in luma(w._read(q), q).items(): held[k][q] = a
most = {k: np.maximum(held[k].max(0), F(1 / 16)) for k in held}
sum0 = m.total(m.levels); today = np.clip(sum0, m.low, m.high); now = B.gaussian(B.lifted(today)[4], 5); mean = [None] * 8
A = {n_: PAGE | v for n_, v in READ.items()}; S = {a: [dict(num=np.zeros((12, *sh[k]), np.float64 if a == 'page' and what == 'base' else F), den=np.zeros(sh[k]), best=np.zeros(sh[k]), bestw=np.zeros(sh[k]), top=np.zeros(sh[k])) for k in range(4)] for a in A}
def factor(a, q, own, k):
    f = np.ones(sh[k])
    for j, h in a['keys'][k]: f *= np.minimum(up(held[j][q] / most[j], j, k) / h, 1.).astype(float) ** a['power']
    d = np.zeros(sh[k])
    for j in range(k + 1, min(k + 1 + a['lights'], 6)):
        x = np.log((np.maximum(own[j], 0) + a['ped']) / (np.maximum(now[j], 0) + a['ped'])); d += up((np.maximum(x - a['allow'], 0) / a['width']) ** 2, j, k)
    if k < a['excused']:
        dk = -np.log((np.maximum(own[k], 0) + a['ped']) / (ex(np.maximum(now[k + 1], 0), sh[k]) + a['ped'])); d *= 1 - np.clip(dk / a['excuse'], 0, 1)
    return f * np.exp(-np.minimum(d, 60))
us = None
for q in range(n):
    L = B.lifted(w._read(q)[:-1]); g = B.gaussian(L, nb); own = [x[4] for x in g[:6]]; dl = [g[k] - ex(g[k + 1], sh[k]) for k in range(nb)] + [g[nb]]
    if us is None: us = [np.zeros(x.shape, F) for x in dl]
    for u, x in zip(us, dl): u += x
    for k in range(4):
        wt = m.weights[k][q].astype(float)
        for name, a in A.items():
            s = S[name][k]; f = factor(a, q, own, k); v = wt * f; np.maximum(s['best'], f, out=s['best']); np.maximum(s['bestw'], np.where(wt > 0, f, 0), out=s['bestw']); np.maximum(s['top'], v, out=s['top']); s['den'] += v
            for c in range(12): s['num'][c] += (v * dl[k][c]).astype(s['num'].dtype)
    if q % 40 == 0: print('plane', q, '%.0f s' % (time.time() - t0), flush=True)
mean = [u / F(n) for u in us]
def big(a, r):
    p = np.pad(a, r, constant_values=-np.inf); from numpy.lib.stride_tricks import sliding_window_view as sw
    p = sw(p, 2 * r + 1, 0).max(-1); return sw(p, 2 * r + 1, 1).max(-1)
def make(s, a, noise_of=None):
    sp = lambda v: np.sqrt(a['noise'][0] + a['noise'][1] * np.maximum(v, 0)); lo, hi = m.low, m.high; slo, shi = sp(lo), sp(hi); out = lambda x: np.maximum((lo - x) / slo, (x - hi) / shi).max(0)
    new = []
    for k in range(4):
        d = s[k]; some = d['den'] > 0; t = np.where(some, d['num'] / np.where(some, d['den'], 1), mean[k]); c = m.chosen[k]; t = np.where(some, mean[k] + (1 if c is None else c) * (t - mean[k]), mean[k]); new.append(np.where(d['best'] < a['nobody'], m.levels[k], t).astype(F))
    def mix(mk):
        Ls = []
        for k in range(8):
            x = m.levels[k].copy()
            if k < 4: x += mk * (new[k] - x); mk = red(mk)
            if k: x[D] = mean[k][D]
            else:
                e = x[D] - mean[0][D]
                for _ in range(a['blurs']): e = sm(e)
                x[D] -= e
            Ls.append(x.astype(F))
        return m.total(Ls)
    o0 = out(sum0); M = np.clip((o0 - a['rng'][0]) / (a['rng'][1] - a['rng'][0]), 0, 1).astype(F); M = sm(sm(big(M, a['grow']).astype(F)))
    t = np.clip(np.log(most[2] / a['ev'][0]) / np.log(a['ev'][1] / a['ev'][0]), 0, 1).astype(F); M = M * up(t, 2, 0)
    o1 = out(mix(M)); x = np.clip((o1 / np.maximum(o0, a['nnr'][0] if a['nnr'][0] < 1e6 else 2.) - a['nn'][0]) / (a['nn'][1] - a['nn'][0]), 0, 1) * np.clip((o1 - a['nnr'][0]) / (a['nnr'][1] - a['nnr'][0]), 0, 1); M = M * (1 - sm(x.astype(F)))
    return np.clip(mix(M), m.low, m.high), M
def keep(name, light, M): np.save(H / f'out/{W}-{name}.npy', light.astype(F)); np.save(H / f'out/{W}-{name}-mask.npy', M.astype(F))
if __name__ == '__main__':
    np.save(H / f'out/{W}-today.npy', today); s = S['page']
    for k in range(4):
        b, bw = s[k]['best'], s[k]['bestw']; in_ = b >= 1e-3; print('%2d px: nobody let in %.4f of the samples; somebody let in, but none that has a weight %.4f (greatest factor of a weighted plane under 1e-3); no weight at all %.5f' % (2 << k, (~in_).mean(), (in_ & (bw < 1e-3)).mean(), (s[k]['den'] <= 0).mean()), flush=True); np.save(H / f'out/{W}-loose-{k}.npy', in_ & (bw < 1e-3))
    for name, a in A.items(): x, M = make(S[name], a); keep(name.replace(' ', '_'), x, M); print('made', name, 'acts on %.4f' % (M > 0).mean(), flush=True)
    for name, v in LAST.items(): x, M = make(s, PAGE | v); keep(name.replace(' ', '_'), x, M); print('made', name, flush=True)

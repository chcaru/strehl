"""The fold of the kept window once more, in Python (torch on the processor), to look inside it and to change one step.
Lying, on the merge's grid. Read from crates/strehl-core/src/pyramid.rs, checked against the engine's own fold."""
import pathlib, numpy as np, torch, bench
torch.set_num_threads(8); torch.set_grad_enabled(False)
import os; W = os.environ['WIN']; HOME = pathlib.Path('G:/strehl-work/qf-pitdiscs/r2'); G = HOME / 'run' / W; (G / 'out').mkdir(parents=True, exist_ok=True)
SLOTS = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]]          # a colour's four sites: (0,0) (1,0) (0,1) (1,1)
K5 = torch.tensor([1., 4, 6, 4, 1]) / 16
NB, GATE, SCALE = 7, 2.0, 65536.0
P = [min(4 * 1.4 ** (NB - 1 - k), 8.0) for k in range(NB)]

def pad(a, n): return torch.nn.functional.pad(a[:, None], (n, n, n, n), mode='replicate')[:, 0]
def conv(a, stride):                                          # a [c, h, w]
    x = pad(a, 2)[:, None]
    x = torch.nn.functional.conv2d(x, K5.view(1, 1, 1, 5), stride=(1, stride))
    return torch.nn.functional.conv2d(x, K5.view(1, 1, 5, 1), stride=(stride, 1))[:, 0]
def reduce(a): return conv(a, 2)
def smooth(a): return conv(a, 1)
def up1(a, n):                                                # along the last axis, to n
    b = torch.cat([a[..., :1], a, a[..., -1:]], -1); out = a.new_empty(a.shape[:-1] + (n,))
    e = .125 * b[..., :-2] + .75 * b[..., 1:-1] + .125 * b[..., 2:]; o = .5 * (b[..., 1:-1] + b[..., 2:])
    out[..., 0::2] = e[..., :(n + 1) // 2]; out[..., 1::2] = o[..., :n // 2]; return out
def expand(a, size): return up1(up1(a, size[1]).transpose(1, 2).contiguous(), size[0]).transpose(1, 2).contiguous()
def gauss(a, n=NB):
    out = [a]
    for _ in range(n): out.append(reduce(out[-1]))
    return out
def lap(a):
    g = gauss(a); return [g[k] - expand(g[k + 1], g[k].shape[1:]) for k in range(NB)] + [g[NB]], g
def collapse(L):
    a = L[-1]
    for k in range(len(L) - 2, -1, -1): a = expand(a, L[k].shape[1:]) + L[k]
    return a
def predict(ll):
    m = pad(ll[None], 1)[0]
    gx, gy = .5 * (m[1:-1, 2:] - m[1:-1, :-2]), .5 * (m[2:, 1:-1] - m[:-2, 1:-1])
    gxy = m[2:, 2:] - m[2:, :-2] - m[:-2, 2:] + m[:-2, :-2]
    return .25 * gx, .25 * gy, gxy / 64
def lift(p):
    q = p.clone()
    for s in SLOTS:
        a, b, c, d = (p[i] for i in s); ll = .25 * (a + b + c + d); x, y, xy = predict(ll)
        q[s[0]] = ll; q[s[1]] = .25 * (b + d - a - c) - x; q[s[2]] = .25 * (c + d - a - b) - y; q[s[3]] = .25 * (a + d - b - c) - xy
    return q
def unlift(q):
    p = q.clone()
    for s in SLOTS:
        ll = q[s[0]]; x, y, xy = predict(ll); lh, hl, hh = q[s[1]] + x, q[s[2]] + y, q[s[3]] + xy
        p[s[0]], p[s[1]], p[s[2]], p[s[3]] = ll - lh - hl + hh, ll + lh - hl - hh, ll - lh + hl - hh, ll + lh + hl + hh
    return p
def gains():
    f = G / 'out/bandgain.npy'
    if f.exists(): return np.load(f)
    acc = np.zeros(NB + 1); n = 0; r = torch.Generator().manual_seed(1)
    for _ in range(12):
        L, _g = lap(torch.randn(1, 1024, 1024, generator=r)); acc += [float((l[0, 4:-4, 4:-4] ** 2).mean() if l.shape[1] > 12 else (l ** 2).mean()) for l in L]; n += 1
    np.save(f, acc / n); return acc / n

def window():
    w = bench.Window((HOME / 'store' / W.split('+')[0]) if W != 'dragonfly' else pathlib.Path('G:/strehl-work/tb3-window/store3/dragonfly'), HOME / 'bin/strehl-r5.exe', HOME / 'store').wide
    if '+' in W: s = int(W.split('+')[1]); w.frames, w.numbers = w.frames[s::2], w.numbers[s::2]
    return w
def frames(w):
    """(number, the twelve site planes, luma, variance, beta) of each plane, lying."""
    own = gains()
    for k, f in enumerate(w.frames):
        d = torch.from_numpy(w._read(k).copy()); p, var = d[:-1], d[-1]
        yield f['plane'], p, .5 * (p[1] + p[2]), var, [*f['beta']] + [float(b) for b in own[len(f['beta']):]]

def evidence(luma, var, beta):
    """Per level: Laplacian of the luma, its smoothed energy, variance, weight, and the finest level's evidence brought down; the luma's Gaussian."""
    L, g = lap(luma[None]); vv = gauss(var[None]); out = []; ev = fine = None
    for k in range(NB):
        sq = smooth(L[k] ** 2); unit = (beta[k] * vv[k].clamp(min=0)).clamp(min=1.0)
        ev = sq / unit if k == 0 else 2 * reduce(ev) + sq / unit
        fine = ev if k == 0 else reduce(fine)
        eff = unit * ev / (2 ** (k + 1) - 1); floor = GATE * beta[k] * vv[k].clamp(min=0)
        r = (eff - floor).clamp(min=0) / floor.clamp(min=1.0) / 64
        w = torch.where(r > 0, torch.exp((P[k] * torch.log(r.clamp(min=1e-38))).clamp(-60, 80)), torch.zeros(()))
        out.append((L[k][0], sq[0], unit[0], w[0], fine[0], vv[k][0]))
    base_w = reduce(out[-1][3][None])[0]
    return out, base_w, reduce(fine)[0], vv, g
def ramp(x, lo, hi): return (torch.log(x / lo) / np.log(hi / lo)).clamp(0, 1)

def node(n): return np.ldexp(1.0 + .5 * (n & 1), (n >> 1) - 127)
def gain_of(e, M, vv_unused=None, r0=.5, power=16.0):
    """What the rule of relative evidence leaves of a plane's weight: e its evidence (after the contrast floor), M the greatest."""
    e, M = np.maximum(e, 1 / 16).astype(np.float32), np.maximum(M, 1 / 16).astype(np.float32)
    rampin = np.clip((M / GATE - .7) / .7, 0, 1); pw = power * rampin
    top = (M.view(np.uint32) >> 22).astype(np.int64) + 1; n = (e.view(np.uint32) >> 22).astype(np.int64)
    lo, hi = node(n), node(n + 1); share = (e - lo) / (hi - lo)
    def g(q):
        ratio = np.where(q + 6 <= top, 1 / 16, node(q) / M); return np.exp(np.maximum(pw * np.log(np.minimum(ratio / r0, 1)), -60))
    return np.where(rampin > 0, (1 - share) * g(n) + share * g(n + 1), 1.0).astype(np.float32)

def store(name, shape, mode='r+'): return np.lib.format.open_memmap(G / f'out/{name}.npy', mode, np.float32, shape) if mode == 'w+' else np.load(G / f'out/{name}.npy', mmap_mode=mode)

def first_pass(w):
    """Evidence of every plane: weights, held evidence, what the averaging gate judges by, the darkest and the brightest."""
    n = len(w.frames); S = None
    for q, (num, p, luma, var, beta) in enumerate(frames(w)):
        out, bw, bfine, vv, g = evidence(luma, var, beta)
        if S is None:
            size = [o[0].shape for o in out] + [bw.shape]
            W = [store(f'w{k}', (n, *s), 'w+') for k, s in enumerate(size)]; E = [None, None] + [store(f'e{k}', (n, *size[k]), 'w+') for k in range(2, NB + 1)]
            S = dict(zmax=[torch.zeros(s) for s in size[:-1]], zsum=[torch.zeros(s) for s in size[:-1]], lsum=[torch.zeros(s) for s in size[:-1]], esum=[torch.zeros(s) for s in size[:-1]])
            lo, hi = p.clone(), p.clone(); M = [None, None] + [np.full(size[k], 1 / 16, np.float32) for k in range(2, NB + 1)]
        lo, hi = torch.minimum(lo, p), torch.maximum(hi, p)
        for k in range(NB + 1):
            ww = bw if k == NB else out[k][3]; W[k][q] = ww.numpy()
            if k >= 2:
                e = bfine if k == NB else out[k][4]; light = g[k][0]; unit = (beta[0] * vv[k][0].clamp(min=0)).clamp(min=1.0)
                det = torch.sqrt((e - 1).clamp(min=0) * unit); L1 = light.clamp(min=1.0)
                held = e * ((det - .04 * L1) / (.04 * L1)).clamp(0, 1); held = torch.where((light <= 0) | (e <= 1), torch.zeros(()), held).numpy()
                E[k][q] = held; M[k] = np.maximum(M[k], held)
        for k in range(NB):
            l, sq, unit = out[k][:3]; z = sq / unit
            S['zmax'][k] = torch.maximum(S['zmax'][k], z); S['zsum'][k] += z; S['lsum'][k] += l; S['esum'][k] += sq
        if q % 20 == 0: print('first', q, flush=True)
    np.save(G / 'out/lo.npy', lo.numpy()); np.save(G / 'out/hi.npy', hi.numpy())
    for k in range(2, NB + 1): np.save(G / f'out/M{k}.npy', M[k])
    for k, t in enumerate(w.about['thresholds']):
        np.save(G / f'out/blend{k}.npy', blend(k, t, S, n))
    np.save(G / 'out/blend7.npy', reduce(torch.from_numpy(np.load(G / 'out/blend6.npy'))[None])[0].numpy())

def box(a, r):
    a = a.double(); c = torch.zeros(a.shape[0] + 1, a.shape[1], dtype=torch.float64); c[1:] = a.cumsum(0); h = a.shape[0]
    i = torch.arange(h); lo, hi = (i - r).clamp(min=0), (i + r + 1).clamp(max=h); a = (c[hi] - c[lo]) / (hi - lo)[:, None]
    c = torch.zeros(a.shape[0], a.shape[1] + 1, dtype=torch.float64); c[:, 1:] = a.cumsum(1); w = a.shape[1]
    i = torch.arange(w); lo, hi = (i - r).clamp(min=0), (i + r + 1).clamp(max=w); return ((c[:, hi] - c[:, lo]) / (hi - lo)).float()
def blend(k, t, S, n):
    f = max(n / 17, 1); sc = lambda v: (1 + (v[0] - 1) * f, 1 + (v[1] - 1) * f)
    zm, zs, ls, es = (S[q][k] for q in ('zmax', 'zsum', 'lsum', 'esum'))
    rest = (zs - zm).clamp(min=0) / (n - 1); typical = (torch.log(rest / 2) / np.log(2)).clamp(0, 1)
    dom = torch.where(rest > 0, torch.maximum(ramp(zm / rest, *t['dominance']), typical), torch.ones(()))
    loc = smooth((ls ** 2)[None])[0]; coh = torch.where(es > 0, ramp(loc / es, *sc(t['coherence'])), torch.ones(()))
    wn, wd = box(ls ** 2, 7), box(es, 7); wide = torch.where(wd > 0, ramp(wn / wd, *sc(t['wide'])), torch.zeros(()))
    return torch.maximum(torch.maximum(dom, coh), wide).numpy()

def weights(rule):
    """k, q -> the weight the merge uses."""
    W = [store(f'w{k}', None, 'r') for k in range(NB + 1)]
    if not rule: return lambda k, q: np.asarray(W[k][q])
    E = {k: store(f'e{k}', None, 'r') for k in range(2, NB + 1)}; M = {k: np.load(G / f'out/M{k}.npy') for k in range(2, NB + 1)}
    return lambda k, q: np.asarray(W[k][q]) if k < 2 else W[k][q] * gain_of(np.asarray(E[k][q]), M[k])

def merge(w, weigh, clamp=True, keep=None):
    """The merged site planes [12, h, w] lying. `weigh(k, q)`. `keep` gets the merged levels (lifted)."""
    num = den = us = None
    for q, (_n, p, luma, var, beta) in enumerate(frames(w)):
        L, _g = lap(lift(p))
        if num is None: num, us = ([torch.zeros_like(l) for l in L] for _ in range(2)); den = [torch.zeros(l.shape[1:]) for l in L]
        for k in range(NB + 1):
            ww = torch.from_numpy(weigh(k, q).copy()); num[k] += ww * (L[k] / SCALE); us[k] += L[k]; den[k] += ww
        if q % 40 == 0: print('merge', q, flush=True)
    out = []
    for k in range(NB + 1):
        b = torch.from_numpy(np.load(G / f'out/blend{k}.npy')); mean = us[k] / len(w.frames)
        sel = torch.where(den[k] > 0, num[k] / den[k].clamp(min=1e-38) * SCALE, mean); out.append(torch.where(den[k] > 0, mean + b * (sel - mean), mean))
    if keep is not None: keep.extend(out)
    img = unlift(collapse(out))
    return torch.minimum(torch.maximum(img, torch.from_numpy(np.load(G / 'out/lo.npy'))), torch.from_numpy(np.load(G / 'out/hi.npy'))) if clamp else img
def upright(w, planes): return w._stand(bench._picture(w, np.asarray(planes)))

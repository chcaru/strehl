"""The replay of a cure: where the merge fell out of the planes' range, its fine sizes are made again out of the planes
that a coarser size chose; the mask is carried down the pyramid, so that each size is blended at its own scale."""
import numpy as np, torch, replay as r
G = r.G; T = torch.from_numpy

def coarse_share(weigh, k, n=int(r.os.environ['NP'])):
    """[plane, h, w]: each plane's share of the weight at size k."""
    a = np.stack([weigh(k, q) for q in range(n)]).astype(np.float64); return T((a / np.maximum(a.sum(0), 1e-300)).astype(np.float32))
def up_to(a, sizes, k0, k):                       # a [h, w] at level k0, brought to level k
    a = a[None]
    for j in range(k0 - 1, k - 1, -1): a = r.expand(a, sizes[j])
    return a[0].clamp(min=0)
def fix_levels(w, weigh, k0=3, eps=1e-2, name='fix3'):
    """Levels 0..k0-1 merged with the fine weights held to the planes that size k0 chose. No average of all planes in it."""
    W = [r.store(f'w{k}', None, 'r') for k in range(8)]; sizes = [x.shape[1:] for x in W]; S = coarse_share(weigh, k0); n = S.shape[0]
    top = [torch.zeros(s) for s in sizes[:k0]]
    for q in range(n):
        for k in range(k0): top[k] = torch.maximum(top[k], up_to(S[q], sizes, k0, k) * T(W[k][q].copy()))
    num = [torch.zeros(12, *s) for s in sizes[:k0]]; den = [torch.zeros(s) for s in sizes[:k0]]
    for q, (_n, p, *_x) in enumerate(r.frames(w)):
        L, _g = r.lap(r.lift(p))
        for k in range(k0):
            s = up_to(S[q], sizes, k0, k); ww = s * T(W[k][q].copy()) / top[k].clamp(min=1e-30) + eps * s
            num[k] += ww * L[k]; den[k] += ww
    out = [a / d.clamp(min=1e-30) for a, d in zip(num, den)]; torch.save(out, G / f'out/levels-{name}.pt'); return out
def fix_group(w, weigh, levels, k0=4, eps=1e-2, name='fix4'):
    """Cure 2. Size k0 names a GROUP of planes: all of it down to half of the greatest share, then falling by the 8th power. Inside
    the group each finer size ranks by its own weight. Where size k0 chose nobody, the merge's own level stays."""
    W = [r.store(f'w{k}', None, 'r') for k in range(8)]; sizes = [x.shape[1:] for x in W]; S = coarse_share(weigh, k0); n = S.shape[0]
    g = (S / (.5 * S.amax(0)).clamp(min=1e-30)).clamp(0, 1) ** 8; g = g / g.sum(0).clamp(min=1e-30)
    top = [torch.zeros(s) for s in sizes[:k0]]
    for q in range(n):
        if float(g[q].max()) < 1e-6: continue
        for k in range(k0): top[k] = torch.maximum(top[k], up_to(g[q], sizes, k0, k) * T(W[k][q].copy()))
    num = [torch.zeros(12, *s) for s in sizes[:k0]]; den = [torch.zeros(s) for s in sizes[:k0]]
    for q, (_n, p, *_x) in enumerate(r.frames(w)):
        if float(g[q].max()) < 1e-6: continue
        L, _g = r.lap(r.lift(p))
        for k in range(k0):
            s = up_to(g[q], sizes, k0, k); ww = s * T(W[k][q].copy()) / top[k].clamp(min=1e-30) + eps * s
            num[k] += ww * L[k]; den[k] += ww
    out = [torch.where(d > 1e-6, a / d.clamp(min=1e-30), l) for a, d, l in zip(num, den, levels)]; torch.save(out, G / f'out/levels-{name}.pt'); return out
def outside(raw, a=1.8, b=.4):
    """How far the unclamped merge lies under the darkest plane (or over the brightest), in noise spreads, the worst of the twelve sites."""
    lo, hi = (T(np.load(G / f'out/{n}.npy')) for n in ('lo', 'hi'))
    s = lambda v: torch.sqrt(a + b * v.clamp(min=0)); return torch.maximum((lo - raw) / s(lo), (raw - hi) / s(hi)).amax(0)
def mask(raw, lo=2.0, hi=4.0, grow=4):
    m = ((outside(raw) - lo) / (hi - lo)).clamp(0, 1)
    m = torch.nn.functional.max_pool2d(m[None, None], 2 * grow + 1, 1, grow)[0]
    return r.smooth(r.smooth(m))[0]
def mix(levels, fixed, m):
    out = list(levels); mk = m[None]
    for k in range(len(fixed)):
        out[k] = (1 - mk) * levels[k] + mk * fixed[k]; mk = r.reduce(mk)
    return out
def finish(L):
    raw = r.unlift(r.collapse(L)); lo, hi = (T(np.load(G / f'out/{n}.npy')) for n in ('lo', 'hi'))
    return raw, torch.minimum(torch.maximum(raw, lo), hi)

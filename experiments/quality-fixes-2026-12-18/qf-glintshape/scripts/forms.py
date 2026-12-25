"""The forms of the search, each a function factor(q, k) for green.Green.merge."""
import numpy as np, torch, green as g
def depth(G, j=2, s=1., sizes=6):
    """One surface: the plane with most held evidence at size j, brought to every size, and planes near it."""
    b = G.held[j].argmax(0).float(); D = {k: G.up(b, j, k)[0] for k in range(sizes)}; return lambda q, k: torch.exp(-.5 * ((q - D[k]) / s) ** 2)
def peaks(G, j=2, h=.7, s=1., near=4, p=16, sharp=8, norm=True):
    """Every plane that is a top of held evidence through focus at size j and has h of the greatest, and planes near it."""
    e = G.held[j]; m = e.amax(0).clamp(min=1 / 16); F = torch.zeros_like(e); n = G.n
    for q in range(n):
        a = e[q]; r = ((a / m) / h).clamp(max=1) ** p * ((a >= e[max(q - near, 0):q + near + 1].amax(0)) & (a > 1 / 16))
        for d in range(-int(3 * s + .5), int(3 * s + .5) + 1):
            if 0 <= q + d < n: F[q + d] = torch.maximum(F[q + d], r * np.exp(-.5 * (d / s) ** 2))
    if not norm: return lambda q, k: G.up(F[q], j, k)[0].clamp(min=0).double() ** sharp
    top = {}                                                  # between two surfaces no plane has a whole share: the greatest one there counts as 1, or a blurred plane with a great weight wins the gap
    def f(q, k):
        if k not in top:
            t = torch.zeros(G.sh[k])
            for x in range(n): t = torch.maximum(t, G.up(F[x], j, k)[0])
            top[k] = t.clamp(min=1e-6)
        return (G.up(F[q], j, k)[0].clamp(min=0) / top[k]).double() ** sharp
    return f
def lightest(G, p, j=3, h=.7, allow=.5, width=.15, near=4):
    """`p`, but a plane whose light at size j lies over that of the darkest named plane by more than `allow` in the logarithm counts less: foreign light only adds."""
    e = G.held[j]; m = e.amax(0).clamp(min=1 / 16); dark = torch.full(G.sh[j], 1e9)
    for q in range(G.n):
        a = e[q]; k = (a >= e[max(q - near, 0):q + near + 1].amax(0)) & (a >= h * m); dark = torch.where(k, torch.minimum(dark, G.g[j][q].clamp(min=0)), dark)
    dark = torch.where(dark > 1e8, torch.zeros(()), dark); L = {q: torch.exp(-((torch.log((G.g[j][q].clamp(min=0) + 20) / (dark + 20)) - allow).clamp(min=0) / width) ** 2) for q in range(G.n)}
    return lambda q, k: p(q, k) * G.up(L[q], j, k)[0].clamp(0, 1)
def union(G, a, b, **kw):
    """A plane is let in by either of two forms."""
    f, h = a, b; return lambda q, k: torch.maximum(f(q, k), h(q, k))
def both(G, a, b): return lambda q, k: a(q, k) * b(q, k)
def core(G, s=.7, lo=.5, hi=.8, r=4, over=(2., 4.), lit=(8., 16.), sure=(.25, .5)):
    """A glint's own core. T: the brightest that any plane has at a sample, under a blur of one; `at`: which plane that is. A core is where T is near the greatest T within r samples (lo to hi of it: outside, the
    brightest plane is only the glint's blur), and over `over` times today's picture at 64 px, and over `lit` times the middle light of the lit picture. There: the plane `at`, and those next to it."""
    if not hasattr(G, 'pic'):
        L = G.light(G.level); x = [L[None]]
        for k in range(5): x.append(g.reduce(x[-1]))
        G.pic = G.up(x[5], 5, 0)[0].clamp(min=1); G.lit = float(L[L > 30].median())
    ramp = lambda x, a: ((x - a[0]) / (a[1] - a[0])).clamp(0, 1); big = torch.nn.functional.max_pool2d(G.T[None, None], 2 * r + 1, 1, r)[0, 0]
    c = ramp(G.T / big.clamp(min=1), (lo, hi)) * ramp(G.T / G.pic, over) * ramp(G.T / G.lit, lit); at = G.at
    if sure:                                                  # where the blur of several glints meets, T has tops too; but there that plane has no fine detail
        e = G.held[3]; m = e.amax(0).clamp(min=1 / 16); r = torch.zeros(G.sh[0])
        for q in range(G.n): k = (at == q) & (c > 0); r[k] = G.up(e[q] / m, 3, 0)[0][k]
        G.surety = r; c = c * ramp(r, sure)
    G.core = c
    def f(q, k):
        a = (c * torch.exp(-.5 * ((q - at) / s) ** 2))[None]
        for _ in range(k): a = g.reduce(a)
        return a[0].double()
    return f
def cored(G, p, s=.7, wide=(5, 8), kill=1., **kw):
    """`p`, but in a glint's own core the planes within `wide` of the glint's own give way to the own plane and its next ones."""
    f0 = core(G, s, **kw); c, at = G.core, G.at
    def f(q, k):
        a = (c * kill * (1 - (((q - at).abs() - wide[0]) / (wide[1] - wide[0])).clamp(0, 1)))[None]
        for _ in range(k): a = g.reduce(a)
        return torch.maximum(p(q, k) * (1 - a[0].double()), f0(q, k))
    return f
def mask(G, c, reach=12, soft=3):
    """Where the form acts: within `reach` samples of a glint's core, fading."""
    m = torch.nn.functional.max_pool2d((c[None, None] - .25).clamp(min=0) / .75, 2 * reach + 1, 1, reach)[0]
    for _ in range(soft): m = g.smooth(m)
    return m[0]
def R1(G, s=.7, lo=.5, hi=.8, reach=12, h=.7, j=3, act=True):
    """The first candidate: tops of held evidence at 16 px, the glint's own plane in its core, near glints only."""
    f = cored(G, peaks(G, j, h, s), s, lo=lo, hi=hi); return f, (mask(G, G.core, reach) if act else torch.ones(G.sh[0]))
def hard(G, f, a=.25, p=2):
    """A share with an end: over the greatest share at a sample, nothing under `a`. Today's weights differ by powers of ten, so a plane that is let in by a fiftieth would still win."""
    top = {}
    def h(q, k):
        if k not in top:
            t = torch.zeros(G.sh[k], dtype=torch.float64)
            for x in range(G.n): t = torch.maximum(t, f(x, k).double())
            top[k] = t.clamp(min=1e-12)
        return ((f(q, k) / top[k] - a) / (1 - a)).clamp(min=0) ** p
    return h
def R2(G, s=.7, lo=.5, hi=.8, reach=12, h=.7, j=3, a=.25, p=2, act=True, sharp=1):
    f = hard(G, cored(G, peaks(G, j, h, s, sharp=sharp, norm=False), s, lo=lo, hi=hi), a, p); return f, (mask(G, G.core, reach) if act else torch.ones(G.sh[0]))
def R3(G, s=.7, lo=.5, hi=.8, reach=12, h=.7, j=3, a=.5, p=1, act=True, allow=.5, width=.15, near=4, **kw):
    q = peaks(G, j, h, s, sharp=1, norm=False); q = lightest(G, q, j, h, allow, width) if allow else q
    return hard(G, cored(G, q, s, lo=lo, hi=hi, **kw), a, p), (mask(G, G.core, reach) if act else torch.ones(G.sh[0]))

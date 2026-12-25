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
def widened(G, a, b, lo=10., hi=30.):
    """Shares `a` where the light stands far over the noise, `b` (wider through focus) where it is near it: light over sqrt(1.8 + 0.4 v), today's picture at 8 px, the injected model."""
    if not hasattr(G, 'noisy'): x = g.smooth(g.smooth(G.light(G.level).clamp(min=0)[None]))[0]; G.noisy = ((hi - x / torch.sqrt(1.8 + .4 * x)) / (hi - lo)).clamp(0, 1)
    K = {}
    def f(q, k):
        if k not in K:
            t = G.noisy[None]
            for _ in range(k): t = g.reduce(t)
            K[k] = t[0].clamp(0, 1)
        return a(q, k) * (1 - K[k]) + b(q, k) * K[k]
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
def T1(G, s=.7, h=.7, j=3, allow=.25, h2=.5, j2=2, where='core', a=.5, reach=12, wide=(5, 8), **kw):
    """R3 with a hair's own say: planes that are tops of held evidence at the finer size j2 with h2 of the greatest are let in too, in a glint's core or everywhere, whatever the core says."""
    q = lightest(G, peaks(G, j, h, s, sharp=1, norm=False), j, h, allow); f = cored(G, q, s, wide=wide, **kw); t = peaks(G, j2, h2, s, sharp=1, norm=False); C = {}
    def r(q, k):
        if where != 'core': return torch.maximum(f(q, k), t(q, k))
        if k not in C:
            b = (G.core > .25).float()[None]
            for _ in range(k): b = g.reduce(b)
            C[k] = b[0].double().clamp(0, 1)
        return torch.maximum(f(q, k), t(q, k) * C[k])
    return hard(G, r, a, 1), mask(G, G.core, reach)
def lines(G, far=1, ramp=(.3, .6), ped=40., h2=.1, long=4, aside=3, near=4, least=2, reachable=True):
    """A second map of hairs, lit or dark: a thin line in one plane, by its contrast ACROSS it. At a sample of plane q the light (logarithm) along a short line (2 long + 1 samples, eight directions) against the light `aside` samples to either
    side; the lesser of the two, where both have one sign. The edge of a blurred glint has one side only. Kept: the plane where that is greatest, if it is a top through focus (`near`), in or beside a glint's core at another plane, with held evidence h2 of the greatest at 8 px."""
    key = (far, ped, h2, long, aside, near)
    if getattr(G, 'linekey', None) != key:
        R = long + aside + 1; yy, xx = torch.meshgrid(torch.arange(-R, R + 1.), torch.arange(-R, R + 1.), indexing='ij'); K = []
        for a in np.arange(8) * np.pi / 8:
            u, v = yy * np.sin(a) + xx * np.cos(a), -yy * np.cos(a) + xx * np.sin(a); on = (u.abs() <= long)
            for off in (-aside, 0, aside): m = (1 - (v - off).abs()).clamp(min=0) * on; K.append(m / m.sum())
        K = torch.stack(K)[:, None].float(); e = G.held[2]; m2 = e.amax(0).clamp(min=1 / 16); H = torch.zeros(G.sh[0]); Q = H.clone(); ring = {}
        def of(q):
            x = torch.log(G.g[0][q].clamp(min=0) + ped)[None, None]; x = torch.nn.functional.conv2d(torch.nn.functional.pad(x, (R,) * 4, mode='replicate'), K)[0]; a, c, b = x[0::3], x[1::3], x[2::3]; u, v = c - a, c - b
            return torch.where(u * v > 0, torch.minimum(u.abs(), v.abs()), torch.zeros(())).amax(0)
        for q in range(near, G.n - near):
            for x in (q - near, q, q + near):
                if x not in ring: ring[x] = of(x)
            t = ring[q]; ok = (t > ring[q - near]) & (t > ring[q + near]) & ((q - G.at).abs() >= far); t = t * ok * ((G.up(e[q] / m2, 2, 0)[0] / h2 - .5) / .5).clamp(0, 1); k = t > H; H[k] = t[k]; Q[k] = q; ring.pop(q - near)
        G.linemap, G.lineat, G.linekey = H, Q, key
    H = ((G.linemap - ramp[0]) / (ramp[1] - ramp[0])).clamp(0, 1); return H * (torch.nn.functional.avg_pool2d((H > .3).float()[None, None], 3, 1, 1)[0, 0] * 9 > least), G.lineat
def T4(G, s=.7, h=.7, j=3, allow=.25, h2=.25, j2=2, near=4, ramp=(.4, .8), a=.5, reach=12, wide=(5, 8), far=4, wins=True, only=False, line=None, rival=None, apart=8, broad=None, inplane=None, wherever=False, fine=None, crest=False, least=0, soft=3, agree=None, **kw):
    """R3 and a map of hairs. A hair in front of a glint: at its plane the light of its own px turns, a dip or a crest between the planes `near` before and after (in the logarithm, `ramp`), while the blur of a glint only comes or goes;
    and there is held evidence at that plane (h2 of the greatest at 8 px). At such a sample the hair's plane and the next ones are let in, and what is behind gives way."""
    f0 = core(G, s, **kw); c, at = G.core, G.at; p = lightest(G, peaks(G, j, h, s, sharp=1, norm=False), j, h, allow); p = widened(G, p, lightest(G, peaks(G, j, h, broad, sharp=1, norm=False), j, h, allow)) if broad else p; L = lambda q: torch.log(G.g[0][q].clamp(min=0) + 10); keep = {}
    e = G.held[j2]; m = e.amax(0).clamp(min=1 / 16); H = torch.zeros(G.sh[0]); Q = H.clone()
    if fine: p0 = p; p = lambda q, k: p0(q, k) * G.up((e[q] / m / fine[0]).clamp(max=1) ** fine[1], j2, k)[0].clamp(0, 1)      # among the named planes, those with evidence at 8 px too
    if agree:                                                # the plane that today's own 2 px size takes: where it is itself a dip, less of a dip is enough
        W0 = torch.zeros(G.sh[0]); T0 = W0 - 9
        for q in range(G.n): k = G.w[0][q] > W0; W0 = torch.maximum(W0, G.w[0][q]); T0[k] = q
    for q in range(near, G.n - near):
        for x in (q - near, q, q + near):
            if x not in keep: keep[x] = L(x)
        u, v = keep[q - near] - keep[q], keep[q + near] - keep[q]; keep.pop(q - near, None); t = torch.minimum(u, v)                      # a dip only: a crest is as often another glint's blur
        if crest: t = torch.maximum(t, torch.minimum(-u, -v))
        
        if agree: k = (T0 - q).abs() <= 1; t = torch.where(k, torch.maximum(t, ramp[0] + (ramp[1] - ramp[0]) * ((t - agree[0]) / (agree[1] - agree[0])).clamp(0, 1) * (t > agree[0])), t)
        t = t * ((q - at).abs() >= far) * (t > ramp[0])
        if inplane: z = G.g[0][q].clamp(min=0); d = torch.log((torch.nn.functional.avg_pool2d(z[None, None], 9, 1, 4, count_include_pad=False)[0, 0] + 10) / (z + 10)); t = t * ((d - inplane[0]) / (inplane[1] - inplane[0])).clamp(0, 1)      # a hair is darker than what lies round it in its own plane; between two glints' discs the light dips too, but over their whole width
        b = ((G.up(e[q] / m, j2, 0)[0] / h2 - .5) / .5).clamp(0, 1); t = t * b; k = t > H; H[k] = t[k]; Q[k] = q
    H = ((H - ramp[0]) / (ramp[1] - ramp[0])).clamp(0, 1); G.hair, G.hairat = H, Q; K = {}
    if least: H = H * (torch.nn.functional.avg_pool2d((H > .3).float()[None, None], 3, 1, 1)[0, 0] * 9 > least)
    if line: H2, Q2 = lines(G, far, **line); k = H2 > H; H = torch.where(k, H2, H); Q = torch.where(k, Q2, Q); G.hair, G.hairat = H, Q
    if rival:                                                 # on a glint's core, a plane `apart` or more from its own that is a top of held evidence at 8 px and has more of it there than the glint's own plane: a hair across it, lit or dark
        own = torch.zeros(G.sh[0]); R2 = own.clone(); Q2 = own.clone()
        for q in range(G.n): k = (at == q) & ((c > 0) | wherever); own[k] = G.up(e[q], j2, 0)[0][k]
        for q in range(G.n): t = G.up(e[q] * (e[q] >= e[max(q - near, 0):q + near + 1].amax(0)), j2, 0)[0]; k = (t > R2) & ((at - q).abs()   >= apart) & ((c > 0) | wherever); R2[k] = t[k]; Q2[k] = q
        r = ((R2 / own.clamp(min=1 / 16) - rival[0]) / (rival[1] - rival[0])).clamp(0, 1) * ((c > 0) | wherever); r = r * (torch.nn.functional.avg_pool2d((r > .3).float()[None, None], 3, 1, 1)[0, 0] * 9 > least); k = r > H; H = torch.where(k, r, H); Q = torch.where(k, Q2, Q); G.hair, G.hairat = H, Q
    if only: H = H * (c > 0)
    def down(x, k):
        x = x[None]
        for _ in range(k): x = g.reduce(x)
        return x[0].double()
    def f(q, k):
        if k not in K: K[k] = down(H, k)
        kill = down(c * (1 - (((q - at).abs() - wide[0]) / (wide[1] - wide[0])).clamp(0, 1)), k); r = torch.maximum(p(q, k) * (1 - kill), f0(q, k))
        return torch.maximum(r * (1 - K[k]) if wins else r, down(H * torch.exp(-.5 * ((q - Q) / s) ** 2), k))
    return hard(G, f, a, 1), mask(G, G.core, reach, soft)
def U(G): return T4(G, least=2, far=1, reach=16)               # THE FORM as it is told
def shifted(G, form, by=24):                                 # the placebo: the same shares, given to planes `by` further
    f, m = form(G); return (lambda q, k: f(q - by, k) if q >= by else torch.zeros(G.sh[k], dtype=torch.float64)), m
def one32(G): return depth(G, 4, .7, 8), torch.ones(G.sh[0])     # one plane a place, at 32 px, everywhere

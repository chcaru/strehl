"""The glint form written by me from the record's section "The form" (items 1 to 6), on the bench's replay; not the lane's forms.py or full.py.
   python shape.py <window>            -> out/<window>-shape/: mask, new levels 0..7, the nine differences in one piece, core, at, hair, hairat
   Numbers the page gives stand in P. What the page does not give is marked GAP and is my own choice."""
import sys, time, pathlib, importlib, numpy as np, cv2, bench
B = importlib.import_module('bench.replay'); B.THREADS = 2; F = np.float32; H = pathlib.Path('G:/strehl-work/qf-review-pitfit'); D = [i for i in range(12) if i not in (0, 4, 5)]
P = dict(near=4, named=.7, s=.7, light=.25, lw=.15, r=4, t=(.5, .8), over=(2., 4.), lit=(8., 16.), sure=(.25, .5), wide=(5., 8.), dip=(.4, .8), ev8=.25, least=3, end=.5, reach=16, blurs=3, hairs=True, cores=True)
ramp = lambda x, a: np.clip((x - a[0]) / (a[1] - a[0]), 0, 1)
def fast(a, k=None):                                          # the binomial blur, edge kept
    return cv2.sepFilter2D(a.astype(F), -1, K5, K5, borderType=cv2.BORDER_REPLICATE)
K5 = np.array([1, 4, 6, 4, 1], F) / 16
def red(a): return fast(a)[::2, ::2]
ex = B.expand
def parts(g): return [a - ex(b, a.shape[-2:]) for a, b in zip(g, g[1:])] + [g[-1]]
def up(a, j, k, sh):
    for q in range(j, k, -1): a = ex(a, sh[q - 1])
    return a
def down(a, k):
    for _ in range(k): a = red(a)
    return a
class Planes:
    def __init__(s, W): s.W = W; s.w = __import__('plant').planted(W) if W in ('cross', 'eighteen', 'nine') else bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; s.m = B.Merge(s.w, {B.HAZE: 'relative-contrast'}); s.sh = s.m.shapes; s.n = s.m.n; s.nb = s.m.bands; s.first()
    def first(s):
        """Read one: held evidence at 8 and 16 px; brightest plane; light at 16 px by plane"""
        m, sh, n = s.m, s.sh, s.n; s.e = {k: np.empty((n, *sh[k]), F) for k in (2, 3)}; s.l3 = np.empty((n, *sh[3]), F); s.T = np.zeros(sh[0], F); s.at = np.zeros(sh[0], F); s.mean = None
        for q in range(n):
            d = s.w._read(q); be = m._beta(q); g = B.gaussian(.5 * (d[1] + d[2]), 4); v = B.gaussian(d[-1], 4); l0 = g[0] - ex(g[1], sh[0]); f = B._smooth(l0 * l0) / np.maximum(be[0] * np.maximum(v[0], 0), F(1))
            for k in (1, 2, 3):
                f = B.reduce(f)
                if k > 1: s.e[k][q] = m._evidence(f, be, v[k], g[k])
            L = B.lifted(d[:-1]); G = B.gaussian(L, s.nb); s.l3[q] = G[3][4]; b = fast(L[4]); k = b > s.T; s.T[k] = b[k]; s.at[k] = q; x = parts(G); s.mean = [a / F(n) for a in x] if s.mean is None else [a + c / F(n) for a, c in zip(s.mean, x)]
        s.top = {k: np.maximum(s.e[k].max(0), F(1 / 16)) for k in s.e}; s.now = np.clip(m.total(m.levels), m.low, m.high); s.lum = B.lifted(s.now)[4]; print('read one', flush=True)
class Form:
    def __init__(s, S, **kw):
        s.S = S; p = s.p = P | kw; n, sh = S.n, S.sh; e, mx = S.e[3], S.top[3]; is_top = np.zeros(e.shape, bool)
        for q in range(n): is_top[q] = (e[q] >= e[max(q - p['near'], 0):q + p['near'] + 1].max(0)) & (e[q] >= p['named'] * mx) & (e[q] > 1 / 16)
        dark = np.where(is_top, np.maximum(S.l3, 0), np.inf).min(0); dark[~np.isfinite(dark)] = 0; s.A = np.zeros(e.shape, F); R = int(3 * p['s'] + .5)
        for q in range(n):
            for d in range(-R, R + 1):
                if 0 <= q + d < n: s.A[q + d] = np.maximum(s.A[q + d], is_top[q] * F(np.exp(-.5 * (d / p['s']) ** 2)))
        x = np.log((np.maximum(S.l3, 0) + 20) / (dark + 20)); s.A *= np.exp(-(np.maximum(x - p['light'], 0) / p['lw']) ** 2)      # GAP: the pedestal under the logarithm (20 DN, the pit form's)
        T = S.T; big = cv2.dilate(T, np.ones((2 * p['r'] + 1,) * 2, np.uint8)); wide = np.maximum(up(down(S.lum, 5), 5, 0, sh), 1); lit = float(np.median(S.lum[S.lum > 40]))      # GAP: what counts as lit (over 40 DN)
        s.c = ramp(T / np.maximum(big, 1), p['t']) * ramp(T / wide, p['over']) * ramp(T / lit, p['lit']); sure = np.zeros(sh[0], F)
        for q in np.unique(S.at[s.c > 0]).astype(int): k = S.at == q; sure[k] = up(e[q] / mx, 3, 0, sh)[k]
        s.c = (s.c * ramp(sure, p['sure'])).astype(F) * p['cores']; s.lit = lit; s.H = np.zeros(sh[0], F); s.Q = np.zeros(sh[0], F)
        if p['hairs']: s.dips()
        m = cv2.dilate((s.c > .25).astype(F), np.ones((2 * p['reach'] + 1,) * 2, np.uint8))      # GAP: where a soft core ends (a quarter)
        for _ in range(p['blurs']): m = fast(m)
        s.m = m; s.tops = {}
    def dips(s):
        S, p, n = s.S, s.p, s.S.n; near = p['near']; keep = {}; g = lambda q: np.log(np.maximum(B.lifted(S.w._read(q)[:-1])[4], 0) + 10)      # GAP: the pedestal (10 DN)
        for q in range(near, n - near):
            for x in (q - near, q, q + near):
                if x not in keep: keep[x] = g(x)
            for x in [x for x in keep if x < q - near]: del keep[x]
            t = np.minimum(keep[q - near], keep[q + near]) - keep[q]; t = t * (np.abs(q - S.at) >= 1); k = t > p['dip'][0]
            if not k.any(): continue
            t = np.where(k & (up(S.e[2][q] / S.top[2], 2, 0, S.sh) >= p['ev8']), t, 0); k = t > s.H; s.H[k] = t[k]; s.Q[k] = q
        s.H = ramp(s.H, p['dip']).astype(F); s.H *= cv2.filter2D((s.H > .3).astype(F), -1, np.ones((3, 3), F), borderType=cv2.BORDER_CONSTANT) >= p['least'] - .5
    def raw(s, q, k):
        S, p = s.S, s.p; own = np.exp(-.5 * ((q - S.at) / p['s']) ** 2); kill = s.c * (1 - ramp(np.abs(q - S.at), p['wide'])); a = s.A[q]
        a = np.maximum(up(a, 3, k, S.sh), 0) if k <= 3 else down(a, k - 3); a = np.maximum(a * (1 - down(kill, k)), down((s.c * own).astype(F), k))
        if p['hairs']: a = np.maximum(a * (1 - down(s.H, k)), down((s.H * np.exp(-.5 * ((q - s.Q) / p['s']) ** 2)).astype(F), k))
        return a
    def ready(s, sizes=range(8)):
        for k in sizes: s.tops[k] = np.maximum.reduce([s.raw(q, k) for q in range(s.S.n)])
        return s
    def share(s, q, k): return np.clip((s.raw(q, k) / np.maximum(s.tops[k], 1e-12) - s.p['end']) / (1 - s.p['end']), 0, 1).astype(np.float64)
def merge(S, form, sizes=range(8), chans=range(12)):
    chans = list(chans); num = {k: np.zeros((len(chans), *S.sh[k])) for k in sizes}; den = {k: np.zeros(S.sh[k]) for k in sizes}; sq = {k: np.zeros(S.sh[k]) for k in sizes}; piece = np.zeros((9, *S.sh[0]), F); even = piece.copy(); es = np.zeros(S.sh[0])
    for q in range(S.n):
        L = B.lifted(S.w._read(q)[:-1]); lap = parts(B.gaussian(L, S.nb))
        for k in sizes:
            f = form.share(q, k); v = f * S.m.weights[k][q]; den[k] += v; sq[k] += v * v
            for i, c in enumerate(chans): num[k][i] += v * lap[k][c]
            if k == 0 and len(chans) == 12: piece += (v[None] * L[D]).astype(F) ; even += (f[None] * L[D]).astype(F); es += f
    new, none = {}, {}
    for k in sizes:
        c = S.m.chosen[k]; c = 1 if c is None else c; none[k] = den[k] <= 1e-30; d = np.where(none[k], 1, den[k]); mean = S.mean[k][chans]; new[k] = np.where(none[k], S.m.levels[k][chans], mean + c * (num[k] / d - mean)).astype(F)
    if len(chans) == 12: c = S.m.chosen[0]; e = even / np.maximum(es, 1e-12); x = piece / np.where(none[0], 1, den[0]); one = (e + (1 if c is None else c) * (x - e)).astype(F); one[:, none[0]] = 0
    else: one = None
    return new, one, {k: np.where(none[k], 0, den[k] ** 2 / np.maximum(sq[k], 1e-300)) for k in sizes}
def lay(levels, new, one, m):
    """the form's levels over any picture's levels"""
    L = [x.copy() for x in levels]
    for k in range(8):
        x = new[k].copy(); x[D] = one if k == 0 else 0; L[k] += m * (x - L[k]); m = red(m)
    return L
def total(L):
    a = L[7]
    for k in range(6, -1, -1): a = ex(a, L[k].shape[1:]) + L[k]
    return B.unlifted(a)
if __name__ == '__main__':
    W = sys.argv[1]; t = time.time(); S = Planes(W); f = Form(S).ready(); O = H / 'out' / (W + '-shape'); O.mkdir(parents=True, exist_ok=True); print(W, 'cores on %.4f, hairs on %.4f, acts on %.3f, wholly %.3f, lit %.0f' % ((f.c > .25).mean(), (f.H > 0).mean(), (f.m > .01).mean(), (f.m > .95).mean(), f.lit), flush=True)
    new, one, neff = merge(S, f); np.save(O / 'mask.npy', f.m); np.save(O / 'one.npy', one); np.save(O / 'core.npy', f.c); np.save(O / 'at.npy', S.at); np.save(O / 'hair.npy', f.H); np.save(O / 'hairat.npy', f.Q); np.save(O / 'T.npy', S.T); np.save(O / 'neff0.npy', neff[0].astype(F)); np.save(O / 'neff2.npy', neff[2].astype(F)); np.save(O / 'gate0.npy', np.ones(S.sh[0], F) if S.m.chosen[0] is None else S.m.chosen[0])
    d = np.zeros(S.sh[0]); q2 = d.copy()
    for q in range(S.n): v = S.m.weights[0][q].astype(float); d += v; q2 += v * v
    np.save(O / 'neff0-today.npy', (d * d / np.maximum(q2, 1e-300)).astype(F))
    for k in new: np.save(O / f'new{k}.npy', new[k])
    s = total(lay(S.m.levels, new, one, f.m)); np.save(O / 'sum.npy', s.astype(F)); np.save(O / 'light.npy', np.clip(s, S.m.low, S.m.high).astype(F)); print('done', W, round(time.time() - t), 's', flush=True)

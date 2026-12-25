"""Ways to join that keep the long exposure where it holds, tried on real planes and on a made one whose light is known.
    python -B ways.py [<folder> <plane> ...]"""
import sys

from made_again import *

rng = np.random.default_rng


def made(seed=1, shift=(.22, .10), ratio=80., size=5, blur=.8, light=1e5, texture=0.):
    """A Plane of made shots: ground 60 DN with grain, one glint, four shots at 1 and four at 1/80."""
    n, r = 64, rng(seed)
    P = Plane.__new__(Plane)
    P.black, P.ratio, P.sites = 512., ratio, [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2], [0, 0, 1], [0, 0, 2], [1, 0, 0], [1, 0, 2], [0, 1, 0], [0, 1, 2], [1, 1, 0], [1, 1, 1]]
    waves = [(r.uniform(.2, 1.4), r.uniform(.2, 1.4), r.uniform(0, 6.3), r.uniform(4, 9)) for _ in range(12)]
    ink = (1.0, 1.0, .8)
    cx, cy = n + r.uniform(-1, 1), n + r.uniform(-1, 1)

    def scene(x, y, c):
        g = 60 + sum(a * np.sin(u * x + v * y + f) for u, v, f, a in waves) * .5
        d = np.hypot(x - cx, y - cy)
        fine = 1 + texture * sum(np.sin(u * x * 1.4 + v * y * 1.4 + f) for u, v, f, _ in waves[:6]) / 6 ** .5
        return ink[c] * (g + light * fine / (1 + np.exp(np.clip((d - size / 2) / (blur / 2.2), -40, 40))))
    P.truth = lambda p, x, y: scene(x, y, P.sites[p][2])
    off, res = [[0, 0], [0, -1], [1, -1], [1, 0]], [[0, 0], [.10, .01], [.035, .03], [.13, .11]]
    y, x = np.mgrid[0:2 * n, 0:2 * n]
    groups = []
    for k, (e, (sx, sy)) in enumerate(((1., (0, 0)), (ratio, shift))):
        shots = []
        for m in range(4):
            c = (y % 2) + (x % 2)
            px, py = x - off[m][0] + sx - res[m][0], y - off[m][1] + sy - res[m][1]
            v = np.choose(c, [scene(px, py, q) for q in range(3)]) / e
            v = v + r.normal(size=v.shape) * np.sqrt(1.78 + .404 * v)
            shots.append(np.clip(np.floor(v + 512.5), 0, 16383))
        groups.append(Group(np.stack(shots), {'rect': [0, 0, 2 * n, 2 * n], 'group': {'offsets': off, 'gains': [1] * 4, 'residuals': res}}, 512.))
    P.base, P.short = groups
    qy, qx = np.mgrid[4:n - 4, 4:n - 4]
    P.at = [[], []]
    for dx, dy, c in P.sites:
        px, py = 2. * qx + dx + .37, 2. * qy + dy + .41
        P.at[0].append((px, py))
        P.at[1].append((px - shift[0], py - shift[1]))
    P.at = [[np.stack([q[a] for q in g]) for a in (0, 1)] for g in P.at]
    P.true = np.stack([P.truth(p, *where(P, p)) for p in range(12)])
    bounds(P)
    P.today, P.alone = P.joined(), P.pulled(0, P.base.light, lambda v, p: steps(v))
    return P


def where(P, p, k=0):
    return P.at[k][0][p], P.at[k][1][p]


def taps(P, c, p):
    x, y = where(P, p)
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    return fx, fy, cubic(x - fx), cubic(y - fy)


def bounds(P):
    near, low, high = [], [], []
    for p, (_, _, c) in enumerate(P.sites):
        fx, fy, _, _ = taps(P, c, p)
        x, y = [np.floor(v + .5).astype(int) for v in where(P, p)]
        m = np.zeros(fx.shape)
        for j in range(-4, 5):
            for i in range(-4, 5):
                m = np.maximum(m, P.base.raw[y + j, x + i])
        s = np.stack([P.base.light[c][fy + j, fx + i] for j in range(-1, 3) for i in range(-1, 3)])
        r = np.stack([P.base.raw[fy + j, fx + i] for j in range(-1, 3) for i in range(-1, 3)])
        near.append(m >= PIN), low.append(s.min(0)), high.append(np.where(r >= PIN, np.inf, s).max(0))
    P.near, P.low, P.high = np.stack(near), np.stack(low), np.stack(high)
    noise = lambda v: np.sqrt(1.78 + .404 * np.maximum(np.where(np.isfinite(v), v, 0), 0))
    P.under, P.over = noise(P.low), noise(P.high)


def short_at(P, c, p=None):
    """The short exposure's light, in long units, at every photosite of the long one."""
    q = [i for i, s in enumerate(P.sites) if s[2] == c][0]
    dx, dy = [np.median(P.at[1][a][q] - P.at[0][a][q]) for a in (0, 1)]
    h, w = P.base.raw.shape
    y, x = np.mgrid[0:h, 0:w].astype(float)
    return P.ratio * pull(P.short.light[c], np.clip(x + dx, 1, w - 3), np.clip(y + dy, 1, h - 3))


def clipped(P, c, own=True, at=PIN):
    """Photosites whose sample of colour c is clipped (or any sample of it)."""
    return (P.base.own[c] if own else P.base.raw) >= at


def patched(P, own=False, before=False, soft=False):
    """The short exposure's light put into the long one's clipped photosites, then today's pull."""
    out = []
    for p, (_, _, c) in enumerate(P.sites):
        s = short_at(P, c)
        w = ramp(P.base.own[c] if own else P.base.raw, P.black) if soft else clipped(P, c, own) * 1.
        a = P.base.bare[c] if before else P.base.light[c]
        a = a * (1 - w) + s * w
        out.append(pull(a, *where(P, p)))
    return np.stack(out)


def held(P, v):
    """`v` kept between the least and the most of the four samples round it, patched ones among them."""
    out = []
    for p, (_, _, c) in enumerate(P.sites):
        s, w = short_at(P, c), clipped(P, c, False)
        a = np.where(w, s, P.base.light[c])
        fx, fy, _, _ = taps(P, c, p)
        q = np.stack([a[fy + j, fx + i] for j in (0, 1) for i in (0, 1)])
        out.append(np.clip(v[p], q.min(0), q.max(0)))
    return np.stack(out)


def inner(P):
    """The least and the most long sample, and the brightest raw one, of the four photosites round each site."""
    out = []
    for p, (_, _, c) in enumerate(P.sites):
        fx, fy, _, _ = taps(P, c, p)
        four = [(fy + j, fx + i) for j in (0, 1) for i in (0, 1)]
        s = np.stack([P.base.light[c][q] for q in four])
        out.append((s.min(0), s.max(0), np.stack([P.base.raw[q] for q in four]).max(0)))
    return [np.stack(v) for v in zip(*out)]


def simple(P, cap=True):
    """The short exposure only as far as one of the four photosites round the site is near its clip; the long one kept between those four, and the short one not under the least of them."""
    low, high, raw = inner(P)
    w = ramp(raw, P.black)
    reached = P.weight() > 0
    long = np.clip(P.pulled(0, P.base.light), low, high if cap else np.inf)
    short = np.maximum(P.ratio * P.pulled(1, P.short.light), low)
    return np.where(reached, steps(long) * (1 - w) + short * w, P.alone)


def peaks(P, v):
    """Peak and pixels above half of it, of each patch of clipped photosites of four or more, over the same of today."""
    from scipy import ndimage
    full = lambda a: P.full(np.maximum(a, 0))[..., 1]
    a, b, out = full(P.today), full(v), []
    seen, n = ndimage.label(P.full(P.weight(0) >= 1)[..., 1] > 0, np.ones((3, 3)))
    for k, box in enumerate(ndimage.find_objects(seen), 1):
        at = seen[box] == k
        if at.sum() < 12:
            continue
        p, q = a[box][at], b[box][at]
        out.append((q.max() / p.max(), (q > p.max() / 2).sum() / (p > p.max() / 2).sum()))
    return np.array(out)


def show(name, P):
    ways = {'today': P.today, 'long alone': P.alone, 'no guard': P.joined(0), 'patched': patched(P), 'patched, own colour': patched(P, True), 'patched soft': patched(P, soft=True), 'patched, held': held(P, patched(P)), 'simple': simple(P), 'as built': final(P)}
    own = P.near & (P.weight() > 0)
    print(name, 'near', P.near.sum())
    for k, v in ways.items():
        v = np.maximum(v, 0)
        a, b = P.faults(v)
        line = '  %-22s under %4d over %4d black %4d  peak %.0f' % (k, a.sum(), b.sum(), (v[P.near] <= 0).sum(), v.max())
        q = peaks(P, v)
        line += '  peaks kept %.3f to %.3f, areas %.3f to %.3f (%d)' % (q[:, 0].min(), q[:, 0].max(), q[:, 1].min(), q[:, 1].max(), len(q)) if len(q) else ''
        if hasattr(P, 'true'):
            e = (v - P.true)[own]
            dark = own & (P.true < 400)
            line += '  off the light: middle %.1f, one in twenty %.0f, dark sites rms %.0f (of %d), one in twenty %.0f' % (np.median(abs(e)), np.quantile(abs(e), .95), np.sqrt(np.mean((v - P.true)[dark] ** 2)), dark.sum(), np.quantile(abs((v - P.true)[dark]), .95))
        print(line)


def final(P):
    """The mend as built (highlight-edge.rs): the bounds from the samples before their shifts are put right."""
    light, P.base.light = P.base.light, P.base.bare
    low, high, raw = inner(P)
    P.base.light = light
    low, high, w = np.maximum(low, 0), np.maximum(high, 0), ramp(raw, P.black)
    pins = np.stack([widest(P.base.raw, *where(P, p), WIDEN) >= PIN for p in range(len(P.sites))])
    long = np.clip(P.pulled(0, light, lambda v, p: steps(v)), low, high)
    short = np.clip(P.ratio * P.pulled(1, P.short.light), low, np.where((w >= 1) & ~(pins & (raw < PIN)), np.inf, high))
    return np.where(P.weight() > 0, long * (1 - w) + short * w, P.alone)


def faint(n=60):
    """Made glints between one and three times the clip: whose peak and half-peak area is nearer to the true ones?"""
    off = {k: [] for k in ('today', 'mend')}
    for s in range(n):
        P = made(seed=s, blur=1.1, size=3, light=rng(s).uniform(1.2, 3) * 15871)
        true = P.full(P.true)
        for k, v in (('today', P.today), ('mend', final(P))):
            v = P.full(v)
            for c in range(3):
                h = true[..., c].max() / 2
                off[k].append((c, v[..., c].max() / (2 * h) - 1, ((v[..., c] > h).sum() / (true[..., c] > h).sum()) - 1))
    for k, v in off.items():
        v = np.array(v)
        print('faint made glints, %-5s: peak off the true one, rms %.3f; area off, rms %.3f' % (k, np.sqrt(np.mean(v[:, 1] ** 2)), np.sqrt(np.mean(v[:, 2] ** 2))))


if __name__ == '__main__':
    faint()
    for blur in (.8, 1.5, 3):
        show('made, blur %.1f' % blur, made(blur=blur))
    a = sys.argv[1:]
    for f, k in zip(a[::2], a[1::2]):
        show(pathlib.Path(f).name, Plane(f, int(k)))

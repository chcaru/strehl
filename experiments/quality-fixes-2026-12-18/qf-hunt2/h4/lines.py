"""The three measures of measure.md: zipper(), register(), twins(). All take display values, 0 to 255, float32."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat  # noqa: E402  (first: it sets the thread limits)
import cv2  # noqa: E402
import numpy as np  # noqa: E402

ANGLES = {'dx': (-45, -22, 0, 22, 45), 'dy': (45, 68, 90, 112, 135), 'dc': (0, 90)}


def codes(a, stops=0.):
    """Linear light as display values, not rounded."""
    v = np.clip(np.asarray(a, 'f4') * 2**stops, 0, 1)
    return np.where(v < .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9)**(1 / 2.4) - .055).astype('f4') * 255


def run(angle, n=9):
    """A straight run of n steps along the angle, as a kernel of single px (nearest), summing to 1."""
    r = n // 2
    k = np.zeros((n, n), 'f4')
    c, s = np.cos(np.deg2rad(angle)), np.sin(np.deg2rad(angle))
    big = max(abs(c), abs(s))
    for t in range(-r, r + 1):
        k[int(round(r + t * s / big)), int(round(r + t * c / big))] = 1
    return k / k.sum()


RUNS = {m: [run(a) for a in v] for m, v in ANGLES.items()}


def spread(m):
    """The usual size of |m| round each px: medians of blocks of 16, then of 5 x 5 blocks, over 0.6745."""
    h, w = m.shape
    H, W = -(-h // 16) * 16, -(-w // 16) * 16
    p = np.pad(np.abs(m), ((0, H - h), (0, W - w)), mode='reflect')
    b = np.median(p.reshape(H // 16, 16, W // 16, 16).swapaxes(1, 2).reshape(H // 16, W // 16, 256), 2).astype('f4')
    b = cv2.medianBlur(np.ascontiguousarray(b), 5) if min(b.shape) > 5 else b
    return cv2.resize(b, (W, H), interpolation=cv2.INTER_LINEAR)[:h, :w] / .6745


def second(v, axis):
    k = np.array([[-.25, .5, -.25]], 'f4')
    return cv2.filter2D(v, -1, k if axis == 1 else k.T, borderType=cv2.BORDER_REFLECT_101)


def modes(v, x0=0, y0=0):
    """dx, dy, dc of one channel, with the signs of the master's own lattice."""
    h, w = v.shape
    sx = (1 - 2 * ((np.arange(w) + x0) & 1)).astype('f4')[None]
    sy = (1 - 2 * ((np.arange(h) + y0) & 1)).astype('f4')[:, None]
    a, b = second(v, 1), second(v, 0)
    return {'dx': a * sx, 'dy': b * sy, 'dc': second(a, 0) * sx * sy}


def zipper(a, x0=0, y0=0, least=4., phase=.75, noise=5., most=7):
    """The excess map (0 = not flagged), and for each px the strongest channel (0 R 1 G 2 B 3 grey) and mode."""
    h, w = a.shape[:2]
    best = np.zeros((h, w), 'f4')
    what = np.zeros((h, w), 'u1')
    grey = a @ np.array([.2126, .7152, .0722], 'f4')
    for c, v in enumerate((a[..., 0], a[..., 1], a[..., 2], grey)):
        v = np.ascontiguousarray(v)
        for m, (name, d) in enumerate(modes(v, x0, y0).items()):
            size = np.abs(d)
            up_, down = (d >= .5 * least).astype('f4'), (d <= -.5 * least).astype('f4')
            for k in RUNS[name]:
                q = np.abs(cv2.filter2D(d, -1, k))
                if q.max() < least:
                    continue
                ok = (q >= least) & (q >= phase * cv2.filter2D(size, -1, k))
                ok &= np.maximum(cv2.filter2D(up_, -1, k), cv2.filter2D(down, -1, k)) * 9 >= most - .01
                if not ok.any():
                    continue
                ok &= q >= noise * spread(q)
                e = np.where(ok, q - least + 1e-3, 0)
                up = e > best
                best[up] = e[up]
                what[up] = c * 3 + m
    return best, what


def fine(v, s=4.):
    return v - cv2.GaussianBlur(v, (0, 0), s)


def oneway(g, window=3.):
    """How far the structure round each px has one direction (0 to 1), and the direction across it."""
    d = np.array([[-.5, 0, .5]], 'f4')
    gx, gy = cv2.filter2D(g, -1, d), cv2.filter2D(g, -1, d.T)
    G = lambda u: cv2.GaussianBlur(u, (0, 0), window)
    xx, yy, xy = G(gx * gx), G(gy * gy), G(gx * gy)
    return np.sqrt((xx - yy)**2 + 4 * xy * xy) / np.maximum(xx + yy, 1e-6), .5 * np.arctan2(2 * xy, xx - yy)


STEPS = [i / 4 for i in range(-12, 13)]


def register(a, window=3., like=.85):
    """Shift of red and of blue against green across the line, px (NaN where not trusted), the direction across, and
    green's fine rms. The shift with the best normalised correlation, tried in steps of a quarter px."""
    r, g, b = (fine(np.ascontiguousarray(a[..., c])) for c in range(3))
    G = lambda u: cv2.GaussianBlur(u, (0, 0), window)
    one, th = oneway(g, window)
    gg = G(g * g)
    h, w = g.shape
    X, Y = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4'))
    c, s = np.cos(th).astype('f4'), np.sin(th).astype('f4')
    best = [np.full((h, w), -1, 'f4') for _ in 'rb']
    at0 = [None, None]
    where = [np.zeros((h, w), 'f4') for _ in 'rb']
    power = [np.sqrt(np.maximum(G(u * u), 1e-3)) for u in (r, b)]
    for t in STEPS:
        # one direction for a whole window: green moved by t along the direction of the window's middle
        m = cv2.remap(g, X - t * c, Y - t * s, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
        mm = np.sqrt(np.maximum(G(m * m), 1e-3))
        for i, u in enumerate((r, b)):
            q = G(u * m) / (power[i] * mm)
            if t == 0:
                at0[i] = q
            up = q > best[i]
            best[i][up] = q[up]
            where[i][up] = t
    out = []
    for i in range(2):
        ok = (best[i] >= like) & (one >= .5) & (gg >= 16) & (power[i] >= 2) & (np.abs(where[i]) < 2.9)
        out.append(np.where(ok, np.where(best[i] - at0[i] < .005, 0, where[i]), np.nan).astype('f4'))
    return out[0], out[1], c, s, np.sqrt(gg)


def places(score, near=6, least=1):
    """Places of a score map: [(sum, x, y, px, x0, y0, w, h)], px within `near` of each other together."""
    on = (score > 0).astype('u1')
    if not on.any():
        return []
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (near + 1, near + 1))
    n, lab, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(on, k), connectivity=8)
    y, x = np.nonzero(on)
    l, v = lab[y, x], score[y, x]
    tot = np.bincount(l, v, n)
    cnt = np.bincount(l, minlength=n)
    X, Y = np.bincount(l, v * x, n), np.bincount(l, v * y, n)
    return sorted(((tot[i], X[i] / tot[i], Y[i] / tot[i], int(cnt[i]), *map(int, st[i, :4]))
                   for i in range(1, n) if cnt[i] >= least), reverse=True)


def ridges(g, s=1.2):
    """Strength of bright lines (codes, about the line's height) and the angle of their normal."""
    v = cv2.GaussianBlur(g, (0, 0), s)
    k = np.array([[1, -2, 1]], 'f4')
    xx, yy = cv2.filter2D(v, -1, k), cv2.filter2D(v, -1, k.T)
    d = np.array([[-.5, 0, .5]], 'f4')
    xy = cv2.filter2D(cv2.filter2D(v, -1, d), -1, d.T)
    q = np.sqrt((xx - yy)**2 + 4 * xy * xy)
    low = .5 * (xx + yy - q)
    th = .5 * np.arctan2(-2 * xy, yy - xx)                    # normal of the most negative curvature
    return np.maximum(-low, 0) * 3 * s * s, th


def twins(merge, shot, least=6.):
    """Score map: px on a line of the merge with a second line beside it that the single shot has not."""
    A, th = ridges(merge)
    B, _ = ridges(shot)
    h, w = A.shape
    c, s = np.cos(th).astype('f4'), np.sin(th).astype('f4')
    X, Y = np.meshgrid(np.arange(w, dtype='f4'), np.arange(h, dtype='f4'))
    at = lambda M, t: cv2.remap(M, X + t * c, Y + t * s, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    top = (A >= least) & (A >= at(A, 1.)) & (A >= at(A, -1.))
    near = lambda M, t: np.maximum.reduce([at(M, t + e) for e in (-1.5, -.75, 0, .75, 1.5)])
    B0 = near(B, 0.)
    top &= B0 >= .5 * least
    out = np.zeros((h, w), 'f4')
    c2, s2 = np.cos(2 * th).astype('f4'), np.sin(2 * th).astype('f4')
    for t in (*range(3, 9), *range(-8, -2)):
        v = at(A, float(t))
        ok = top & (v >= .5 * A) & (v >= at(A, t + 1.)) & (v >= at(A, t - 1.))
        ok &= at(c2, float(t)) * c2 + at(s2, float(t)) * s2 >= np.cos(np.deg2rad(50))
        ok &= near(B, float(t)) < .35 * B0
        out = np.maximum(out, np.where(ok, v, 0))
    return out


LAGS = {'dx': ((7, 0), (9, 0), (7, 7), (7, -7), (7, 3), (7, -3)), 'dy': ((0, 7), (0, 9), (7, 7), (-7, 7), (3, 7), (-3, 7)),
        'dc': ((7, 0), (9, 0), (0, 7), (0, 9))}


def locked(a, x0=0, y0=0, s=5.):
    """How far an alternation keeps one phase of the lattice at 7 to 9 px: for each mode of each colour, the mean
    over the lags of d(p) d(p + lag), its root with its sign (codes), and its share of the mean of d d. A structure that
    keeps its shape along any of these lags gives a NEGATIVE figure, noise gives both signs alike, a pattern locked to
    the lattice a positive one: so the count of negative places is the count of false ones to expect.
    Returns the largest root (codes) over colour and mode where its share is over .3, the same for the negative side,
    and which."""
    h, w = a.shape[:2]
    up, down, what = np.zeros((h, w), 'f4'), np.zeros((h, w), 'f4'), np.zeros((h, w), 'u1')
    for c in range(3):
        for m, (name, d) in enumerate(modes(np.ascontiguousarray(a[..., c]), x0, y0).items()):
            d = np.clip(d, -30, 30)
            all_ = cv2.GaussianBlur(d * d, (0, 0), s)
            q = np.zeros((h, w), 'f4')
            for lx, ly in LAGS[name]:
                q += d * np.roll(d, (ly, lx), (0, 1)) + d * np.roll(d, (-ly, -lx), (0, 1))
            q = cv2.GaussianBlur(q / (2 * len(LAGS[name])), (0, 0), s)
            r = np.where(np.abs(q) > .3 * all_, np.sign(q) * np.sqrt(np.abs(q)), 0)
            t = r > up
            what[t] = c * 3 + m
            up = np.maximum(up, r)
            down = np.maximum(down, -r)
    return up, down, what

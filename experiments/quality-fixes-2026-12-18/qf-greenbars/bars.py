"""bars.py: green bars one px wide inside blue, violet or white light, in a finished picture (sRGB numbers, 8 or 16 bits).

Greenness is green less the mean of red and blue: white and grey have 0, violet less, green and sea green more. A px is of a bar where its
greenness is `GROW` steps of 255 more than that of both neighbours across the bar, which is half or more of what it stands over the two px beyond them (so the crest of a wider hair is none, nor a grid of two px); where
both neighbours are light (128 or more) and no greener than blue. A bar is a run of such px that touch, 3 to 40 px long, with one px at least that is green itself, `GREEN` steps or more, and stands out by `SEED`.
What is shorter is a dot and counted apart; what is longer is called a hair.
Fooled: a bar of sea green or cyan in white light counts too, for the eye sees it as the same fault. A real green hair or edge one px wide over a violet light is called a bar. Bars two px wide, two bars two px apart, and bars beside dark
or green light are not seen."""
import cv2, numpy as np
SEED, GROW, GREEN, LIGHT, SHORT, LONG = 20., 10., 8., 128., 3, 40


def marks(a, seed=SEED, grow=GROW):
    """a: [y, x, 3], 8 or 16 bits. Two maps of how far the green stands out (0 where it is no bar px): upright bars, level bars; and the greenness."""
    v = a.astype(np.float32) / (257 if a.dtype == np.uint16 else 1); e = v[..., 1] - (v[..., 0] + v[..., 2]) / 2
    ok = (v.max(-1) >= LIGHT) & (v[..., 2] >= v[..., 1]); out = []
    for ax in (1, 0):
        s = lambda t, k: np.roll(t, k, ax)
        c = e - np.maximum(s(e, 1), s(e, -1)); far = e - np.maximum(s(e, 2), s(e, -2)); q = (c >= grow) & (c >= far / 2) & (far >= grow) & s(ok, 1) & s(ok, -1)
        for i in (0, 1, -1, -2): q[(slice(None), i) if ax else i] = False
        out.append(np.where(q, c, 0))
    return out, e


def find(a, x0=0, y0=0, seed=SEED, grow=GROW, whole=False):
    """The bars as (x, y of the strongest px, length, across, strength, up or level, its px). whole: dots and hairs too, by a word at the end."""
    m, e = marks(a, seed, grow); out = []
    for c, way in zip(m, ('upright', 'level')):
        n, lab, st, _ = cv2.connectedComponentsWithStats((c > 0).astype(np.uint8), connectivity=8)
        if n < 2: continue
        ys, xs = np.nonzero(lab); k = np.argsort(lab[ys, xs], kind='stable'); ys, xs = ys[k], xs[k]; ends = np.cumsum(np.bincount(lab[ys, xs], minlength=n)[1:])
        for i, (lo, hi) in enumerate(zip(np.r_[0, ends[:-1]], ends), 1):
            y, x = ys[lo:hi], xs[lo:hi]; s = c[y, x]; long = int(st[i, 3 if way == 'upright' else 2]); g = (e[y, x] >= GREEN) & (s >= seed)
            if not g.any(): continue
            j = np.argmax(np.where(g, s, 0)); kind = 'dot' if long < SHORT else 'hair' if long > LONG else 'bar'
            if kind == 'bar' or whole: out.append(dict(x=int(x[j]) + x0, y=int(y[j]) + y0, long=long, strength=round(float(s[j]), 1), way=way, kind=kind, px=[(int(p) + x0, int(q) + y0) for p, q in zip(x, y)]))
    return out


def count(read, h, step=512, pad=48, **k):
    """A whole picture in strips: read(y0, y1) gives its rows. A bar belongs to the strip that holds its strongest px."""
    out = []
    for y in range(0, h, step):
        t = max(y - pad, 0); out += [b for b in find(np.asarray(read(t, min(y + step + pad, h))), 0, t, **k) if y <= b['y'] < y + step]
    return sorted(out, key=lambda b: -b['strength'])

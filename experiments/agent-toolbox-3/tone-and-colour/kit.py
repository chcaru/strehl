"""The primitives of the note, in numpy, for trying on masters. Light is linear BT.709, 1 = sensor white, as the master holds it.

    sieve(n, sizes)          light divided by the size of what is lit; the parts are never negative and add up exactly
    level(n, w, size)        how bright a part is: the mean log light within `size`, inside the mask w
    Medium                   what a picture is shown on
    develop(p, h, medium)    the picture program: handles h -> linear light in the medium, 1 = its white
    solve(parts, aims, ...)  handles from statements about the finished picture, with what stopped each statement
"""
from dataclasses import dataclass

import cv2
import numpy as np
from scipy.optimize import minimize

cv2.setNumThreads(1)
LUMA = np.array([.2126, .7152, .0722], np.float32)
G_E, READ_DN, RANGE_DN = .4040, 1.334, 14848.   # profile.rs ILCE-7CR at ISO 100: DN per electron, dark sigma; white - black


def lum(v):
    return v @ LUMA


def enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= .0031308, x * 12.92, 1.055 * x ** (1 / 2.4) - .055)


def lightness(y):
    """CIE L*, carried on above the white for HDR."""
    y = np.maximum(y, 0)
    return np.where(y > .008856, 116 * np.cbrt(y) - 16, 903.3 * y)


# --- light by size ----------------------------------------------------------------------------------------------------

def _disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def _open(x, r):
    """Opening by reconstruction: bright things that hold no disc of radius r go, all others keep their exact shape."""
    m, k = cv2.erode(x, _disc(r)), np.ones((3, 3), np.uint8)
    for i in range(60 * r):
        q = np.minimum(cv2.dilate(m, k), x)
        if i % 8 == 7 and np.array_equal(q, m):
            break
        m = q
    return m


def blur(x, s):
    return cv2.GaussianBlur(x, (0, 0), float(s), borderType=cv2.BORDER_REPLICATE)


def level(n, w, size):
    return blur(np.log2(n + 2e-5) * w, size) / np.maximum(blur(w, size), 1e-4)


def level_edges(x, w, size, eps):
    """The same level, but a step of the light larger than about sqrt(eps) stops stays where it is (guided filter, He and others)."""
    k = (2 * size + 1, 2 * size + 1)
    box = lambda a: cv2.blur(a, k, borderType=cv2.BORDER_REPLICATE)
    W = np.maximum(box(w), 1e-3)
    m = box(x * w) / W
    v = np.maximum(box(x * x * w) / W - m * m, 0)
    a = v / (v + eps)
    b = m - a * m
    return box(a * w) / W * x + box(b * w) / W


def sieve(n, sizes, w):
    """[light of things under sizes[0], ..., the rest]. Each part is smoothed below the one before, so no edge is drawn."""
    parts, x = [], n
    for r in sizes:
        o = np.minimum(np.exp2(level(_open(x, r), w, max(1, r * .6))), x)
        parts.append(x - o)
        x = o
    return parts + [x]


# --- what it is shown on ----------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class Medium:
    name: str
    peak: float = 1.        # brightest light over its white
    black: float = 0.       # light of its black over its white (paper, room light on a screen)
    average: float = 14.    # master pixels in one of its pixels


WEB, FULL = Medium('Web', average=14.), Medium('100 %', average=1.)
HDR = Medium('HDR', peak=1000 / 203, average=1.)
MATTE = Medium('matte paper', black=.022, average=1.)


def sigma(y, medium, planes=1.):
    """Noise of the luminance y in this medium, from the injected model: green dominates and has two of the four shots."""
    dn = np.maximum(y, 0) * RANGE_DN
    return np.sqrt((G_E * dn + READ_DN ** 2) / (1.6 * planes * medium.average)) / RANGE_DN


# --- the picture program ----------------------------------------------------------------------------------------------

def shoulder(m, peak, k, reach, top=8.):
    """Light of any size into 0..peak, always rising: straight to k, then a soft bend, with a share that goes on by the stop."""
    m = m / peak
    x = np.maximum(m - k, 0) / (1 - k)
    far = np.minimum(np.log2(np.maximum(m / k, 1)) / top, 1)
    return peak * np.where(m > k, k + (1 - k) * ((1 - reach) * (1 - np.exp(-x)) + reach * far), m)


HANDLES = dict(lift=0., form=1., roof=1., contrast=1., glints=1., dust=1., knee=.45, reach=.4, white=.5, depth=1.)
ROOF = 2.5       # stops over the median part from which a part counts as a mirror


def develop(p, h, medium):
    """p: rgb (.., 3), small (of which fine), body, B (level of the body at the size of a part), mid (its median). One place at a time from here on.

    One gain a place, the same for its three channels, so no hue is made here; only `white` and `depth` touch colour."""
    n = p['small'] + p['body']
    b = p['B'] - p['mid']
    over = .5 * (b - ROOF + np.sqrt((b - ROOF) ** 2 + .25))
    g = h['lift'] + (h['form'] - 1) * (b - over) + (h['roof'] - 1) * over    # parts: brighter, flatter, mirrors nearer the rest
    g = g + (h['contrast'] - 1) * (np.log2(p['body'] + 2e-5) - p['B'])       # structure inside a part
    away = np.clip(1 - over / 3, 0, 1) / np.maximum(n, 1e-9)                 # light by size is steered on the skin, not in mirrors
    m = n * np.exp2(g) * (1 + ((h['glints'] - 1) * (p['small'] - p['fine']) + (h['dust'] - 1) * p['fine']) * away)
    out = shoulder(m, medium.peak, h['knee'], h['reach'])
    rgb = p['rgb'] / np.maximum(n, 1e-9)[..., None]                          # the colour, 1 = its largest channel
    if h['depth'] != 1:
        y = lum(rgb)[..., None]
        rgb = np.maximum(y + (rgb - y) * h['depth'], 0)
        rgb = rgb / np.maximum(rgb.max(-1, keepdims=True), 1e-9)
    t = np.clip((np.log2(np.maximum(m / medium.peak, 1e-6)) - h['white']) / 3, 0, 1)
    rgb = rgb + (1 - rgb) * (.92 * t * t * (3 - 2 * t))[..., None]           # far over the white, light instead of colour
    return rgb * out[..., None] * p['alpha'][..., None]


def parts(rgb, alpha, sizes=(3, 10), part=40, mask=None):
    w = (alpha > .5).astype(np.float32) if mask is None else mask.astype(np.float32)
    rgb = np.maximum(rgb, 0)
    n = rgb.max(-1)
    s = sieve(n, sizes, w)
    B = level_edges(np.log2(s[-1] + 2e-5), w, part, 1.)
    return dict(rgb=rgb, small=sum(s[:-1]), fine=s[0], body=s[-1], B=B, mid=float(np.median(B[w > 0])), alpha=alpha, w=w)


def sample(p, k=9000, seed=1):
    i = np.random.default_rng(seed).choice(np.flatnonzero((p['w'] > 0) & (p['alpha'] > .98)), k)
    q = {a: (v.reshape(-1, 3)[i] if v.ndim == 3 else v.reshape(-1)[i]) for a, v in p.items() if isinstance(v, np.ndarray)}
    return dict(q, mid=p['mid'])


# --- statements and the solve -----------------------------------------------------------------------------------------

def masks(p):
    b = p['B'] - p['mid']
    glint = p['small'] > 3 * p['body']
    m = dict(animal=np.ones(b.shape, bool), glints=glint & (b < ROOF), mirrors=b > ROOF, blaze=b > 6, skin=~glint & (b < ROOF))
    return {**m, **p.get('masks', {})}


def read(p, h, medium, aims):
    """What a statement (mask, measure) reads in a sampled picture."""
    y = lum(develop(p, h, medium))
    seen = lambda y: lightness((y + medium.black) / (1 + medium.black))       # with the light its black sends back
    L, m, r, noise = seen(y), masks(p), {}, None
    for w, k in aims:
        i = m[w]
        if i.sum() < 20:
            r[w, k] = np.nan
        elif k == 'noise':                                                   # in L*: what one sigma of the capture becomes
            if noise is None:
                e = .02
                q = dict(p, rgb=p['rgb'] * (1 + e), small=p['small'] * (1 + e), fine=p['fine'] * (1 + e), body=p['body'] * (1 + e))
                y0 = lum(p['rgb'])
                noise = np.abs(seen(lum(develop(q, h, medium))) - L) / e * sigma(y0, medium) / np.maximum(y0, 1e-7)
            r[w, k] = float(np.percentile(noise[i], 90))
        elif k == 'burnt':                                                   # per cent of the place that is nearly white
            r[w, k] = float(100 * np.mean(y[i] > .85 * medium.peak))
        elif k == 'spread':
            r[w, k] = float(np.subtract(*np.percentile(L[i], [90, 10])))
        else:                                                                # 'q50': a percentile of lightness
            r[w, k] = float(np.percentile(L[i], float(k[1:])))
    return r


SCALE = dict(lift=3., form=.4, roof=.5, contrast=.3, glints=1., dust=.5, knee=.2, reach=.3, white=2., depth=.3)
BOX = dict(lift=(-4, 14), form=(.35, 1.2), roof=(.1, 1.2), contrast=(.7, 1.5), glints=(.2, 4), dust=(0, 2), knee=(.2, .8),
           reach=(.1, .9), white=(-1, 4), depth=(.6, 1.6))


def solve(p, aims, medium, start=None, free=('lift', 'form', 'roof', 'contrast', 'glints'), change=1.5, first=(), price=False):
    """aims: (mask, measure) -> (low, high); those in `first` win a conflict. The least change of the handles that makes them true, or as nearly true as can be."""
    h0 = dict(HANDLES, **(start or {}))
    s = p if p['rgb'].ndim == 2 else sample(p)

    def h_of(x):
        return dict(h0, **{k: float(np.clip(h0[k] + v * SCALE[k], *BOX[k])) for k, v in zip(free, x)})

    def cost(x, aims=aims):
        r = read(s, h_of(x), medium, aims)
        c = sum((25 if k in first else 1) * (max(lo - r[k], 0) + max(r[k] - hi, 0)) ** 2 for k, (lo, hi) in aims.items() if r[k] == r[k])
        return c + float(np.sum((change * np.asarray(x)[1:]) ** 2))            # exposure is free, all else is change

    def run(aims, x0=None):
        if x0 is None:
            x0 = np.zeros(len(free))
            x0[0] = min((cost(np.r_[v / SCALE['lift'], x0[1:]], aims), v / SCALE['lift']) for v in np.arange(-3, 13, .5))[1]
        f = lambda x: cost(x, aims)
        for _ in range(2):
            x0 = minimize(f, x0, method='Nelder-Mead', options=dict(maxiter=300, xatol=.003, fatol=.001, initial_simplex=np.vstack(
                [x0, x0 + np.eye(len(x0)) * .3]))).x
        return x0
    x = run(aims)
    out = h_of(x), read(s, h_of(x), medium, aims)
    if not price:
        return out
    # what each statement costs the others: the body's gain in lightness when that one statement is dropped
    cost_of = {}
    for k in aims:
        rest = {a: v for a, v in aims.items() if a != k}
        r = read(s, h_of(run(rest, x)), medium, aims)
        cost_of[k] = {a: round(r[a] - out[1][a], 2) for a in aims if a != k and abs(r[a] - out[1][a]) > .5}
    return out + (cost_of,)


def settle(v, medium=FULL, planes=1., r=3):
    """Structure held to the measured noise: what a small neighbourhood varies more than its noise stays, the rest goes to the mean.

    Works on the captured light before any gain, so the tone that follows cannot make noise visible as texture."""
    y = lum(v)
    k = (2 * r + 1, 2 * r + 1)
    m, m3 = cv2.blur(y, k), cv2.blur(v, k)
    var = np.maximum(cv2.blur(y * y, k) - m * m, 0)
    keep = np.maximum(1 - sigma(m, medium, planes) ** 2 / np.maximum(var, 1e-16), 0)
    keep = cv2.blur(keep, k)[..., None]
    return m3 + (v - m3) * keep, keep[..., 0]

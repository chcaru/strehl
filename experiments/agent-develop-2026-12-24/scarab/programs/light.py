"""light.py: the picture's own arithmetic, for any window of the upright master, at full size or at a third of it.

Light is parted by size: wide (~90 px), middle (~10 px), fine. Wide differences are pressed, the rest is kept or lifted a
little, and one curve that always rises turns stops into lightness. Colour is eased into sRGB before it is scaled, so gold
keeps its orange, lemon and green grains instead of clipping to one yellow.
"""
import numpy as np, cv2, os
from concurrent.futures import ThreadPoolExecutor
cv2.setNumThreads(1)
from place import D
EPS = .0004
VEIL = np.array([0, .0004, .0009], np.float32)

P0 = dict(ev=2.3, press=.6, pivot=np.log2(.03), mid=.9, fine=1.05, wide=90., roll=2.2, top=.965, toe=.0010,
          knee=.85, chroma=1.0, pale=.7, white0=.92, white=.15, relief=.07, rsize=3., quiet=.0035, gold=0., gleam=0., mask=None)


def norm(v):
    """one number for 'how bright' that is fair to pure blue and to pure gold"""
    p = np.maximum(v, 0); return .7 * p.max(-1) + .1 * p.sum(-1)


def smooth(x, a, b):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def blur(x, s):
    f = 1
    while s / f > 10: f *= 2
    if f == 1: return cv2.GaussianBlur(x, (0, 0), s)
    h, w = x.shape[:2]; y = cv2.resize(x, (max(1, w // f), max(1, h // f)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(y, (0, 0), s / f), (w, h), interpolation=cv2.INTER_CUBIC)


def nblur(x, a, s): return blur(x * a, s) / np.maximum(blur(a, s), 1e-3)


class Master:
    """third=True: the whole at a third for judging the tone. Otherwise the full size, read window by window."""
    def __init__(s, third=False, light=None):
        s.K = 1 / 3 if third else 1.
        s.v = np.load(D + ('up3.npy' if third else light or 'up.npy'), mmap_mode='r')
        a = np.load(D + 'alpha.npy', mmap_mode='r')
        s.a = cv2.resize(np.asarray(a), (s.v.shape[1], s.v.shape[0]), interpolation=cv2.INTER_AREA) if third else a
        s.H, s.W = s.v.shape[:2]; s.fields = {}

    def coarse(s, wide):
        """the wide level: mean of log light over the animal alone, on a grid of 8 full-size px, once for all windows"""
        f = D + 'wide-%g.npy' % wide
        if not os.path.exists(f):
            m = np.load(D + 'up.npy', mmap_mode='r'); al = np.load(D + 'alpha.npy', mmap_mode='r'); H, W = al.shape
            n = np.zeros((H // 8, W // 8), np.float32); d = n.copy()
            for y in range(0, H, 512):
                a = np.asarray(al[y:y + 512], np.float32) / 255; e = np.log2(norm(np.asarray(m[y:y + 512]) - VEIL) + EPS) * a
                q = lambda x: x.reshape(a.shape[0] // 8, 8, W // 8, 8).mean((1, 3))
                n[y // 8:y // 8 + a.shape[0] // 8] = q(e); d[y // 8:y // 8 + a.shape[0] // 8] = q(a)
            I = n / np.maximum(d, 1e-3); g = lambda x, sg: cv2.GaussianBlur(x, (0, 0), sg) / np.maximum(cv2.GaussianBlur(d, (0, 0), sg), 1e-3)
            sg = wide / 8; mu = g(n, sg); var = np.maximum(g(I * I * d, sg) - mu * mu, 0)
            k = var / (var + 2.5)                                  # follows an edge between a leg and the body, not the net
            np.save(f, g(((1 - k) * mu + k * g(n, 2.5)) * d, 2.5).astype(np.float32))
        return np.load(f)

    def window(s, y0, y1, x0, x1, p, gain=None):
        """-> coded sRGB 0..1, float. gain: function(rows, columns in full-size px) -> stops"""
        K = s.K; M = int(40 * K) + 2; Y0, Y1, X0, X1 = max(y0 - M, 0), min(y1 + M, s.H), max(x0 - M, 0), min(x1 + M, s.W)
        a = np.asarray(s.a[Y0:Y1, X0:X1], np.float32) / 255
        if a.max() < .004: return np.zeros((y1 - y0, x1 - x0, 3), np.float32)
        v = np.asarray(s.v[Y0:Y1, X0:X1]) - VEIL
        w8 = s.fields.setdefault(p['wide'], s.coarse(p['wide']))
        yy = ((np.arange(Y0, Y1) + .5) / K - 4) / 8; xx = ((np.arange(X0, X1) + .5) / K - 4) / 8
        up = lambda f: cv2.remap(f, np.repeat(xx[None].astype(np.float32), len(yy), 0), np.repeat(yy[:, None].astype(np.float32), len(xx), 1), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        base = up(w8)
        N = norm(v); aw = np.maximum(a, 1e-3)
        # the finest grain where the light is near its own noise: softened (mesh of two pixels, sensor noise)
        if p['quiet'] and K == 1:
            q = 1 - smooth(cv2.GaussianBlur(N, (0, 0), 3), p['quiet'] * .5, p['quiet'] * 2)
            v = v + (cv2.GaussianBlur(v, (0, 0), 1.1) - v) * (q * .8)[..., None]; N = norm(v)
        E = np.log2(N + EPS); mid = nblur(E, aw, 10 * K)
        x = p['pivot'] + p['press'] * (base - p['pivot']) + p['mid'] * (mid - base) + p['fine'] * (E - mid) + p['ev']
        mx = cv2.GaussianBlur(np.maximum(v.max(-1), 0), (0, 0), 2.5 * K); mn = cv2.GaussianBlur(np.maximum(v.min(-1), 0), (0, 0), 2.5 * K)
        colourless = smooth(mn / (mx + 1e-5), .22, .55)
        if p['pale']: x = x - p['pale'] * colourless * smooth(mid - base, -.5, 1.5)
        if gain is not None:
            G = gain((np.arange(Y0, Y1) + .5) / K, (np.arange(X0, X1) + .5) / K)
            x = x + G
        t = np.exp2(x); t = t * t / (t + p['toe']); c = np.cbrt(t)
        L = c / (1 + (c / p['top']) ** (2 * p['roll'])) ** (1 / (2 * p['roll']))
        if p['relief']:                                           # inside a flash the curve is nearly flat: its fine relief is laid back in lightness
            f = np.clip(E - nblur(E, aw, p['rsize'] * K), -1.5, 1.2)
            L = np.clip(L + p['relief'] * f * smooth(L, .55, .85) * smooth(nblur(L, aw, p['rsize'] * K), .5, .8), 0, 1)
        T = L ** 3
        # colour: distance of each channel from the strongest, eased under 1, so none falls below zero
        m = np.maximum(v.max(-1), 1e-6); d = (m[..., None] - v) / m[..., None] * p['chroma']
        k = p['knee']; o = np.maximum(d - k, 0) / (.998 - k); o2 = o * o; d = np.where(d > k, k + (.998 - k) * o / np.sqrt(np.sqrt(1 + o2 * o2)), d)
        r = 1 - d
        if p['gold']:                                             # lemon leans to gold: less green where red and green lead
            lem = smooth(r[..., 0], .55, .95) * smooth(r[..., 1], .45, .9) * (1 - smooth(r[..., 2], .3, .75)); r[..., 1] *= 1 - p['gold'] * lem
        n = .7 * r.max(-1) + .1 * r.sum(-1)
        y = r * (T / np.maximum(n, 1e-4))[..., None]
        # the hottest light pales a little, as metal does, and never passes white
        h = smooth(L, p['white0'], 1.)[..., None] * p['white']; y = y + (T[..., None] - y) * h
        top = y.max(-1, keepdims=True); s1 = np.where(top > .85, (.85 + .15 * (1 - np.exp(-(top - .85) / .15))) / np.maximum(top, 1e-6), 1); y = y * s1
        if p['gleam']:                                            # what a pure colour cannot carry in brightness it pays in paleness, as a flash on metal does; gold less
            lost = np.maximum(T - (.7 * y.max(-1) + .1 * y.sum(-1)), 0) * p['gleam'] * (1 - .7 * smooth(y[..., 0], .5, .9))
            lost = cv2.GaussianBlur(lost, (0, 0), 3 * K); y = y + (1 - y) * np.minimum(lost, .8)[..., None]
        o = np.where(y < .0031308, 12.92 * y, 1.055 * np.maximum(y, 1e-9) ** (1 / 2.4) - .055) * a[..., None]
        o[a < .02] = 0
        return np.clip(o, 0, 1)[y0 - Y0:y0 - Y0 + y1 - y0, x0 - X0:x0 - X0 + x1 - x0].astype(np.float32)

    def whole(s, p, gain=None, out=None, step=384):
        """the whole picture, 16 bit; four threads"""
        out = np.zeros((s.H, s.W, 3), np.uint16) if out is None else out
        s.fields.setdefault(p['wide'], s.coarse(p['wide']))

        def one(y): out[y:min(y + step, s.H)] = s.window(y, min(y + step, s.H), 0, s.W, p, gain) * 65535 + .5
        with ThreadPoolExecutor(4) as ex: list(ex.map(one, range(0, s.H, step)))
        return out


def show(im): return cv2.cvtColor((im * 255 + .5).astype(np.uint8) if im.dtype != np.uint16 else (im >> 8).astype(np.uint8), cv2.COLOR_RGB2BGR)







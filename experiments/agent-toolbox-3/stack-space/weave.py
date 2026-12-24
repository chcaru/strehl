"""Weave: a picture as a choice, for every place, scale and colour, of which planes give the light.

A program is a function (k, z, F) -> weight field of level k for plane z. Every program of one call shares one reading of the stack and
one pyramid a plane, so a sheet of ten looks costs little more than one. Weights are never negative and are divided by their sum, so a
weave is made of captured light only.

Fields F hold whatever the program needs, at each level's own size: F.surface('name', k).
"""
import cv2
import numpy as np

from columns import ROOT, dec, info

BANDS = 7
K5 = np.array([1, 4, 6, 4, 1], np.float32) / 16
GAIN, READ = .404, 1.334                             # the injected noise model: DN an electron, DN of read noise, one site one frame


def lap(v, bands=BANDS):
    out = []
    for _ in range(bands):
        d = cv2.pyrDown(v)
        out.append(v - cv2.pyrUp(d, dstsize=(v.shape[1], v.shape[0])))
        v = d
    return out + [v]


def gau(v, bands=BANDS):
    out = [v]
    for _ in range(bands):
        out.append(cv2.pyrDown(out[-1]))
    return out


def join(p):
    v = p[-1]
    for d in p[-2::-1]:
        v = d + cv2.pyrUp(v, dstsize=(d.shape[1], d.shape[0]))
    return v


smooth = lambda v: cv2.sepFilter2D(v, -1, K5, K5)      # noqa: E731


class Volume:
    def __init__(self, path, n, shape=(3168, 4752, 3)):
        self.f, self.n, self.shape = open(path, 'rb', buffering=0), n, shape

    def read(self, z, y, h, x=0, w=None):
        _, W, c = self.shape
        w = w or W
        self.f.seek((z * self.shape[0] + y) * W * c * 2)
        return np.fromfile(self.f, np.uint16, h * W * c).reshape(h, W, c)[:, x:x + w]


class Stack:
    def __init__(self, subject, rect=None, small=1):
        self.small = small
        self.q = info(subject)
        self.n = self.q['n']
        self.vol = Volume(ROOT / subject / 'half.u16', self.n)      # read in pieces: a mapping would count as this process's memory
        self.rect = rect or (0, 0, 4752, 3168)              # x, y, w, h in half-size pixels
        self.name = subject

    def plane(self, z):
        x, y, w, h = self.rect
        v = dec(self.vol.read(z, y, h, x, w))
        return cv2.resize(v, (w // self.small, h // self.small), interpolation=cv2.INTER_AREA) if self.small > 1 else v


class Fields:
    """Surfaces and masks at the picture's size; asked for at any level."""

    def __init__(self, **f):
        self.f = {k: gau(np.asarray(v, np.float32)) for k, v in f.items()}

    def __call__(self, name, k):
        return self.f[name][k]

    def add(self, name, v):
        self.f[name] = gau(np.asarray(v, np.float32))


def noise_gain(bands=BANDS, n=512):
    r = np.random.default_rng(1).standard_normal((n, n)).astype(np.float32)
    return [float((b ** 2).mean()) for b in lap(r)]


def weave(stack, programs, fields=None, planes=None, spill=None, say=False):
    """programs: name -> f(k, z, F). F.ev(k): this plane's evidence in noise units, pooled as the engine pools it; F.light(k): its light."""
    F = fields or Fields()
    beta = noise_gain()
    num, den, tot = {}, {}, {}
    for i, z in enumerate(planes if planes is not None else range(stack.n)):
        v = stack.plane(z)
        P = lap(v)
        lu = v[..., 1]
        L = [p[..., 1] for p in P]
        V = gau(np.maximum(lu, 0) * GAIN / 8 + READ ** 2 / 8)              # four shots, two greens, binned 2 x 2
        G = gau(lu)
        e, ev = None, []
        for k in range(BANDS):
            u = smooth(L[k] ** 2) / np.maximum(beta[k] * V[k], 1e-6)
            e = u if e is None else cv2.pyrDown(e) * 2 + u                  # finer levels count double, pooled down
            ev.append(e / (2 ** (k + 1) - 1))
        ev.append(cv2.pyrDown(ev[-1]))
        F.ev = lambda k: ev[k]
        F.light = lambda k: G[k]
        F.fine = lambda k: ev[0] if k == 0 else gau(ev[0], k)[k]
        for name, f in programs.items():
            if name not in num:
                num[name] = [np.zeros_like(p) for p in P]
                den[name] = [np.zeros(p.shape[:2], np.float32) for p in P]
            for k in range(BANDS + 1):
                w = f(k, z, F)
                if w is None:
                    continue
                if np.isscalar(w):
                    if w == 0:
                        continue
                    w = np.full(P[k].shape[:2], w, np.float32)
                num[name][k] += w[..., None] * P[k]
                den[name][k] += w
        if say and i % 20 == 0:
            print('plane', z, flush=True)
    return {a: join([n / np.maximum(d, 1e-30)[..., None] for n, d in zip(num[a], den[a])]) for a in num}


# ---- words for programs -----------------------------------------------------------------------------------------------------------
def fold(p=8.0, coarse=4.0):
    """What the product does, in short: evidence to a power, gentler where the detail is coarse; a plain mean where nothing is above noise."""
    def f(k, z, F):
        q = min(p, coarse * 1.4 ** (BANDS - 1 - min(k, BANDS - 1)))
        return np.exp(np.clip(q * np.log(np.maximum(F.ev(k) - 2, 1e-4) / 64), -60, 60)) + 1e-27
    return f


def take(surface, thick=1.0):
    """The plane at `surface` (a field in plane numbers, or a number), `thick` planes deep."""
    def f(k, z, F):
        s = F(surface, k) if isinstance(surface, str) else surface
        j = (z - s) / thick
        w = np.exp(-.5 * j * j)
        return w if np.isscalar(w) else w + 1e-20
    return f


def scales(*parts):
    """scales((3, a), (8, b)): program a on levels 0 to 2, b from level 3 up to 7."""
    def f(k, z, F):
        for top, g in parts:
            if k < top:
                return g(k, z, F)
        return parts[-1][1](k, z, F)
    return f


def near(surface, thick, prog):
    """Another program, held near a surface."""
    t = take(surface, thick)
    return lambda k, z, F: prog(k, z, F) * t(k, z, F)

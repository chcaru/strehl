"""A stack at film size, and what can be done with it many times a second.

Reel   every plane, placed by the engine's own warp map, on the grid of one view (upright, any crop, any size)
fold   the planes as one picture: soft selection by evidence on a Laplacian pyramid, with a shift that may grow
       with depth (a sheared stack is a view from the side) and a window of planes
Look   sensor light to the plate's look: one matrix and one curve, fitted once and then held for every frame
write  frames to a file a phone plays, plus the sheet of stills

Probe code; numpy, cv2, tifffile and the ffmpeg program.
"""
import json
import struct
import subprocess

import cv2
import numpy as np

cv2.setNumThreads(6)
G = 'G:/strehl-work/tb3-plate-and-motion/'
PW, PH = 2376, 1584                                  # proxy px: 4 sensor px, 2 merge px


def mul(a, b):
    return np.c_[a[:, :2] @ b[:, :2], a[:, :2] @ b[:, 2] + a[:, 2]]


def warpmap(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]
    out = {}
    for line in open(path, encoding='utf8'):
        q = line.split()
        if len(q) > 5 and q[1] == 'placed':
            out[int(q[0])] = [f(v) for v in q[2:6]]
    return out


class Reel:
    def __init__(self, name, maps, k, n, inverse, size, wb, black_left=0.):
        """`inverse`: 2 x 3, film px -> master px. Every plane is warped once, sensor px to film px."""
        self.n, self.size = n, size
        raw = np.memmap(G + name + '.f16', np.float16, 'r', shape=(n, PH, PW, 3))
        w = warpmap(maps)
        self.planes = np.empty((n, size[1], size[0], 3), np.float16)
        # master px -> merge px about the centre -> the reference's frame -> each plane's -> proxy px
        to_centre = np.array([[.5, 0, .25 - .5 - 2376 + .5], [0, .5, .25 - .5 - 1584 + .5]])
        for i in range(n):
            ar, ai, br, bi = w[i]
            P = np.array([[ar * k, -ai * k, br], [ai * k, ar * k, bi]])
            Q = np.array([[.5, 0, PW / 2 - .5], [0, .5, PH / 2 - .5]])
            M = mul(Q, mul(P, mul(to_centre, inverse)))
            s = np.sqrt(abs(np.linalg.det(M[:, :2])))
            p = np.array(raw[i], np.float32) * np.array(wb, np.float32) - black_left
            if s > 1.02:
                p = cv2.GaussianBlur(p, (0, 0), .42 * np.sqrt(s * s - 1))
            self.planes[i] = np.clip(cv2.warpAffine(p, M, size, flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP,
                                                    borderMode=cv2.BORDER_CONSTANT, borderValue=0), -6e4, 6e4) / 16
        self.scale = s

    def plane(self, p):
        """The light of one plane; between two planes, a mixture of the two."""
        p = min(max(p, 0), self.n - 1)
        a, t = int(p), p - int(p)
        v = self.planes[a].astype(np.float32)
        return v if t < 1e-3 else v * (1 - t) + self.planes[a + 1].astype(np.float32) * t


class Fold:
    """The running stack: planes go in one by one, and it can be looked at after any of them."""

    def __init__(self, levels=6, power=3., floor=2.):
        self.levels, self.power, self.floor = levels, power, floor
        self.num, self.den = None, None

    def add(self, img, weight=1.):
        lap, g = [], img
        for _ in range(self.levels):
            d = cv2.pyrDown(g)
            lap.append(g - cv2.pyrUp(d, dstsize=(g.shape[1], g.shape[0])))
            g = d
        if self.num is None:
            self.num = [np.zeros_like(v) for v in lap] + [np.zeros_like(g)]
            self.den = [np.full(v.shape[:2] + (1,), 1e-20, np.float32) for v in lap + [g]]
        for i, v in enumerate(lap):
            e = cv2.GaussianBlur((v * v).sum(2), (0, 0), 1.6) + self.floor ** 2 / 4 ** i
            w = (weight * (e * 1e-3) ** self.power)[..., None]
            self.num[i] += v * w
            self.den[i] += w
        w = cv2.resize(w[..., 0], g.shape[1::-1], interpolation=cv2.INTER_AREA)[..., None] + 1e-20
        self.num[-1] += g * w
        self.den[-1] += w

    def look(self):
        v = self.num[-1] / self.den[-1]
        for n, d in zip(self.num[-2::-1], self.den[-2::-1]):
            v = cv2.pyrUp(v, dstsize=(n.shape[1], n.shape[0])) + n / d
        return v


def fold(reel, shear=(0., 0.), about=None, planes=None, **kw):
    """`shear`: film px of shift for each plane away from `about`, which stays still."""
    f = Fold(**kw)
    about = reel.n / 2 if about is None else about
    for i in planes if planes is not None else range(reel.n):
        p = reel.planes[i].astype(np.float32)
        dx, dy = shear[0] * (i - about), shear[1] * (i - about)
        if dx or dy:
            p = cv2.warpAffine(p, np.array([[1, 0, dx], [0, 1, dy]], float), reel.size, flags=cv2.INTER_CUBIC,
                               borderMode=cv2.BORDER_REPLICATE)
        f.add(p)
    return f.look()


class Look:
    """A matrix and a curve that take one picture to another of the same view; then held for everything."""

    LUM = np.array([.2290, .6917, .0793], np.float32)

    def __init__(self, src, want):
        a, b = src[::3, ::3].reshape(-1, 3).astype(float), want[::3, ::3].reshape(-1, 3).astype(float)
        ok = (b.max(1) > .002) & (b.max(1) < .8) & (a.min(1) > 0)
        a, b = a[ok], b[ok]
        w = 1 / (b.max(1) + .01)
        A = np.linalg.lstsq(a * w[:, None], b * w[:, None], rcond=None)[0]
        for _ in range(8):
            r = np.abs(a @ A - b).mean(1) * w
            k = r < 2.5 * np.median(r)
            A = np.linalg.lstsq((a * w[:, None])[k], (b * w[:, None])[k], rcond=None)[0]
        self.A = A.astype(np.float32)
        q = np.r_[0, np.linspace(.02, .98, 60), .99, .995, .998, .9995, 1]
        la = np.maximum((src.reshape(-1, 3) @ self.A) @ self.LUM, 0)
        lb = np.maximum(want.reshape(-1, 3) @ self.LUM, 0)
        x, y = np.quantile(la, q), np.quantile(lb, q)
        keep = np.r_[True, np.diff(x) > 1e-7]
        self.x, self.y = np.r_[0, x[keep][1:], x[-1] * 8], np.r_[0, y[keep][1:], 1.2]

    def __call__(self, img, gain=1.):
        v = np.maximum(img.reshape(-1, 3) @ self.A * np.float32(gain), 0)
        l = v @ self.LUM
        g = np.interp(l, self.x, self.y).astype(np.float32) / np.maximum(l, 1e-7)
        return (v * g[:, None]).reshape(img.shape)


def encode8(v, seed=0):
    """Display code with a grain of dither under one code, so that dark sweeps do not band."""
    v = np.clip(v, 0, 1)
    e = np.where(v <= .0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - .055) * 255
    d = np.random.default_rng(seed).random(e.shape[:2] + (1,), np.float32)
    return np.where(e < .3, 0, np.floor(e + d)).clip(0, 255).astype(np.uint8)


P3_709 = np.array([[1.2249, -.2247, 0], [-.0420, 1.0419, 0], [-.0197, -.0786, 1.0979]], np.float32)


def write(path, frames, fps, size, crf=20, extra=()):
    """Frames of linear Display P3 to H.264, BT.709, 4:2:0, playable while it loads."""
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', '%dx%d' % size,
                          '-r', str(fps), '-i', '-', '-vf', 'scale=out_color_matrix=bt709:out_range=tv,format=yuv420p,setparams=color_primaries=bt709:color_trc=iec61966-2-1:colorspace=bt709',
                          '-c:v', 'libx264', '-preset', 'veryslow', '-refs', '4', '-level', '4.2', '-threads', '6', '-crf', str(crf), '-colorspace', 'bt709',
                          '-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-movflags', '+faststart', *extra,
                          path], stdin=subprocess.PIPE)
    stills = []
    for i, f in enumerate(frames):
        e = encode8(np.maximum(f @ P3_709.T, 0), i)
        p.stdin.write(e.tobytes())
        stills.append(e[::2, ::2])
    p.stdin.close()
    assert p.wait() == 0
    return stills


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)

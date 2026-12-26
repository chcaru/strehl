"""Saint Elmo: one photograph on black, and round it the electric field of a charged body with exactly
its outline. Every line ends on one point of the edge and carries the colour of the hair or claw there.

  python make.py --master P [--outline M] [--turn N] --out FOLDER
                 [--only close,print,whole] [--check] [--look 0,6.5]

close: the part of the animal with the most charge, for the phone. print: the same frame, 6,000 px
tall, one pixel for one pixel of the photograph if it has so many. whole: the whole animal, for the
phone. film: only when it is asked for; --look writes single frames of it, at these seconds.
P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, on black, the animal whole in the frame. M: a
picture, white where the animal is; without it the ground's own black is used, and that keeps more
hairs. --check sends blind motes at the animal and counts where they touch. Nothing is set by hand
for one animal. numpy, cv2 and PIL (scipy and tifffile when they are there). ffmpeg as a program
makes the film; without it the frames are left.
"""

import os

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_k, "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2

cv2.setNumThreads(4)
PANELS = 5000  # straight pieces of the outline, each with its own charge
SILVER = np.array([0.64, 0.70, 0.80])  # a line far away
REACH = 0.75  # how far the colour of a hair goes out along its line, in animals
LIGHT, LIFT, LEAST = 0.34, 1.35, 0.013  # light of a line: LIGHT x field ^ LIFT, never under LEAST
FULL = 0.5  # the most light that crowded lines give together
GROUND = 0.022  # skin is what is lighter than this share of white
FPS = 30
BT709 = "scale=out_color_matrix=bt709:out_range=tv,"
BT709 += "setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709"
WHOLE = (1080, 1920, 600, 0.58)  # wide, tall, lines round the whole animal, half width of a line
CLOSE = (1080, 1920, 1000, 0.58)
PRINT = (3375, 6000, 1500, 1.1)
DIM = 0.3  # a field under this is dark: 1 is the field of the whole charge one animal away
FRAME = (1.39, 1.47)  # height of the close view, in animals; inside this, as tall as the print
ENLARGED = 1.5  # skin that is enlarged more than this is owned up to
LINES = ("PHOTOGRAPH CAPTURED. FIELD COMPUTED FOR A", "FLAT, ENDLESS SHAPE, NOT THE ROUND ANIMAL.")


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((np.maximum(v, 0) + 0.055) / 1.055) ** 2.4)


def disp(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def smooth(v, a, b):
    v = np.clip((v - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


def read(path):
    if not path or not os.path.exists(path):
        lacks("a finished picture on black")
    e = os.path.splitext(path)[1].lower()
    if e == ".npy":
        return np.load(path, mmap_mode="r")
    if e in (".tif", ".tiff"):
        import tifffile

        try:
            return tifffile.memmap(path, mode="r")
        except ValueError:
            return tifffile.imread(path)
    a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
    if a is None:
        lacks("a picture that can be read")
    return a[..., 2::-1] if a.ndim == 3 else a


def animal(a, m):
    """white where the animal is, at the full size, with every hair; one piece, its rings closed"""
    fh, fw = a.shape[:2]
    if m is not None:
        m = np.asarray(m)
        m = m[..., 0] if m.ndim == 3 else m
        m = (m > (0 if m.max() <= 1 else m.max() / 2)).astype(np.uint8)
        m = cv2.resize(m, (fw, fh), interpolation=cv2.INTER_NEAREST)
    else:
        top = 65535.0 if a.dtype == np.uint16 else 255.0
        m = np.zeros((fh, fw), np.uint8)
        for y in range(0, fh, 512):
            m[y : y + 512] = np.asarray(a[y : y + 512, :, :3]).max(2) > top * GROUND
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (5, 5)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        lacks("an animal on a black ground, or its outline")
    c = max(cs, key=cv2.contourArea)
    if not 0.01 < cv2.contourArea(c) / m.size < 0.85:
        lacks("an animal on a black ground, or its outline")
    c = c[:, 0].astype(float)
    if ((c <= 1) | (c >= np.array([fw, fh]) - 2)).any(1).mean() > 0.03:
        lacks("an animal that is whole in the frame")
    return c


class Field:
    """the outline as a charged wire: the charge that makes it one even potential, solved piece by
    piece, and the field that it makes everywhere. Unit: 1 = the farthest point of the animal."""

    def __init__(s, q, n=PANELS, even=False):
        s.c = (q.min(0) + q.max(0)) / 2
        s.R = np.hypot(*(q - s.c).T).max()
        z = ((q[:, 0] - s.c[0]) - 1j * (q[:, 1] - s.c[1])) / s.R
        f = np.fft.fftfreq(len(z))
        z = np.fft.ifft(np.fft.fft(z) * np.exp(-2 * (np.pi * f * 2.0) ** 2))  # 2 px: no pixel stairs
        if (z * np.conj(np.roll(z, -1))).imag.sum() > 0:
            z = z[::-1]  # so that the outside lies to the right of the way
        zz = np.r_[z, z[:1]]
        d = np.r_[0, np.cumsum(abs(np.diff(zz)))]
        at = lambda u: np.interp(u, d, zz.real) + 1j * np.interp(u, d, zz.imag)
        u = np.linspace(0, d[-1], 2501)
        s.solve(at(u[:-1]))
        g = np.r_[0, np.cumsum(s.q + 0.8 / 2500)]  # more pieces where the charge sits
        s.solve(at(np.interp(np.linspace(0, g[-1], n + 1), g, u)[:-1]))
        s.table()

    def solve(s, z):
        n = len(z)
        e = np.roll(z, -1)
        h = abs(e - z)
        d = (e - z) / h
        mid = (z + e) / 2
        A = np.zeros((n + 1, n + 1), order="F")
        F = lambda x, y: 0.5 * x * np.log(x * x + y * y + 1e-300) - x + y * np.arctan2(x, y + 1e-300)
        for i in range(0, n, 500):
            w = (mid[i : i + 500, None] - z) * np.conj(d)
            x, y = w.real, abs(w.imag)
            A[i : i + 500, :n] = (F(x, y) - F(x - h, y)) / h
        A[:n, n] = -1
        A[n, :n] = 1
        r = np.zeros(n + 1)
        r[n] = 1
        try:
            from scipy.linalg import solve

            v = solve(A, r, overwrite_a=True, check_finite=False)
        except ImportError:
            v = np.linalg.solve(A, r)
        s.z, s.e, s.h, s.d, s.mid, s.q, s.v = z, e, h, d, mid, np.maximum(v[:n], 0), v[n]
        s.neg = float(-v[:n][v[:n] < 0].sum())
        s.q /= s.q.sum()

    def table(s, half=2.6, G=208, K=10):
        h = 2 * half / G
        g = -half + h * (np.arange(G) + 0.5)
        c = (g[None] + 1j * g[:, None]).ravel()
        T = np.zeros((G * G, K), complex)
        near = []
        for i in range(0, G * G, 2048):
            d = c[i : i + 2048, None] - s.mid
            far = abs(d) > 2.5 * h
            v = np.where(far, 1 / np.where(far, d, 1), 0)
            p = v * s.q
            for k in range(K):
                T[i : i + 2048, k] = (-1) ** k * p.sum(1)
                p *= v
            near += [np.nonzero(~r)[0] for r in far]
        s.half, s.G, s.T, s.cc = half, G, T, c
        s.nn = np.array([len(v) for v in near])
        s.near = np.zeros((G * G, s.nn.max()), np.int32)
        for i, v in enumerate(near):
            s.near[i, : len(v)] = v

    def slope(s, x):
        """field at x (its conjugate), and how far the outline is"""
        out = np.zeros(len(x), complex)
        dist = np.full(len(x), 1.0)
        h = 2 * s.half / s.G
        i = ((x.real + s.half) / h).astype(int)
        j = ((x.imag + s.half) / h).astype(int)
        off = (i < 0) | (j < 0) | (i >= s.G) | (j >= s.G)
        c = np.clip(j, 0, s.G - 1) * s.G + np.clip(i, 0, s.G - 1)
        e = x - s.cc[c]
        T = s.T[c]
        L = T[:, -1].copy()
        for k in range(T.shape[1] - 2, -1, -1):
            L = L * e + T[:, k]
        out = L
        o = np.argsort(s.nn[c], kind="stable")
        o = o[s.nn[c[o]] > 0]
        while len(o):
            m = s.nn[c[o[-1]]]
            b = o[-max(1, 400000 // m) :]
            o = o[: -len(b)]
            w = s.near[c[b], :m]
            ok = np.arange(m) < s.nn[c[b], None]
            d1 = x[b, None] - s.z[w]
            d2 = x[b, None] - s.e[w]
            v = np.log(d1 / d2) * np.conj(s.d[w]) / s.h[w] * s.q[w]
            out[b] += np.where(ok, v, 0).sum(1)
            t = np.clip((d1 * np.conj(s.d[w])).real, 0, s.h[w])
            dist[b] = np.where(ok, abs(d1 - t * s.d[w]), 9).min(1)
        k = np.nonzero(off)[0]
        for a in range(0, len(k), 500):
            out[k[a : a + 500]] = (s.q / (x[k[a : a + 500], None] - s.mid)).sum(1)
        return out, dist

    def lines(s, n, box, first=0.5):
        """n lines, each with one n-th of the charge, from the outline to the edge of the box"""
        g = np.r_[0, np.cumsum(s.q)]
        t = np.interp((np.arange(n) + first) / n, g, np.arange(len(s.q) + 1))
        i = np.minimum(t.astype(int), len(s.q) - 1)
        x = s.z[i] + s.d[i] * s.h[i] * (t - i) - 1j * s.d[i] * 0.3 / s.R
        s.foot_dir = -1j * s.d[i]
        live = np.arange(n)
        P = [[v] for v in x]
        E = [[] for _ in range(n)]
        u = lambda y: (lambda r: (np.conj(r[0]) / abs(r[0]), abs(r[0]), r[1]))(s.slope(y))
        for _ in range(4000):
            k1, m, d = u(x)
            for a, b in zip(live, m):
                E[a].append(b)
            st = np.clip(0.12 * d, 0.5 / s.R, 0.01)
            k2 = u(x + st / 2 * k1)[0]
            k3 = u(x + st * 0.75 * k2)[0]
            x = x + st * (2 * k1 + 3 * k2 + 4 * k3) / 9
            for a, b in zip(live, x):
                P[a].append(b)
            ok = (x.real > box[0]) & (x.real < box[1]) & (x.imag > box[2]) & (x.imag < box[3])
            x, live = x[ok], live[ok]
            if not len(x):
                break
        for p, q in zip(P, E):
            q.append(q[-1])
        return [np.array(p) for p in P], [np.array(q) for q in E]


def foot_colour(a, s, P, n):
    """the hue of the skin or hair on which each line ends"""
    top = 65535.0 if a.dtype == np.uint16 else 255.0
    C = np.zeros((n, 3))
    small = min(1, s.R / 4000)
    r = np.arange(1, 40, 3) * small
    for i, p in enumerate(P):
        d = s.foot_dir[i]
        z = p[0] - d * r[:, None] / s.R + 1j * d * np.arange(-6, 7, 3) * small / s.R
        x = np.clip(s.c[0] + z.real * s.R, 0, a.shape[1] - 1).astype(int).ravel()
        y = np.clip(s.c[1] - z.imag * s.R, 0, a.shape[0] - 1).astype(int).ravel()
        v = np.asarray(a[y.min() : y.max() + 1, x.min() : x.max() + 1, :3])
        v = lin(v[y - y.min(), x - x.min()] / top)
        w = v.max(1) * (v.max(1) - v.min(1) + 0.02)
        C[i] = (v * w[:, None]).sum(0) / max(w.sum(), 1e-9)
    return C


def whole(q, form):
    """the whole animal in the middle: middle of the frame, and pixels for one of the photograph"""
    w, h = np.ptp(q, axis=0)
    return (q.min(0) + q.max(0)) / 2, min(form[0] * 0.72 / w, form[1] * 0.62 / h)


def close(a, s):
    """A frame as tall as the print is in the photograph's own pixels, but always between FRAME[0] and
    FRAME[1] of the animal, so that a small file gives the same view. It stands where it is nearest to a
    third animal, a third dark that no line reaches, and the rest lines, with the most charge in its
    middle (0.6 of its width and height)."""
    h = min(max(PRINT[1] / s.R, FRAME[0]), FRAME[1])
    w, d = h * PRINT[0] / PRINT[1], 0.02
    x = np.arange(-1.7, 1.7, d)
    z = x + 1j * x[:, None]
    dim = abs(s.slope(z.ravel())[0]).reshape(z.shape) < DIM
    top = 65535.0 if a.dtype == np.uint16 else 255.0
    n = max(1, round(8 * min(1, s.R / 4000)))
    skin = (np.asarray(a[::n, ::n, :3]).max(2) > top * GROUND).astype(np.uint8)
    skin = cv2.morphologyEx(skin, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    u = np.round((s.c[0] + z.real * s.R) / n).astype(int)
    v = np.round((s.c[1] - z.imag * s.R) / n).astype(int)
    ok = (u >= 0) & (v >= 0) & (u < skin.shape[1]) & (v < skin.shape[0])
    on = np.zeros(z.shape, bool)
    on[ok] = skin[v[ok], u[ok]] > 0
    edge = np.r_[x - d / 2, x[-1] + d / 2]
    q = np.histogram2d(s.mid.imag, s.mid.real, bins=[edge, edge], weights=s.q)[0]

    def share(v, part=1.0, mean=True):
        n = (round(w * part / d), round(h * part / d))
        return cv2.boxFilter(v.astype(float), -1, n, normalize=mean, borderType=cv2.BORDER_CONSTANT)

    dark, body, tips = share(~on & dim), share(on), share(q, 0.6, False)
    i = np.unravel_index((abs(dark - 1 / 3) + abs(body - 1 / 3) - tips).argmin(), z.shape)
    num = {"dark": dark[i], "animal": body[i], "charge_in_the_middle": tips[i]}
    num = {k: round(float(v), 3) for k, v in num.items()}
    print("close view:", num, flush=True)
    return s.c + np.array([z[i].real, -z[i].imag]) * s.R, h * s.R, num


class Plate:
    """the picture at one size: the photograph, and the lines as light. c: the middle of the frame in
    the photograph; k: pixels here for one of its pixels"""

    def __init__(p, a, s, form, c, k):
        p.W, p.H, p.n, p.fine = form
        p.k, p.a, p.s = k, a, s
        p.r = s.R * k
        p.ox, p.oy = (c - s.c) / s.R * [1, -1]
        w, h = p.W / 2 / p.r + 0.01, p.H / 2 / p.r + 0.01
        x, y = s.z.real, s.z.imag
        box = (min(x.min() - 0.05, p.ox - w), max(x.max() + 0.05, p.ox + w))
        box += (min(y.min() - 0.05, p.oy - h), max(y.max() + 0.05, p.oy + h))
        p.P, p.E = s.lines(p.n, box)
        p.C = foot_colour(a, s, p.P, p.n)
        c = (p.C / np.maximum(p.C.max(1, keepdims=True), 1e-6)) ** 1.2
        p.hue = c / (c @ [0.35, 0.45, 0.35])[:, None] * 0.75
        p.each = p.r / p.n  # wider apart, stronger

    def on(p, z):
        return p.W / 2 + (z.real - p.ox) * p.r - 0.5, p.H / 2 - (z.imag - p.oy) * p.r - 0.5

    def points(p, kind="still"):
        """the lines as points: where, and how much light of which colour"""
        X, L = [], []
        step = 0.5 if p.fine < 0.7 else 0.8
        for z, e, h in zip(p.P, p.E, p.hue):
            d = np.r_[0, np.cumsum(abs(np.diff(z)))]
            m = max(2, int(d[-1] * p.r / step))
            t = (np.arange(m) + 0.5) / m * d[-1]
            f = np.interp(t, d, e)
            b = np.clip(LIGHT * f**LIFT, LEAST, 1.4) * p.each
            b = np.minimum(b, FULL * 2 * np.pi * p.r / p.n / np.maximum(f, 1e-6))  # crowded, not burnt
            b *= d[-1] * p.r / m
            w = np.exp(-((t / REACH) ** 1.5))[:, None]
            c = SILVER * (1 - w) + h * w
            if kind == "silver":
                c = np.tile(SILVER, (m, 1))
            if kind == "height":  # height of the field above the skin, and its slope
                g = np.r_[0, np.cumsum((e[1:] + e[:-1]) / 2 * np.diff(d))]
                c = np.stack([np.interp(t, d, g), f, np.ones(m)], 1)
            z = np.interp(t, d, z.real) + 1j * np.interp(t, d, z.imag)
            x, y = p.on(z)
            ok = (x > -4) & (x < p.W + 3) & (y > -4) & (y < p.H + 3)
            X.append(np.stack([x, y], 1)[ok].astype(np.float32))
            L.append((c * b[:, None])[ok].astype(np.float32))
        X, L = np.concatenate(X), np.concatenate(L)
        o = np.argsort(X[:, 1], kind="stable")
        p.X, p.L = X[o], L[o]

    def lines(p, y0, n):
        """rows y0 to y0 + n: lines that meet add up, as light does"""
        W, R, w = p.W, 3 if p.fine > 0.8 else 2, p.fine
        a, b = np.searchsorted(p.X[:, 1], [y0 - R - 0.5, y0 + n + R + 0.5])
        x, y = p.X[a:b, 0], p.X[a:b, 1] - y0
        ix, iy = np.round(x).astype(int), np.round(y).astype(int)
        out = np.zeros((3, n * W))
        for dy in range(-R, R + 1):
            for dx in range(-R, R + 1):
                jx, jy = ix + dx, iy + dy
                ok = np.nonzero((jx >= 0) & (jx < W) & (jy >= 0) & (jy < n))[0]
                g = np.exp(-((jx - x) ** 2 + (jy - y) ** 2) / 2 / w**2)[ok] / (2 * np.pi * w * w)
                i = (jy * W + jx)[ok]
                for c in range(3):
                    out[c] += np.bincount(i, g * p.L[a:b, c][ok], n * W)
        return out.T.reshape(n, W, 3).astype(np.float32)

    def photo(p, y0, n):
        """the same rows of the photograph, linear"""
        a, k, s = p.a, p.k, p.s
        top = 65535.0 if a.dtype == np.uint16 else 255.0
        f = max(1, int(0.7 / k))  # whole means first, then a fine step
        g = lambda v, half: ((v - half) / k) / f
        u = (np.arange(2 * n) + 0.5) / 2 + y0
        v = (np.arange(2 * p.W) + 0.5) / 2
        v = (g(v, p.W / 2) + (s.c[0] + p.ox * s.R + 0.5) / f - 0.5).astype(np.float32)
        u = (g(u, p.H / 2) + (s.c[1] - p.oy * s.R + 0.5) / f - 0.5).astype(np.float32)
        r0, r1 = max(0, int(u[0]) - 3), min(a.shape[0] // f, int(u[-1]) + 5)
        c0, c1 = max(0, int(v[0]) - 3), min(a.shape[1] // f, int(v[-1]) + 5)
        if r1 - r0 < 2 or c1 - c0 < 2:
            return np.zeros((n, p.W, 3), np.float32)
        b = np.asarray(a[r0 * f : r1 * f, c0 * f : c1 * f, :3])
        b = lin(b.astype(np.float32) / np.float32(top)).astype(np.float32)
        b = b.reshape(r1 - r0, f, c1 - c0, f, 3).mean((1, 3))
        b = cv2.remap(b, *np.meshgrid(v - c0, u - r0), cv2.INTER_CUBIC, borderValue=0)
        return np.maximum(b.reshape(n, 2, p.W, 2, 3).mean((1, 3)), 0)

    def still(p):
        p.points()
        out = np.zeros((p.H, p.W, 3), np.uint8)
        for y in range(0, p.H, 480):
            n = min(480, p.H - y)
            out[y : y + n] = byte(tone(p.lines(y, n)) + p.photo(y, n))
        return sign(out)


def byte(v):
    return (disp(v) * 255 + 0.5).astype(np.uint8)


def tone(f):
    """much light goes to full, and keeps its colour"""
    m = f.max(2, keepdims=True)
    return f * (1 - np.exp(-m)) / np.maximum(m, 1e-9)


def sign(im):
    """the words: 34 px at a width of 1080, letters 0.06 em apart, on ground that fades into black"""
    from PIL import Image, ImageDraw, ImageFont

    k = im.shape[1] / 1080
    size, edge, step = round(34 * k), round(36 * k), round(44 * k)
    try:
        font = ImageFont.truetype("consola.ttf", size)
    except OSError:
        font = ImageFont.load_default(size)
    y = (im.shape[0] - 0.5 - np.arange(im.shape[0])) / k  # height above the lower edge
    low = im.shape[0] - round(220 * k)
    fade = smooth(y[low:], 116, 212)[:, None, None]
    im[low:] = byte(lin(im[low:] / 255.0) * fade)
    p = Image.fromarray(im)
    g = ImageDraw.Draw(p)
    for i, line in enumerate(LINES[::-1]):
        x = edge
        for c in line:
            g.text((x, im.shape[0] - edge - i * step), c, font=font, fill=(170,) * 3, anchor="ls")
            x += font.getlength(c) + 0.06 * size
    return np.array(p)


# ---------------------------------------------------------------- the film
class Film:
    """The lines draw back until the frame is empty, and come again. All of them stand at one height of
    the field at any moment, so the dark that they leave is a circle first, and at last the animal."""

    HOLD, GO, AWAY, COME, TAKE = 2.0, 2.2, 1.6, 7.2, 2.4

    def __init__(f, p):
        full = lambda k: (p.points(k), np.concatenate([p.lines(y, 480) for y in range(0, p.H, 480)]))[1]
        f.p = p
        f.skin = np.concatenate([p.photo(y, 480) for y in range(0, p.H, 480)])
        f.colour, f.silver = full("still"), full("silver")
        h = full("height")
        w = np.maximum(h[..., 2], 1e-9)
        f.g, f.e = h[..., 0] / w, h[..., 1] / w / p.r
        f.top = float(np.percentile(f.g[w > 1e-6], 99.9)) * 1.03
        Y, X = np.mgrid[0 : p.H, 0 : p.W].astype(np.float32)
        f.rad = np.hypot(X - p.W / 2, Y - p.H / 2) / p.r
        f.long = f.HOLD + f.GO + f.AWAY + f.COME + f.TAKE

    def frame(f, t):
        t %= f.long
        a, b, c, d = np.cumsum([f.HOLD, f.GO, f.AWAY, f.COME])
        if t < a:
            lit, front = 1.0, 0.0
        elif t < b:
            lit, front = 1 - (t - a) / f.GO, 0.0
        elif t < c:
            lit, front = 0.0, f.top * float(smooth((t - b) / f.AWAY, 0, 1))
        elif t < d:
            u = (t - c) / f.COME
            lit, front = 0.0, 0.97 * f.top * (1 - u) ** 2.1
        else:
            lit, front = (t - d) / f.TAKE, 0.0
        # light goes in from the tips to the heart, and the colour out along the lines
        lit = float(smooth(lit, 0, 1))
        skin = smooth(f.rad, 1.0 - 1.35 * lit, 1.35 - 1.35 * lit) if lit < 1 else np.float32(1)
        far = -1.4 * f.top * lit
        out = smooth(-f.g, far, far + 0.4 * f.top) if lit < 1 else np.float32(1)
        out = np.asarray(out, np.float32)[..., None]
        v = f.silver + (f.colour - f.silver) * out
        if front > 0:
            s = (f.g - front) / np.maximum(f.e, 1e-6)  # pixels behind the front
            s = np.clip(s / 6, 0, 1) * (1 + 1.6 * np.exp(-np.maximum(s, 0) / 14))
            v = v * s[..., None].astype(np.float32)
        return sign(byte(tone(v) + f.skin * np.asarray(skin, np.float32)[..., None]))

    def write(f, path, limit=5.9e6):
        n = round(f.long * FPS)
        d = os.path.join(os.path.dirname(path), "frames")
        os.makedirs(d, exist_ok=True)
        old = None
        for i in range(n):
            if i / FPS >= f.HOLD or old is None:
                old = f.frame(i / FPS)
            name = os.path.join(d, "%04d.png" % i)
            cv2.imwrite(name, old[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        if not shutil.which("ffmpeg"):
            return [d]
        for crf in range(17, 40, 2):
            subprocess.run(
                ["ffmpeg", "-y", "-loglevel", "error", "-threads", "4", "-framerate", str(FPS)]
                + ["-i", os.path.join(d, "%04d.png"), "-vf", BT709]
                + ["-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p"]
                + ["-color_primaries", "bt709", "-color_trc", "bt709", "-colorspace", "bt709"]
                + ["-color_range", "tv", "-movflags", "+faststart", path],
                check=True,
            )
            if os.path.getsize(path) < limit:
                break
        shutil.rmtree(d)
        return [path]


# ---------------------------------------------------------------- the check
def walkers(q, s, n=40000, arcs=40, seed=1):
    """The same shares without the solution: n motes start evenly from far away and drift blindly until
    they touch. The share that touches a piece of the outline has to be its share of the charge."""
    k = min(1.0, 2000 / (q.max(0) - q.min(0)).max())
    B = s.R * k * 1.02  # the ring from which they start
    o = s.c - (B + 5) / k
    c = np.round((q - o) * k).astype(np.int32)
    w = h = int(2 * B) + 11
    m = np.zeros((h, w), np.uint8)
    cv2.drawContours(m, [c[:, None]], -1, 1, -1)
    dt = cv2.distanceTransform(1 - m, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
    mid = (s.c - o) * k
    r = np.random.default_rng(seed)
    a = r.uniform(0, 2 * np.pi, n)
    x, y = mid[0] + B * np.cos(a), mid[1] + B * np.sin(a)
    live = np.arange(n)
    for _ in range(3000):
        u, v = x[live], y[live]
        i, j = np.round(u).astype(int), np.round(v).astype(int)
        inn = (i >= 0) & (j >= 0) & (i < w) & (j < h)
        rad = np.hypot(u - mid[0], v - mid[1])
        d = np.where(inn, dt[np.clip(j, 0, h - 1), np.clip(i, 0, w - 1)] - 0.5, np.maximum(rad - B, 1))
        go = d > 0.8
        live, u, v, d = live[go], u[go], v[go], d[go]
        if not len(live):
            break
        a = r.uniform(0, 2 * np.pi, len(live))
        u, v = u + d * np.cos(a), v + d * np.sin(a)
        rad = np.hypot(u - mid[0], v - mid[1])
        far = rad > B * 1.5  # from out there it comes back to the ring by a known law
        rho = B / rad[far]
        a = np.arctan2(v - mid[1], u - mid[0])[far]
        a += 2 * np.arctan((1 - rho) / (1 + rho) * np.tan(np.pi * (r.uniform(size=len(a)) - 0.5)))
        u[far], v[far] = mid[0] + B * np.cos(a), mid[1] + B * np.sin(a)
        x[live], y[live] = u, v
    z = ((x - mid[0]) - 1j * (y - mid[1])) / (s.R * k)
    g = np.cumsum(s.h) / s.h.sum()
    part = np.minimum((g * arcs - 1e-9).astype(int), arcs - 1)
    hit = np.zeros(arcs)
    for t in range(0, n, 500):
        hit += np.bincount(part[abs(z[t : t + 500, None] - s.mid).argmin(1)], minlength=arcs)
    return hit / n, np.bincount(part, s.q, arcs)


def check(q, s):
    hit, share = walkers(q, s)
    even = np.full(len(hit), 1 / len(hit))
    far = lambda u, v: round(float(abs(u - v).sum() / 2), 4)
    i = np.argsort(-s.q / s.h)
    half = np.searchsorted(np.cumsum(s.q[i]), 0.5)
    return {
        "motes_that_disagree": far(hit, share),
        "chance_alone": round(float(np.sqrt(2 * share * (1 - share) / np.pi / 40000).sum() / 2), 4),
        "control_even_by_length": far(hit, even),
        "outline_that_takes_half_the_lines": round(float(s.h[i][:half].sum() / s.h.sum()), 4),
    }


# ---------------------------------------------------------------- the whole
def main():
    raw = argparse.RawDescriptionHelpFormatter
    g = argparse.ArgumentParser(description=__doc__, formatter_class=raw)
    g.add_argument("--master", required=True)
    g.add_argument("--outline")
    g.add_argument("--turn", type=int, default=0)
    g.add_argument("--out", required=True)
    g.add_argument("--only", default="close,print,whole")
    g.add_argument("--look")
    g.add_argument("--check", action="store_true")
    o = g.parse_args()
    from PIL import Image

    a = read(o.master)
    if a.ndim != 3 or a.shape[2] < 3 or a.dtype not in (np.uint8, np.uint16):
        lacks("a finished picture in colour, 8 or 16 bit")
    m = read(o.outline) if o.outline else None
    a = np.rot90(a, o.turn)
    q = animal(a, None if m is None else np.rot90(m, o.turn))
    s = Field(q)
    os.makedirs(o.out, exist_ok=True)
    to = lambda n: os.path.join(o.out, n)
    files, num = [], {"outline_points": len(q), "pieces": PANELS}
    only = o.only.split(",")
    if o.check:
        num["check"] = check(q, s)
        print(json.dumps(num["check"], indent=1), flush=True)
    c, tall, num["close_view"] = close(a, s)
    notes = []
    for word, form, c, k, name in (
        ("close", CLOSE, c, CLOSE[1] / tall, "saint-elmo.jpg"),
        ("print", PRINT, c, PRINT[1] / tall, "saint-elmo-print.jpg"),
        ("whole", WHOLE, *whole(q, WHOLE), "saint-elmo-whole.jpg"),
    ):
        if word in only:
            if k > ENLARGED:
                note = "NOTE: in %s the skin is enlarged %.1f times: the file has no more."
                notes.append(note % (name, k))
                print(notes[-1], flush=True)
            v = Image.fromarray(Plate(a, s, form, c, k).still())
            v.save(to(name), quality=95, subsampling=0)
            files.append(name)
    if "film" in only:
        f = Film(Plate(a, s, WHOLE, *whole(q, WHOLE)))
        if o.look:
            for t in map(float, o.look.split(",")):
                files.append("look-%05.2f.jpg" % t)
                Image.fromarray(f.frame(t)).save(to(files[-1]), quality=92)
        else:
            files += [os.path.basename(v) for v in f.write(to("saint-elmo-film.mp4"))]
    made = {"files": files, "marks": " ".join(LINES), "notes": notes, "numbers": num}
    with open(to("made.json"), "w") as v:
        json.dump(made, v, indent=1)


if __name__ == "__main__":
    main()

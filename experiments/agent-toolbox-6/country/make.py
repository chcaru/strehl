"""The country round one spark: one finished photograph of one animal as a landscape at night.

The map is the logarithm of the plane, w = log(z), with z measured from one spot on the animal. Turning
round becomes left and right, walking away becomes up. A pit at one's feet is a boulder, the rest of
the animal is hills, and feelers and legs are bare trees on the skyline. The map is conformal: no small
shape is bent, only turned and made larger or smaller. The program chooses the spot, the bearing and
the angle of view by itself (see `Views`).

    python make.py --master PICTURE --out FOLDER [--outline MASK] [--turn N]
                   [--what wide,still,film] [--sheet 1] [--nth N]

It writes country-wide.jpg (one whole turn, 8000 pixels), country-wide-phone.jpg (the same, smaller),
country.jpg (1080 x 1920), country-film.mp4 (the family w = (z^s - 1) / s, from s = 1, the photograph,
to s = 0, the country), preview.jpg and made.json. Needs numpy, cv2, PIL and tifffile; ffmpeg as a
program for the film.
"""

import os

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(_k, "4")
import argparse, json, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np, cv2, tifffile
from PIL import Image, ImageDraw, ImageFont

cv2.setNumThreads(4)

PHONE = (1080, 1920)  # width, height of the still
UP = 2.5  # no point of the photograph is ever enlarged more than this
WIDE = 8000  # width of the large file, one whole turn
UP_WIDE = 2.0  # the same for the large file
SUNK = 0.09  # the lowest part of a picture, which sinks into black
MARK = "PHOTOGRAPH CAPTURED, LAND COMPUTED"


# ---------------------------------------------------------------- light and the pyramid


def lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4).astype(np.float32)


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055).astype(np.float32)


LIGHT = lin(np.arange(65536) / 65535.0)


def halve(a):
    """Half size, averaged as light, strip by strip."""
    h, w = a.shape[0] // 2, a.shape[1] // 2
    o = np.empty((h, w, 3), np.uint16)
    for y in range(0, h, 256):
        q = LIGHT[np.asarray(a[2 * y : 2 * min(h, y + 256), : 2 * w])]
        o[y : y + 256] = (
            enc((q[::2, ::2] + q[1::2, ::2] + q[::2, 1::2] + q[1::2, 1::2]) / 4) * 65535 + 0.5
        )
    return o


def open_master(path, turn):
    a = None
    if path.lower().endswith(".npy"):
        a = np.load(path, mmap_mode="r")
    elif path.lower().endswith((".tif", ".tiff")):
        try:
            a = tifffile.memmap(path, mode="r")
        except Exception:
            a = tifffile.imread(path)
    else:
        a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        a = None if a is None or a.ndim != 3 else a[..., 2::-1]
    if a is None or a.ndim != 3 or a.shape[2] < 3:
        lacks("a colour picture")
    if a.dtype == np.uint8:
        a = a.astype(np.uint16) * 257
    if a.dtype != np.uint16:
        lacks("a picture of 8 or 16 bits a colour")
    return np.rot90(a[..., :3], turn)


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


class Land:
    """The photograph in seven sizes. Its own border fades, so that a limb that leaves it goes into
    the night."""

    def __init__(self, a):
        self.P = [a]
        for _ in range(6):
            self.P.append(halve(self.P[-1]))
        self.h, self.w = a.shape[:2]
        self.fade = 0.022 * self.h

    def look(self, X, Y, L):
        """Light at the full-size places X, Y, read from size L."""
        s = 2.0**L
        a = self.P[L]
        H, W = a.shape[:2]
        u, v = (X + 0.5) / s - 0.5, (Y + 0.5) / s - 0.5
        x0, x1 = int(np.clip(u.min() - 6, 0, W)), int(np.clip(u.max() + 7, 0, W))
        y0, y1 = int(np.clip(v.min() - 6, 0, H)), int(np.clip(v.max() + 7, 0, H))
        if x1 - x0 < 2 or y1 - y0 < 2:
            return np.zeros(X.shape + (3,), np.float32)
        c = np.ascontiguousarray(a[y0:y1, x0:x1])
        o = LIGHT[
            cv2.remap(
                c,
                (u - x0).astype(np.float32),
                (v - y0).astype(np.float32),
                cv2.INTER_LANCZOS4 if L == 0 else cv2.INTER_CUBIC,
                borderMode=cv2.BORDER_CONSTANT,
            )
        ]
        e = np.clip(
            np.minimum(np.minimum(X, self.w - 1 - X), np.minimum(Y, self.h - 1 - Y)) / self.fade, 0, 1
        )
        return o * (e * e * (3 - 2 * e)).astype(np.float32)[..., None]


def country(P, x, y, phi, A, rn, W, H, stretch=1.0):
    """W x H of the land as light: A radians wide, looking along phi (0 is up the picture,
    clockwise), the lowest row rn full pixels from (x, y). Rows of one height share one scale, so
    each strip reads one size. `stretch` spoils the map, for the control of the check only."""
    ss = 2
    w, h, p = W * ss, H * ss, W * ss / A
    ang = phi + ((np.arange(w) + 0.5) / w - 0.5) * A
    o = np.empty((H, W, 3), np.float32)
    for y0 in range(0, H, 32):
        n = min(32, H - y0)
        r = rn * np.exp((h - np.arange(y0 * ss, (y0 + n) * ss) - 0.5) / p * stretch)
        L = int(np.clip(np.floor(np.log2(r.max() / p)), 0, 6))
        for x0 in range(0, w, 4096):
            a = ang[x0 : x0 + 4096]
            q = P.look(x + np.outer(r, np.sin(a)), y - np.outer(r, np.cos(a)), L)
            o[y0 : y0 + n, x0 // ss : x0 // ss + len(a) // ss] = q.reshape(
                n, ss, len(a) // ss, ss, 3
            ).mean((1, 3))
    return o


# ---------------------------------------------------------------- where to stand


def maps(P, outline=None):
    """At quarter size: colour (Lab), the animal (0 or 1), and the finest grain of the full picture."""
    a, q = P.P[0], P.P[2]
    h, w = q.shape[:2]
    fine = np.zeros((h, w), np.float32)
    for y in range(0, h, 128):
        y0, y1 = max(0, 4 * y - 8), min(a.shape[0], 4 * (y + 128) + 8)
        g = np.asarray(a[y0:y1, : 4 * w]).max(2).astype(np.float32) / 65535
        d = np.abs(g - cv2.GaussianBlur(g, (0, 0), 1.3))
        t, n = 4 * y - y0, min(128, h - y)
        fine[y : y + n] = d[t : t + 4 * n].reshape(n, 4, w, 4).mean((1, 3))
    f = (q / 65535.0).astype(np.float32)
    lab = cv2.cvtColor(f, cv2.COLOR_RGB2LAB)
    if outline is not None:
        return (
            lab,
            (cv2.resize(outline, (w, h), interpolation=cv2.INTER_AREA) > 0.5).astype(np.uint8),
            fine,
        )
    m = cv2.copyMakeBorder((f.max(2) > 0.03).astype(np.uint8), 30, 30, 30, 30, cv2.BORDER_REPLICATE)
    b = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (25, 25)))
    n, l, s, _ = cv2.connectedComponentsWithStats(1 - b)
    b[np.isin(l, np.flatnonzero(s[:, 4] < 0.01 * b.size)) & (b == 0)] = 1
    n, l, s, _ = cv2.connectedComponentsWithStats(b)
    b = np.isin(l, 1 + np.flatnonzero(s[1:, 4] > 0.002 * b.size)).astype(np.uint8)
    b = cv2.erode(b, cv2.getStructuringElement(2, (17, 17))) | (
        b & cv2.dilate(m, np.ones((3, 3), np.uint8))
    )
    return lab, b[30:-30, 30:-30], fine


def boulders(lab, m, fine, lo=90, hi=300, keep=160):
    """Compact things of another colour than their surroundings and fuller of fine grain. Sizes in
    full pixels."""
    C, D = [], lo
    while D <= hi:
        s = D / 4 / 2.6
        d = np.linalg.norm(
            cv2.GaussianBlur(lab, (0, 0), s) - cv2.GaussianBlur(lab, (0, 0), s * 2.2), axis=2
        )
        g = cv2.GaussianBlur(fine, (0, 0), s)
        e = g / (cv2.GaussianBlur(fine, (0, 0), s * 3) + 0.002)
        v = d / (d + 18) * g / (g + 0.015) * np.clip((e - 1) / 0.8, 0.02, 1) * (D / 150) ** 0.3
        v = v * cv2.erode(m, np.ones((int(D / 4) * 2 + 1,) * 2, np.uint8))
        n = int(D / 4) | 1
        y, x = np.nonzero((v == cv2.dilate(v, np.ones((n, n), np.uint8))) & (v > 0))
        C += [(float(v[i, j]), 4.0 * j + 2, 4.0 * i + 2, D) for i, j in zip(y, x)]
        D *= 1.25
    C.sort(reverse=True)
    o = []
    for c in C:
        if all(np.hypot(c[1] - e[1], c[2] - e[2]) > 0.6 * max(c[3], e[3]) for e in o):
            o.append(c)
        if len(o) == keep:
            break
    return o


def angle(rf, W, ratio):
    """The angle of view for which the top row is rf away while the lowest row is enlarged UP times."""
    A = 2.0
    for _ in range(40):
        c = rf * UP * A / W
        if c <= 1:
            return 0.0
        A = np.log(c) / ratio
    return A


class Views:
    """The rule. A view stands behind one boulder and looks past it. Its worth is a product of: the
    boulder, its size, the share of sky, whole trees on the skyline, a skyline that rises and
    falls, no limb or body that the photograph cuts off, ground without a hole, and fine grain
    everywhere below."""

    def __init__(self, P, outline=None):
        self.lab, self.m, self.fine = maps(P, outline)
        self.P, m = P, self.m
        self.hue = np.hypot(self.lab[..., 1], self.lab[..., 2])
        if m.mean() < 0.02:
            lacks("an animal on a dark ground")
        self.B = boulders(self.lab, m, self.fine)
        if not self.B:
            lacks("something small and sharp to stand before")
        edge = np.zeros_like(m)
        edge[:3] = edge[-3:] = 1
        edge[:, :3] = edge[:, -3:] = 1
        self.M = m + 2 * (edge & m)
        y, x = np.nonzero(cv2.morphologyEx(m, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8))[::3, ::3])
        self.rim = x * 12.0, y * 12.0

    def view(self, b, phi, off, T=80):
        W, H = PHONE
        ratio = H / W
        v, bx, by, D = b
        xs, ys = self.rim
        A = angle(0.8 * max(self.P.h, self.P.w), W, ratio)
        for _ in range(3):
            if not A:
                return None
            rn = W / (UP * A)
            rho = 1.36 * rn + 0.6 * D
            t = phi + off * A
            x, y = bx - rho * np.sin(t), by + rho * np.cos(t)
            dx, dy = xs - x, y - ys
            s = np.abs((np.arctan2(dx, dy) - phi + np.pi) % (2 * np.pi) - np.pi) < A / 2
            if s.sum() < 9:
                return None
            A = angle(np.hypot(dx, dy)[s].max() * np.exp(0.09 * ratio * A), W, ratio)
        if not 0.8 < A < 3.2:
            return None
        rn = W / (UP * A)
        if np.log(rho / rn) / (ratio * A) > 0.36:
            return None
        n = int(T * ratio)
        g = phi + ((np.arange(T) + 0.5) / T - 0.5) * A
        r = rn * np.exp((n - 0.5 - np.arange(n)) * A / T)
        X = ((x + np.outer(r, np.sin(g))) / 4).astype(np.float32)
        Y = ((y - np.outer(r, np.cos(g))) / 4).astype(np.float32)
        k = cv2.remap(self.M, X, Y, cv2.INTER_NEAREST)
        a = (k & 1).astype(np.uint8)
        if a[int(n * 0.8) :].mean() < 0.985:
            return None
        cut = (k & 2).any(0).mean()
        body = cv2.morphologyEx(a, cv2.MORPH_OPEN, np.ones((1, 13), np.uint8))
        st = cv2.connectedComponentsWithStats(a & (1 - body), connectivity=8)[2][1:]
        tall = [(z[3] / T, z[0] > 1 and z[0] + z[2] < T - 1) for z in st if z[3] >= 0.1 * T]
        trees = sum(min(z, 0.8) for z, o in tall if o) - 0.7 * sum(
            min(z, 0.5) for z, o in tall if not o
        )
        top = np.array([np.argmax(z) if z.any() else n for z in body.T])
        ground = np.array([np.argmin(np.r_[z[::-1], 0]) for z in a.T]) / n
        rich = np.minimum(cv2.remap(self.fine, X, Y, 1)[n // 3 :], 0.03).mean() / 0.03
        S = dict(
            boulder=v,
            size=min(D / rho / A / 0.2, 1),
            sky=np.exp(-(((1 - a.mean() - 0.36) / 0.16) ** 2)),
            trees=0.15 + np.clip(trees, -0.1, 1.6) / 1.6,
            cut=np.exp(-((cut / 0.12) ** 2)),
            relief=0.5 + min((np.percentile(top, 90) - np.percentile(top, 10)) / T, 0.5),
            ground=min(np.percentile(ground, 4) / 0.38, 1) ** 2,
            rich=rich**0.5,
            colour=0.4 + min(cv2.remap(self.hue, X, Y, 1)[n // 2 :].mean() / 25, 0.6),
        )
        S = {a: round(float(b), 3) for a, b in S.items()}
        return dict(
            worth=float(np.prod(list(S.values()))),
            x=x,
            y=y,
            phi=phi,
            A=A,
            rn=rn,
            boulder=b,
            off=off,
            why=S,
        )

    def best(self, n=10):
        R = [
            self.view(b, 2 * np.pi * i / 30, off)
            for b in self.B
            for i in range(30)
            for off in (-0.2, 0, 0.2)
        ]
        R = sorted((r for r in R if r), key=lambda r: -r["worth"])
        self.tried, self.all = len(self.B) * 90, R
        if not R:
            lacks("a place with ground at the feet and sky behind")
        o = []
        for r in R:
            if all(
                np.hypot(r["x"] - e["x"], r["y"] - e["y"]) > 500
                or abs((r["phi"] - e["phi"] + np.pi) % (2 * np.pi) - np.pi) > 0.8
                for e in o
            ):
                o.append(r)
            if len(o) == n:
                break
        for i, r in enumerate(o):
            F = [
                self.view(r["boulder"], r["phi"] + a, r["off"] + b)
                for a in np.radians(np.arange(-9, 10, 3))
                for b in (-0.1, -0.05, 0, 0.05, 0.1)
                if abs(r["off"] + b) < 0.22
            ]
            o[i] = max((f for f in F if f), key=lambda f: f["worth"])
        o.sort(key=lambda r: -r["worth"])
        return o

    def round(self, first, rn):
        """For the whole turn there must be ground on every side: the best view whose place, seen
        from farther off because the large file may enlarge less, has the animal round it for 2.2
        times the nearest row."""
        far = cv2.distanceTransform(np.pad(self.m, 1, mode="edge"), cv2.DIST_L2, 5) * 4
        o = []
        for v in [first] + self.all:
            _, bx, by, D = v["boulder"]
            t, rho = v["phi"] + v["off"] * v["A"], 1.3 * rn + 0.6 * D
            x, y = bx - rho * np.sin(t), by + rho * np.cos(t)
            i, j = int(np.clip(y / 4, 0, self.m.shape[0])), int(np.clip(x / 4, 0, self.m.shape[1]))
            o.append((min(far[i, j] / rn / 2.2, 1), x, y, v["phi"]))
            if o[-1][0] == 1:
                break
        return max(o, key=lambda q: q[0])[1:3]

    def ahead(self, x, y, phi):
        """The view from (x, y) along phi, with the angle of view of the rule: for the film."""
        W, H = PHONE
        dx, dy = self.rim[0] - x, y - self.rim[1]
        a, d = np.abs((np.arctan2(dx, dy) - phi + np.pi) % (2 * np.pi) - np.pi), np.hypot(dx, dy)
        A = 1.8
        for _ in range(4):
            A = angle(d[a < A / 2].max() * np.exp(0.09 * H / W * A), W, H / W)
        return dict(x=x, y=y, phi=phi, A=A, rn=W / (UP * A))

    def valley(self, x, y):
        """The bearing with the lowest skyline, or with none, over 12 degrees: there the turn is cut."""
        dx, dy = self.rim[0] - x, y - self.rim[1]
        top = np.zeros(360)
        np.maximum.at(top, np.degrees(np.arctan2(dx, dy)).astype(int) % 360, np.hypot(dx, dy))
        top = np.max([np.roll(top, k) for k in range(-6, 7)], axis=0)
        low = np.flatnonzero(top <= top.min() * 1.02)
        return np.radians(low[len(low) // 2] + 0.5)


# ---------------------------------------------------------------- pictures


def sink(o, share):
    n = int(share * len(o))
    t = np.clip((np.arange(n)[::-1] - 0.38 * n) / (0.62 * n), 0, 1).astype(np.float32)
    o[-n:] *= (t * t * (3 - 2 * t))[:, None, None]
    return o


def letter(a, unit):
    """The one line at the foot, readable on a telephone: Consolas if there is one, 34 units high, grey 170."""
    size, H = round(34 * unit), a.shape[0]
    try:
        font = ImageFont.truetype("consola.ttf", size)
    except OSError:
        font = ImageFont.load_default(size)
    im = Image.fromarray(a)
    low = 12 if a.shape[1] > a.shape[0] else 36  # a wide picture has only a thin black strip
    d, x = ImageDraw.Draw(im), 36 * unit
    for c in MARK:
        d.text((x, H - low * unit), c, font=font, anchor="ls", fill=(170,) * 3 if a.ndim == 3 else 170)
        x += font.getlength(c) + 0.06 * size
    return np.asarray(im)


def write(path, o, q=93, unit=0, most=6e6):
    a = (enc(o) * 255 + 0.5).astype(np.uint8)
    if unit:
        a = letter(a, unit)
    while True:
        ok, b = cv2.imencode(
            ".jpg",
            a[..., ::-1],
            [
                1,
                q,
                cv2.IMWRITE_JPEG_OPTIMIZE,
                1,
                cv2.IMWRITE_JPEG_SAMPLING_FACTOR,
                cv2.IMWRITE_JPEG_SAMPLING_FACTOR_444,
            ],
        )
        if len(b) <= most:
            break
        q -= 3
    open(path, "wb").write(b.tobytes())
    return a


# ------------------------------------------------ the film: from the photograph to the country


class Family:
    """w = (z^s - 1) / s: s = 1 is the photograph, s = 0 the country. The plane has to be cut behind
    one's back, and the cut is never seen: the camera first comes down on the photograph until the place
    where one stands has gone under the lower edge, and only then does s move. From there on the lower
    and the upper edge keep to the same two spots straight ahead. `widest` is the largest angle that a
    frame has shown while s < 1; the cut is at pi. The camera shifts and scales: nothing is bent."""

    def __init__(self, P, V, v, W, H):
        self.P, self.v, self.W, self.H, self.widest = P, v, W, H, 0.0
        self.r0 = r0 = v["rn"] * np.exp(0.7 * H / W * v["A"])
        x0, x1, y0, y1 = V.rim[0].min(), V.rim[0].max(), V.rim[1].min(), V.rim[1].max()
        f = min(0.94 * W / (x1 - x0), 0.82 * H / (y1 - y0))
        c = (y0 + y1) / 2
        # lower edge, upper edge and middle, in units of r0 from the place: at first, then at last
        self.a = np.array([v["y"] - c - H / 2 / f, v["y"] - c + H / 2 / f, (x0 + x1) / 2 - v["x"]]) / r0
        self.b = np.array([v["rn"], v["rn"] * np.exp(H / W * v["A"]), 0]) / r0
        q = np.linspace(0, 1, 2001)
        clear = self.a[0] + (self.b[0] - self.a[0]) * smooth(q) > 0.25 * self.b[0]
        self.start = 0.45 * q[np.argmax(clear)]  # the share of the time at which the unfolding begins

    def at(self, t):
        """t = 0 .. 1 of the unfolding: s and the three camera numbers."""
        low, high, mid = self.a + (self.b - self.a) * smooth(t / 0.45)
        s = 1 - smooth((t - self.start) / (1 - self.start))
        if s > 1e-4:
            low, high = (np.sign(low) * abs(low) ** s - 1) / s, (np.sign(high) * abs(high) ** s - 1) / s
        else:
            s, low, high = 0.0, np.log(low), np.log(high)
        k = self.H / (high - low)
        return s, k, self.W / 2 - k * mid, self.H + k * low

    def part(self, cam, y0, n):
        (s, k, sx, sy), ss, P, v, r0 = cam, 2, self.P, self.v, self.r0
        kind = np.float64 if s < 0.1 else np.float32
        b = ((np.arange(self.W * ss) + 0.5) / ss - sx) / k
        a = (sy - (np.arange(y0 * ss, (y0 + n) * ss) + 0.5) / ss) / k
        b, a = np.meshgrid(b.astype(kind), a.astype(kind))
        if s:
            m, g = cv2.cartToPolar(1 + kind(s) * a, kind(s) * b)
            g = np.where(g > np.pi, g - kind(2 * np.pi), g) / kind(s)
            a = cv2.log(np.maximum(m, 1e-9)) / kind(s)
        else:
            g = b
        a = np.minimum(a, 3)
        r = r0 * np.exp(a)
        X = (v["x"] + r * np.sin(g + v["phi"])).astype(np.float32)
        Y = (v["y"] - r * np.cos(g + v["phi"])).astype(np.float32)
        on = (a < 3) & (X > 0) & (X < P.w - 1) & (Y > 0) & (Y < P.h - 1)
        if s < 1:
            self.widest = max(self.widest, float(np.abs(g).max()))
            on &= np.abs(g) < np.pi
        q = np.zeros(on.shape + (3,), np.float32)
        L = np.clip(np.floor(((1 - s) * a + np.log(r0 / k / ss)) / np.log(2) + 0.3), 0, 6)
        for l in np.unique(L[on]):
            t = on & (L == l)
            ys, xs = np.flatnonzero(t.any(1)), np.flatnonzero(t.any(0))
            c = slice(ys[0], ys[-1] + 1), slice(xs[0], xs[-1] + 1)
            t = t[c]
            q[c] += (
                P.look(np.where(t, X[c], X[c][t].mean()), np.where(t, Y[c], Y[c][t].mean()), int(l))
                * t[..., None]
            )
        return q.reshape(n, ss, self.W, ss, 3).mean((1, 3))

    def frame(self, t, pool):
        cam = self.at(t)
        o = pool.map(lambda y: self.part(cam, y, min(120, self.H - y)), range(0, self.H, 120))
        return sink(np.concatenate(list(o)), SUNK)


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def ease(t):
    t = np.clip(t, 0, 1)
    return t * t * t * (t * (6 * t - 15) + 10)


def film(P, V, v, out, W=1080, H=1920, fps=30, times=(1.0, 11.0, 0.1, 20.0, 0.6, 5.5), most=5.9e6):
    """Photograph, unfolding, a turn of the head in the country, folding back: a closed loop."""
    F = Family(P, V, v, W, H)
    # on the way there the coming down and the landing go twice as fast as the unfolding between them
    u = np.linspace(0, 1, 2001)
    cost = np.cumsum(1 / (2 - smooth((u - 0.36) / 0.16) + smooth((u - 0.8) / 0.1)))
    n = int(times[1] * fps * cost[-1] / len(u))
    go = np.interp(np.linspace(0, 1, n + 1), (cost - cost[0]) / (cost[-1] - cost[0]), u)
    back = int(times[5] * fps)
    show = [*go, *(1 - (i + 1) / back for i in range(back - 1))]
    raw = os.path.join(out, "frames.raw")
    M = np.memmap(raw, np.uint8, "w+", shape=(len(show), H, W, 3))
    mark = letter(np.zeros((H, W), np.uint8), W / 1080)[..., None]
    done = lambda o: np.maximum((enc(o) * 255 + 0.5).astype(np.uint8), mark)
    with ThreadPoolExecutor(4) as pool:
        for i, t in enumerate(show):
            M[i] = done(F.frame(t, pool))
    N = int(round(W / v["A"] * 2 * np.pi))
    ring = sink(country(P, v["x"], v["y"], v["phi"], 2 * np.pi * (N + W) / N, v["rn"], N + W, H), SUNK)
    ring = np.pad(ring, ((0, 0), (8, 8), (0, 0)), mode="edge")

    def turned(t):
        c = (N / 2 + t * N) % N + 8  # the left edge of the frame, in the strip
        A = np.float32([[1, 0, -c], [0, 1, 0]])
        return done(np.maximum(cv2.warpAffine(ring, A, (W, H), flags=cv2.INTER_CUBIC), 0))

    def sweep(t, soft=0.22):
        q = lambda t: t * t / 2 / soft if t < soft else t - soft / 2
        return (q(t) if t < 0.5 else (1 - soft) - q(1 - t)) / (1 - soft)

    # ground at one's feet on every side: a whole turn. Otherwise a look to the left and to the right.
    b = np.linspace(-np.pi, np.pi, 720, endpoint=False)
    d = v["rn"] * np.exp(np.linspace(0.1, 0.16, 5) * H / W * v["A"])[:, None]
    i = np.clip((v["y"] - d * np.cos(v["phi"] + b)) / 4, 0, V.m.shape[0] - 1).astype(int)
    j = np.clip((v["x"] + d * np.sin(v["phi"] + b)) / 4, 0, V.m.shape[1] - 1).astype(int)
    bare = np.abs(b[~V.m[i, j].astype(bool).all(0)])
    path, times = sweep, list(times)
    if len(bare):
        reach = max(0, bare.min() - v["A"] / 2) / (2 * np.pi)
        times[3] = max(4.0, 4 * reach * times[3]) if reach > 0.015 else 2.0
        path = (lambda t: reach * np.sin(2 * np.pi * ease(t))) if reach > 0.015 else (lambda t: 0)
    k = [int(t * fps) for t in times]
    order = [("f", 0)] * k[0] + [("f", i) for i in range(n + 1)] + [("f", n)] * k[2]
    order += [("t", path((i + 1) / k[3])) for i in range(k[3])] + [("f", n)] * k[4]
    order += [("f", n + 1 + i) for i in range(back - 1)]
    exe, name = shutil.which("ffmpeg"), os.path.join(out, "country-film.mp4")
    if not exe:
        print("no ffmpeg: frames.raw keeps the unfolding, %d frames of %d x %d" % (len(show), W, H))
        return F, None
    rate = most * 8 / (len(order) / fps)
    for p in (1, 2):
        c = [
            exe,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-pix_fmt",
            "yuv420p",
            "-b:v",
            str(int(rate * 0.97)),
            "-pass",
            str(p),
            "-passlogfile",
            os.path.join(out, "pass"),
            "-threads",
            "4",
            "-x264-params",
            "colorprim=bt709:transfer=bt709:colormatrix=bt709",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-movflags",
            "+faststart",
        ]
        e = subprocess.Popen(c + (["-f", "null", "-"] if p == 1 else [name]), stdin=subprocess.PIPE)
        for w, i in order:
            e.stdin.write((M[i] if w == "f" else turned(i)).tobytes())
        e.stdin.close()
        e.wait()
    T = [M[np.searchsorted(go, t)] for t in (0, 0.22, 0.4, 0.5, 0.58, 0.68)] + [
        M[n],
        turned(path(0.35)),
        turned(path(0.5)),
    ]
    T = np.hstack(
        [
            np.pad(
                cv2.resize(t, (W // 3, H // 3), interpolation=cv2.INTER_AREA),
                ((0, 0), (0, 6), (0, 0)),
                constant_values=70,
            )
            for t in T
        ]
    )
    cv2.imwrite(os.path.join(out, "frames.jpg"), T[..., ::-1], [1, 88])
    del M
    for f in ("frames.raw", "pass-0.log", "pass-0.log.mbtree"):
        if os.path.exists(os.path.join(out, f)):
            os.remove(os.path.join(out, f))
    return F, name


# ---------------------------------------------------------------- the check: is a small shape bent?


def bend(P, v, pic, stretch=1.0, size=71):
    """How far small patches of the finished picture `pic` differ from the photograph's own patches,
    once these are turned and scaled only: an affine map is fitted by the pixels (it knows
    nothing of the formula), and its longest stretch over its shortest is 1 for a patch that is
    not bent. `stretch` is how far `pic` was spoilt on purpose: the control."""
    W, H = PHONE
    p, h, R = W / v["A"], size // 2, []
    for cy in range(int(0.3 * H), int(0.9 * H), 60):
        for cx in range(60, W - 59, 80):
            r, a = v["rn"] * np.exp((H - cy - 0.5) / p * stretch), v["phi"] + (cx + 0.5 - W / 2) / p
            L = int(np.clip(np.floor(np.log2(r / p) + 0.3), 0, 6))
            land = pic[cy - h : cy + h + 1, cx - h : cx + h + 1]
            I, J = np.meshgrid(np.arange(-h - 12, h + 13) * r / p, np.arange(-h - 12, h + 13) * r / p)
            photo = P.look(
                v["x"] + r * np.sin(a) + I * np.cos(a) - J * np.sin(a),
                v["y"] - r * np.cos(a) + I * np.sin(a) + J * np.cos(a),
                L,
            )
            g = [cv2.GaussianBlur(enc(t).max(2), (0, 0), 1) for t in (land, photo)]
            if g[0].std() < 0.05:
                continue
            A = np.float32([[1, 0, 12], [0, 1, 12]])
            try:
                c, A = cv2.findTransformECC(g[0], g[1], A, cv2.MOTION_AFFINE, (3, 200, 1e-6), None, 3)
            except cv2.error:
                continue
            if c > 0.9:
                t = np.linalg.svd(A[:, :2], compute_uv=False)
                R.append(t[0] / t[1])
    return dict(
        patches=len(R),
        median=round(float(np.median(R)), 4),
        worst_of_95=round(float(np.percentile(R, 95)), 4),
    )


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--master", required=True)
    ap.add_argument("--outline")
    ap.add_argument("--turn", type=int, default=0)
    ap.add_argument("--out", required=True)
    ap.add_argument("--what", default="wide,still,film")
    ap.add_argument("--sheet", type=int, default=0, help="1: also the ten best places, small")
    ap.add_argument(
        "--nth", type=int, default=0, help="take the nth place of the ten instead of the best"
    )
    z = ap.parse_args()
    os.makedirs(z.out, exist_ok=True)
    at = lambda n: os.path.join(z.out, n)
    P = Land(open_master(z.master, z.turn))
    out = None
    if z.outline:
        out = np.load(z.outline) if z.outline.endswith(".npy") else cv2.imread(z.outline, 0)
        out = np.rot90(out, z.turn).astype(np.float32)
        out = np.ascontiguousarray(out / out.max())
    V = Views(P, out)
    B = V.best()
    v = B[z.nth]
    W, H = PHONE
    files = []
    if z.sheet:
        T = [
            np.pad(
                (enc(country(P, b["x"], b["y"], b["phi"], b["A"], b["rn"], 360, 640)) * 255).astype(
                    np.uint8
                ),
                ((0, 8), (0, 8), (0, 0)),
                constant_values=90,
            )
            for b in B
        ]
        T += [T[0] * 0] * (10 - len(T))
        cv2.imwrite(
            at("places.jpg"), np.vstack([np.hstack(T[:5]), np.hstack(T[5:])])[..., ::-1], [1, 88]
        )
        for b in B:
            print({k: (round(float(c), 3) if np.isscalar(c) else c) for k, c in b.items()})
    view = P, v["x"], v["y"], v["phi"], v["A"], v["rn"], W, H
    land = country(*view)
    bent, spoilt = bend(P, v, land), bend(P, v, country(*view, 1.15), 1.15)
    x, y = V.round(v, WIDE / 2 / np.pi / UP_WIDE)
    more = {}
    if "wide" in z.what:
        rn = WIDE / 2 / np.pi / UP_WIDE
        rf = np.hypot(V.rim[0] - x, V.rim[1] - y).max()
        h = int(np.log(rf / rn) * WIDE / 2 / np.pi * 1.13) // 2 * 2
        o = sink(country(P, x, y, V.valley(x, y) + np.pi, 2 * np.pi, rn, WIDE, h), 0.1)
        write(at("country-wide.jpg"), o, 92, WIDE / 2600, 6e7)
        small = lambda w: cv2.resize(o, (w, round(h * w / WIDE)), interpolation=cv2.INTER_AREA)
        write(at("country-wide-phone.jpg"), small(5400), 92, 5400 / 2600)
        write(at("preview.jpg"), small(1600), 86, 0, 195e3)
        files += ["country-wide.jpg", "country-wide-phone.jpg"]
    if "still" in z.what:
        write(at("country.jpg"), sink(land, SUNK), 93, 1)
        files.append("country.jpg")
    if "film" in z.what:
        F, name = film(P, V, V.ahead(x, y, 0.0), z.out)
        more = {
            "film_widest_angle_degrees": round(float(np.degrees(F.widest)), 1),
            "film_cut_at_degrees": 180,
        }
        if name:
            files.append("country-film.mp4")
    json.dump(
        {
            "files": files,
            "marks": MARK,
            "numbers": {
                "stand": [round(v["x"]), round(v["y"])],
                "bearing_degrees": round(float(np.degrees(v["phi"])) % 360, 1),
                "angle_of_view_degrees": round(float(np.degrees(v["A"])), 1),
                "nearest_row_pixels": round(v["rn"]),
                "bend": bent,
                "bend_of_a_map_spoilt_by_15_percent": spoilt,
                "worth": v["why"],
                "views_tried": V.tried,
                **more,
            },
        },
        open(at("made.json"), "w"),
        indent=1,
    )


if __name__ == "__main__":
    main()

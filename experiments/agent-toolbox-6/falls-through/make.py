"""The light that falls through it: a beetle taken as a lens, and what a lamp behind it throws on a black table.

  python make.py --master P [--outline M] [--depth D] [--turn N] --out FOLDER [--only film,still] [--check] [--look 0,3.5,8]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black. M: a picture, white where the animal is.
D: a .tif or .npy laid over the master by its shape, larger = nearer; without it the back is domed from the outline.
Nothing is set by hand for one animal. numpy, cv2, scipy and tifffile; numba makes it quick (NO_NUMBA=1 leaves it
out); ffmpeg as a program makes the film, without it the frames are left as pictures.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2

cv2.setNumThreads(4)
try:
    if os.environ.get("NO_NUMBA"):
        raise ImportError
    import numba

    numba.set_num_threads(4)
except ImportError:
    numba = None

FPS, W, H, SECONDS = 30, 1080, 1350, 15.0
LIMIT = 5.8e6  # bytes of the film and of the light still
NAME = "falls-through"
WORDS = "PHOTOGRAPH CAPTURED. THE LENS IS INVENTED:"
WITH_DEPTH = "ROUGH DEPTH AND BRIGHTNESS, NOT ITS SURFACE."
NO_DEPTH = "DRAWN FROM BRIGHTNESS, NOT THE REAL SURFACE."
# lengths in heights of the animal, angles of light in radians
FAR = 2.2  # the eye: so far before the glass. How high above the table: as the picture's height asks
SWING, LOW, STEEP = (
    21,
    41,
    49,
)  # degrees: the lamp's way to either side, its lowest and its highest stand
FINE = 0.0085  # rms bend of a ray by the fine relief: the net closes about half way up the animal
DOME = 0.095  # bend at the flanks by the great form: a thin dome, its light runs together near the head
ROD = 0.8  # a leg is a rod that brings its light together at this share of the way to the table
SPREAD = 0.16  # the bend of blue over the bend of red, less one: dense flint, doubled
SUN = 0.0007  # radius of the lamp in radians
FLAT = 0.95  # the eye is at least so high above the table
DEEP = 1.7  # power of the skin's colour in the glass
LIGHT = 1.0  # the brightest twentieth of the light on the table is shown at this


# ---------------------------------------------------------------- picture in, picture out
def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def linear(c):
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def bytes8(l):
    l = np.clip(l, 0, 1)
    return (
        np.where(l <= 0.0031308, l * 12.92, 1.055 * np.maximum(l, 1e-9) ** (1 / 2.4) - 0.055) * 255
        + 0.5
    ).astype(np.uint8)


def keep_hue(l):
    """Too much light keeps its hue and goes to white only by and by."""
    m = np.maximum(l.max(-1, keepdims=True), 1)
    l = l / m
    return l + (1 - l) * (1 - 1 / m) * 0.38


def opened(path, turn):
    if not os.path.isfile(path):
        lacks("the file named by --master, --outline or --depth")
    if path.endswith(".npy"):
        a = np.load(path, mmap_mode="r")
    elif path.lower().endswith((".tif", ".tiff")):
        import tifffile

        try:
            a = tifffile.memmap(path, mode="r")
        except ValueError:
            a = tifffile.imread(path)
    else:
        a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        a = a[..., 2::-1] if a.ndim == 3 else a
    return np.rot90(a, turn)


def blur(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


class Animal:
    """Colour (linear), outline and depth, cut to the animal, `N` pixels high, with a rim of black."""

    def __init__(s, master, outline, depth, turn, N):
        P = opened(master, turn)
        if P.ndim != 3 or P.dtype not in (np.uint8, np.uint16):
            lacks("a colour picture of 8 or 16 bits")
        full = np.iinfo(P.dtype).max
        if outline:
            M = np.asarray(opened(outline, turn))
            M = ((M.max(2) if M.ndim == 3 else M) > 0).astype(np.uint8)
        else:
            q = max(1, P.shape[0] // 2000)
            M = (np.asarray(P[::q, ::q]).max(2) > 0.03 * full).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(M, connectivity=8)
        if n < 2:
            lacks("an animal that is brighter than its ground")
        M = (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)
        if M.mean() < 0.002 or M.mean() > 0.8:
            lacks("one whole animal on a true black ground, or its outline")
        ys, xs = np.where(M)
        my, mx, ny, nx = ys.min(), xs.min(), ys.max() + 1, xs.max() + 1
        if min(my, mx) < 2 or ny > M.shape[0] - 2 or nx > M.shape[1] - 2:
            print(
                "NOTE: the frame cuts this animal; the cut is treated as its edge and shows as a straight edge."
            )
        if not depth:
            print(
                "NOTE: no depth map; the great form is domed from the outline, and the light is another."
            )
        r = P.shape[0] / M.shape[0]
        e = 2 * r
        box = [
            int(v)
            for v in (
                max(my * r - e, 0),
                min(ny * r + e, P.shape[0]),
                max(mx * r - e, 0),
                min(nx * r + e, P.shape[1]),
            )
        ]
        y0, y1, x0, x1 = box
        k = max(1, int((ny - my) * r / N))
        rows = []
        for y in range(y0, y1 - k + 1, k * 64):  # small bands: the picture is never whole in memory
            b = linear(np.asarray(P[y : min(y + k * 64, y1), x0:x1, :3], np.float32) / full)
            h, w = b.shape[0] // k, b.shape[1] // k
            if h:
                rows.append(b[: h * k, : w * k].reshape(h, k, w, k, 3).mean((1, 3)))
        a = np.vstack(rows)
        f = N / ((ny - my) * r)
        h, w = round((y1 - y0) * f), round((x1 - x0) * f)
        p = s.pad = max(8, N // 40)
        rim = lambda v: cv2.copyMakeBorder(v, p, p, p, p, cv2.BORDER_CONSTANT)
        s.c = rim(
            cv2.resize(
                a, (w, h), interpolation=cv2.INTER_AREA if h < a.shape[0] else cv2.INTER_CUBIC
            ).clip(0, 1)
        )

        def lay(v):
            q = v.shape[0] / P.shape[0]
            b = [int(round(z * q)) for z in box]
            v = np.asarray(v[b[0] : b[1], b[2] : b[3]], np.float32)
            return rim(
                cv2.resize(
                    v, (w, h), interpolation=cv2.INTER_AREA if h < v.shape[0] else cv2.INTER_LINEAR
                )
            )

        m = lay(M)
        s.c *= np.clip(
            blur(
                cv2.dilate((m > 0.5).astype(np.uint8), np.ones((2 * (N // 200) + 1,) * 2)).astype(
                    np.float32
                ),
                N / 400,
            ),
            0,
            1,
        )[..., None]
        s.m = smooth((blur(m, N / 500) - 0.5) * 3 + 0.5)
        s.N = N
        s.d = None
        if depth:
            d = np.asarray(opened(depth, turn), np.float32)
            s.d = lay(np.nan_to_num(d if d.ndim == 2 else d[..., 0]))


class Glass:
    """The shell as a lens: how much each place bends a ray, and which colours it lets through."""

    def __init__(s, A):
        N, m, a = A.N, A.m, A.N / 1100
        s.N, s.m = N, m
        mm = (m > 0.5).astype(np.float32)
        k = int(0.075 * N) | 1
        body = cv2.morphologyEx(
            mm.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
        )
        n, lab, st, _ = cv2.connectedComponentsWithStats(body)
        if n < 2:
            lacks("a body that is broader than its legs")
        b = (lab == 1 + np.argmax(st[1:, 4])).astype(np.float32)
        s.b = b
        on = b > 0
        within = lambda v, z, w=b: blur(v * w, z) / np.maximum(blur(w, z), 1e-3)
        # the fine relief is MADE: log of brightness between two sizes. A dark pit is a hollow, it spreads the light
        g = A.c.mean(2)
        h = np.log(g + 0.01)
        h = within(h, 2.1 * a) - within(h, 13 * a)
        h *= np.clip(blur(b, 5 * a) * 2 - 1, 0, 1)
        h = np.tanh(h / np.sqrt((h[on] ** 2).mean()) / 2)
        gy, gx = np.gradient(h)
        k = FINE / np.sqrt((gx[on] ** 2 + gy[on] ** 2).mean())
        s.fx, s.fy = gx * k, gy * k
        # the great form: the depth map, or a dome over the outline
        dt = cv2.distanceTransform(on.astype(np.uint8), 2, 5)
        if A.d is not None and np.ptp(A.d[on]) > 0:
            lo, hi = np.percentile(A.d[on], [3, 99])
            z = np.clip((A.d - lo) / (hi - lo), 0, 1.05)
        else:
            u = 1 - np.clip(dt / dt.max(), 0, 1)
            z = np.sqrt(1 - u * u)
        z = within(z.astype(np.float32), 0.022 * N)
        gy, gx = np.gradient(z)
        k = DOME / np.quantile(np.hypot(gx, gy)[on], 0.9)
        lim = lambda v, t: np.tanh(v / t) * t
        s.zx, s.zy = lim(gx * k, 2 * DOME) * b, lim(gy * k, 2 * DOME) * b
        # a leg is a rod, round across, from its outline
        dt = cv2.distanceTransform(mm.astype(np.uint8), 2, 5)
        w = blur(cv2.dilate(dt, np.ones((int(24 * a) | 1,) * 2)), 4 * a)
        foot = float(np.nonzero(mm)[0].max() + 1)
        way = np.clip((foot - np.arange(len(m))) / N, 0.15, None)[:, None] / np.sin(
            np.radians((LOW + STEEP) / 2)
        )
        off = np.clip(w - dt, 0, None) * mm * np.clip(1 - 1.3 * blur(b, 3 * a), 0, 1)
        gy, gx = np.gradient(blur(dt, 1.2 * a))
        n = np.maximum(np.hypot(gx, gy), 0.3)
        s.rx, s.ry = (
            blur((v / n * off * ROD / (N * way)).astype(np.float32), 1.0 * a) for v in (gx, gy)
        )
        # the colour: the skin's own, without its glints, deepened. Dark skin lets less through
        t = np.stack([within(A.c[..., i], 6 * a, mm) for i in range(3)], 2)
        v = t.max(2, keepdims=True)
        mid = np.median(v[on])
        t = t / (v + 1e-6)
        s.t = (t**DEEP * np.clip(1.3 * v / (v + 0.30 * mid), 0, 1)).astype(np.float32)
        s.gx, s.gy = [
            (p + q + r).astype(np.float32) for p, q, r in ((s.fx, s.zx, s.rx), (s.fy, s.zy, s.ry))
        ]
        ys, xs = np.nonzero(on)
        s.cx = float(np.median(xs))
        s.foot = foot
        s.top = float(np.nonzero(mm)[0].min())

    def flat(s):
        """The control: the same outline as a flat pane, clear."""
        import copy

        o = copy.copy(s)
        o.gx, o.gy, o.t = s.gx * 0, s.gy * 0, np.ones_like(s.t)
        return o


def spectrum(k=12):
    """k colours of light: their share in red, green and blue (each sums to one: white stays white), and their bend."""
    l = np.linspace(420, 660, k)
    g = lambda x, p, q: np.exp(-0.5 * ((l - x) / np.where(l < x, p, q)) ** 2)
    w = np.stack([g(610, 28, 40) + 0.10 * g(430, 15, 15), g(540, 30, 28), g(455, 22, 22)], 1)
    n = 1 / l**2
    n = (n - n.mean()) / np.ptp(n)
    return (w / w.sum(0)).astype(np.float32), (1 + SPREAD * n).astype(np.float32)


# ---------------------------------------------------------------- the light
def pour_rows(L, sums, rows, gx, gy, t, m, share, N, cx, foot, sun, w, bend, sub, eye, seed):
    """Every ray leaves the shell, is bent, and is added up in the pixel of the table that it meets, by the table's area
    in that pixel. sums: light sent, light that met the table, light on the table inside the picture (white)."""
    dx, dy, dz = sun
    f, X0, Y0, HIGH = eye
    h, wd = L.shape[:2]
    K = len(bend)
    r = np.uint64(1234567 + 7919 * seed)
    a1, a2, low, b8 = np.uint64(1664525), np.uint64(1013904223), np.uint64(0xFFFFFFFF), np.uint64(8)
    for y in rows:
        if share[y] <= 0 or y >= foot:
            continue
        for x in range(1, m.shape[1] - 1):
            if m[y, x] < 0.004:
                continue
            for s in range(sub):
                for k in range(K):
                    r = (r * a1 + a2) & low
                    u = (r >> b8) / 16777216.0
                    r = (r * a1 + a2) & low
                    v = (r >> b8) / 16777216.0
                    r = (r * a1 + a2) & low
                    p = (r >> b8) / 16777216.0 * 6.283185
                    r = (r * a1 + a2) & low
                    q = np.sqrt((r >> b8) / 16777216.0) * SUN
                    c0, c1, c2, c3 = (1 - u) * (1 - v), u * (1 - v), (1 - u) * v, u * v
                    ax = (
                        dx
                        + (
                            gx[y, x] * c0
                            + gx[y, x + 1] * c1
                            + gx[y + 1, x] * c2
                            + gx[y + 1, x + 1] * c3
                        )
                        * bend[k]
                        + np.cos(p) * q
                    )
                    ay = (
                        dy
                        - (
                            gy[y, x] * c0
                            + gy[y, x + 1] * c1
                            + gy[y + 1, x] * c2
                            + gy[y + 1, x + 1] * c3
                        )
                        * bend[k]
                        + np.sin(p) * q
                    )
                    up = (foot - y - v) / N
                    if up <= 0:
                        continue
                    e = m[y, x] * share[y] * dz / (N * N * sub)
                    sums[0] += e / K
                    if ay > -0.02:
                        continue
                    far = -up / ay
                    z = far * dz
                    if z > FAR - 0.2:
                        continue
                    sums[1] += e / K
                    g = f / (FAR - z)
                    px = X0 + ((x + u - cx) / N + far * ax) * g
                    py = Y0 + HIGH * g
                    i, j = int(np.floor(px)), int(np.floor(py))
                    if i < 0 or j < 0 or i >= wd - 1 or j >= h - 1:
                        continue
                    fu, fv = px - i, py - j
                    e *= HIGH * g * g * g / f
                    sums[2] += e * w[k, 1] * f / (HIGH * g * g * g)
                    for c in range(3):
                        o = e * w[k, c] * t[y, x, c]
                        L[j, i, c] += o * (1 - fu) * (1 - fv)
                        L[j, i + 1, c] += o * fu * (1 - fv)
                        L[j + 1, i, c] += o * (1 - fu) * fv
                        L[j + 1, i + 1, c] += o * fu * fv


if numba:
    _rows = numba.njit(fastmath=True)(pour_rows)

    @numba.njit(parallel=True)
    def _pour(Ls, S, gx, gy, t, m, share, N, cx, foot, sun, w, bend, sub, eye):
        P = len(Ls)
        for p in numba.prange(P):
            _rows(
                Ls[p],
                S[p],
                range(p, m.shape[0] - 1, P),
                gx,
                gy,
                t,
                m,
                share,
                N,
                cx,
                foot,
                sun,
                w,
                bend,
                sub,
                eye,
                p,
            )


def pour_plain(L, sums, G, share, sun, w, bend, sub, eye):
    """The same with numpy alone: slower, the same light."""
    dx, dy, dz = sun
    f, X0, Y0, HIGH = eye
    h, wd = L.shape[:2]
    K = len(bend)
    rng = np.random.default_rng(1)
    N = G.N
    Y, X = np.nonzero((G.m[:-1, 1:-1] >= 0.004) & (share[:-1, None] > 0))
    X = X + 1
    keep = Y < G.foot
    Y, X = Y[keep], X[keep]
    for a in range(0, len(Y), 200000):
        y, x = Y[a : a + 200000], X[a : a + 200000]
        for s in range(sub * K):
            k = s % K
            u, v, p, q = rng.random((4, len(y)), np.float32)
            q = np.sqrt(q) * SUN
            p = p * 2 * np.pi
            at = lambda g: (
                (g[y, x] * (1 - u) + g[y, x + 1] * u) * (1 - v)
                + (g[y + 1, x] * (1 - u) + g[y + 1, x + 1] * u) * v
            )
            ax = dx + at(G.gx) * bend[k] + np.cos(p) * q
            ay = dy - at(G.gy) * bend[k] + np.sin(p) * q
            up = (G.foot - y - v) / N
            e = G.m[y, x] * share[y] * dz / (N * N * sub) * (up > 0)
            sums[0] += e.sum() / K
            far = up / np.maximum(-ay, 0.02)
            z = far * dz
            ok = (ay <= -0.02) & (z <= FAR - 0.2) & (up > 0)
            sums[1] += e[ok].sum() / K
            g = f / np.maximum(FAR - z, 0.2)
            px, py = X0 + ((x + u - G.cx) / N + far * ax) * g, Y0 + HIGH * g
            i, j = np.floor(px).astype(int), np.floor(py).astype(int)
            ok &= (i >= 0) & (j >= 0) & (i < wd - 1) & (j < h - 1)
            area = HIGH * g**3 / f
            sums[2] += e[ok].sum() * w[k, 1]
            i, j, fu, fv, e = (
                i[ok],
                j[ok],
                (px - np.floor(px))[ok],
                (py - np.floor(py))[ok],
                (e * area)[ok],
            )
            col = G.t[y, x][ok]
            for di, dj, z in (
                (0, 0, (1 - fu) * (1 - fv)),
                (1, 0, fu * (1 - fv)),
                (0, 1, (1 - fu) * fv),
                (1, 1, fu * fv),
            ):
                for c in range(3):
                    L[..., c] += np.bincount(
                        (j + dj) * wd + i + di, e * z * w[k, c] * col[:, c], h * wd
                    ).reshape(h, wd)


def toward(az, el):
    a, e = np.radians(az), np.radians(el)
    return float(np.cos(e) * np.sin(a)), float(-np.sin(e)), float(np.cos(e) * np.cos(a))


class Stage:
    """How large, how high the eye, and where in the picture: the animal and its light together fill it at every stand of the lamp."""

    def __init__(s, G, w=W, h=H):
        s.w, s.h = w, h
        y, x = np.nonzero(G.m[::6, ::6] > 0.5)
        s.xy = (x * 6 - G.cx) / G.N, np.clip((G.foot - y * 6) / G.N, 0, None)
        s.tall = (G.foot - G.top) / G.N
        now = [lamp(t) for t in np.linspace(1.5, SECONDS - 1.5, 27)]
        ends = [s.ends(*n) for n in now]
        reach = max(max(b - c, c - a) for a, b, c, _ in ends)
        z1 = max(e[3] for e in ends)
        h = 0.935 * h  # the foot of the picture is left to the words
        s.size = min(0.472 * w / reach, 0.90 * h / (s.tall + FLAT * (z1 - 1)))
        s.high = float(np.clip((0.90 * h / s.size - s.tall) / (z1 - 1), FLAT, 3.0))
        s.y = (h - s.size * (s.tall + s.high * (z1 - 1))) * 0.42 + s.size * s.tall
        s.rows = min(s.h, int(s.y) + 4)
        s.look(0, 0, LOW)

    def ends(s, line, az, el):
        """Left and right end of animal and light, the middle that the eye turns to, and how much larger the nearest light is."""
        x, y = s.xy
        dx, dy, dz = toward(az, el)
        t = -y / dy
        g = FAR / (FAR - t * dz)
        v = (x + t * dx) * g
        a, b = min(np.quantile(v, 0.001), x.min()), max(np.quantile(v, 0.999), x.max())
        return (
            a,
            b,
            line * (a + b) / 2 + (1 - line) * (x.min() + x.max()) / 2,
            float(np.quantile(g, 0.998)),
        )

    def look(s, line, az, el):
        s.x = float(s.w / 2 - s.size * s.ends(line, az, el)[2])
        s.eye = float(s.size * FAR), s.x, float(s.y - s.high * s.size), s.high

    def lay(s, a, G):
        """Something on the shell's grid, seen in the upper part of the picture: the rows down to the table."""
        k = s.size / G.N
        b = cv2.resize(
            a,
            (round(a.shape[1] * k), round(a.shape[0] * k)),
            interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC,
        )
        o = np.zeros((s.rows, s.w) + a.shape[2:], np.float32)
        x, y = round(s.w / 2 - G.cx * k), round(s.y - G.foot * k)
        s.x0 = x + G.cx * k
        u, v = max(0, -x), max(0, -y)
        b = b[v : s.rows - y, u : s.w - x]
        o[y + v : y + v + b.shape[0], x + u : x + u + b.shape[1]] = b
        return o


def table(G, stage, az, el, share, sub, threads=4):
    """Light on the table, 1 = the light that a clear flat pane lets fall on a sheet held square behind it."""
    w, bend = spectrum()
    sun = toward(az, el)
    if numba:
        Ls, S = np.zeros((threads, stage.h, stage.w, 3), np.float32), np.zeros((threads, 3))
        _pour(
            Ls, S, G.gx, G.gy, G.t, G.m, share, float(G.N), G.cx, G.foot, sun, w, bend, sub, stage.eye
        )
        for p in range(1, threads):
            Ls[0] += Ls[p]
        return Ls[0], S.sum(0)
    L, S = np.zeros((stage.h, stage.w, 3), np.float32), np.zeros(3)
    pour_plain(L, S, G, share, sun, w, bend, sub, stage.eye)
    return L, S


def standing(G, stage, photo):
    """The photograph itself, and what is needed to light it from behind: outline, form, colour."""
    q = np.quantile(np.hypot(G.zx, G.zy)[G.b > 0], 0.9)
    lay = lambda v: stage.lay(v, G)
    return dict(
        p=lay(photo), b=lay(blur(G.b, G.N / 250)), t=lay(G.t), zx=lay(G.zx / q), zy=lay(G.zy / q)
    )


def see(S, az, el):
    """The real skin, every pit and hair, sunk, with the lamp coming through where the form bends it to the eye."""
    a = np.sin(np.radians(az)) * 1.6
    near = lambda p, q, k: np.exp(-((S["zx"] - p) ** 2 + (S["zy"] - q) ** 2) / k**2)
    through = (near(a, 0.1, 0.45) + 0.4 * near(-1.35 * a, -0.3, 0.3)) * S["b"]
    p = S["p"]
    return (
        p * (DIM + THROUGH * through + 0.5 * (1 - S["b"]))[..., None]
        + S["t"] * (GLOW * through * S["b"])[..., None]
    )


DIM, THROUGH, GLOW = 0.20, 0.62, 0.04


# ---------------------------------------------------------------- the film
def lamp(s):
    """Second of the film to: height of the line where the skin opens (below it light comes through), and the lamp's stand."""
    line = ease((s - 0.9) / 3.0) - ease((s - 10.9) / 3.0)
    u = ease((s - 1.6) / 11.4)
    return (
        line,
        -SWING * np.cos(np.pi * u),
        LOW + (STEEP - LOW) * (0.5 + 0.5 * np.cos(2 * np.pi * np.clip((s - 2.2) / 10.2, 0, 1))),
    )


def ffmpeg(*a, **k):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", *map(str, a)], **k)


def script(im, deep):
    """The two lines at the foot: capitals, spaced, grey, on ground that darkens softly under them."""
    from PIL import Image, ImageDraw, ImageFont

    words = WORDS, WITH_DEPTH if deep else NO_DEPTH
    h, w = im.shape[:2]
    k = w / 1080
    try:
        f = ImageFont.truetype("consola.ttf", round(34 * k))
    except OSError:
        f = ImageFont.load_default(round(34 * k))
    top = h - round(180 * k)
    P = Image.new("L", (w, h - top))
    d = ImageDraw.Draw(P)
    for n, line in enumerate(words):
        x, y = 36 * k, h - top - 36 * k - 44 * k * (len(words) - 1 - n)
        for c in line:
            d.text((x, y), c, 170, f, anchor="ls")
            x += f.getlength(c) + 0.06 * 34 * k
    dark = 1 - 0.92 * smooth(np.arange(h - top) / (75 * k))[:, None, None].astype(np.float32)
    im[top:] = np.maximum((im[top:] * dark).astype(np.uint8), np.asarray(P)[..., None])


class Scene:
    def __init__(s, A, w=W, h=H, threads=4):
        s.G = Glass(A)
        s.stage = Stage(s.G, w, h)
        s.S = standing(s.G, s.stage, A.c)
        L, _ = table(s.G, Stage(s.G), 0, LOW, np.ones(len(s.G.m), np.float32), 1, threads)
        v = blur(L, 2).max(2)
        s.gain = float(LIGHT / np.quantile(v[v > 0.02], 0.95))

    def frame(s, line, az, el, sub, threads=4):
        G, st = s.G, s.stage
        tall = st.tall
        wide = 0.13
        edge = lambda up: smooth((line * (tall + wide) - up) / wide)
        st.look(line, az, el)
        move = np.float32([[1, 0, st.x - st.x0], [0, 1, 0]])
        if line > 0:
            L, s.sums = table(
                G,
                st,
                az,
                el,
                edge((G.foot - np.arange(len(G.m)) - 0.5) / G.N).astype(np.float32),
                sub,
                threads,
            )
        else:
            L = np.zeros((st.h, st.w, 3), np.float32)
        out = np.empty(L.shape, np.uint8)
        for y in range(0, st.h, 500):  # in strips, for the memory
            im = L[y : y + 500] * s.gain
            e = min(y + 500, st.rows)
            if e > y:
                g = edge((st.y - np.arange(y, e) - 0.5) / st.size)[:, None, None].astype(np.float32)
                S = {k: v[y:e] for k, v in s.S.items()}
                top = S["p"] * (1 - g) + (see(S, az, el) * g if line > 0 else 0)
                im[: e - y] += np.maximum(
                    cv2.warpAffine(top, move, (st.w, e - y), flags=cv2.INTER_CUBIC), 0
                )
            out[y : y + 500] = bytes8(keep_hue(im))
        return out


def film(A, out, sheet=None, sub=5):
    S = Scene(A)
    n = round(SECONDS * FPS)
    shot = lambda i: S.frame(*lamp(i / FPS), sub)
    if sheet:
        return [shot(round(s * FPS)) for s in sheet]
    raw = out + "-raw.mkv"
    ff = None
    if shutil.which("ffmpeg"):
        ff = ffmpeg(
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            FPS,
            "-i",
            "-",
            "-c:v",
            "libx264rgb",
            "-preset",
            "ultrafast",
            "-crf",
            6,
            "-threads",
            4,
            raw,
            stdin=subprocess.PIPE,
        )
    else:
        os.makedirs(out + "-frames", exist_ok=True)
    first = None
    for i in range(n):
        if lamp(i / FPS)[0] > 0 or first is None:
            im = shot(i)
            script(im, A.d is not None)
        else:
            im = first
        if first is None:
            first = im
        if ff:
            ff.stdin.write(im.tobytes())
        else:
            cv2.imwrite(f"{out}-frames/{i:04d}.png", im[..., ::-1])
    if not ff:
        return print("no ffmpeg: the frames are left as pictures")
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    encode(raw, out, n / FPS)
    os.remove(raw)


def encode(raw, out, seconds):
    log = out + "-pass"
    rate = LIMIT * 0.985 * 8 / seconds
    tags = "color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    same = [
        "-i",
        raw,
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,setparams=" + tags,
        "-c:v",
        "libx264",
        "-preset",
        "slower",
        "-aq-mode",
        3,
        "-threads",
        6,
        "-b:v",
        int(rate),
        "-passlogfile",
        log,
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-map_metadata",
        -1,
    ]
    for k, to in ((1, ["-f", "null", "-"]), (2, ["-movflags", "+faststart", out + ".mp4"])):
        if ffmpeg(*same, "-pass", k, *to).wait():
            raise SystemExit("ffmpeg failed")
    for e in ("-0.log", "-0.log.mbtree"):
        os.path.exists(log + e) and os.remove(log + e)


STILL = 6.0  # the second of the film that the still shows


def still(A, out, w=4800, h=6000, sub=14):
    im = Scene(A, w, h, 2).frame(*lamp(STILL), sub, 2)
    script(im, A.d is not None)
    cv2.cvtColor(im, cv2.COLOR_RGB2BGR, dst=im)
    cv2.imwrite(out + "-still-full.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 94])
    im = cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA)
    for q in range(94, 60, -3):
        cv2.imwrite(out + "-still.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])
        if os.path.getsize(out + "-still.jpg") < LIMIT:
            break


# ---------------------------------------------------------------- the check
def check(A):
    """Light sent = light on the table, summed back from the pixels; and the control, a flat pane, throws an even patch."""
    G = Glass(A)
    st = Stage(G)
    pane = G.flat()
    one = np.ones(len(G.m), np.float32)
    found = {}
    white = np.ones_like(G.t)
    f, _, up, high = st.eye
    g = np.maximum((np.arange(st.h) - up) / high, 1e-3)
    area = (f / (high * g**3))[:, None]  # the table inside one pixel
    G.t = white
    dy = -toward(0, LOW)[1]
    for name, X in (("the shell as a lens", G), ("CONTROL a flat pane", pane)):
        L, s = table(X, st, 0, LOW, one, 24)
        v = L[..., 1]
        back = float((v * area).sum(dtype=np.float64))
        f, _ = table(pane, st, 0, LOW, one, 24) if X is not pane else (L, s)
        core = cv2.erode((f[..., 1] > 0.5 * dy).astype(np.uint8), np.ones((15, 15))) > 0
        core[: int(st.y + 0.1 * st.size)] = False
        u = blur(v, 1.5)[core]
        spread = float(u.std() / u.mean())
        found[name] = {
            "sent": round(float(s[0]), 6),
            "met the table": round(float(s[1] / s[0]), 6),
            "inside the picture": round(float(s[2] / s[0]), 6),
            "summed back from the pixels": round(back / float(s[0]), 6),
            "unevenness of the patch, per cent": round(100 * spread, 2),
            "mean light over what a flat pane should give": round(float(u.mean() / dy), 4),
        }
        print(name, found[name])
    return found


if __name__ == "__main__":
    P = argparse.ArgumentParser()
    P.add_argument("--master", required=True)
    P.add_argument("--outline")
    P.add_argument("--depth")
    P.add_argument("--turn", type=int, default=0)
    P.add_argument("--out", required=True)
    P.add_argument("--only", default="film,still")
    P.add_argument("--check", action="store_true")
    P.add_argument("--look")
    o = P.parse_args()
    os.makedirs(o.out, exist_ok=True)
    to = os.path.join(o.out, NAME)
    numbers = {"seconds": SECONDS, "sums by": "numba" if numba else "numpy"}
    get = lambda N: Animal(o.master, o.outline, o.depth, o.turn, N)
    if o.check:
        numbers["check"] = check(get(1100))
    if o.look:
        t = film(get(1100), to, [float(x) for x in o.look.split(",")])
        c = min(5, len(t))
        t += [t[0] * 0] * (-len(t) % c)
        if len(t) > 1:
            t = [cv2.resize(x, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA) for x in t]
        cv2.imwrite(
            to + "-look.jpg",
            np.vstack([np.hstack(t[i : i + c]) for i in range(0, len(t), c)])[..., ::-1],
            [1, 93],
        )
        sys.exit()
    if "film" in o.only:
        film(get(1100), to)
    if "still" in o.only:
        still(get(2800), to)
    files = sorted(f for f in os.listdir(o.out) if f.startswith(NAME))
    json.dump(
        {
            "files": files,
            "marks": f"{WORDS} {WITH_DEPTH if o.depth else NO_DEPTH}".lower(),
            "numbers": numbers,
        },
        open(os.path.join(o.out, "made.json"), "w"),
        indent=1,
    )
    print(*files, sep="\n")

"""The coast that is made of itself: one photograph on black, one polynomial whose filled Julia set is
its outline. A film that dives into the edge and closes, and two stills.

  python make.py --master P [--outline M] [--turn N] --out FOLDER
                 [--only film,still,row] [--look 0,3.5,8] [--part 0/2] [--check]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black. M: a picture, white where
the animal is. --look writes single frames of the film, at these seconds. --part renders every second
frame, so that two runs share the work; a later run of the film finds what is there. Nothing is set by
hand for one animal. numpy, cv2, PIL and tifffile. Numba, when it imports, makes it some ten times
quicker (NO_NUMBA=1 leaves it out: then the film takes hours). ffmpeg as a program makes the film;
without it the frames are left.
"""

import os

for _k in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "NUMBA_NUM_THREADS"):
    os.environ.setdefault(_k, "4")
import argparse, json, math, shutil, subprocess, sys, tempfile
import numpy as np, cv2

cv2.setNumThreads(4)
try:
    if os.environ.get("NO_NUMBA"):
        raise ImportError
    import numba as nb
except Exception:
    nb = None

FPS, W, H = 30, 1080, 1350
DEGREE = 500  # beetles on one coast
FLOOR = 0.10  # size of the polynomial's moving part on the outline
FOOT = 0.22  # the point every copy grows from: this share of the animal's height above its lowest end
DARK = (-2.4, -0.3)  # light of the skin, by log2 of its pixels in one screen pixel: 0 here, 1 there
WIDE = (0.075, 0.125)  # copies wider than this (in animals) fade: they only fill bays
SITES = (0.40, 2.70, 1.30, 2.90)  # wished direction of the coast at each generation, radians
SECONDS = (8.0, 8.0, 8.0, 11.0)  # each generation; the last also unbends its beetle
CALM = 0.96  # how much the dive slows where a beetle stands: 1 is a full stop
SPAN = 0.77  # how much of the way from one copy to the next the frame is wide, at a rest
LIMIT = 5.9e6  # bytes of the film
LINE = "PHOTOGRAPH CAPTURED, COAST COMPUTED."
CUT = "The frame cuts the animal: a false row will grow along the cut."


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


# ---------------------------------------------------------------- light
def lin(v):
    return np.where(v <= 0.04045, v / 12.92, ((np.maximum(v, 0) + 0.055) / 1.055) ** 2.4)


def disp(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


def byte(v):
    return (disp(v) * 255 + 0.5).astype(np.uint8)


def smooth(v, a, b):
    v = np.clip((v - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


# ---------------------------------------------------------------- the photograph in every size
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


def outline(path, a):
    """white where the animal is, at most 2,400 px tall; one piece, no holes"""
    if path:
        m = np.asarray(read(path))
        m = m[..., 0] if m.ndim == 3 else m
        m = m > (0 if m.max() <= 1 else m.max() / 2)
        m = m.astype(np.uint8)
        if max(m.shape) > 2600:
            k = 2400 / max(m.shape)
            m = cv2.resize(m, None, fx=k, fy=k, interpolation=cv2.INTER_NEAREST)
    else:
        k = max(1, round(a.shape[0] / 2300))
        top = 65535.0 if a.dtype == np.uint16 else 255.0
        h, w = a.shape[0] // k, a.shape[1] // k
        g = np.zeros((h, w), np.float32)
        for y in range(0, h, 128):
            s = np.asarray(a[y * k : (y + 128) * k, : w * k, :3], np.float32).max(2) / top
            n = len(s) // k
            g[y : y + n] = s[: n * k].reshape(n, k, w, k).mean((1, 3))
        g = cv2.GaussianBlur(g, (0, 0), 1.2)
        m = (g > 0.045).astype(np.uint8)
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (7, 7)))
    cs, _ = cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    if not cs:
        lacks("an animal on a black ground, or its outline")
    c = max(cs, key=cv2.contourArea)
    share = cv2.contourArea(c) / m.size
    if not 0.01 < share < 0.85:
        lacks("an animal on a black ground, or its outline")
    m = np.zeros_like(m)
    cv2.drawContours(m, [c], -1, 1, -1)
    return m


def sheet(a, m, turn):
    """every size of the photograph (red, green, blue as displayed; how much is animal), side by side"""
    fh, fw = a.shape[:2]
    top = 65535.0 if a.dtype == np.uint16 else 255.0
    lut = lin(np.arange(int(top) + 1) / top).astype(np.float32)
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 0.7)
    q = (fh, fw) if turn % 2 == 0 else (fw, fh)
    half = np.zeros((fh // 2, fw // 2, 4), np.float32)
    at = np.zeros((q[0] + 160, q[1] + (q[1] + 1) // 2 + 8, 4), np.uint8)
    full = np.zeros((fh, fw, 4), np.uint8) if turn else at
    gx = ((np.arange(fw) + 0.5) * m.shape[1] / fw - 0.5).astype(np.float32)
    for y in range(0, fh // 2 * 2, 256):
        s = np.asarray(a[y : y + 256, :, :3])
        n = len(s)
        gy = ((np.arange(y, y + n) + 0.5) * m.shape[0] / fh - 0.5).astype(np.float32)
        al = cv2.remap(soft, *np.meshgrid(gx, gy), cv2.INTER_LINEAR)
        near = np.clip(al * 20, 0, 1)[..., None]
        al = np.clip(al * 2.2 - 0.6, 0, 1)
        full[y : y + n, :fw, :3] = s.astype(np.float32) * near * (255 / top) + 0.5
        full[y : y + n, :fw, 3] = al * 255 + 0.5
        z = np.dstack([lut[s] * near, al])
        h = n // 2
        half[y // 2 : y // 2 + h] = z[: h * 2, : fw // 2 * 2].reshape(h, 2, fw // 2, 2, 4).mean((1, 3))
    if turn:
        at[: q[0], : q[1]] = np.rot90(full, turn)
    del full
    pos = [(0, 0, q[0], q[1])]
    y = 0
    f = np.ascontiguousarray(np.rot90(half, turn))
    del half
    while True:
        h, w = f.shape[:2]
        x = q[1] + 8
        for i in range(0, h, 256):
            at[y + i : y + min(h, i + 256), x : x + w, :3] = byte(f[i : i + 256, :, :3])
            at[y + i : y + min(h, i + 256), x : x + w, 3] = f[i : i + 256, :, 3] * 255 + 0.5
        pos.append((y, x, h, w))
        y += h + 8
        for y0, x0, bh, bw in (
            pos[-1:] if len(pos) > 2 else pos
        ):  # beyond the photograph there is nothing
            if min(bh, bw) >= 64:
                at[[y0, y0 + bh - 1], x0 : x0 + bw] = 0
                at[y0 : y0 + bh, [x0, x0 + bw - 1]] = 0
        if min(h, w) < 8:
            return at, np.array(pos, float), np.ascontiguousarray(np.rot90(m, turn))
        h, w = h // 2, w // 2
        f = f[: h * 2, : w * 2].reshape(h, 2, w, 2, 4).mean((1, 3))


# ---------------------------------------------------------------- the formula
class Coast:
    """P(z) = b + c (z - w1)(z - w2) ... : the points w stand on the outline as an electric charge
    would, so the product is small and nearly even inside and grows by the same factor with each step
    outside. Positions are in animals: 0 is the middle of the body, 1 the farthest point of the
    animal, y is up."""

    def __init__(s, m, full, n=DEGREE, seg=3000, even=False):
        dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
        cy, cx = np.unravel_index(dt.argmax(), dt.shape)
        k = full / m.shape[0]
        q = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)[
            :, 0
        ].astype(float)
        R = np.hypot(q[:, 0] - cx, q[:, 1] - cy).max()
        z = ((q[:, 0] - cx) - 1j * (q[:, 1] - cy)) / R
        s.R, s.cx, s.cy, s.n, s.m, s.small = (
            R * k,
            (cx + 0.5) * k - 0.5,
            (cy + 0.5) * k - 0.5,
            n,
            m,
            (cx, cy, R),
        )
        s.box = (z.real.min(), z.real.max(), z.imag.min(), z.imag.max())
        low = np.nonzero(m[:, cx])[0]
        s.foot = 1j * (cy - (low[-1] - FOOT * (low[-1] - low[0]))) / R

        def walk(z, k):
            zz = np.r_[z, z[:1]]
            d = np.r_[0, np.cumsum(abs(np.diff(zz)))]
            u = np.linspace(0, d[-1], k, endpoint=False)
            return np.interp(u, d, zz.real) + 1j * np.interp(u, d, zz.imag), d[-1]

        z, L = walk(z, seg * 4)
        f = np.fft.fftfreq(len(z))
        z = np.fft.ifft(np.fft.fft(z) * np.exp(-2 * (np.pi * f * 0.0035 / L * len(z)) ** 2))
        z, _ = walk(z, seg)
        s.z = z
        e = np.roll(z, -1)
        h = abs(e - z)
        d = (e - z) / h
        mid = (z + e) / 2
        s.out = -1j if (z * np.conj(e)).imag.sum() < 0 else 1j
        A = np.zeros((seg + 1, seg + 1))
        F = lambda x, y: 0.5 * x * np.log(x * x + y * y + 1e-300) - x + y * np.arctan2(x, y + 1e-300)
        for i in range(0, seg, 500):
            u = (mid[i : i + 500, None] - z) * np.conj(d)
            x, y = u.real, abs(u.imag)
            A[i : i + 500, :seg] = (F(x, y) - F(x - h, y)) / h
        A[:seg, seg] = -1
        A[seg, :seg] = 1
        r = np.zeros(seg + 1)
        r[seg] = 1
        v = np.linalg.solve(A, r)
        del A
        w = np.clip(v[:seg], 0, None) if not even else h.copy()
        w /= w.sum()
        t = np.interp((np.arange(n) + 0.5) / n, np.r_[0, np.cumsum(w)], np.arange(seg + 1))
        i = t.astype(int) % seg
        s.w = z[i] + (e[i] - z[i]) * (t % 1)
        s.lc = math.log(FLOOR) - n * v[seg]
        s.table()
        s.q0 = complex(np.exp(s.log(np.zeros(1, complex))[0][0]))
        s.b = s.foot - s.q0  # so the whole inside goes to the foot

    def table(s, half=1.5, G=400, K=14):
        """log of the product about each of G x G cells: far ones as a series, near ones listed"""
        h = 2 * half / G
        g = -half + h * (np.arange(G) + 0.5)
        c = (g[None] + 1j * g[:, None]).ravel()
        T = np.zeros((G * G, K + 1), complex)
        near = []
        for i in range(0, G * G, 8192):
            d = c[i : i + 8192, None] - s.w
            far = abs(d) > 3 * h
            v = np.where(far, 1 / np.where(far, d, 1), 0)
            p = v.copy()
            T[i : i + 8192, 0] = np.log(np.where(far, d, 1)).sum(1) + s.lc
            for k in range(1, K + 1):
                T[i : i + 8192, k] = (-1) ** (k + 1) / k * p.sum(1)
                p *= v
            near += [np.nonzero(~r)[0] for r in far]
        s.half, s.G, s.T, s.c = half, G, T, c
        s.nn = np.array([len(v) for v in near], np.int32)
        s.near = np.zeros((G * G, max(1, s.nn.max())), np.int32)
        for i, v in enumerate(near):
            s.near[i, : len(v)] = v

    def log(s, x):
        """log of the product (on any branch) and its slope"""
        h = 2 * s.half / s.G
        i = np.clip(((x.real + s.half) / h).astype(int), 0, s.G - 1)
        j = np.clip(((x.imag + s.half) / h).astype(int), 0, s.G - 1)
        c = j * s.G + i
        e = x - s.c[c]
        T = s.T[c]
        L = T[:, -1].copy()
        D = np.zeros_like(L)
        p = np.ones_like(L)
        for k in range(T.shape[1] - 2, -1, -1):
            D = D * e + L
            L = L * e + T[:, k]
        for k in range(s.near.shape[1]):
            q = np.nonzero(s.nn[c] > k)[0]
            if not len(q):
                break
            d = x[q] - s.w[s.near[c[q], k]]
            d[d == 0] = 1e-30
            p[q] *= d
            D[q] += 1 / d
        return L + np.log(p), D

    def P(s, x):
        return s.b + np.exp(s.log(np.atleast_1d(np.asarray(x, complex)))[0])

    def back(s, y, x):
        """the point near x that the formula sends to y"""
        t = np.log(y - s.b)
        for _ in range(60):
            L, D = s.log(np.array([x]))
            e = t - L[0]
            e -= 2j * np.pi * round(e.imag / (2 * np.pi))
            st = e / D[0]
            x = x + st * min(1, 0.3 * abs(2 * np.pi / D[0]) / (abs(st) + 1e-300))
        return x

    def sites(s, reach=5):
        """for each wished direction the root about which the coast runs most evenly"""
        n = s.n
        e = np.array([s.w[(np.arange(n) + k) % n] for k in range(-reach, reach + 1)])
        d = np.diff(e, axis=0)
        t = (d / abs(d)).mean(0)
        gap = abs(d).mean(0)
        rough = np.std(np.log(abs(d)), 0) + 12 * (1 - abs(t))
        up = t / abs(t) * s.out
        cost = lambda a: (
            rough
            + 1.2 * (1 - (up * np.exp(-1j * a)).real)
            - 0.3 * np.log(gap / np.median(gap))
            + 9 * (abs(d).max(0) > WIDE[0] * 0.6)
        )
        return [int(np.argmin(cost(a))) for a in SITES], up, gap


# ---------------------------------------------------------------- what one sees at a point
NO = (-1, 0.0, 0.0, 0.0, 0.0, 0j, 0j, 0j, 0j, 0j)  # the last beetle is not being unbent


def shade(s, x, f, share, bend=NO, deep=10):
    """x: points, f: size of a screen pixel, share: how much of it one sample stands for. Linear light.
    The photograph where the point is on the animal; else it goes through the formula, and again."""
    N = len(x)
    col = np.zeros((N, 3), np.float32)
    if nb is not None:
        _shade(
            x,
            f,
            share,
            bend,
            deep,
            col,
            s.at,
            s.pos,
            s.cx,
            s.cy,
            s.R,
            s.foot,
            s.q0,
            s.half,
            s.G,
            s.T,
            s.c,
            s.near,
            s.nn,
            s.w,
            _LUT,
        )
        return col
    T = np.ones(N)
    start = x
    ids = np.arange(N)
    f = np.full(N, f)
    lit = np.ones(N)
    keep = np.ones(N)
    at, flat, k, show, dim, xc, Dc, v0, Lc, Gc = bend
    for step in range(deep):
        ok = abs(x) < 1.25
        ids, x, f, lit, keep = ids[ok], x[ok], f[ok], lit[ok], keep[ok]
        if not len(ids):
            break
        fm = f * s.R
        c = look(s, x, fm * share)
        l = lit * keep * smooth(np.log2(np.maximum(fm, 1e-9)), *DARK) * (1 - dim if step <= at else 1)
        a = c[:, 3] * (1 - show if step <= at else 1)
        col[ids] += (_LUT[(c[:, :3] * 1023 + 0.5).astype(int)] * (T[ids] * l)[:, None]).astype(
            np.float32
        )
        T[ids] *= 1 - a
        ok = (T[ids] > 0.02) & (fm < s.R * 0.7)
        ids, x, f, keep = ids[ok], x[ok], f[ok], keep[ok]
        if not len(ids):
            break
        L, D = s.log(x)
        ok = L.real < 9
        ids, x, f, keep, L, D = ids[ok], x[ok], f[ok], keep[ok], L[ok], D[ok]
        y = np.exp(L)
        dy = y * D
        y = y - s.q0
        y[y == 0] = 1e-30
        D = dy / y
        if step == at:
            g = np.log(y) - Lc
            af = Gc * (start[ids] - xc)
            g = g + 2j * np.pi * np.round((af - g).imag / (2 * np.pi))
            g = g + (af - g) * flat
            D = D + (Dc - D) * flat
            u = 1 + k * g
            u[u == 0] = 1e-30
            ok = g.real < 9
            g = np.minimum(g.real, 9) + 1j * g.imag
            y = v0 * (np.exp(np.log(u) / k) if k > 1e-5 else np.exp(g))
            dy = y / u * D
            side = 1 - smooth(abs(np.angle(u)), 0.62 * np.pi, 0.86 * np.pi)
            r = 1 - smooth(k, 0.80, 1.0)
            lit = (r * side + 1 - r) * (r * smooth(abs(y), FLOOR, 3 * FLOOR) + 1 - r)
        else:
            ok = abs(y) < 3.3
            lit = smooth(abs(y), FLOOR, 3 * FLOOR)
            keep = keep * (1 - smooth(2 * np.pi / abs(D), *WIDE))
        f = f * abs(dy)
        y = s.foot + y
        ids, x, f, lit, keep = ids[ok], y[ok], f[ok], lit[ok], keep[ok]
    return col


_LUT = lin(np.arange(1024) / 1023).astype(np.float32)


def look(s, x, fm):
    lod = np.clip(np.log2(np.maximum(fm, 1e-9)), 0, len(s.pos) - 1.001)
    l = lod.astype(int)
    f = lod - l
    out = 0
    px = s.cx + x.real * s.R
    py = s.cy - x.imag * s.R
    for q, wt in ((l, 1 - f), (l + 1, f)):
        y0, x0, h, w = s.pos[q].T
        k = 2.0**q
        u = np.clip((px + 0.5) / k - 0.5, 0, w - 1.001) + x0
        v = np.clip((py + 0.5) / k - 0.5, 0, h - 1.001) + y0
        i, j = u.astype(int), v.astype(int)
        u, v = (u - i)[:, None], (v - j)[:, None]
        A = s.at
        out = (
            out
            + (
                (A[j, i] * (1 - u) + A[j, i + 1] * u) * (1 - v)
                + (A[j + 1, i] * (1 - u) + A[j + 1, i + 1] * u) * v
            )
            * wt[:, None]
        )
    return out / 255


if nb is not None:

    @nb.njit
    def _s(v, a, b):
        v = min(max((v - a) / (b - a), 0.0), 1.0)
        return v * v * (3 - 2 * v)

    @nb.njit(parallel=True)
    def _shade(
        X, F, share, bend, deep, col, A, pos, cx, cy, R, b, q_, half, G, TT, cc, near, nn, w, lut
    ):
        at, flat, k, show, dim, xc, Dc, v0, Lc, Gc = bend
        h = 2 * half / G
        K = TT.shape[1] - 1
        lv = len(pos) - 1.001
        for q in nb.prange(len(X)):
            x = X[q]
            f = F
            T = 1.0
            lit = 1.0
            keep = 1.0
            for step in range(deep):
                if not abs(x) < 1.25:
                    break
                fm = max(f * R, 1e-9)
                lod = min(max(math.log2(max(fm * share, 1e-9)), 0.0), lv)
                l0 = int(lod)
                lf = lod - l0
                px = cx + x.real * R
                py = cy - x.imag * R
                r0 = g0 = b0 = a0 = 0.0
                for z in range(2):
                    p = pos[l0 + z]
                    m = 1.0 / (1 << (l0 + z))
                    wt = lf if z else 1 - lf
                    u = min(max((px + 0.5) * m - 0.5, 0.0), p[3] - 1.001) + p[1]
                    v = min(max((py + 0.5) * m - 0.5, 0.0), p[2] - 1.001) + p[0]
                    i = int(u)
                    j = int(v)
                    u -= i
                    v -= j
                    for jj, ii, ww in (
                        (j, i, (1 - u) * (1 - v)),
                        (j, i + 1, u * (1 - v)),
                        (j + 1, i, (1 - u) * v),
                        (j + 1, i + 1, u * v),
                    ):
                        t = ww * wt
                        r0 += A[jj, ii, 0] * t
                        g0 += A[jj, ii, 1] * t
                        b0 += A[jj, ii, 2] * t
                        a0 += A[jj, ii, 3] * t
                l = (
                    T
                    * lit
                    * keep
                    * _s(math.log2(fm), DARK[0], DARK[1])
                    * (1 - dim if step <= at else 1.0)
                )
                e = 1023 / 255.0
                col[q, 0] += lut[int(r0 * e + 0.5)] * l
                col[q, 1] += lut[int(g0 * e + 0.5)] * l
                col[q, 2] += lut[int(b0 * e + 0.5)] * l
                a = a0 / 255
                if step <= at:
                    a *= 1 - show
                T *= 1 - a
                if T <= 0.02 or fm >= R * 0.7:
                    break
                i = min(max(int((x.real + half) / h), 0), G - 1)
                j = min(max(int((x.imag + half) / h), 0), G - 1)
                c = j * G + i
                e_ = x - cc[c]
                L = TT[c, K]
                D = 0j
                p_ = 1 + 0j
                for n in range(K - 1, -1, -1):
                    D = D * e_ + L
                    L = L * e_ + TT[c, n]
                for n in range(nn[c]):
                    d = x - w[near[c, n]]
                    if d == 0:
                        d = 1e-30 + 0j
                    p_ *= d
                    D += 1 / d
                y = np.exp(L) * p_
                dy = y * D
                y -= q_
                if not abs(y) < 8000.0:
                    break
                if y == 0:
                    y = 1e-30 + 0j
                D = dy / y
                if step == at:
                    g = np.log(y) - Lc
                    af = Gc * (X[q] - xc)
                    g += 2j * np.pi * np.round((af - g).imag / (2 * np.pi))
                    g += (af - g) * flat
                    D += (Dc - D) * flat
                    if g.real >= 9:
                        break
                    u_ = 1 + k * g
                    if u_ == 0:
                        u_ = 1e-30 + 0j
                    y = v0 * (np.exp(np.log(u_) / k) if k > 1e-5 else np.exp(g))
                    dy = y / u_ * D
                    r = 1 - _s(k, 0.80, 1.0)
                    side = 1 - _s(abs(math.atan2(u_.imag, u_.real)), 0.62 * np.pi, 0.86 * np.pi)
                    lit = (r * side + 1 - r) * (r * _s(abs(y), FLOOR, 3 * FLOOR) + 1 - r)
                else:
                    if abs(y) >= 3.3:
                        break
                    lit = _s(abs(y), FLOOR, 3 * FLOOR)
                    keep *= 1 - _s(2 * np.pi / abs(D), WIDE[0], WIDE[1])
                f *= abs(dy)
                x = b + y


def picture(s, c, a, w, h, S=2, bend=NO):
    """c: the middle of the frame, a: size of a screen pixel; its angle is the turn of the camera"""
    o = (np.arange(S) + 0.5) / S - 0.5
    out = np.zeros((h, w, 3), np.uint8)
    st = max(16, (1458000 if nb is not None else 162000) // w)
    X = np.arange(w) - w / 2 + 0.5
    for y0 in range(0, h, st):
        Y = np.arange(y0, min(h, y0 + st)) - h / 2 + 0.5
        z = (X[None] - 1j * Y[:, None]).ravel()
        v = shade(s, c + z * a, abs(a), 1, bend)
        lit = (v.max(1) > 2e-5).reshape(-1, w).astype(np.uint8)  # black stays black
        q = np.nonzero(cv2.dilate(lit, np.ones((7, 7), np.uint8)).ravel())[0]
        v[:] = 0
        z = z[q]
        t = 0
        for m in o:
            for n in o:
                t = t + shade(s, c + (z + m - 1j * n) * a, abs(a), 1 / S, bend)
        v[q] = t / S / S
        out[y0 : y0 + st] = byte(v).reshape(-1, w, 3)
    return out


# ---------------------------------------------------------------- the dive
class Dive:
    """keys: the photograph; a beetle on its coast; one on that one's coast; ...; the last is unbent"""

    def __init__(d, s):
        d.s = s
        x0, x1, y0, y1 = s.box
        mid = (x0 + x1) / 2 + 1j * (y0 + y1) / 2
        a0 = max((y1 - y0) / (H * 0.86), (x1 - x0) / (W * 0.90))
        k, up, gap = s.sites()
        d.k = k
        n = len(k)
        d.n = n
        d.mid, d.a0 = mid, a0
        v0 = mid - s.foot
        d.v0 = v0
        c, a = [mid], [a0 + 0j]
        chains = []
        for j in range(1, n + 1):
            x = mid
            ch = [mid]
            for i in range(j - 1, -1, -1):
                x = s.back(x, s.w[k[i]] + up[k[i]] * gap[k[i]] * 0.3)
                ch.insert(0, x)
            g = 1.0
            for x in ch[:-1]:
                L, D = s.log(np.array([x]))
                g = g * np.exp(L[0]) * D[0]
            c.append(ch[0])
            a.append((abs(v0) * 2 * np.pi * SPAN / W if j < n else a0) / g)
            chains.append(ch)
        d.c, d.a = c, a
        x = chains[-1][n - 1]
        L, D = s.log(np.array([x]))
        Q = np.exp(L[0])
        d.end = (c[-1], D[0] * Q / v0, v0, np.log(v0), a0 / a[-1] / v0)
        d.long = sum(SECONDS)
        d.turned = abs(g / Q / D[0])
        d.keys = [abs(v) for v in a]
        u = np.linspace(0, 1, 2001)
        q = u - CALM * np.sin(2 * np.pi * u) / (2 * np.pi)
        fm = np.log2(d.keys[-2] * (d.keys[-1] / d.keys[-2]) ** q * d.turned * s.R)
        d.start = float(u[np.argmax(fm < -2.3)])

    def at(d, t):
        u = t % d.long
        j = 0
        while u >= SECONDS[j]:
            u -= SECONDS[j]
            j += 1
        u /= SECONDS[j]
        q = u - CALM * math.sin(2 * math.pi * u) / (2 * math.pi)
        r = np.log(d.a[j + 1] / d.a[j])
        r = r.real + 1j * math.remainder(r.imag, 2 * math.pi)
        a = np.exp(r * q)
        bend = NO
        if j == d.n - 1:
            fm = math.log2(abs(d.a[j] * a) * d.turned * d.s.R)
            on = lambda p, e: float(smooth(-fm, p, e))
            u0 = d.start
            k = min(max((u - u0) / (1 - u0), 0), 1)
            k = k**3 * (10 - 15 * k + 6 * k * k)
            bend = (j, on(1.5, 2.4), k, on(1.1, 1.5), on(0.4, 1.2), *map(complex, d.end))
        w = min(q / 0.86, 1)  # the next beetle comes to the middle well before it is large
        w = w**3 * (10 - 15 * w + 6 * w * w)
        return d.c[j + 1] - (d.c[j + 1] - d.c[j]) * a * (1 - w), d.a[j] * a, bend

    def frame(d, t, S=3):
        c, a, b = d.at(t)
        return picture(d.s, c, a, W, H, S, b)


def sign(im, line):
    """the words, bottom left, on ground that is softly darkened under them"""
    from PIL import Image, ImageDraw, ImageFont

    h, w = im.shape[:2]
    k = (w if w <= h else h * W / H) / W  # size of the letters against a film 1080 px wide
    size, edge = 34 * k, 36 * k
    try:
        f = ImageFont.truetype("consola.ttf", round(size))
    except OSError:
        f = ImageFont.load_default(round(size))
    step = [f.getlength(c) + 0.06 * size for c in line]
    top = h - edge - 0.8 * size  # of the capitals
    y0 = max(0, int(top - 80 * k))
    down = smooth(np.arange(y0, h), top - 78 * k, top - 10 * k)[:, None]
    along = 1 - smooth(np.arange(w), edge + sum(step) + 20 * k, edge + sum(step) + 260 * k)[None]
    im = im.copy()
    im[y0:] = (im[y0:] * (1 - 0.88 * down * along)[..., None] + 0.5).astype(np.uint8)
    p = Image.fromarray(im)
    g = ImageDraw.Draw(p)
    x = edge
    for c, a in zip(line, step):
        g.text((x, h - edge), c, font=f, fill=(170, 170, 170), anchor="ls")
        x += a
    return np.array(p)


# ---------------------------------------------------------------- the check
def check(m, full, s):
    """how well the points that never leave cover the animal; also with roots spread by length alone"""
    out = {}
    cx, cy, R = s.small
    h, w = m.shape
    k = 3
    Y, X = np.mgrid[1:h:k, 1:w:k]
    x = ((X - cx) - 1j * (Y - cy)).ravel() / R
    ref = m[1::k, 1::k].ravel() > 0
    for name, c in (
        ("charge", s),
        ("four_times", Coast(m, full, 4 * s.n)),
        ("by_length", Coast(m, full, even=True)),
    ):
        z = x.copy()
        ids = np.arange(len(z))
        for _ in range(12):
            z = z[ok := abs(z) < 1.49]
            ids = ids[ok]
            y = np.full(len(z), 9 + 0j)
            for i in range(0, len(z), 200000):
                L = c.log(z[i : i + 200000])[0]
                y[i : i + 200000] = c.b + np.exp(np.minimum(L.real, 3) + 1j * L.imag)
            z = y
        stay = np.zeros(len(x), bool)
        stay[ids[abs(z) < 1.49]] = True
        out[name] = {
            "animal_that_stays": round(float((stay & ref).sum() / ref.sum()), 4),
            "ground_that_leaves": round(float((~stay & ~ref).sum() / (~ref).sum()), 4),
        }
    return out


# ---------------------------------------------------------------- the whole
def film(d, out, part, line):
    fr = os.path.join(out, "frames")
    os.makedirs(fr, exist_ok=True)
    N = round(d.long * FPS)
    i0, n = part
    for i in range(i0, N, n):
        p = os.path.join(fr, "%05d.png" % i)
        if os.path.exists(p):
            continue
        im = sign(d.frame(i / FPS), line)
        q = p[:-4] + ".tmp.png"
        cv2.imwrite(q, im[..., ::-1])
        os.replace(q, p)
        if i % 30 < n:
            print("frame", i, "of", N, flush=True)
    if len([1 for f in os.listdir(fr) if f.endswith(".png") and "tmp" not in f]) < N:
        print("frames are missing: another part has them")
        return None
    exe = shutil.which("ffmpeg")
    if not exe:
        print("no ffmpeg: the frames are left")
        return "frames"
    dst = os.path.join(out, "coast.mp4")
    rate = int(LIMIT * 8 / d.long * 0.985)
    # a fresh picture in the stream shows as a jump of fine detail: put it where the dive is fastest
    keys = ",".join(["0"] + ["%.3f" % (sum(SECONDS[:j]) + SECONDS[j] * 0.45) for j in range(d.n)])
    with tempfile.TemporaryDirectory(dir=out) as tmp:
        for k in (1, 2):
            subprocess.run(
                [
                    exe,
                    "-y",
                    "-loglevel",
                    "error",
                    "-framerate",
                    str(FPS),
                    "-i",
                    os.path.join(fr, "%05d.png"),
                    "-c:v",
                    "libx264",
                    "-preset",
                    "slower",
                    "-g",
                    "9999",
                    "-force_key_frames",
                    keys,
                    "-x264-params",
                    "scenecut=0:bframes=0:ipratio=1.0:qcomp=0.6:rc-lookahead=90:trellis=0:psy-rd=0.6,0"
                    + ":no-dct-decimate=1:no-fast-pskip=1:deadzone-inter=8:deadzone-intra=11",
                    "-b:v",
                    str(rate),
                    "-pass",
                    str(k),
                    "-passlogfile",
                    os.path.join(tmp, "p"),
                    "-pix_fmt",
                    "yuv420p",
                    "-vf",
                    "scale=out_color_matrix=bt709:out_range=tv",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-colorspace",
                    "bt709",
                    "-color_range",
                    "tv",
                    "-movflags",
                    "+faststart",
                    "-an",
                ]
                + (["-f", "null", os.devnull] if k == 1 else [dst]),
                check=True,
            )
    return "coast.mp4"


def main():
    p = argparse.ArgumentParser()
    [p.add_argument(k) for k in ("--master", "--outline", "--look")]
    p.add_argument("--turn", type=int, default=0)
    p.add_argument("--out", required=True)
    p.add_argument("--only", default="film,still,row")
    p.add_argument("--part", default="0/1")
    p.add_argument("--check", action="store_true")
    o = p.parse_args()
    a = read(o.master)
    if a.ndim != 3 or a.dtype not in (np.uint8, np.uint16):
        lacks("a colour picture of 8 or 16 bits")
    os.makedirs(o.out, exist_ok=True)
    m = outline(o.outline, a)
    at, pos, m = sheet(a, m, o.turn % 4)
    full = int(pos[0][2])
    s = Coast(m, full)
    s.at, s.pos = at, pos
    d = Dive(s)
    files = []
    num = {
        "degree": s.n,
        "seconds": d.long,
        "generations": d.n,
        "turned_about": [round(s.foot.real, 4), round(s.foot.imag, 4)],
        "magnification_of_the_dive": float("%.3g" % (d.keys[0] / d.keys[-1])),
        "numba": nb is not None,
        "cut_by_the_frame": bool(m[0].any() or m[-1].any() or m[:, 0].any() or m[:, -1].any()),
    }
    if num["cut_by_the_frame"]:
        num["note"] = CUT
        print(CUT)
    print(num, flush=True)
    if o.look:
        for t in o.look.split(","):
            n = "look-%06.2f.png" % float(t)
            cv2.imwrite(os.path.join(o.out, n), sign(d.frame(float(t), 2), LINE)[..., ::-1])
            files.append(n)
    else:
        if o.check:
            num["check"] = check(m, full, s)
            print(num["check"], flush=True)
        if "still" in o.only:
            k = 6000 / H
            im = picture(s, d.mid, d.a0 / k, round(W * k), 6000, 2)
            cv2.imwrite(os.path.join(o.out, "coast-still.jpg"), sign(im, LINE)[..., ::-1], [1, 92])
            files.append("coast-still.jpg")
        if "row" in o.only:
            a = d.a[1] * W / 9000 * 4.6 / SPAN  # 4.6 beetles of the first coast, side by side
            im = sign(picture(s, d.c[1], a, 9000, 3200, 2), LINE)
            cv2.imwrite(os.path.join(o.out, "coast-row.jpg"), im[..., ::-1], [1, 92])
            files.append("coast-row.jpg")
        if "film" in o.only:
            f = film(d, o.out, tuple(int(v) for v in o.part.split("/")), LINE)
            files += [f] if f else []
    json.dump(
        {
            "files": files,
            "marks": "Photograph captured, coast computed: one polynomial of degree %d." % s.n,
            "numbers": num,
        },
        open(os.path.join(o.out, "made.json"), "w"),
        indent=1,
    )


if __name__ == "__main__":
    main()

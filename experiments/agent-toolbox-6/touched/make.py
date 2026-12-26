"""Everything that ever touched it: the marks on one insect's shell are kept and the insect is taken away.

python make.py --master PICTURE --outline OUTLINE --out FOLDER [--turn N] [--no-film]

Finds the thin scratches and hairlines on the shell, sets its own bar by a control in which no line can be, and
leaves: a large still made of nothing but the marks (touched.png), the same for a phone (touched.jpg), a film in
which they arrive one by one (touched.mp4), and made.json. Nothing about one animal is written in here.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import sys, argparse, json, numpy as np, cv2

cv2.setNumThreads(4)
RIM = 0.025
NA = 36
T, M = 1024, 256  # directions; tile and its margin, in half-size pixels
E = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def lacks(w):
    print("LACKS: it needs " + w)
    sys.exit(3)


def openpic(p, turn=0):
    """the picture, not read but mapped; turned to the left by quarters"""
    if p.endswith(".npy"):
        a = np.load(p, mmap_mode="r")
    else:
        import tifffile

        try:
            a = tifffile.memmap(p, mode="r")
        except Exception:
            try:
                a = tifffile.imread(p)
            except Exception:
                a = cv2.imread(p, -1)
                a = None if a is None else a[..., 2::-1]
    if a is None or a.ndim != 3 or a.shape[2] < 3:
        lacks("a colour picture as --master")
    return np.rot90(a, turn)[..., :3]


UNIT = lambda a: 65535.0 if a.dtype == np.uint16 else 255.0


def halfgrey(a):
    """half size, one grey: the three colours' logs added, which also hears a red line on green"""
    H, W = a.shape[0] // 2, a.shape[1] // 2
    o = np.empty((H, W), "f4")
    for y in range(0, H, 256):
        b = np.asarray(a[2 * y : 2 * min(H, y + 256), : 2 * W]).astype("f4") * (255 / UNIT(a))
        b = b.reshape(b.shape[0] // 2, 2, W, 2, 3).mean((1, 3))
        o[y : y + 256] = np.exp(np.log(b + 6).mean(2)) - 6
    return o


def body_of(mask, H, W):
    """the trunk: what is left of the outline when legs and feelers are opened away"""
    m = (mask > 0).astype("u1")
    s = 4
    q = cv2.resize(m, (m.shape[1] // s, m.shape[0] // s), interpolation=cv2.INTER_AREA)
    q = cv2.copyMakeBorder(q, 120, 120, 120, 120, cv2.BORDER_REPLICATE)
    wid = q.sum(1).max()
    r = int(wid * 0.16)
    e = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    q = cv2.morphologyEx(q, cv2.MORPH_OPEN, e)[120:-120, 120:-120]
    return cv2.resize(q * 255, (W, H), interpolation=cv2.INTER_LINEAR) > 127


def detail(Y, body):
    """log brightness less its surroundings, in units of its own local unrest, so lamp and shade count alike"""
    eps = max(1.0, 0.35 * np.median(Y[body]))
    g = np.log(Y + eps)
    bf = body.astype("f4")
    b = cv2.GaussianBlur(g * body, (0, 0), 9) / (cv2.GaussianBlur(bf, (0, 0), 9) + 1e-3)
    d = (g - b) * body
    del g, b
    s = np.sqrt(
        cv2.GaussianBlur(np.clip(d, -0.6, 0.6) ** 2, (0, 0), 40)
        / (cv2.GaussianBlur(bf, (0, 0), 40) + 1e-3)
    )
    s = np.maximum(s, 0.35 * np.median(s[body]))
    z = (np.clip(d / s, -1.6, 1.6) * body).astype("f4")
    del d, s
    # what is no line: lumps that a disc wider than any scratch still fits into, and pits and tufts, where all is unrest
    lump = cv2.dilate(cv2.morphologyEx(z, cv2.MORPH_OPEN, E(5)), E(1)) > 0.45
    busy = cv2.GaussianBlur((np.abs(z) > 0.9).astype("f4"), (0, 0), 5) > 0.5
    pit = cv2.dilate(cv2.morphologyEx(busy.astype("u1"), cv2.MORPH_OPEN, E(13)), E(2)) > 0
    on = body & ~pit
    z -= np.maximum(cv2.morphologyEx(z, cv2.MORPH_OPEN, E(3)), 0)
    z[lump | ~on] = 0
    return z, on


def scramble(z, B=9, seed=1):
    """the control: the same specks and glints cut into crooked crumbs of 9 pixels, each turned and moved. No line is left"""
    r = np.random.default_rng(seed)
    H, W = z.shape
    h, w = H // B + 3, W // B + 3
    cy = (np.arange(h)[:, None] - 1 + r.uniform(0, 1, (h, w))) * B
    cx = (np.arange(w)[None] - 1 + r.uniform(0, 1, (h, w))) * B
    oy, ox = r.integers(-70, 71, (2, h, w))
    k = r.integers(0, 4, (h, w))
    o = np.zeros_like(z)
    for y in range(0, H, 256):
        yy, xx = np.mgrid[y : min(H, y + 256), :W].astype("i4")
        gy, gx = yy // B + 1, xx // B + 1
        best = np.full(yy.shape, 1e9, "f4")
        sy = np.zeros_like(yy)
        sx = np.zeros_like(xx)
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                u, v = gy + a, gx + b
                dy = yy - cy[u, v]
                dx = xx - cx[u, v]
                d = dy * dy + dx * dx
                q = d < best
                best[q] = d[q]
                t = k[u, v]
                py = np.where(t == 0, dy, np.where(t == 1, dx, np.where(t == 2, -dy, -dx)))
                px = np.where(t == 0, dx, np.where(t == 1, -dy, np.where(t == 2, -dx, dy)))
                sy[q] = (cy[u, v] + oy[u, v] + py)[q]
                sx[q] = (cx[u, v] + ox[u, v] + px)[q]
        o[y : y + 256] = z[np.clip(sy, 0, H - 1), np.clip(sx, 0, W - 1)]
    return o


WID = ((0.9, 3), (1.7, 5))  # width of the stroke and where its two neighbours lie


def kernels():
    R = 12
    yy, xx = np.mgrid[-R : R + 1, -R : R + 1].astype("f4")
    out = []
    for sg, _ in WID:
        for k in range(NA):
            t = np.pi * k / NA
            u = xx * np.cos(t) + yy * np.sin(t)
            v = -xx * np.sin(t) + yy * np.cos(t)
            q = np.exp(-v * v / 2 / sg**2 - u * u / 2 / 3.5**2)
            out.append((q / q.sum()).astype("f4"))
    return out


def stroke(z, k):
    """how much brighter a short stroke is than BOTH its neighbours, in units of the local unrest"""
    best = None
    for i, (sg, d) in enumerate(WID):
        c = cv2.filter2D(z, -1, field.K[i * NA + k])
        a = np.pi * k / NA + np.pi / 2
        dx, dy = int(round(d * np.cos(a))), int(round(d * np.sin(a)))
        r = c - np.maximum(np.roll(c, (dy, dx), (0, 1)), np.roll(c, (-dy, -dx), (0, 1)))
        best = r if best is None else np.maximum(best, r)
    return (np.clip(best, 0, 1.7) * 150).astype("u1")


def offsets():
    S = [-8, -4, 0, 4, 8]
    B = [-2, -1, 0, 1, 2]
    o = np.zeros((3, len(B), len(S), NA), np.int32)
    for b, bend in enumerate(B):
        for i, s in enumerate(S):
            for k in range(NA):
                a = np.pi * k / NA + np.pi / NA * bend * s / 12.0 * 0.45
                o[:, b, i, k] = (
                    round(s * np.cos(a)),
                    round(s * np.sin(a)),
                    int(round(k + bend * s / 12.0 * 0.9)) % NA,
                )
    return o


def field(z, on):
    """for each place and direction: how well a line, straight or gently bent, is there along ALL of its length"""
    OX, OY, OK = field.O
    H, W = z.shape
    m = 13
    R = []
    for k in range(NA):
        R.append(stroke(z, k))
    V = np.zeros((H, W, NA), "u1")
    h, w = H - 2 * m, W - 2 * m
    for k in range(NA):
        best = np.zeros((h, w), "u1")
        for b in range(OX.shape[0]):
            sm = np.zeros((h, w), "u2")
            lo = np.full((h, w), 255, "u1")
            for s in range(OX.shape[1]):
                y, x = m + OY[b, s, k], m + OX[b, s, k]
                v = R[OK[b, s, k]][y : y + h, x : x + w]
                sm += v
                np.minimum(lo, v, out=lo)
            np.maximum(best, ((sm // OX.shape[1] + lo) // 2).astype("u1"), out=best)
        V[m:-m, m:-m, k] = best * on[m:-m, m:-m]
    return V


field.K = kernels()
field.O = offsets()


def seeds(V, hi, core):
    """the best place of each small neighbourhood"""
    m = V.max(2)
    q = (m >= hi) & (m == cv2.dilate(m, np.ones((5, 5), "u1")))
    q &= core
    y, x = np.nonzero(q)
    return y, x, V[y, x].argmax(1), m[y, x]


def walk(V, y, x, k, sign, lo, gap, st=1.5, most=700):
    """all seeds walk at once, each along its own line, until the line has been gone for `gap` pixels"""
    H, W, A = V.shape
    N = len(y)
    X = x.astype("f4").copy()
    Y = y.astype("f4").copy()
    t = np.pi * k / A + (0 if sign > 0 else np.pi)
    t = t.astype("f4")
    P = np.zeros((most, N, 3), "f4")
    good = np.zeros(N, int)
    act = np.arange(N)
    da = np.repeat([-1, 0, 1], 3) * np.pi / A * 0.8
    l = np.tile([-0.8, 0, 0.8], 3)
    pen = np.where(da == 0, 1, 0.97) * np.where(l == 0, 1, 0.97)
    for n in range(most):
        tt = t[act, None] + da
        c, s = np.cos(tt), np.sin(tt)
        xx = X[act, None] + st * c - l * s
        yy = Y[act, None] + st * s + l * c
        ix = np.clip(np.rint(xx).astype(int), 0, W - 1)
        iy = np.clip(np.rint(yy).astype(int), 0, H - 1)
        kk = np.rint((tt % np.pi) / np.pi * A).astype(int) % A
        v = V[iy, ix, kk] * pen
        b = v.argmax(1)
        r = np.arange(len(act))
        vm = v[r, b]
        X[act], Y[act], t[act] = xx[r, b], yy[r, b], tt[r, b]
        P[n, act] = np.stack([X[act], Y[act], vm], 1)
        good[act[vm >= lo]] = n + 1
        act = act[(n + 1 - good[act]) * st <= gap]
        if not len(act):
            break
    return P, good


def smooth(p, s=5.0):
    """the path without its wriggles: a scratch is straight or gently bent"""
    r = int(3 * s)
    n = len(p)
    q = p[:, :2].astype("f8")
    m = min(r, n - 1)
    a = 2 * q[0] - q[m:0:-1]
    b = 2 * q[-1] - q[-2 : -m - 2 : -1]
    k = np.exp(-(np.arange(-m, m + 1) ** 2) / 2 / s**2)
    k /= k.sum()
    e = np.concatenate([a, q, b])
    return np.stack([np.convolve(e[:, i], k, "valid") for i in (0, 1)], 1).astype("f4")


def judge(z, L, tau=0.45, cap=1.2, least=3.0):
    """Walk each smoothed path again and keep its best unbroken stretches. Evidence: the sum along it of (contrast - tau),
    contrast being how much the line is brighter than BOTH its sides. Gives (path, evidence, contrast, half width)"""
    out = []
    k = np.exp(-(np.arange(-4, 5) ** 2) / 2 / 1.7**2)
    k /= k.sum()
    for i in range(0, len(L), 400):
        S = [smooth(p) for p in L[i : i + 400]]
        Q = np.concatenate(S)
        G = np.concatenate([np.gradient(q, axis=0) for q in S])
        G /= np.hypot(G[:, 0], G[:, 1])[:, None] + 1e-9
        o = np.arange(-8, 9, dtype="f4")
        X = Q[:, :1] - G[:, 1:] * o
        Y = Q[:, 1:] + G[:, :1] * o
        R = np.concatenate(
            [
                cv2.remap(z, X[j : j + 20000], Y[j : j + 20000], cv2.INTER_LINEAR)
                for j in range(0, len(X), 20000)
            ]
        )
        D = [
            R[:, 8 - w : 9 + w].mean(1)
            - np.maximum(R[:, 8 - a - 1 : 8 - a + 1].mean(1), R[:, 8 + a : 8 + a + 2].mean(1))
            for w, a in ((0, 2), (1, 3), (2, 5), (3, 7))
        ]
        c = 0
        for q in S:
            n = len(q)
            todo = []
            for w, d in enumerate(D):
                d = np.convolve(np.pad(np.minimum(d[c : c + n], cap), 4, mode="edge"), k, "valid")
                todo.append((0, n, d, w))
            c += n

            def run(a0, b0, d):
                e = np.concatenate([[0], np.cumsum((d[a0:b0] - tau) * 1.5)])
                lo = np.minimum.accumulate(e)
                b = int((e - lo).argmax())
                a = int(e[: b + 1].argmin())
                return e[b] - e[a], a0 + a, a0 + b

            rs = [run(0, n, t[2]) for t in todo]
            w = int(np.argmax([r[0] for r in rs]))
            d = todo[w][2]
            st = [(0, n)]
            while st:
                a0, b0 = st.pop()
                if b0 - a0 < 10:
                    continue
                e, a, b = run(a0, b0, d)
                if e < least:
                    continue
                if b - a >= 10:
                    out.append((q[a:b], float(e), float(d[a:b].mean()), w + 0.5))
                st += [(a0, a), (b, b0)]
    return out


def bins(p):
    a = p[np.maximum(np.arange(len(p)) - 2, 0)]
    b = p[np.minimum(np.arange(len(p)) + 2, len(p) - 1)]
    f = (np.arctan2(b[:, 1] - a[:, 1], b[:, 0] - a[:, 0]) % np.pi) / np.pi * 12
    k = f.astype(int) % 12
    return k, (k + np.where(f % 1 > 0.5, 1, -1)) % 12


N7 = np.stack(np.mgrid[-3:4, -3:4], -1).reshape(-1, 2)


def find(z, on, hi, gap=9, tiles=None):
    """all marks, half-size pixels: (path, evidence, contrast, half width). The surest first in each tile; none twice"""
    H, W = z.shape
    out = []
    S = np.zeros((H, W), "u2")
    for y in range(0, H, T):
        for x in range(0, W, T):
            if tiles is not None and (y // T, x // T) not in tiles:
                continue
            if not on[y : y + T, x : x + T].any():
                continue
            a, b, c, d = max(0, y - M), min(H, y + T + M), max(0, x - M), min(W, x + T + M)
            V = field(z[a:b, c:d], on[a:b, c:d])
            core = np.zeros(V.shape[:2], bool)
            core[y - a : y - a + T, x - c : x - c + T] = 1
            sy, sx, sk, sv = seeds(V, hi, core)
            pp = []
            for i in range(0, len(sy), 2000):
                q = slice(i, i + 2000)
                P1, g1 = walk(V, sy[q], sx[q], sk[q], 1, 0.6 * hi, gap)
                P2, g2 = walk(V, sy[q], sx[q], sk[q], -1, 0.6 * hi, gap)
                pp += [
                    np.concatenate(
                        [P2[: g2[n], n][::-1], [[sx[i + n], sy[i + n], 0]], P1[: g1[n], n]]
                    ).astype("f4")
                    + np.array([c, a, 0], "f4")
                    for n in range(len(g1))
                    if g1[n] + g2[n] >= 12
                ]
            del V, P1, P2
            pp = judge(z, pp)
            pp.sort(key=lambda p: -p[1])
            for m in pp:
                p = m[0]
                k0, k1 = bins(p)
                ix, iy = np.rint(p[:, 0]).astype(int), np.rint(p[:, 1]).astype(int)
                if (S[iy, ix] >> k0 & 1).mean() > 0.3:
                    continue
                yy = np.clip(iy[:, None] + N7[:, 0], 0, H - 1)
                xx = np.clip(ix[:, None] + N7[:, 1], 0, W - 1)
                np.bitwise_or.at(S, (yy, xx), ((1 << k0) | (1 << k1)).astype("u2")[:, None])
                out.append(m)
    return out


def lay(a, marks, most=9.0):
    """every pixel of every mark: place in the picture, which mark, how much, how far along it, and how near to its line"""
    H, W = a.shape[:2]
    out = []
    off = np.arange(-14, 15, dtype="f4")
    for i, m in enumerate(marks):
        p = m[0] * 2 + 0.5
        d = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
        n = max(2, int(d[-1]))
        u = np.linspace(0, d[-1], n)
        q = np.stack([np.interp(u, d, p[:, j]) for j in (0, 1)], 1)
        g = np.gradient(q, axis=0)
        g /= np.hypot(g[:, 0], g[:, 1])[:, None] + 1e-9
        x0, y0 = np.floor(q.min(0)).astype(int) - 18
        x1, y1 = np.ceil(q.max(0)).astype(int) + 19
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(W, x1), min(H, y1)
        c = np.asarray(a[y0:y1, x0:x1]).max(2).astype("f4") * (65535 / UNIT(a))
        r = cv2.remap(
            c,
            (q[:, :1] - x0 - g[:, 1:] * off).astype("f4"),
            (q[:, 1:] - y0 + g[:, :1] * off).astype("f4"),
            cv2.INTER_LINEAR,
            borderMode=cv2.BORDER_REPLICATE,
        )
        f = np.median(r, 0)
        f = f - min(f[:9].min(), f[-9:].min())
        top = f[12:17].max()
        L = R = 1
        while L < most and f[14 - L] > 0.4 * top:
            L += 1
        while R < most and f[14 + R] > 0.4 * top:
            R += 1
        hw = np.clip((L + R) / 2, 1.5, 2 * m[3] + 2.5) + 1.0
        h = int(hw + 0.5)
        # the skin under it and its own light, along its way: only what stands above the skin is the mark
        sk = np.maximum(
            np.minimum(r[:, 14 - h - 4 : 14 - h - 1].mean(1), r[:, 14 + h + 2 : 14 + h + 5].mean(1)), 1
        )
        tp = r[:, 12:17].max(1)
        kk = np.exp(-(np.arange(-20, 21) ** 2) / 2 / 7.0**2)
        kk /= kk.sum()
        P = lambda v: np.convolve(np.pad(v, 20, mode="edge"), kk, "valid")
        sk, tp = P(sk), P(tp)
        far = np.minimum(np.arange(n), np.arange(n)[::-1])
        wd = hw * np.clip((far + 2) / 22, 0.0, 1) ** 0.5 + 0.3
        e = int(hw + 2.5)
        gy, gx = np.mgrid[-e : e + 1, -e : e + 1]
        iq = np.rint(q).astype(int)
        X = (iq[:, 0, None] + gx.ravel()) - x0
        Y = (iq[:, 1, None] + gy.ravel()) - y0
        ds = np.hypot(X + x0 - q[:, 0, None], Y + y0 - q[:, 1, None])
        ok = (X >= 0) & (Y >= 0) & (X < x1 - x0) & (Y < y1 - y0) & (ds < hw + 2.5)
        w = x1 - x0
        key = (Y * w + X)[ok]
        dd = ds[ok]
        ss = np.repeat(np.arange(n), X.shape[1])[ok.ravel()]
        o = np.lexsort((dd, key))
        key, dd, ss = key[o], dd[o], ss[o]
        f = np.r_[True, key[1:] != key[:-1]]
        key, dd, ss = key[f], dd[f], ss[f]
        al = np.clip((wd[ss] + 1 - dd) / 2.2, 0, 1)
        al = al * al * (3 - 2 * al)
        wide = np.clip(hw + 2.5 - dd, 0, 1)
        v = np.clip(((c.ravel()[key] - sk[ss]) / np.maximum(tp[ss] - sk[ss], 1) - 0.12) / 0.45, 0, 1)
        al *= v * v * (3 - 2 * v)
        out.append(
            (
                (key // w + y0) * W + key % w + x0,
                np.full(len(key), i, "i4"),
                (al * 255).astype("u1"),
                (ss / n * 255).astype("u1"),
                (wide * 255).astype("u1"),
            )
        )
    return [np.concatenate(q) for q in zip(*out)]


def company(R, near=36.0, turn=9.0):
    """scratches come in sheaves: a mark is surer when others beside it run the same way. The control has to pass the same rule"""
    from scipy.spatial import cKDTree

    if len(R) < 2:
        return R
    C = np.array([p[0][len(p[0]) // 2] for p in R])
    e = np.array([p[1] for p in R])
    d = np.array([p[0][-1] - p[0][0] for p in R])
    th = np.arctan2(d[:, 1], d[:, 0])
    q = cKDTree(C).query_pairs(2.5 * near, output_type="ndarray")
    i, j = q[:, 0], q[:, 1]
    t = np.degrees(np.abs((th[i] - th[j] + np.pi / 2) % np.pi - np.pi / 2))
    w = np.exp(-((C[i] - C[j]) ** 2).sum(1) / 2 / near**2 - t * t / 2 / turn**2)
    a = np.bincount(i, w * e[j], len(R)) + np.bincount(j, w * e[i], len(R))
    return [(p[0], float(x + min(0.6 * y, x))) + p[2:] for p, x, y in zip(R, e, a)]


def ruled(p):
    """a line that follows the rows or columns of the sensor to a hair is the machine's own, and no scratch"""
    d = np.abs(p[-1] - p[0])
    return d.min() < 0.035 * d.max() and p.std(0).min() < 1.0


def seams(R, tall, wide=6.0, share=0.13):
    """marks that lie one behind the other on one straight line over a good part of the body, many more than on the
    lines beside it, are a seam of the shell"""
    if not R:
        return R
    A = np.array([p[0][0] for p in R])
    B = np.array([p[0][-1] for p in R])
    D = B - A
    L = np.hypot(D[:, 0], D[:, 1]) + 1e-6
    U = D / L[:, None]
    M = (A + B) / 2
    e = np.array([p[1] for p in R])
    bad = np.zeros(len(R), bool)
    g = e > 7
    for i in np.nonzero(g & (L > 40))[0]:
        n = np.array([-U[i, 1], U[i, 0]])
        d = (M - A[i]) @ n
        al = np.abs(U @ U[i]) > 0.995
        q = al & (np.abs(d) < wide)
        s = L[q & g].sum()
        if (
            s > share * tall
            and s > 3 * L[al & g & (np.abs(d) > 3 * wide) & (np.abs(d) < 9 * wide)].sum() / 6
        ):
            bad |= q
    return [p for p, b in zip(R, bad) if not b]


def finder(a, mask, rate=0.15):
    """the marks and the honest part: the bar is set where the control, in which no line can be, gives at most
    `rate` of what the shell gives; for each width by itself"""
    Y = halfgrey(a)
    body = body_of(mask, *Y.shape)
    if body.mean() < 0.02:
        lacks("an outline that is white where the animal is")
    z, on = detail(Y, body)
    del Y
    share = [
        (on[y : y + T, x : x + T].mean(), (y // T, x // T))
        for y in range(0, on.shape[0], T)
        for x in range(0, on.shape[1], T)
    ]
    ct = [q[1] for q in sorted(share, reverse=True)[:6:2]]
    R = [p for p in find(z, on, 30) if not ruled(p[0])]
    s = scramble(z)
    C = [p for p in find(s, on, 30, tiles=ct) if not ruled(p[0])]
    y, x = ct[0][0] * T + 212, ct[0][1] * T + 212
    show = np.stack([z[y : y + 600, x : x + 600], s[y : y + 600, x : x + 600]]).astype("f2")
    at = (y, x)
    # a mark is long for its width, or it is healed but not counted; and the rim, where the shell bends away and has folds of its own, is left out
    long = lambda L: [p if 3 * len(p[0]) >= 9 * (2 * p[3] + 1) else (p[0], 0.0) + p[2:] for p in L]
    dt = cv2.distanceTransform(
        cv2.copyMakeBorder(body.astype("u1"), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5
    )[1:-1, 1:-1]
    rim = RIM * body.sum(1).max()
    inn = lambda L: [
        p for p in L if np.median(dt[p[0][:, 1].astype(int), p[0][:, 0].astype(int)]) > rim
    ]
    tall = body.any(1).sum()
    R, C = seams(R, tall), seams(C, tall)
    return company(inn(long(R))), company(inn(long(C))), ct, body, show, at


def bar(R, C, ct, rate=0.15):
    mid = lambda p: (int(p[0][len(p[0]) // 2, 1]) // T, int(p[0][len(p[0]) // 2, 0]) // T) in ct
    bars = []
    nr = nc = 0
    for w in range(4):
        r = np.array([p[1] for p in R if int(p[3]) == w and mid(p)] + [0])
        c = np.array([p[1] for p in C if int(p[3]) == w] + [0])
        b = next((q for q in np.arange(4, 40, 0.25) if (c > q).sum() <= rate * (r > q).sum()), 99.0)
        bars.append(float(b))
        nr += int((r > b).sum())
        nc += int((c > b).sum())
    return bars, dict(
        bars=bars,
        marks=int(sum(p[1] > bars[int(p[3])] for p in R)),
        same_places_shell=nr,
        same_places_control=nc,
    )


def controls(show, at, R, C, bars, out):
    """the same place twice: the shell, and its crumbs dealt out anew. Above what the finder sees, below what it finds"""
    y, x = at
    P = []
    for v, L in zip(show, (R, C)):
        g = (np.clip(v.astype("f4") / 1.6, -1, 1) * 110 + 128).astype("u1")
        g = np.repeat(cv2.resize(g, None, fx=1.5, fy=1.5)[..., None], 3, 2)
        d = g // 3
        for p in L:
            if p[1] > bars[int(p[3])]:
                cv2.polylines(
                    d,
                    [np.rint((p[0] - [x, y] + 0.5) * 12).astype("i4").reshape(-1, 1, 2)],
                    False,
                    (225, 225, 60),
                    1,
                    cv2.LINE_AA,
                    3,
                )
        P.append(np.vstack([g, d]))
    cv2.imwrite(
        os.path.join(out, "control.jpg"),
        np.hstack([P[0], np.zeros((P[0].shape[0], 12, 3), "u1"), P[1]]),
        [1, 85],
    )


def words(im, t, size, y, x=None, v=150, left=None):
    """one plain line; a font of the system when there is one"""
    from PIL import Image, ImageDraw, ImageFont

    f = None
    for n in ("bahnschrift.ttf", "DejaVuSans.ttf", "Arial.ttf"):
        try:
            f = ImageFont.truetype(n, size)
            break
        except OSError:
            pass
    f = f or ImageFont.load_default(size)
    W = im.shape[1]
    g = Image.new("L", (W, int(size * 1.6)))
    d = ImageDraw.Draw(g)
    sp = size * 0.14
    w = sum(d.textlength(c, font=f) + sp for c in t) - sp
    px = (W - w) / 2 if left is None else left
    for c in t:
        d.text((px, 0), c, font=f, fill=v)
        px += d.textlength(c, font=f) + sp
    g = np.asarray(g)[: im.shape[0] - y, :, None]
    q = im[y : y + len(g)]
    q[:] = np.maximum(q, g) if v > 0 else q


def still(a, R, body, num, out):
    I, K, A = lay(a, R)[:3]
    H, W = a.shape[:2]
    al = np.zeros(H * W, "u1")
    np.maximum.at(al, I, A)
    al = al.reshape(H, W)
    yy = np.nonzero(body.any(1))[0] * 2
    xx = np.nonzero(body.any(0))[0] * 2
    mg = int(0.05 * (xx[-1] - xx[0]))
    y0, y1, x0, x1 = max(0, yy[0] - mg), min(H, yy[-1] + mg), max(0, xx[0] - mg), min(W, xx[-1] + mg)
    J = I[A > 128][::37]
    v = np.sort(np.array([a[j // W, j % W].max() for j in J], "f4") / UNIT(a))
    g = float(np.clip(np.log(0.75) / np.log(np.clip(v[int(0.5 * len(v))], 0.02, 0.98)), 0.3, 1))
    num["curve"] = round(g, 3)
    o = np.empty((y1 - y0 + mg, x1 - x0, 3), "u1")
    o[y1 - y0 :] = 0
    for y in range(0, y1 - y0, 512):
        q = np.asarray(a[y0 + y : min(y1, y0 + y + 512), x0:x1]).astype("f4") / UNIT(a)
        mx = np.maximum(q.max(2, keepdims=True), 1e-4)
        o[y : y + len(q)] = (
            255 * np.minimum(q * mx ** (g - 1), 1) * (al[y0 + y : y0 + y + len(q), x0:x1, None] / 255.0)
            + 0.5
        ).astype("u1")
    n = f"{len(R):,}".replace(",", " ")
    sz = int(min(o.shape[0] * 0.009, o.shape[1] * 0.02))
    words(o, n + " MARKS, SEEN BY ONE LAMP", sz, o.shape[0] - int(mg * 0.75))
    o = o[..., ::-1]
    cv2.imwrite(os.path.join(out, "touched.png"), o, [cv2.IMWRITE_PNG_COMPRESSION, 6])
    for q in (93, 90, 86, 82, 78, 74, 70, 66, 60):
        b = cv2.imencode(".jpg", o, [1, q])[1]
        if len(b) < 5.9e6:
            break
    b.tofile(os.path.join(out, "touched.jpg"))
    return g


def main():
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--master")
    ap.add_argument("--outline")
    ap.add_argument("--turn", type=int, default=0)
    ap.add_argument("--out", default=".")
    ap.add_argument("--no-film", action="store_true")
    ap.add_argument("--at", help="film pictures at these seconds only, for a look")
    o = ap.parse_args()
    if not o.master:
        lacks("the finished picture as --master")
    if not o.outline:
        lacks("the outline of the animal as --outline")
    os.makedirs(o.out, exist_ok=True)
    a = openpic(o.master, o.turn)
    m = np.load(o.outline) if o.outline.endswith(".npy") else cv2.imread(o.outline, 0)
    if m is None:
        lacks("an outline that can be read")
    m = np.rot90(m, o.turn)
    m = m > (m.max() / 2.0)
    f = os.path.join(o.out, "marks.npz")
    if os.path.exists(f):
        q = np.load(f, allow_pickle=True)
        R, C, ct, body = list(q["R"]), list(q["C"]), [tuple(v) for v in q["ct"]], q["body"]
        show, at = q["show"], q["at"]
    else:
        R, C, ct, body, show, at = finder(a, m)
        ob = lambda v: (lambda o: (o.__setitem__(slice(None), v), o)[1])(np.empty(len(v), object))
        np.savez_compressed(f, R=ob(R), C=ob(C), ct=ct, body=body, show=show, at=at)
    bars, num = bar(R, C, ct)
    controls(show, at, R, C, bars, o.out)
    sure = [p for p in R if p[1] > bars[int(p[3])]]
    at = [float(q) for q in o.at.split(",")] if o.at else None
    g = num.get("curve", 0.6) if at else still(a, sure, body, num, o.out)
    print(num)
    if not o.no_film:
        from film import film

        film(a, R, bars, body, m, lay, words, g, len(sure), o.out, at)
    files = [
        f
        for f in ("touched.jpg", "touched.png", "touched.mp4", "frames.jpg", "control.jpg", "marks.npz")
        if os.path.exists(os.path.join(o.out, f))
    ]
    with open(os.path.join(o.out, "made.json"), "w") as f:
        json.dump(
            dict(
                files=files,
                marks="marks, seen by one lamp; the order is ours; photograph captured, motion computed",
                numbers=num,
            ),
            f,
            indent=1,
        )


if __name__ == "__main__":
    main()

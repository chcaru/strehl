"""An insect's eye read from a finished picture: its outline, its dome, and the six-sided net of its facets.

The dome is half an egg: its edge is the eye's edge against the black ground, its height comes from the depth
file where there is one, and is as round as it is wide where there is none. The net is two phases, smooth over
the eye; a facet stands wherever both are whole numbers. They are found by lock-in: the skin is multiplied with
the net's three waves, and what stays in step pulls the net into place, from one clear spot outwards.
"""

import itertools
import cv2, numpy as np
from scipy.optimize import least_squares

DEG, SCALE = 5, 150.0
BLUR = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
count = lambda n: (n + 1) * (n + 2) // 2
POWERS = [(i, t - i) for t in range(DEG + 1) for i in range(t, -1, -1)]


def find(c, y, x):
    """The eye round a place inside it: grown by colour and lightness, then closed to a rounded outline."""
    for part in (28, 45, 70):  # from a wide start, or from a small one in a narrow eye
        g = grown(c, y, x, min(c.shape[:2]) // part)
        if g is not None:
            return g


def grown(c, y, x, start):
    s = BLUR(cv2.medianBlur((c * 255).astype(np.uint8), 7), 2)
    lab = cv2.cvtColor(s, cv2.COLOR_RGB2LAB).astype(np.float32)
    h, w = c.shape[:2]
    yy, xx = np.mgrid[:h, :w]
    R = np.hypot(yy - y, xx - x)
    m = R < start
    for _ in range(14):
        v = lab[m]
        mu = np.median(v, 0)
        d = lab - mu
        D = np.sqrt(np.einsum("...i,ij,...j", d, np.linalg.inv(np.cov(v.T) + np.diag([60, 12, 12])), d))
        g = cv2.morphologyEx(
            ((D < 2.6) & (lab[..., 0] > max(18, 0.33 * mu[0]))).astype(np.uint8),
            cv2.MORPH_OPEN,
            np.ones((7, 7), np.uint8),
        )
        n, L = cv2.connectedComponents(g)
        k = np.bincount(L[m & (L > 0)], minlength=n)
        if n < 2 or not k.any():
            return None
        new = (L == k.argmax()) & (R < R[m].max() * 1.35 + 2)
        done = new.sum() < 1.01 * m.sum()
        m = new  # a third at most in each step
        if done:
            break
    if m[[0, -1]].any() or m[:, [0, -1]].any() or m.sum() < 2000:
        return None  # it ran out of the eye
    g = cv2.morphologyEx(
        np.pad(m.astype(np.uint8), 40), cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (41, 41))
    )[40:-40, 40:-40]
    g = cv2.morphologyEx(g, cv2.MORPH_OPEN, cv2.getStructuringElement(2, (25, 25)))
    cs, _ = cv2.findContours(g, 0, cv2.CHAIN_APPROX_NONE)
    if not cs:
        return None
    hull = cv2.convexHull(max(cs, key=cv2.contourArea))
    g = np.zeros((h, w), np.uint8)
    cv2.drawContours(g, [hull], -1, 1, -1)
    if g.sum() > 0.3 * h * w or m.sum() < 0.6 * g.sum():
        return None
    return g


class Dome:
    def __init__(s, c, g, depth=None):
        """c: picture, g: outline, depth: planes on the same pixels, larger is nearer."""
        s.g = g
        gr = cv2.morphologyEx(
            (BLUR(c.max(2), 1) < 0.035).astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)
        )
        n, L, st, _ = cv2.connectedComponentsWithStats(gr)
        gr = np.isin(L, [i for i in range(1, n) if st[i, 4] > 3000])
        dist = (
            cv2.distanceTransform((~gr).astype(np.uint8), 2, 5) if gr.any() else np.full(g.shape, 99.0)
        )
        cs, _ = cv2.findContours(g, 0, cv2.CHAIN_APPROX_NONE)
        p = max(cs, key=len)[:, 0]
        gy, gx = np.where((dist > 0) & (dist < 1.6))
        near = p[dist[p[:, 1], p[:, 0]] < 16][::3]
        s.edge = len(near) * 3 / len(p)
        q = (
            np.array(
                [(gx[i], gy[i]) for x, y in near for i in [np.argmin((gx - x) ** 2 + (gy - y) ** 2)]],
                float,
            )
            if len(near) > 20
            else p[::3].astype(float)
        )

        def f(t):
            u = q - t[:2]
            C, S = np.cos(t[4]), np.sin(t[4])
            return np.r_[
                (np.hypot(u @ [C, S] / np.exp(t[2]), u @ [-S, C] / np.exp(t[3])) - 1)
                * np.exp((t[2] + t[3]) / 2)
                / np.sqrt(len(q) / 100),
                150 * (t[2] - t[3]),
            ]

        r = np.log(np.sqrt(g.sum()))
        s.t = min(
            (least_squares(f, [*p.mean(0), r, r - 0.2, a], loss="soft_l1") for a in (0, 0.8, 1.6, 2.4)),
            key=lambda r: r.cost,
        ).x
        s.R = float(np.exp((s.t[2] + s.t[3]) / 2))
        s.off = float(np.sqrt(np.mean(f(s.t)[:-1] ** 2) * len(q) / 100))
        s.depth = depth
        s.l = np.zeros(2)
        s.bulge = s.R
        s.px = 1.0

    def e(s, x, y):
        cx, cy, la, lb, th = s.t
        C, S = np.cos(th), np.sin(th)
        X, Y = x - cx, y - cy
        u, v = (X * C + Y * S) * np.exp(-la), (-X * S + Y * C) * np.exp(-lb)
        return (
            u * u + v * v,
            2 * (u * C * np.exp(-la) - v * S * np.exp(-lb)),
            2 * (u * S * np.exp(-la) + v * C * np.exp(-lb)),
        )

    def share(s):  # planes at a net of places inside the eye
        if s.depth is None:
            return None
        ys, xs = np.where(cv2.erode(s.g, np.ones((9, 9), np.uint8))[::12, ::12])
        ys = ys * 12
        xs = xs * 12
        return xs, ys, s.depth[ys, xs]

    def slope(s, x, y, flat=1.0):  # height gained for each pixel to the right and down
        e, ex, ey = s.e(x, y)
        r = np.sqrt(np.clip(1 - e, 0.02, 1))
        zx, zy = flat * (s.l[0] - s.bulge * ex / 2 / r), flat * (s.l[1] - s.bulge * ey / 2 / r)
        m = np.hypot(zx, zy)
        f = np.minimum(1, 6 / (m + 1e-9))
        return zx * f, zy * f


def settle(domes, seen):
    """The domes from two witnesses: the depth file (planes, of unknown thickness) and the facets themselves, which are
    even-sided on the eye and look squeezed where it turns away. seen: for each eye what Skin.starts gives."""
    P = [d.share() for d in domes]
    n = len(domes)

    def f(v):
        out = []
        for i, d in enumerate(domes):
            d.l, d.bulge = v[3 * i + 1 : 3 * i + 3], d.R * np.exp(v[3 * i + 3])
            out.append([1.5 * v[3 * i + 3]])  # as deep as it is wide, unless told
            if P[i] is not None:
                x, y, z = P[i]
                e = d.e(x, y)[0]
                h = (d.l[0] * x + d.l[1] * y + d.bulge * np.sqrt(np.clip(1 - e, 0, 1))) * np.exp(-v[0])
                t = z - h
                t = t - np.median(t)
                out.append(np.arctan(t / 1.0) * 4 / np.sqrt(len(t)))
            else:
                out.append(0.5 * d.l)
            if seen[i]:
                w, x, y, G = (np.array([t[k] for t in seen[i]]) for k in (0, 1, 2, 5))
                zx, zy = d.slope(x, y)
                a, b, c = 1 + zx * zx, zx * zy, 1 + zy * zy
                q = np.sqrt(a * c - b * b)
                D = np.stack([a / q - G[:, 0], 1.4 * (b / q - G[:, 1]), c / q - G[:, 2]], 1)
                m = np.sqrt((D**2).sum(1)) + 1e-9
                w = np.minimum(w, 20) ** 0.5
                out.append(
                    (D * (np.arctan(m / 0.4) * 0.4 / m * w)[:, None]).ravel()
                    * 6
                    / np.sqrt((w * w).sum())
                )
        return np.concatenate(out)

    best = min(
        (least_squares(f, [np.log(px), *([0, 0, 0] * n)]) for px in (12, 24, 48)), key=lambda r: r.cost
    )
    f(best.x)
    return float(np.exp(best.x[0])) if any(p is not None for p in P) else np.nan


def terms(x, y):
    return np.stack([x**i * y**j for i, j in POWERS], -1)


def slopes(x, y):
    return np.stack([i * x ** max(i - 1, 0) * y**j for i, j in POWERS], -1) / SCALE, np.stack(
        [j * x**i * y ** max(j - 1, 0) for i, j in POWERS], -1
    ) / SCALE


class Skin:
    """The fine grain of the eye, evened out, and what a net reads from it."""

    def __init__(s, c, g):
        e = cv2.erode(g, np.ones((9, 9), np.uint8)).astype(np.float32)
        e = BLUR(e, 2) * (e > 0)
        l = np.log(c @ np.float32([0.35, 0.5, 0.15]) + 0.03)
        m = (l - BLUR(l * e, 2) / (BLUR(e, 2) + 1e-6)) * e
        m = m / np.sqrt((BLUR(m * m, 10) + 1e-6) / (BLUR(e, 10) + 1e-3))
        s.m, s.w, s.inside = np.clip(m, -2.2, 2.2) * e, e, e > 0.5
        s.h, s.v = g.shape

    def starts(s, T=48, N=192):
        """Places where the grain shows all three rows of a six-sided net: strength of the weakest row, x, y, two of
        the waves, the shape of a facet there and its longer width."""
        win = np.outer(np.hanning(T), np.hanning(T))
        f = np.fft.fftfreq(N)
        R = np.hypot(*np.meshgrid(f, f))
        ring = (R > 1 / 7.5) & (R < 1 / 2.8)
        b = (R * 60).astype(int)
        out = []
        for y, x in itertools.product(range(0, s.h - T, 8), range(0, s.v - T, 8)):
            if s.w[y : y + T, x : x + T].mean() < 0.85:
                continue
            P = np.abs(np.fft.fft2(s.m[y : y + T, x : x + T] * win, (N, N))) ** 2
            md = np.array([np.median(P[b == i]) for i in range(b.max() + 1)])
            P /= np.convolve(np.r_[md[0], md, md[-1]], [0.25, 0.5, 0.25], "valid")[b] + 1e-9
            Q = np.where(ring, P, 0)
            pk = sorted(
                np.argwhere((Q == cv2.dilate(Q, np.ones((7, 7)))) & (Q > 3)).tolist(),
                key=lambda t: -Q[t[0], t[1]],
            )[:24]
            best = (5.0,)
            for (a, b_), (c, d) in itertools.combinations(pk, 2):
                k1, k2 = np.array([f[b_], f[a]]), np.array([f[d], f[c]])
                k3 = k1 - k2
                if not 1 / 7.5 < np.hypot(*k3) < 1 / 2.8:
                    continue
                i = np.rint(k3 * N).astype(int)
                w = min(
                    Q[a, b_],
                    Q[c, d],
                    P[
                        np.ix_(
                            [(i[1] + j) % N for j in (-1, 0, 1)], [(i[0] + j) % N for j in (-1, 0, 1)]
                        )
                    ].max(),
                )
                if w <= best[0]:
                    continue
                A = np.array([[k[0] ** 2, 2 * k[0] * k[1], k[1] ** 2] for k in (k1, k2, k3)])
                if abs(np.linalg.det(A)) < 1e-9:
                    continue
                h = np.linalg.solve(A, np.ones(3) * 4 / 3)
                G = np.linalg.inv([[h[0], h[1]], [h[1], h[2]]])
                v = np.linalg.eigvalsh(G)  # G: the surface as the facets measure it
                if v[0] > 0 and v[1] / v[0] < 7:
                    best = (
                        w,
                        x + T / 2,
                        y + T / 2,
                        k1,
                        k2,
                        np.array([G[0, 0], G[0, 1], G[1, 1]]) / np.sqrt(v[0] * v[1]),
                        1 / np.sqrt(v[0]),
                    )
            if len(best) > 1:
                out.append(best)
        keep = []
        for t in sorted(out, key=lambda t: -t[0]):
            if all(np.hypot(t[1] - u[1], t[2] - u[2]) > 16 for u in keep):
                keep.append(t)
        return keep

    def dust(s, seed=1):
        """The control: a skin with the same grain, as strong and as coarse, but without any order in it."""
        P = np.abs(np.fft.fft2(s.m)) ** 2
        R = np.hypot(*np.meshgrid(np.fft.fftfreq(s.v), np.fft.fftfreq(s.h)))
        b = (R * 80).astype(int)
        A = np.sqrt((np.bincount(b.ravel(), P.ravel()) / np.bincount(b.ravel()))[b])
        n = object.__new__(Skin)
        n.__dict__.update(s.__dict__)
        z = np.fft.ifft2(np.fft.fft2(np.random.default_rng(seed).standard_normal(s.m.shape)) * A).real
        z *= s.m[s.inside].std() / z[s.inside].std()
        n.m = np.clip(z, -2.2, 2.2).astype(np.float32) * s.w
        return n

    def read(s, ph, sg=12.0):  # strength of the three waves at each place, and their steps
        w = BLUR(s.w, sg) + 0.05
        A = []
        for q in (ph[0], ph[1], ph[0] - ph[1]):
            z = s.m * np.exp(-2j * np.pi * q)
            A.append((BLUR(z.real, sg) + 1j * BLUR(z.imag, sg)) / w)
        return np.sqrt(sum(abs(a) ** 2 for a in A)), A

    def judge(s, net):
        """Against the control: the same net turned by 17, 30 and 43 degrees on the same skin."""
        loc, A = s.read(net.phases)
        base = []
        yy, xx = np.mgrid[: s.h, : s.v].astype(np.float32)
        cx, cy = s.v / 2, s.h / 2
        for d in (17, 30, 43):
            C, S = np.cos(np.radians(d)), np.sin(np.radians(d))
            X, Y = (
                (cx + (xx - cx) * C - (yy - cy) * S).astype(np.float32),
                (cy + (xx - cx) * S + (yy - cy) * C).astype(np.float32),
            )
            base.append(
                np.stack([abs(a[s.inside]) for a in s.read([net.at(X, Y, i) for i in (0, 1)])[1]])
            )
        base = np.concatenate(base, 1)
        net.steps = [float(np.angle((a[s.inside] * abs(a[s.inside])).sum())) for a in A]
        net.size = [float((a[s.inside] * np.exp(-1j * o)).real.mean()) for a, o in zip(A, net.steps)]
        net.rows = [float((abs(a[s.inside]) ** 2).mean() / (b**2).mean()) for a, b in zip(A, base)]
        net.times = float(np.prod(net.rows) ** (1 / 3))
        q = np.quantile(np.sqrt((base**2).sum(0)), 0.95)
        net.share = float((loc[s.inside] > q).mean())
        net.map = loc / q
        return net


class Net:
    """Two phases as polynomials of the fifth degree about a start."""

    def __init__(s, skin, start, dome, flat=1.0, size=None):
        s.x0, s.y0, k1, k2 = start[1:5]
        xx, yy = np.meshgrid((np.arange(skin.v) - s.x0) / SCALE, (np.arange(skin.h) - s.y0) / SCALE)
        C = s.C = np.zeros((2, count(DEG)))
        C[0, 1:3] = k1 * SCALE
        C[1, 1:3] = k2 * SCALE
        r = np.hypot(xx, yy) * SCALE
        I = skin.inside
        far = (r * I).max()
        B = terms(xx, yy)
        rad, sg, st = 34.0, 9.0, 5
        sl = (slice(None, None, st),) * 2
        gs = (slice(4, None, 16),) * 2
        gx, gy = xx[gs][I[gs]], yy[gs][I[gs]]
        Dx, Dy = slopes(gx, gy)
        zx, zy = dome.slope(gx * SCALE + s.x0, gy * SCALE + s.y0, flat)
        q = 1 + zx**2 + zy**2
        G = np.stack([1 - zx * zx / q, -zx * zy / q, 1 - zy * zy / q])
        gr = np.hypot(gx, gy) * SCALE
        dot = lambda a, b, c, d, i: G[0, i] * a * c + G[1, i] * (a * d + b * c) + G[2, i] * b * d
        j = gr.argmin()
        k0 = (dot(*[Dx[j] @ C[0], Dy[j] @ C[0]] * 2, j) + dot(*[Dx[j] @ C[1], Dy[j] @ C[1]] * 2, j)) / 2
        k0 = 4 / 3 / size**2 if size else k0
        s.pitch = float(np.sqrt(4 / 3 / k0))  # of one facet, seen straight on
        while True:
            k = count(2 if rad < 75 else 3 if rad < 120 else 4 if rad < 170 else DEG)
            for _ in range(3 if rad < far else 10):
                ph = B @ C.T
                at = (r[sl] < rad) & I[sl]
                b = B[sl][at][:, :k]
                rows, rhs = [], []
                for p, q in (
                    (1, 0),
                    (0, 1),
                    (1, -1),
                ):  # the grain pulls: the wave's lag, where the wave is there
                    z = skin.m * np.exp(-2j * np.pi * (p * ph[..., 0] + q * ph[..., 1]))
                    A = (BLUR(z.real, sg) + 1j * BLUR(z.imag, sg))[sl][at]
                    A = A * np.exp(-1j * np.angle((A * abs(A)).sum()))
                    w = np.minimum(abs(A) / 0.08, 2) ** 2 * st / sg / 2
                    rows.append(np.hstack([p * b, q * b]) * w[:, None])
                    rhs.append(np.angle(A) / 2 / np.pi * w)
                u = gr < rad * 1.35
                X, Y = Dx[u][:, :k], Dy[u][:, :k]
                a, b_, c, d = Dx[u] @ C[0], Dy[u] @ C[0], Dx[u] @ C[1], Dy[u] @ C[1]
                g0, g1, g2 = G[:, u, None]  # the dome holds: facets are even-sided on it
                P1 = (
                    (g0[:, 0] * a + g1[:, 0] * b_)[:, None] * X
                    + (g1[:, 0] * a + g2[:, 0] * b_)[:, None] * Y
                ) / k0
                P2 = (
                    (g0[:, 0] * c + g1[:, 0] * d)[:, None] * X
                    + (g1[:, 0] * c + g2[:, 0] * d)[:, None] * Y
                ) / k0
                q11, q22, q12 = (
                    dot(a, b_, a, b_, u) / k0,
                    dot(c, d, c, d, u) / k0,
                    dot(a, b_, c, d, u) / k0,
                )
                rows += [
                    np.hstack([2 * P1, -2 * P2]),
                    np.hstack([2 * P2 - P1, 2 * P1 - P2]),
                    0.5 * np.hstack([P1, P2]),
                ]
                rhs += [q22 - q11, (q11 + q22) / 2 - 2 * q12, 0.25 * (2 - q11 - q22)]
                sol = np.linalg.lstsq(np.vstack(rows), np.concatenate(rhs), rcond=None)[0]
                C[0, :k] += sol[:k]
                C[1, :k] += sol[k:]
            if rad >= far:
                break
            rad = min(rad * 1.12 + 1, far)
        s.phases = [(B @ C[i]).astype(np.float32) for i in (0, 1)]

    def at(s, X, Y, i):
        x, y = (X - s.x0) / SCALE, (Y - s.y0) / SCALE
        return sum(c * x**p * y**q for c, (p, q) in zip(s.C[i], POWERS))

    def centre(s):
        """Shift the phases so that a facet's middle, the bright point of the three waves, is at whole numbers."""
        a, b = np.meshgrid(np.arange(60) / 60, np.arange(60) / 60)
        v = sum(
            z * np.cos(2 * np.pi * q - o)
            for z, q, o in zip(s.size, (a, b, a - b), (-s.steps[0], -s.steps[1], -s.steps[2]))
        )
        i = v.argmax()
        s.C[0, 0] -= a.flat[i]
        s.C[1, 0] -= b.flat[i]
        s.phases = [p - t for p, t in zip(s.phases, (a.flat[i], b.flat[i]))]
        return s


def fit(skins, domes, seen, say=print):
    """The best net for each eye: every clear place is a start, and the best end counts."""
    w, z = (np.array([t[k] for v in seen for t in v if t[0] > 7]) for k in (0, 6))
    i = np.argsort(z)
    size = float(z[i][np.searchsorted(np.cumsum(w[i]), w.sum() / 2)]) if len(z) > 5 else None
    best = []
    for k, d, v in zip(skins, domes, seen):
        nets = []
        for t in v[:12]:
            n = k.judge(Net(k, t, d, size=size))
            n.start, n.asked = t, size
            nets.append(n)
        best.append(max(nets, key=lambda n: n.times) if nets else None)
        if nets:
            say("  all starts", sorted((round(n.times, 2) for n in nets), reverse=True), flush=True)
    for b in best:
        if b:
            say(
                "net",
                round(b.times, 2),
                "times the turned net; rows",
                np.round(b.rows, 1),
                "share",
                round(b.share, 2),
                "facet",
                round(b.pitch, 2),
                "px",
            )
            b.centre()
    return best

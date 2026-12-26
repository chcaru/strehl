"""Between its two hands: one photograph on black, carried to its own mirror image and back. A film that closes, and a still.

  python make.py --master P [--outline M] [--turn N] --out FOLDER [--only film,still] [--check] [--look 0,.25,.5]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black. M: a picture, white where the animal is.
Nothing is set by hand for one animal. numpy, cv2, scipy, tifffile. ffmpeg as a program makes the film; without it
the frames are left as pictures.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2
from scipy import ndimage as ndi
from scipy.optimize import linear_sum_assignment
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra

cv2.setNumThreads(4)

FPS, W, H = 30, 1080, 1350
SS = float(os.environ.get("SS", 1.0))  # all is drawn this much larger than the film and then made small
CW, CH = int(W * SS), int(H * SS)
THIN = 0.2  # a limb is what is thinner than this share of the body's half width
SEAM = 0.16  # half of the band at the seam that keeps the grain of one side, as a share of the body's half width
FADE = 0.1  # where an edge of the film cuts the body, it goes into black over this share of the height
NODES = 40  # points along the middle line of a limb
REST, GO, HOLD = 1.3, 2.8, 1.2  # seconds: at rest, from rest to half-way, at half-way
LAG = 0.5  # how much later the last foot moves than the head
LIMIT = 5.95e6
MARK, HALF, FOOT = (
    "PHOTOGRAPH CAPTURED, MOTION INVENTED.",
    "IT NEVER LIVED",
    72,
)  # the words, and the height of the black foot they stand on
WORDS = 106  # both lines of words: a body that the lower edge cuts is gone above them
NEAR = 1.75  # how much nearer the film stands than a picture of the whole animal
FINE = 1.25  # the film is drawn this much larger and then made small


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def opened(path, turn):
    if not os.path.isfile(path):
        lacks("the file named by --master or --outline")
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


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def px(v):
    """A length in pixels of the canvas, given for a canvas of one and a half films."""
    return v * SS / 1.5


def mirror(a):
    return np.ascontiguousarray(a[:, ::-1])


def resample(p, n):
    """A line in n steps of one length."""
    l = np.r_[0, np.cumsum(np.hypot(*np.diff(p, axis=0).T))]
    u = np.linspace(0, l[-1], n)
    return np.stack([np.interp(u, l, p[:, k]) for k in (0, 1)], 1)


# ---------------------------------------------------------------- the animal, its axis, its canvas
def outline_of(P, outline, turn):
    if outline:
        M = np.asarray(opened(outline, turn))
        M = (M.max(2) if M.ndim == 3 else M) > 0
        s = max(1, M.shape[0] // 2400)
        M = M[::s, ::s]
    else:
        s = max(1, P.shape[0] // 2000)
        M = np.asarray(P[::s, ::s]).max(2) > 0.03 * np.iinfo(P.dtype).max
    n, lab, st, _ = cv2.connectedComponentsWithStats(M.astype(np.uint8), connectivity=8)
    if n < 2:
        lacks("an animal that is brighter than its ground")
    M = lab == 1 + np.argmax(st[1:, 4])
    hole, k = ndi.label(~M)
    size = np.bincount(hole.ravel())
    size[0] = 0
    M = M | (
        (size < 0.003 * M.sum())[hole] & (hole > 0)
    )  # small holes are dark skin; a large one is ground between two legs
    if M.mean() < 0.002 or M.mean() > 0.8:
        lacks("one whole animal on a true black ground, or its outline")
    return M.astype(np.uint8)


def body_of(M, thin=THIN):
    """What is left when everything thin is taken away: what a disc of a fifth of the half width can reach."""
    pad = cv2.copyMakeBorder(M, 2, 2, 2, 2, cv2.BORDER_CONSTANT)
    d = cv2.distanceTransform(pad, cv2.DIST_L2, 5)
    r = thin * d.max()
    return (cv2.distanceTransform((d <= r).astype(np.uint8), cv2.DIST_L2, 5) < r)[2:-2, 2:-2].astype(
        np.uint8
    ), r


def axis_of(B):
    """Turn and place of the line in which the body best covers its own mirror image."""
    f = 700 / max(B.shape)
    b = cv2.resize(B.astype(np.float32), None, fx=f, fy=f, interpolation=cv2.INTER_AREA)
    h, w = b.shape
    c = (w / 2, h / 2)

    def cover(a):
        m = cv2.warpAffine(b, cv2.getRotationMatrix2D(c, a, 1), (w, h))
        F = np.fft.rfft(m, 2 * w, axis=1)
        s = np.fft.irfft((F * F).sum(0))
        k = int(s.argmax())
        y0, y1, y2 = s[k - 1], s[k], s[(k + 1) % len(s)]
        return y1, a, (k + 0.5 * (y0 - y2) / (y0 - 2 * y1 + y2 + 1e-9)) / 2

    best = max(cover(a) for a in np.arange(-8, 8.1, 1))
    best = max(cover(a) for a in best[1] + np.arange(-1, 1.01, 0.1))
    return float(best[1]), best[2] / f + (1 / f - 1) / 2, float(best[0] / (b * b).sum())


class Animal:
    def __init__(s, P, M):
        s.win, s.P, s.full = None, P, float(np.iinfo(P.dtype).max)
        B, _ = body_of(M)
        ang, ax, s.cover = axis_of(B)
        s.turned = ang
        h, w = M.shape
        R = np.vstack(
            [cv2.getRotationMatrix2D((w / 2, h / 2), ang, 1), [0, 0, 1]]
        )  # outline -> stood upright
        ys, xs = np.nonzero(M)
        q = R[:2] @ np.stack([xs, ys, np.ones(len(xs))])
        wide = 2 * abs(q[0] - ax).max()
        y0, y1 = q[1].min(), q[1].max()
        s.z = z = min(0.93 * CW / wide, 0.885 * CH / (y1 - y0))
        mid = (y0 + y1) / 2
        T = (
            np.array([[z, 0, (CW - 1) / 2 - z * ax], [0, z, 0.488 * CH - z * mid], [0, 0, 1]]) @ R
        )  # outline -> canvas
        k = P.shape[0] / h
        U = np.array([[k, 0, (k - 1) / 2], [0, k, (k - 1) / 2], [0, 0, 1]])  # outline -> picture
        s.G = U @ np.linalg.inv(T)  # canvas -> picture
        s.per = np.hypot(*s.G[:2, 0])  # pixels of the picture in one of the canvas
        n = max(1, int(s.per))
        rows = []
        for y in range(0, P.shape[0] - n + 1, n * 64):
            b = np.asarray(P[y : y + n * 64, :, :3], np.float32)
            a, c = b.shape[0] // n, b.shape[1] // n
            if a:
                rows.append(b[: a * n, : c * n].reshape(a, n, c, n, 3).mean((1, 3)) / s.full)
        small = np.vstack(rows)
        V = np.array([[1 / n, 0, (1 / n - 1) / 2], [0, 1 / n, (1 / n - 1) / 2], [0, 0, 1]]) @ s.G
        s.I = np.clip(
            cv2.warpAffine(small, V[:2], (CW, CH), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP), 0, 1
        )
        s.M = (
            cv2.warpAffine(M.astype(np.float32), T[:2], (CW, CH), flags=cv2.INTER_LINEAR) > 0.5
        ).astype(np.uint8)
        s.parts()
        s.J = mirror(s.I)

    # -------------------------------------------------------- body and limbs
    def parts(s):
        s.B, r = body_of(s.M)
        s.r = r
        left = s.M.astype(bool) & (s.B == 0)
        far = cv2.distanceTransform(1 - s.B, cv2.DIST_L2, 5)
        out = far > 1.5 * r
        left[:, CW // 2 - 1 : CW // 2 + 1] &= out[:, CW // 2 - 1 : CW // 2 + 1]
        g = np.arange(
            CW // 2 - int(px(90)), CW // 2 + int(px(90))
        )  # two feet that touch are parted where they are thinnest
        if (left & out)[:, CW // 2].any():
            x = g[np.argmin((left & out)[:, g].sum(0) + 0.02 * np.abs(g - CW / 2))]
            left[:, x : x + 2] &= ~out[:, x : x + 2]
        n, lab = cv2.connectedComponents(left.astype(np.uint8), connectivity=8)
        lab = lab.astype(np.int32)
        top, low = ndi.maximum(far, lab, np.arange(n)), ndi.minimum(far, lab, np.arange(n))
        limbs, crumbs = [], []
        for i in range(1, n):
            if low[i] > px(12):
                crumbs.append(lab == i)
                continue
            if top[i] > 1.5 * r:
                limbs.append(lab == i)
            else:
                s.B[lab == i] = 1
        s.limbs = [s.midline(L, far) for L in limbs]
        A = [i for i, l in enumerate(s.limbs) if l["p"][0, 0] < CW / 2]
        Z = [i for i in range(len(limbs)) if i not in A]
        s.pairs = []
        s.lone = []
        if A and Z:
            m = lambda i: np.r_[CW - 1 - s.limbs[i]["p"][0, 0], s.limbs[i]["p"][0, 1]]
            m2 = lambda i: np.c_[CW - 1 - s.limbs[i]["p"][:, 0], s.limbs[i]["p"][:, 1]]
            C = np.array(
                [
                    [
                        np.hypot(*(s.limbs[a]["p"][0] - m(z)))
                        + 0.5 * np.hypot(*(s.limbs[a]["p"] - m2(z)).T).mean()
                        for z in Z
                    ]
                    for a in A
                ]
            )
            for a, z in zip(*linear_sum_assignment(C)):
                if C[a, z] < 6 * r:
                    s.pairs.append(s.pair(s.limbs[A[a]], s.limbs[Z[z]]))
        for c in crumbs:  # a crumb of a foot goes with the nearest limb that is rooted on its side
            y, x = (v.mean() for v in np.nonzero(c))
            near = [
                (np.hypot(l["p"][:, 0] - x, l["p"][:, 1] - y).min(), i)
                for i, l in enumerate(s.limbs)
                if (l["p"][0, 0] < CW / 2) == (x < CW / 2)
            ]
            if near:
                l = s.limbs[min(near)[1]]
                l["m"] = l["m"] | c
        used = {id(x) for p in s.pairs for x in p["who"]}
        s.lone = [l for l in s.limbs if id(l) not in used]
        for l in s.lone:  # its partner is nothing: it stands still, draws back to its root on one side and grows on the other
            none = {
                "m": np.zeros_like(l["m"]),
                "p": np.c_[CW - 1 - l["p"][:, 0], l["p"][:, 1]],
                "w": l["w"],
            }
            left = l["p"][0, 0] < CW / 2
            s.pairs.append(s.pair(*((l, none) if left else (none, l)), 1 if left else -1))
        # who owns which pixel: the nearest part, a little way out over the hairs and, for limbs, a little way under the body
        d0 = cv2.distanceTransform(1 - s.B, cv2.DIST_L2, 5)
        near = cv2.distanceTransform(1 - s.M, cv2.DIST_L2, 5) < px(13)
        s.a = cv2.GaussianBlur(s.B.astype(np.float32), (0, 0), px(1.2))
        D = [
            cv2.distanceTransform((~l["m"]).astype(np.uint8), cv2.DIST_L2, 5)
            for p in s.pairs
            for l in p["who"]
        ]
        un = np.zeros_like(s.a)
        for i, l in enumerate(l for p in s.pairs for l in p["who"]):
            o = np.minimum.reduce([d for j, d in enumerate(D) if j != i] + [np.full_like(d0, 1e9)])
            own = near & (D[i] <= o) & ((D[i] < d0) | (D[i] < px(12)))
            l["o"] = cv2.GaussianBlur(own.astype(np.float32), (0, 0), px(0.8))
            un += l["o"]
        s.c = (1 - (1 - s.a) * np.clip(un, 0, 1)) * cv2.GaussianBlur(
            near.astype(np.float32), (0, 0), px(1)
        )

    def midline(s, L, far):
        """From where the limb leaves the body to its farthest tip, along the middle."""
        ys, xs = np.nonzero(L)
        y0, x0 = max(ys.min() - 2, 0), max(xs.min() - 2, 0)
        m = L[y0 : ys.max() + 3, x0 : xs.max() + 3]
        m = m[::2, ::2]
        d = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
        idx = -np.ones(m.shape, int)
        idx[m] = np.arange(m.sum())
        e = [[], [], [], []]
        cost = 1 / (d + 0.3) ** 2
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a = idx[: m.shape[0] - dy, max(0, -dx) : m.shape[1] - max(0, dx)]
            b = idx[dy:, max(0, dx) : m.shape[1] - max(0, -dx)]
            ca = cost[: m.shape[0] - dy, max(0, -dx) : m.shape[1] - max(0, dx)]
            cb = cost[dy:, max(0, dx) : m.shape[1] - max(0, -dx)]
            k = (a >= 0) & (b >= 0)
            l = np.hypot(dy, dx)
            e[0].append(a[k])
            e[1].append(b[k])
            e[2].append(np.full(k.sum(), l))
            e[3].append(l * (ca[k] + cb[k]) / 2)
        i, j, l, c = map(np.concatenate, e)
        n = int(m.sum())
        g = lambda v: coo_matrix((v, (i, j)), (n, n)).tocsr()
        P = np.stack(np.nonzero(m), 1)
        f = far[y0 + 2 * P[:, 0], x0 + 2 * P[:, 1]]
        foot = np.nonzero(f <= f.min() + 3)[0]
        c0 = P[foot].mean(0)
        foot0 = foot[np.argmin(((P[foot] - c0) ** 2).sum(1))]
        geo = dijkstra(g(l), directed=False, indices=foot0)
        geo[~np.isfinite(geo)] = -1
        tip = int(geo.argmax())
        _, pre = dijkstra(g(c), directed=False, indices=foot0, return_predecessors=True)
        way = [tip]
        while way[-1] != foot0 and pre[way[-1]] >= 0:
            way.append(pre[way[-1]])
        p = P[way[::-1]][:, ::-1] * 2.0 + [x0, y0]
        q = resample(p, 160)
        q = np.stack(
            [
                ndi.gaussian_filter1d(np.pad(q[:, k], 20, "reflect", reflect_type="odd"), 3)[20:-20]
                for k in (0, 1)
            ],
            1,
        )
        q = resample(q, 160)
        w = cv2.distanceTransform(L.astype(np.uint8), cv2.DIST_L2, 5)
        return {
            "m": L,
            "p": q,
            "w": cv2.remap(w, *(q.T.astype(np.float32)[:, None]), cv2.INTER_LINEAR)[0],
        }

    def pair(s, l, z, lone=0):
        """The two middle lines of a left and a right limb, joint laid to joint by width and colour (a warp of the length)."""
        p, q = l["p"], np.c_[CW - 1 - z["p"][:, 0], z["p"][:, 1]]
        G = cv2.GaussianBlur(s.I, (0, 0), px(4))

        def marks(a, wd):
            c = cv2.remap(G, *(a.T.astype(np.float32)[:, None]), cv2.INTER_LINEAR)[0]
            t = np.unwrap(np.arctan2(*np.gradient(a, axis=0).T[::-1]))
            f = np.c_[
                2 * wd / wd.max(), c / (c.max() + 1e-6), 0.5 * ndi.gaussian_filter1d(t - t.mean(), 4)
            ]
            return (f - f.mean(0)) / (
                np.r_[f[:, :1].std(), [f[:, 1:4].std()] * 3, max(f[:, 4].std(), 0.15)] + 1e-3
            )

        a, b = marks(p, l["w"]), marks(z["p"], z["w"])
        b[:, 4] *= -1
        n = len(p)
        C = ((a[:, None] - b[None]) ** 2).mean(2) + 0.0025 * (
            np.arange(n)[:, None] - np.arange(n)[None]
        ) ** 2 * 0.3
        S = np.full((n + 1, n + 1), 1e9)
        S[0, 0] = 0
        K = np.zeros((n, n), int)
        for i in range(n):
            for j in range(n):
                o = S[i, j], S[i, j + 1] + 0.15, S[i + 1, j] + 0.15
                K[i, j] = k = int(np.argmin(o))
                S[i + 1, j + 1] = o[k] + C[i, j]
        i = j = n - 1
        way = [(i, j)]
        while i or j:
            k = K[i, j]
            i, j = i - (k != 2), j - (k != 1)
            i, j = max(i, 0), max(j, 0)
            way.append((i, j))
        way = np.array(way[::-1], float)
        u = np.linspace(0, 1, NODES)
        t = way.sum(1) / way.sum(1)[-1]
        uv = np.stack(
            [
                np.interp(
                    u,
                    t,
                    ndi.gaussian_filter1d(np.pad(way[:, k], 24, "reflect", reflect_type="odd"), 8)[
                        24:-24
                    ],
                )
                for k in (0, 1)
            ],
            1,
        )
        uv = np.linspace([0, 0], [n - 1, n - 1], NODES) if lone else np.clip(uv, 0, n - 1)
        uv[0], uv[-1] = 0, n - 1
        at = lambda a, x: np.stack([np.interp(x, np.arange(n), a[:, k]) for k in (0, 1)], 1)
        p, q = at(p, uv[:, 0]), at(q, uv[:, 1])

        def poles(a):
            v = np.diff(a, axis=0)
            return np.unwrap(np.arctan2(v[:, 1], v[:, 0])), np.hypot(*v.T)

        (tp, lp), (tq, lq) = poles(p), poles(q)
        tq += 2 * np.pi * np.round((tp - tq).mean() / 2 / np.pi)
        return {
            "who": (l, z),
            "lone": lone,
            "first": lone > 0 or (lone == 0 and lq.sum() > lp.sum()),
            "p": p,
            "q": q,
            "tp": tp,
            "tq": tq,
            "lp": lp,
            "lq": lq,
            "wide": max(l["w"].max(), z["w"].max()),
        }

    # -------------------------------------------------------- the way from left to right
    def flow(s):
        """The body's own small unevenness, smooth, the same seen from both sides: first the seam and the two edges, then the rest."""
        s.X, s.Y = np.meshgrid(np.arange(CW, dtype=np.float32), np.arange(CH, dtype=np.float32))
        m = s.B.astype(np.float32)
        c = (CW - 1) / 2
        rows = np.nonzero(m.sum(1) > px(8))[0]
        y0, y1 = rows[0], rows[-1] + 1
        l = s.B[y0:y1].argmax(1).astype(float)
        r = CW - 1 - s.B[y0:y1, ::-1].argmax(1).astype(float)
        run = int(4 * s.r) | 1
        side = ndi.gaussian_filter1d(
            ndi.median_filter((l + r) / 2 - c, run, mode="nearest"), px(5), mode="nearest"
        )
        wide = ndi.gaussian_filter1d(
            ndi.median_filter((r - l) / 2, run, mode="nearest"), px(5), mode="nearest"
        )
        # the seam: in every row the place about which the skin close by repeats itself most strongly in the mirror; it may wander only slowly
        g = np.clip(s.I[y0:y1].max(2), 0, 1) ** 0.6
        g = cv2.GaussianBlur(g, (0, 0), px(1.2)) - cv2.GaussianBlur(g, (0, 0), px(12))
        reach, near = int(px(32)), int(px(30))
        cc = CW // 2
        cost = []
        for d2 in range(
            -2 * reach, 2 * reach + 1
        ):  # twice the offset: the line may lie between two pixels
            a = np.arange(near) + (cc - near // 2) + d2 // 2
            b = CW - 1 - a + d2
            cost.append(-(g[:, a] * g[:, b]).mean(1))
        cost = np.stack(cost, 1)
        cost = ndi.gaussian_filter1d(cost, px(9), axis=0) / (
            ndi.gaussian_filter1d(g[:, cc - 2 * reach : cc + 2 * reach].var(1), px(9))[:, None] + 1e-6
        )
        n = cost.shape[1]
        cost += 0.15 * (np.arange(n) / 2 - reach) ** 2 / reach**2
        S, K = cost[0].copy(), np.zeros(cost.shape, int)
        st = np.abs(np.arange(n)[:, None] - np.arange(n)[None])
        st = np.where(st <= 2, 0.06 * st, 1e6)
        for y in range(1, len(cost)):
            t = S[None] + st
            K[y] = t.argmin(1)
            S = t.min(1) + cost[y]
        k = int(S.argmin())
        way = [k]
        for y in range(len(cost) - 1, 0, -1):
            k = K[y, k]
            way.append(k)
        seam = ndi.gaussian_filter1d(np.array(way[::-1]) / 2 - reach, px(7), mode="nearest")
        s.seam = float(np.abs(seam).max())
        full = lambda v: np.interp(np.arange(CH), np.arange(y0, y1), v).astype(np.float32)[:, None]
        e = np.clip(np.abs(s.X - c) / full(wide), 0, 1) ** 1.5
        f = np.zeros((CH, CW, 2), np.float32)
        f[..., 0] = -2 * (full(seam) * (1 - e) + full(side) * e)
        # what is left over: broad form, by optical flow on the picture that has the seam in the middle already
        h = lambda a: cv2.remap(a, s.X - f[..., 0] / 2, s.Y, cv2.INTER_LINEAR)
        q = np.clip(cv2.GaussianBlur(s.I, (0, 0), px(3)), 0, 1) ** 0.6
        q = q[..., int(np.argmax([q[..., c][s.B > 0].std() for c in range(3)]))]
        g = h(q * 190 * m + 40 * m).astype(
            np.uint8
        )  # the colour that varies most over the skin shows its bands best
        o = cv2.DISOpticalFlow_create(2)
        o.setFinestScale(1)
        o.setPatchSize(12)
        o.setPatchStride(4)
        v = o.calc(g, mirror(g), None)
        w = cv2.GaussianBlur(m, (0, 0), px(9))
        v = cv2.GaussianBlur(v * m[..., None], (0, 0), px(9)) / (w + 1e-4)[..., None]
        e = np.clip(np.abs(s.X - c) / px(40), 0, 1) * np.clip(
            (cv2.GaussianBlur(m, (0, 0), px(12)) - 0.5) * 2.2, 0, 1
        )
        v[..., 0] *= e
        o = v[:, ::-1]  # the seam and the edges stay as they were laid
        s.v = f / 2 + np.stack([(v[..., 0] + o[..., 0]) / 4, (v[..., 1] - o[..., 1]) / 4], 2).astype(
            np.float32
        )
        off = smooth(cv2.distanceTransform(1 - body_of(s.M, 0.5)[0], cv2.DIST_L2, 5) / px(24))
        off = np.minimum(off, off[:, ::-1])[..., None]
        for k in s.pairs:  # where a limb is rooted its stump goes with it, the wing case does not
            d = (k["q"][0] - k["p"][0]) / 2
            x, y = (k["q"][0] + k["p"][0]) / 2
            g = np.exp(-0.5 * ((s.X - x) ** 2 + (s.Y - y) ** 2) / (0.9 * s.r) ** 2)[..., None] * off
            s.v += g * (d - s.v)
            d, g = d * [1, -1], g[:, ::-1]
            s.v += (g * (d - s.v)).astype(np.float32)
        s.v = s.v.astype(np.float32)
        d = cv2.distanceTransform(1 - s.B, cv2.DIST_L2, 5)
        d = np.minimum(d, d[:, ::-1])
        s.free = smooth(d / px(34)).astype(np.float32)
        s.on = np.where(
            off[..., 0] > 0.5, 0, np.maximum(s.a, s.a[:, ::-1])
        )  # the stump changes hands with its limb

    def poses(s, k, t):
        """The middle line on its way, once for the left limb and once for the mirrored right one: its angles and lengths move,
        so that it swings and bends and never shrinks across. The change is even along the line: a claw swings, it does not uncurl."""
        m = (t[1:] + t[:-1]) / 2
        even = lambda v: ndi.gaussian_filter1d(v, 2.5, mode="nearest")
        turn, grow = even(k["tq"] - k["tp"]), even(np.log(k["lq"] / k["lp"]))
        root = k["p"][0] + (k["q"][0] - k["p"][0]) * t[0]
        for a, l in (
            (k["tp"] + turn * m, k["lp"] * np.exp(grow * m)),
            (k["tq"] - turn * (1 - m), k["lq"] * np.exp(-grow * (1 - m))),
        ):
            yield np.vstack([root, root + np.cumsum(np.c_[np.cos(a), np.sin(a)] * l[:, None], 0)]), a

    def limb_maps(s, k, t):
        """For every pixel near the limb on its way: where it was in the left limb, and where in the mirrored right one."""
        P = list(s.poses(k, t))
        r = k["wide"] * 2 + px(21)
        Q = np.vstack([P[0][0], P[1][0]])
        x0, y0 = np.maximum(np.floor(Q.min(0) - r), 0).astype(int)
        x1, y1 = np.minimum(np.ceil(Q.max(0) + r), [CW, CH]).astype(int)
        gx, gy = np.meshgrid(
            np.arange(x0, x1, 2, dtype=np.float32), np.arange(y0, y1, 2, dtype=np.float32)
        )
        F = np.stack([gx.ravel(), gy.ravel()], 1)
        out = []
        big = lambda m: cv2.warpAffine(
            m.reshape(gx.shape).astype(np.float32),
            np.float32([[0.5, 0, 0], [0, 0.5, 0]]),
            (x1 - x0, y1 - y0),
            flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
            borderMode=cv2.BORDER_REPLICATE,
        )
        for (Q, a), src, th in zip(P, (k["p"], k["q"]), (k["tp"], k["tq"])):
            mids = ((Q[1:] + Q[:-1]) / 2).astype(np.float32)
            d2 = ((F[:, None] - mids[None]) ** 2).sum(2)
            w = 1 / (d2 + px(2.4) ** 2) ** 2
            w /= w.sum(1, keepdims=True)
            if not out:
                along, near = (
                    big(w @ ((np.arange(NODES - 1) + 0.5) / (NODES - 1)).astype(np.float32)),
                    big(d2.min(1)),
                )
            m0 = (src[1:] + src[:-1]) / 2
            c, n = np.cos(th - a), np.sin(th - a)
            ox = m0[:, 0] - (c * mids[:, 0] - n * mids[:, 1])
            oy = m0[:, 1] - (n * mids[:, 0] + c * mids[:, 1])
            c, n, ox, oy = (v.astype(np.float32) for v in (c, n, ox, oy))
            C, N = w @ c, w @ n
            out.append(
                [big(C * F[:, 0] - N * F[:, 1] + w @ ox), big(N * F[:, 0] + C * F[:, 1] + w @ oy)]
            )
        return x0, y0, out, along, near

    def layers(s, T, away=True):
        """All parts of the photograph at the time T(place along the limb, height) and of its mirror image: maps into the photograph.
        [the photograph's, the mirror image's]; each (x0, y0, map x, map y, the part's own share of the picture)."""
        ty = T(0, np.arange(CH) / CH).astype(np.float32)[:, None]
        out = []
        for sgn in (0, 1):  # the mirror image at T is the photograph at 1 - T, turned over
            f = (1 - ty) if sgn else ty
            one = [(0, 0, s.X - 2 * f * s.v[..., 0], s.Y - 2 * f * s.v[..., 1], None)]
            out.append(one)
        when = np.repeat(ty, CW, 1)
        own = (
            np.where(s.mid, 0.95 if away else 0.12 + 0.3 * s.tau2, s.tau)
            if hasattr(s, "tau")
            else np.full_like(when, 0.5)
        )
        dist = np.full_like(when, 1e9)
        for k in s.pairs:
            if s.win and (
                max(k["p"][:, 1].max(), k["q"][:, 1].max()) + px(60) < s.win[1]
                or min(k["p"][:, 1].min(), k["q"][:, 1].min()) - px(60) > s.win[1] + s.win[3]
            ):
                continue  # out of the frame
            t = T(np.linspace(0, 1, NODES), k["p"][0, 1] / CH)
            for sgn in (0, 1):
                x0, y0, (a, b), u, d = s.limb_maps(k, 1 - t if sgn else t)
                c = np.s_[y0 : y0 + u.shape[0], x0 : x0 + u.shape[1]]
                j = s.free[c]
                v = s.v[c]
                f = (1 - ty if sgn else ty)[
                    c[0]
                ]  # close to the body a limb still moves as the body does
                for m, g in ((a, -2 * f), (b, 2 - 2 * f)):
                    for i, base in ((0, s.X), (1, s.Y)):
                        m[i] = j * m[i] + (1 - j) * (base[c] + g * v[..., i])
                # along a limb the hands change from the root to the tip on the one side, from the tip to the root on the other
                z = np.interp(u, np.linspace(0, 1, NODES), t).astype(np.float32)
                h = 0.1 + 0.8 * (1 - u if k["first"] else u)
                xx = x0
                if sgn:
                    z, h, d, xx = z[:, ::-1], 1 - h[:, ::-1], d[:, ::-1], CW - x0 - u.shape[1]
                box = np.s_[y0 : y0 + u.shape[0], xx : xx + u.shape[1]]
                n = (d < dist[box]) & (s.on[box] < 0.5) & (d < (2 * k["wide"] + px(16)) ** 2)
                when[box][n], own[box][n], dist[box][n] = z[n], h[n], d[n]
                out[sgn].append((x0, y0, *a, k["who"][0]["o"]))
                w = b[0].shape[1]
                out[1 - sgn].append(
                    (CW - x0 - w, y0, CW - 1 - b[0][:, ::-1], b[1][:, ::-1], k["who"][1]["o"])
                )
        s.g = np.where(dist < 1e9, 0.045, 0.07).astype(np.float32)
        return out, when, own

    def draw(s, layer):
        """The photograph with its parts moved. Colour times share, and share."""
        g = lambda a, x, y: cv2.remap(
            a,
            np.ascontiguousarray(x),
            np.ascontiguousarray(y),
            cv2.INTER_CUBIC,
            borderMode=cv2.BORDER_CONSTANT,
        )
        if not hasattr(s, "bodyI"):
            soft = s.soft = cv2.GaussianBlur(s.M.astype(np.float32), (0, 0), px(0.8))
            s.bodyI = np.dstack([s.I * s.c[..., None], s.a])
            for k in s.pairs:
                for l in k["who"]:
                    l["I"] = np.dstack([s.I * l["o"][..., None], l["o"] * soft])
        L = np.zeros((CH, CW, 4), np.float32)
        im = {id(l["o"]): l["I"] for k in s.pairs for l in k["who"]}
        for x0, y0, mx, my, o in layer[1:]:
            h, w = mx.shape
            L[y0 : y0 + h, x0 : x0 + w] += g(im[id(o)], mx, my)
        C = g(s.bodyI, layer[0][2], layer[0][3])
        return np.clip(C + (1 - np.clip(C[..., 3:], 0, 1)) * L, 0, 1.02)

    # -------------------------------------------------------- how the skin changes hands
    def grains(s, size):
        """Every grain of the skin has its own moment; its partner on the other side has the opposite one. The borders of the
        grains run where the two hands are alike, so that no pit and no hair is cut."""
        A = s.draw(s.layers(even(0.5))[0][0])
        d = cv2.GaussianBlur(np.abs(A[..., :3] - A[:, ::-1, :3]).max(2), (0, 0), px(1.5))
        h = CW // 2
        d = d / (cv2.GaussianBlur(d, (0, 0), size) + 0.01)
        rng = np.random.default_rng(4)
        gy, gx = np.mgrid[0 : int(CH / size), 0 : int(h / size)]
        p = (
            np.stack(
                [gy + rng.uniform(0.15, 0.85, gx.shape), gx + rng.uniform(0.15, 0.85, gx.shape)], 2
            ).reshape(-1, 2)
            * size
        ).astype(int)
        mark = np.zeros((CH, h), np.int32)
        mark[np.minimum(p[:, 0], CH - 1), np.minimum(p[:, 1], h - 1)] = np.arange(1, len(p) + 1)
        own = ndi.watershed_ift(np.clip(255 - 90 * d[:, :h], 1, 255).astype(np.uint8), mark)
        mark_own = own
        v = np.r_[0, rng.permutation(len(p)) / (len(p) - 1.0)]
        half = v[own].astype(np.float32)
        own = np.hstack([half, 1 - half[:, ::-1]])
        # close to the seam a picture that meets its own mirror image looks like a blot of ink. There all grain is from one side
        band = SEAM * cv2.distanceTransform(s.B, cv2.DIST_L2, 5).max()
        near = np.r_[False, h - p[:, 1] < band][mark_own]
        s.mid = np.hstack([near, near[:, ::-1]])
        return own

    def frame(s, T, away=True, low=9):
        """One moment. Broad light mixes; fine grain is never mixed: it changes hands, each grain at its own moment."""
        if not hasattr(s, "tau"):
            s.tau = s.grains(px(13))
            s.tau2 = np.where(s.X < CW / 2, s.tau, 1 - s.tau).astype(np.float32)
        (la, lb), t, own = s.layers(T, away)
        A, B = s.draw(la), mirror(s.draw(lb))
        g = s.g
        w = cv2.GaussianBlur(
            smooth((own * (1 - 2 * g) + g - t) / (2 * g) + 0.5).astype(np.float32), (0, 0), px(0.9)
        )[..., None]

        def broad(a):
            a = cv2.resize(a, None, fx=1 / 3, fy=1 / 3, interpolation=cv2.INTER_AREA)
            a = cv2.GaussianBlur(a, (0, 0), px(low) / 3)
            return a[..., :3] / (a[..., 3:] + 0.02)

        D = cv2.resize(broad(B) - broad(A), (CW, CH), interpolation=cv2.INTER_LINEAR)
        s.D = D
        t = t[..., None]
        return np.clip(
            w * (A[..., :3] + t * D * A[..., 3:]) + (1 - w) * (B[..., :3] - (1 - t) * D * B[..., 3:]),
            0,
            1,
        )


def even(tau):
    return lambda u, y: np.full(np.broadcast(np.asarray(u), np.asarray(y)).shape, float(tau))


def ordered(p, away):
    """The way from the photograph (0) to half-way (.5). The head goes first and the last foot last; a limb begins at its root."""

    def T(u, y):
        d = 0.55 * np.asarray(y) + 0.45 * np.asarray(u)
        e = smooth(np.clip(p * (1 + LAG) - LAG * d, 0, 1))
        return 0.5 * e if away else 0.5 - 0.5 * e

    return T


def small(im):
    return (np.clip(cv2.resize(im, (W, H), interpolation=cv2.INTER_AREA), 0, 1) * 255 + 0.5).astype(
        np.uint8
    )


# ---------------------------------------------------------------- a part of the animal, drawn from the photograph itself
def reader(s, n):
    """The photograph made n times smaller, and the way from the canvas to it."""
    if n == 1:
        return s.P, s.G
    h, w = s.P.shape[0] // n, s.P.shape[1] // n
    a = np.zeros((h, w, 3), np.uint16)
    for y in range(0, h, 64):
        b = np.asarray(s.P[y * n : (y + 64) * n, : w * n, :3], np.float32)[: min(64, h - y) * n]
        a[y : y + 64] = b.reshape(-1, n, w, n, 3).mean((1, 3)) * (65535 / s.full)
    return a, np.array([[1 / n, 0, (1 / n - 1) / 2], [0, 1 / n, (1 / n - 1) / 2], [0, 0, 1]]) @ s.G


def near(s, layer, src, z, ox, oy, w, h):
    """Colour times share, and share, of one hand: w x h pixels, z of them to one of the canvas, from the corner ox, oy (in those pixels)."""
    P, G = src
    full = float(np.iinfo(P.dtype).max)

    def up(a, x0, y0, X0, Y0, X1, Y1):  # a map of the canvas, read at these pixels
        m = np.float32(
            [[1 / z, 0, (ox + X0 + 0.5) / z - 0.5 - x0], [0, 1 / z, (oy + Y0 + 0.5) / z - 0.5 - y0]]
        )
        return cv2.warpAffine(
            np.ascontiguousarray(a),
            m,
            (X1 - X0, Y1 - Y0),
            flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
            borderMode=cv2.BORDER_REPLICATE,
        )

    def photo(mx, my):
        gx = G[0, 0] * mx + G[0, 1] * my + G[0, 2]
        gy = G[1, 0] * mx + G[1, 1] * my + G[1, 2]
        a, b = int(max(gx.min() - 3, 0)), int(max(gy.min() - 3, 0))
        c, d = int(min(gx.max() + 4, P.shape[1])), int(min(gy.max() + 4, P.shape[0]))
        if c <= a + 4 or d <= b + 4:
            return np.zeros((*mx.shape, 3), np.float32)
        return (
            cv2.remap(
                np.ascontiguousarray(P[b:d, a:c, :3]),
                (gx - a).astype(np.float32),
                (gy - b).astype(np.float32),
                cv2.INTER_LANCZOS4,
                borderMode=cv2.BORDER_CONSTANT,
            ).astype(np.float32)
            / full
        )

    share = lambda a, mx, my: np.clip(
        cv2.remap(a, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT), 0, 1
    )[..., None]
    if not hasattr(s, "soft"):
        s.soft = cv2.GaussianBlur(s.M.astype(np.float32), (0, 0), px(0.8))
    A = np.zeros((h, w, 4), np.float32)
    for x0, y0, mx, my, o in layer[1:]:
        a, b = max(0, int(y0 * z) - oy), min(h, int((y0 + mx.shape[0]) * z) - oy)
        l, r = max(0, int(x0 * z) - ox), min(w, int((x0 + mx.shape[1]) * z) - ox)
        if b <= a or r <= l:
            continue
        X, Y = up(mx, x0, y0, l, a, r, b), up(my, x0, y0, l, a, r, b)
        k = share(o, X, Y)
        if k.max() > 0:
            A[a:b, l:r, :3] += photo(X, Y) * k
            A[a:b, l:r, 3:] += k * share(s.soft, X, Y)
    X, Y = up(layer[0][2], 0, 0, 0, 0, w, h), up(layer[0][3], 0, 0, 0, 0, w, h)
    k = share(s.a, X, Y)
    A *= 1 - k
    A[..., :3] += photo(X, Y) * share(s.c, X, Y)
    A[..., 3:] += k
    return A, up


def frame_of(s):
    """Where the film looks: NEAR times nearer, on the axis, at the height where most of the motion is in sight."""
    w = CW / NEAR
    h = w * (H - FOOT) / W
    ys = np.nonzero(s.M.any(1))[0]
    lo, hi = ys[0] - 0.08 * h, ys[-1] + 0.08 * h - h
    best = (-1, lo)
    for y in np.linspace(lo, max(lo, hi), 60):
        seen = sum(
            float(
                (
                    np.hypot(*(k["p"] - k["q"]).T)
                    * (
                        (m[:, 1] > y + 0.07 * h)
                        & (m[:, 1] < y + 0.93 * h)
                        & (np.abs(m[:, 0] - CW / 2) < 0.48 * w)
                    )
                    * (k["lp"].sum() + k["lq"].sum())
                ).sum()
            )
            for k in s.pairs
            for m in [(k["p"] + k["q"]) / 2]
        )
        if seen > best[0] * 1.001:
            best = (seen, y)
    return (CW - w) / 2, best[1], w, h


def fade_of(s):
    """How bright each row of the film is: the same at every moment and on both sides, so the loop and the even moment stay."""
    n = H - FOOT
    far = np.arange(n, dtype=np.float32) / (FADE * H)
    a, b = int(s.win[1]), int(s.win[1] + s.win[3])
    f = np.ones(n, np.float32)
    if a > 0 and s.B[a].any():  # the upper edge cuts the body
        f *= smooth(far)
    if b < CH and s.B[b].any():  # the lower edge does
        f *= smooth(far[::-1] - (WORDS - FOOT) / (FADE * H))
    return f[:, None, None]


def close(s, T, away):
    """One moment of the film, near."""
    if not hasattr(s, "tau"):
        s.frame(even(0.5))
    if not s.win:
        s.win = frame_of(s)
        s.z = NEAR * FINE / SS
        s.src = reader(s, max(1, int(s.per / s.z)))
        s.fade = fade_of(s)
    z = s.z
    w, h = int(W * FINE), int((H - FOOT) * FINE)
    ox, oy = round((CW * z - w) / 2), round(s.win[1] * z)
    (la, lb), t, own = s.layers(T, away)
    A, up = near(s, la, s.src, z, ox, oy, w, h)
    B = mirror(near(s, lb, s.src, z, ox, oy, w, h)[0])
    g = s.g
    v = up(
        cv2.GaussianBlur(
            smooth((own * (1 - 2 * g) + g - t) / (2 * g) + 0.5).astype(np.float32), (0, 0), px(0.7)
        ),
        0,
        0,
        0,
        0,
        w,
        h,
    )[..., None]
    t = up(t, 0, 0, 0, 0, w, h)[..., None]

    def broad(a):
        a = cv2.resize(a, None, fx=1 / 6, fy=1 / 6, interpolation=cv2.INTER_AREA)
        a = cv2.GaussianBlur(a, (0, 0), px(9) * z / 6)
        return a[..., :3] / (a[..., 3:] + 0.02)

    D = cv2.resize(broad(B) - broad(A), (w, h), interpolation=cv2.INTER_LINEAR)
    im = v * (A[..., :3] + t * D * A[..., 3:]) + (1 - v) * (B[..., :3] - (1 - t) * D * B[..., 3:])
    out = np.zeros((H, W, 3), np.uint8)
    out[: H - FOOT] = (
        np.clip(cv2.resize(im, (W, H - FOOT), interpolation=cv2.INTER_AREA), 0, 1) * s.fade * 255 + 0.5
    )
    return out


# ---------------------------------------------------------------- the film
def write(im, text, grey, line=0):
    """Plain capitals of one width, set a little wide, at the lower left; line 1 stands above line 0."""
    from PIL import Image, ImageDraw, ImageFont

    h, w = im.shape[:2]
    size, margin, up = (int(a * w / 1080 + 0.5) for a in (34, 36, 26 + 44 * line))
    for name in ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc", None):
        try:
            f = ImageFont.truetype(name, size) if name else ImageFont.load_default(size)
            break
        except OSError:
            pass
    step = f.getlength("M") + 0.06 * size
    wide = int(step * len(text)) + 2
    a = Image.new("L", (wide, int(size * 1.4)), 0)
    d = ImageDraw.Draw(a)
    for i, c in enumerate(text):
        d.text((i * step, 0), c, font=f, fill=255)
    a = np.asarray(a, np.float32)[..., None] / 255
    x = margin
    y = h - up - a.shape[0] + int(0.25 * size)
    b = im[y : y + a.shape[0], x : x + wide]
    b[:] = (b * (1 - a) + grey * a + 0.5).astype(np.uint8)
    return im


def timeline():
    """Every frame of the film: (key of the drawing, turned over?, how plainly the words stand there)."""
    n = round(GO * FPS)
    rest, hold = round(REST * FPS), round(HOLD * FPS)
    out = []
    fade = lambda j, m: float(smooth(min((j + 1) / 8, (m - j) / 8, 1)))
    for (key, over, m), (name, turned) in zip(
        [(("a", 0), 0, rest), (("a", n), 0, hold), (("a", 0), 1, rest), (("a", n), 1, hold)],
        [("a", 0), ("b", 1), ("a", 1), ("b", 0)],
    ):
        out += [(key, over, fade(j, m) * (key[1] == n)) for j in range(m)] + [
            ((name, j), turned, 0.0) for j in range(1, n)
        ]
    k = rest // 2
    return out[k:] + out[:k]  # it opens at rest


def ffmpeg(*a, **k):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", *map(str, a)], **k)


def film(s, to, every=1):
    n = round(GO * FPS)
    line = timeline()
    store = {}
    folder = to + "-frames"
    os.makedirs(folder, exist_ok=True)
    for name, i in [("a", 0)] + [
        (name, i) for i in range(1, n + 1) for name in "ab" if i % every == 0 and (name, i) != ("b", n)
    ]:  # each moment is drawn once; its mirror image is only turned over
        store[name, i] = f"{folder}/{name}{i:03d}.png"
        cv2.imwrite(
            store[name, i],
            close(s, ordered(i / n, name == "a") if i else even(0), name == "a")[..., ::-1],
            [cv2.IMWRITE_PNG_COMPRESSION, 1],
        )
    pipe = None
    last = None
    m = 0
    if shutil.which("ffmpeg"):
        raw = to + "-raw.mkv"
        pipe = ffmpeg(
            "-f",
            "rawvideo",
            "-pix_fmt",
            "bgr24",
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
            4,
            "-threads",
            4,
            raw,
            stdin=subprocess.PIPE,
        )
    for (name, i), over, say in line:
        key = (
            store.get((name, i))
            or store[min((k for k in store if k[0] == name), key=lambda k: abs(k[1] - i))]
        )
        if last is None or last[0] != key:
            last = key, cv2.imread(key)
        im = write((last[1][:, ::-1] if over else last[1]).copy(), MARK, 170)
        if say > 0:
            write(im, HALF, 240 * say, 1)
        if pipe:
            pipe.stdin.write(im.tobytes())
        else:
            cv2.imwrite(f"{folder}/film-{m:04d}.png", im)
        m += 1
    if not pipe:
        return print("no ffmpeg: the frames are left as pictures")
    pipe.stdin.close()
    bad = pipe.wait()
    encode(raw, to, len(line) / FPS)
    os.remove(raw)
    shutil.rmtree(folder)
    if bad:
        raise SystemExit("ffmpeg failed")


def encode(raw, to, seconds):
    """Two passes, to stay under the limit. The rests at both ends are the same picture: each begins with a whole picture of its
    own and gets more bytes, so that nothing jerks where the film closes. No frames between frames (bframes): they are softer
    than their neighbours, and the skin would flicker."""
    n = round(seconds * FPS)
    half = round(REST * FPS) // 2
    log = to + "-pass"
    rate = LIMIT * 0.97 * 8 / seconds
    tags = "color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    same = [
        "-i",
        raw,
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv:flags=lanczos+accurate_rnd+full_chroma_int,setparams="
        + tags,
        "-c:v",
        "libx264",
        "-preset",
        "slower",
        "-tune",
        "grain",
        "-aq-mode",
        3,
        "-threads",
        4,
        "-force_key_frames",
        f"{(n - half) / FPS:.4f}",
        "-x264-params",
        f"bframes=0:zones=0,{half},b=2.5/{n - half},{n - 1},b=1.7",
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
    for k, end in ((1, ["-f", "null", "-"]), (2, ["-movflags", "+faststart", to + ".mp4"])):
        if ffmpeg(*same, "-pass", k, *end).wait():
            raise SystemExit("ffmpeg failed")
    for e in ("-0.log", "-0.log.mbtree"):
        os.path.exists(log + e) and os.remove(log + e)


# ---------------------------------------------------------------- the still: the animal half-way, at the photograph's own size
def still(s, to):
    s.win = None
    s.frame(even(0.5))
    (la, _), _, own = s.layers(even(0.5))
    z = s.per
    w, h = int(CW * z) // 2 * 2, int(CH * z)
    out = np.zeros((h, w, 3), np.uint8)
    src = reader(s, 1)
    wide = cv2.GaussianBlur(smooth((own - 0.5) / 0.16 + 0.5).astype(np.float32), (0, 0), px(0.7))
    for y in range(0, h, 384):
        n = min(384, h - y)
        A, up = near(s, la, src, z, 0, y, w, n)
        A = A[..., :3] + 0.5 * up(s.D, 0, 0, 0, 0, w, n) * A[..., 3:]
        v = up(wide, 0, 0, 0, 0, w, n)[..., None]
        out[y : y + n] = np.clip(v * A + (1 - v) * A[:, ::-1], 0, 1) * 255 + 0.5
    write(out, MARK, 170)
    write(out, HALF, 240, 1)
    cv2.cvtColor(out, cv2.COLOR_RGB2BGR, dst=out)
    cv2.imwrite(to + "-still-full.jpg", out, [cv2.IMWRITE_JPEG_QUALITY, 93])
    k = 3000 / w
    im = cv2.resize(out, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    for q in range(93, 60, -3):
        cv2.imwrite(to + "-still.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, q])
        if os.path.getsize(to + "-still.jpg") < LIMIT:
            break


# ---------------------------------------------------------------- the check
def check(s):
    b = lambda a: (np.clip(a, 0, 1) * 255 + 0.5).astype(int)
    f = {t: s.frame(even(t), t < 0.9) for t in (0, 0.5, 1, 0.1)}
    out = {}
    every = s.M > 0
    clear = every & (cv2.dilate(s.mid.astype(np.uint8), np.ones((9, 9))) == 0)
    differ = lambda p, q, m=every: round(100 * float((np.abs(b(p) - b(q)).max(2) > 2)[m].mean()), 3)
    out["half-way against its own mirror image, beside the seam"] = differ(
        f[0.5], mirror(f[0.5]), clear
    )
    out["the same, all of the animal"] = differ(f[0.5], mirror(f[0.5]))
    out["CONTROL the photograph against its mirror image"] = differ(s.I, s.J)
    out["the first frame against the photograph"] = differ(f[0], s.I)
    out["the last frame against the mirror image"] = differ(f[1], s.J)
    out["CONTROL a tenth of the way against the photograph"] = differ(f[0.1], s.I)
    skin = cv2.distanceTransform(s.B, cv2.DIST_L2, 5) > s.r
    g = lambda a: float(
        (cv2.Laplacian(cv2.GaussianBlur(a, (0, 0), px(1.2)).max(2), cv2.CV_32F)[skin] ** 2).mean()
    )
    (la, lb), _, _ = s.layers(even(0.5))
    mixed = (s.draw(la)[..., :3] + mirror(s.draw(lb))[..., :3]) / 2
    out["fine grain half-way, share of the photograph's"] = round(g(f[0.5]) / g(s.I), 3)
    out["CONTROL the same when the two are only mixed"] = round(g(mixed) / g(s.I), 3)
    for k, v in out.items():
        print(f"{k:55s} {v}")
    return out


if __name__ == "__main__":
    A = argparse.ArgumentParser()
    A.add_argument("--master", required=True)
    A.add_argument("--outline")
    A.add_argument("--turn", type=int, default=0)
    A.add_argument("--out", required=True)
    A.add_argument("--only", default="film,still")
    A.add_argument("--check", action="store_true")
    A.add_argument(
        "--look",
        help="moments: .25 for a quarter of the way, a.6 for six tenths of the first leg, b.6 of the way home",
    )
    A.add_argument("--every", type=int, default=1)
    o = A.parse_args()
    os.makedirs(o.out, exist_ok=True)
    to = os.path.join(o.out, "two-hands")
    P = opened(o.master, o.turn)
    if P.ndim != 3 or P.dtype not in (np.uint8, np.uint16):
        lacks("a colour picture of 8 or 16 bits")
    import time

    t0 = time.time()
    s = Animal(P, outline_of(P, o.outline, o.turn))
    s.flow()
    print(
        "turned %.2f cover %.4f limbs %d pairs %d lone %d per %.2f  %.0fs"
        % (
            s.turned,
            s.cover,
            len(s.limbs),
            len(s.pairs) - len(s.lone),
            len(s.lone),
            s.per,
            time.time() - t0,
        )
    )
    if o.look:
        v = (s.I * 255).astype(np.uint8)[..., ::-1].copy()
        v[cv2.morphologyEx(s.B, cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0] = (255, 255, 0)
        for i, k in enumerate(s.pairs):
            for a, col in ((k["p"], (0, 255, 0)), (k["q"], (0, 128, 255))):
                for j, p in enumerate(a):
                    cv2.circle(v, tuple(int(x) for x in p), 4 if j % 5 == 0 else 2, col, -1)
        for l in s.lone:
            cv2.polylines(v, [l["p"].astype(int)], False, (0, 0, 255), 3)
        cv2.imwrite(to + "-parts.jpg", cv2.resize(v, (W, H), interpolation=cv2.INTER_AREA))
        im = []
        for t in o.look.split(","):
            im.append(
                close(
                    s,
                    ordered(float(t[1:]), t[0] == "a") if t[0] in "ab" else even(float(t)),
                    t[0] != "b",
                )
            )
            cv2.imwrite(f"{to}-{t}.png", im[-1][..., ::-1])
            print(t, "%.1fs" % (time.time() - t0))
        cv2.imwrite(to + "-look.jpg", np.hstack(im)[..., ::-1])
        sys.exit()
    numbers = {
        "turned by degrees": round(s.turned, 2),
        "pairs of limbs": len(s.pairs) - len(s.lone),
        "limbs without a partner": len(s.lone),
        "body covered by its mirror image": round(s.cover, 4),
        "farthest swing of a tip, share of the height": round(
            max([float(np.hypot(*(k["p"][-1] - k["q"][-1]))) for k in s.pairs] + [0.0]) / CH, 3
        ),
    }
    if o.check:
        numbers["check"] = check(s)
    if "film" in o.only:
        film(s, to, o.every)
        numbers["seconds"] = round(len(timeline()) / FPS, 2)
    if "still" in o.only:
        still(s, to)
    files = sorted(f for f in os.listdir(o.out) if f.startswith("two-hands"))
    json.dump(
        {"files": files, "marks": "photograph captured, motion invented", "numbers": numbers},
        open(os.path.join(o.out, "made.json"), "w"),
        indent=1,
    )
    print(*files, sep="\n")

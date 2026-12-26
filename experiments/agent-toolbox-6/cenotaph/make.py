"""The cenotaph: stand inside one insect, where each real pit lets down a shaft of light.

python make.py --master picture.tiff --depth depth.npy --outline outline.png --out folder
The back of one beetle, seen from above with its head up (else --turn), becomes a hall 60 m wide.
It writes cenotaph.mp4 (20 seconds, a loop: from the photograph through its back into the hall, one day,
and out again), cenotaph.jpg (noon) and cenotaph-large.jpg (noon, 6,000 px wide).
--only look draws eight small moments first. The film may be stopped and started again.
Torch with a graphics card is used where there is one; else plain.py does the same with NumPy, slowly.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import argparse, math, subprocess, sys
import numpy as np, cv2

try:
    if os.environ.get("PLAIN"):
        raise ImportError  # PLAIN=1: go without torch
    import torch
    import torch.nn.functional as F
except ImportError:
    import plain as torch

    F = torch.functional  # NumPy and OpenCV: the same picture, slower
cv2.setNumThreads(4)
torch.set_grad_enabled(False)
D = "cuda" if torch.cuda.is_available() else "cpu"
HALF = torch.half if D == "cuda" else torch.float32
BOOL = getattr(torch, "bool", None) or torch.bool_  # without a card: the same, hours instead of minutes
if D == "cuda":
    torch.cuda.set_per_process_memory_fraction(0.1)
NOON = 58.0  # how high the sun stands at noon, degrees
WIDTH = 60.0  # the widest part of the body becomes a hall 60 m wide
SUN = math.tan(math.radians(0.2665))  # half the true width of the sun
gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def lin(a):
    return torch.where(a < 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)


def load(path, turn=0):
    """A picture as rows, columns, colours, stood upright; read through a memory map where the file
    allows it."""
    a = read(path)
    a = a[..., None] if a.ndim == 2 else a[..., :3]
    return np.rot90(a, turn) if turn % 4 else a


def read(path):
    if path.endswith(".npy"):
        return np.load(path, mmap_mode="r")
    if path.lower().endswith((".tif", ".tiff")):
        import tifffile

        try:
            return tifffile.memmap(path, mode="r")
        except ValueError:
            return tifffile.imread(path)
    a = cv2.imread(path, -1)
    return a if a.ndim == 2 else a[:, :, 2::-1]


def body_of(mask):
    """The body without legs and feelers: what is left where a wide disc still fits."""
    m = cv2.copyMakeBorder((mask > 0).astype(np.uint8), 300, 300, 300, 300, cv2.BORDER_REPLICATE)
    d = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    r = 0.45 * d.max()
    d2 = cv2.distanceTransform((d <= r).astype(np.uint8), cv2.DIST_L2, 5)
    b = ((d2 <= r) & (m > 0)).astype(np.uint8)[300:-300, 300:-300]
    _, l, s, _ = cv2.connectedComponentsWithStats(b)
    return (l == 1 + np.argmax(s[1:, 4])).astype(np.uint8)


def pits_of(c, B):
    """Small places that differ from their surround, in light or in colour, whichever singles out
    few places best."""
    Bf = B.astype(np.float32)
    inn = cv2.erode(B, np.ones((31, 31), np.uint8)) > 0
    n = lambda a, s: gb(a * Bf, s) / (gb(Bf, s) + 1e-3)
    s = gb(c.sum(2), 1.2) + 0.01
    ch = {
        "light": np.cbrt(c @ np.array([0.2126, 0.7152, 0.0722], np.float32) + 1e-5),
        "blueness": (gb(c[..., 2], 1.2) - gb(c[..., 0], 1.2)) / s,
    }
    res = {}
    for name, a in ch.items():
        R = [n(a, g) - n(a, g * 3.2) for g in (1.5, 3, 5)]
        sk = []
        for r in R:
            x = r[inn][::5]
            x = x - x.mean()
            sk.append(float((x**3).mean() / (x**2).mean() ** 1.5))
        res[name] = (sum(sk), R)
    best = max(res, key=lambda k: abs(res[k][0]))
    tot, R = res[best]
    M = np.zeros(B.shape, np.uint8)
    size = np.zeros(B.shape, np.float32)
    for g, r in zip((1.5, 3, 5), R):
        r = r * np.sign(tot)
        x = r[inn]
        med = np.median(x)
        mad = 1.48 * np.median(abs(x - med))
        t = max(med + min(4 * mad, (1.25 if abs(tot) > 3 else 1.0) * x.std()), 0)
        k, l, st, _ = cv2.connectedComponentsWithStats(((r > t) & (B > 0)).astype(np.uint8))
        ok = (
            (st[:, 4] > 2 * g * g)
            & (st[:, 4] < (g * 9) ** 2)
            & (st[:, 2:4].max(1) < 4 * st[:, 2:4].min(1))
        )
        ok[0] = False
        M |= ok[l].astype(np.uint8)
    k, l, st, _ = cv2.connectedComponentsWithStats(M)
    depth = cv2.distanceTransform(M, cv2.DIST_L2, 5)
    fat = np.zeros(k)
    np.maximum.at(fat, l.ravel(), depth.ravel())
    ok = st[:, 4] < 2.6 * math.pi * (fat + 0.8) ** 2
    ok[0] = False  # round, not a scratch or a sheen
    M = ok[l].astype(np.uint8)
    dia = 2 * np.sqrt(st[:, 4] / math.pi)
    size = np.where(ok, dia, 0)[l].astype(np.float32)
    count = int(ok.sum())
    print(
        "pits by",
        "-" if tot < 0 else "+",
        best,
        {k: round(v[0], 2) for k, v in res.items()},
        "found",
        count,
        "cover %.3f" % M[inn].mean(),
    )
    return M, size


def seam_of(c, B):
    """The joint of the wing cases: the straightest long line near the middle. Column for each row,
    and its first and last row."""
    L = np.cbrt(c.sum(2) + 1e-4)
    r = np.abs(cv2.GaussianBlur(L, (0, 0), 2) - cv2.GaussianBlur(L, (0, 0), 7))
    r[B == 0] = 0
    r = np.minimum(r, np.percentile(r[B > 0], 97))
    r = cv2.blur(r, (1, 61))
    ys = np.nonzero(B.sum(1) > 40)[0]
    W = np.median(B.sum(1)[ys])
    mid = np.array([np.nonzero(B[y])[0].mean() for y in ys])
    mid = np.polyval(np.polyfit(ys, mid, 1), ys)
    h = int(0.07 * W)
    band = np.stack([r[y, int(m) - h : int(m) + h + 1] for y, m in zip(ys, mid)])
    S = band.copy()
    back = np.zeros(S.shape, np.int8)
    for i in range(1, len(S)):
        p = np.pad(S[i - 1], 1, constant_values=-9)
        o = np.stack([p[:-2] - 0.002, p[1:-1], p[2:] - 0.002])
        back[i] = o.argmax(0) - 1
        S[i] += o.max(0)
    j = int(S[-1].argmax())
    path = np.zeros(len(S), int)
    for i in range(len(S) - 1, -1, -1):
        path[i] = j
        j = min(max(j + int(back[i][j]), 0), 2 * h)
    v = band[np.arange(len(S)), path] / (np.median(band, 1) + 1e-4)
    on = cv2.blur((v > 1.8).astype(np.float32)[:, None], (1, 81))[:, 0] > 0.5
    if not on.any():
        on[len(on) // 3 :] = True
        print("no seam found: a slit is cut along the middle")
    e = np.flatnonzero(np.diff(np.r_[0, on.astype(int), 0])).reshape(-1, 2)
    a, b = max(e, key=lambda q: q[1] - q[0])
    x = np.interp(
        np.arange(B.shape[0]),
        ys,
        gb(((mid.astype(int) - h) + path).astype(np.float32)[:, None], 28)[:, 0],
    )
    k = np.arange(a + 25, b - 25)
    f = np.polyfit(ys[k] - ys[a], x[ys[k]], 3)  # one calm curve: no hook at the ends
    for _ in range(3):
        e = x[ys[k]] - np.polyval(f, ys[k] - ys[a])
        k = k[abs(e) < 2.5 * e.std() + 0.5]
        f = np.polyfit(ys[k] - ys[a], x[ys[k]], 3)
    x = np.polyval(f, np.arange(B.shape[0]) - ys[a])
    print("seam rows", ys[a], ys[b - 1], "column", x[ys[a]].round(), x[ys[b - 1]].round())
    return x.astype(np.float32), ys[a], ys[b - 1]


T_ = lambda a: torch.from_numpy(np.ascontiguousarray(a)).to(D)


def deep(c):
    return (
        c
        + 0.35
        * (
            c
            - (
                c * torch.tensor([0.2126, 0.7152, 0.0722], device=D).reshape(3, *[1] * (c.ndim - 1))
            ).sum(0)
        )
    ).clamp(min=0)  # colour, a third deeper


class Hall:
    def __init__(s, picture, depth, mask, turn=0):
        half = True
        s.source = picture, turn
        A = load(picture, turn)
        H, W = A.shape[:2]
        top = 65535.0 if A.dtype == np.uint16 else 255.0
        z = 2 if half else 1
        h, w = H // 4, W // 4
        H, W = h * 4 // z, w * 4 // z
        q = 4 // z  # read in strips, never whole
        s.full = torch.zeros((1, 4, H, W), dtype=HALF, device=D)
        for y in range(0, H, 512):
            a = lin(
                T_(np.asarray(A[y * z : min(y + 512, H) * z, : W * z]).astype(np.float32) / top)
            ).permute(2, 0, 1)[None]
            s.full[0, :3, y : y + 512] = (F.avg_pool2d(a, 2) if half else a)[0].to(HALF)
        q = torch.cat(
            [F.avg_pool2d(s.full[:, :3, y : min(y + 512, H)].float(), q) for y in range(0, H, 512)], 2
        )[0]
        c = q.permute(1, 2, 0).cpu().numpy()
        del q
        s.photo = T_(c).permute(2, 0, 1)[None].to(HALF)  # the photograph as it is, for the way in
        rs = lambda p: cv2.resize(
            np.ascontiguousarray(load(p, turn)[..., 0]).astype(np.float32),
            (w, h),
            interpolation=cv2.INTER_AREA,
        )
        dep = rs(depth)
        a = rs(mask)
        a = a > a.max() / 2
        if a.mean() < 0.02 or a.mean() > 0.97:
            lacks("an outline that is white where the animal is and black elsewhere")
        B = body_of(a)
        s.B = B
        ys = np.nonzero(B.sum(1) > 40)[0]
        wid = B.sum(1)[ys]
        s.S = float(WIDTH / np.percentile(wid, 95))
        s.y0 = float(ys[0])
        s.len = float(ys[-1] - ys[0]) * s.S
        M, size = pits_of(c, B)
        s.count = int(cv2.connectedComponents(M)[0] - 1)
        if s.count < 200:
            lacks("a back with at least 200 separate pits or bright points; %d were found" % s.count)
        sx, sa, sb = seam_of(c, B)
        s.sx = sx
        s.seam = (sa, sb)
        cols = np.array([np.nonzero(B[y])[0].mean() for y in ys])
        s.cx = float(sx[(sa + sb) // 2]) if sb - sa > 0.25 * len(ys) else float(cols.mean())
        # the vault: the depth map, much smoothed; the wall falls plumb at the rim. Height
        # chosen by eye.
        Bf = B.astype(np.float32)
        k = 0.035 * w
        d = gb(dep * Bf, k) / (gb(Bf, k) + 1e-3)
        lo, hi = np.percentile(d[B > 0], [3, 99.5])
        rise = cv2.distanceTransform(B, cv2.DIST_L2, 5)[B > 0]
        if np.corrcoef(d[B > 0], rise)[0, 1] < 0:
            d = -d
            lo, hi = -hi, -lo  # a depth map that counts the other way
        u = np.clip((d - lo) / (hi - lo), 0, 1)
        P = cv2.copyMakeBorder(B, 0, 400, 0, 0, cv2.BORDER_REPLICATE)
        r = cv2.distanceTransform(P, cv2.DIST_L2, 5)[:h] * s.S / 24.0
        v = np.minimum(r, 1)
        rim = 0.5 * v + 0.5 * (1 - (1 - v) ** 2)
        rim = np.sin(rim * math.pi / 2)
        Z = 34.0 * (0.45 + 0.55 * u**0.8) * rim
        Z = gb(Z, 5) * Bf
        s.h = T_(Z.astype(np.float32))[None, None]
        s.zmax = float(Z.max()) + 0.5
        s.w, s.hh = w, h
        gy, gx = np.gradient(gb(Z, 6) / s.S)
        n = np.stack([-gx, gy, np.ones_like(gx)])
        s.n = T_(n / np.linalg.norm(n, axis=0))[None].float()
        # the slit: the seam's true place, opened by hand to 0.3 m
        yy, xx = np.mgrid[:h, :w].astype(np.float32)
        sl = (
            np.exp(-(((xx - sx[:, None]) * s.S / 0.2) ** 4))
            * np.clip((yy - sa) / 30, 0, 1)
            * (yy < sb)
            * B
        )
        col = gb(c, 12)
        s.white = float(np.percentile((c.sum(2) / 3)[M > 0], 90))
        lum = c.mean(2)
        far_ = gb(lum * Bf, 26) / (gb(Bf, 26) + 1e-3)
        even = 1 / (1 + (far_ / (0.6 * np.median(far_[B > 0]) + 1e-5)) ** 1.2)
        even = even / np.median(even[B > 0])
        ev = T_(np.clip(even, 0, 1.6).astype(np.float32))[
            None, None
        ]  # the lamp's own broad shine on the back is not part of the building
        for y in range(0, H, 1024):
            s.full[:, :3, y : y + 1024] *= F.interpolate(ev, size=(H, W), mode="bilinear")[
                :, :, y : y + 1024
            ].to(HALF)
        c = c * np.clip(even, 0, 1.6)[..., None]
        s.skinw = float(np.percentile(c.mean(2)[B > 0], 97))
        wide = np.percentile(size[M > 0], 90)
        thick = np.clip(cv2.dilate(size, np.ones((3, 3))) / wide, 0, 1).astype(np.float32)
        calm = 1 / (1 + (far_ / (1.7 * np.median(far_[B > 0]) + 1e-5)) ** 4)
        m = gb(M * (0.3 + 0.7 * thick) * calm.astype(np.float32), 0.9)
        s.full[:, 3:] = F.interpolate(T_(m)[None, None].to(HALF), size=(H, W), mode="bilinear")
        s.pyr = [s.full] * 2
        s.ev = ev  # a film never comes near enough for the finest pixels: see fine()
        while len(s.pyr) < 5:
            s.pyr.append(F.avg_pool2d(s.pyr[-1], 2))
        tint = col / (col.max(2, keepdims=True) + 1e-4)
        slit = sl[..., None] * (0.45 + 0.55 * tint) * 1.0
        t = s.pyr[1].float()
        thick = thick**1.7  # a narrow hole in a thick shell lets little through
        t = (
            t[:, :3]
            * t[:, 3:]
            / s.white
            * F.interpolate(
                T_(gb(thick.astype(np.float32), 0.8))[None, None], size=t.shape[2:], mode="bilinear"
            )
        )
        s.slit = F.interpolate(
            T_(slit).permute(2, 0, 1)[None].float(), size=t.shape[2:], mode="bilinear"
        ).to(HALF)
        p_ = s.pyr[1][:, :3].float().mean(1, keepdim=True)
        p_ = (p_ / (F.avg_pool2d(p_, 31, 1, 15) + 1e-4)).clamp(0, 2.5)
        s.slit *= (0.3 + 0.7 * p_).to(HALF)
        del p_  # its edge is ragged as the real edge is
        t *= 0.019 / float(
            t.mean() * H * W / B.sum() / 16 * z * z
        )  # every animal lets in the same sum of light
        s.T = (t + s.slit).to(HALF)
        s.M = M
        del t
        torch.cuda.empty_cache()

    def fine(s):
        """For the great still: the skin at its full size. The maps of the sun are made by then
        and their source can go."""
        s.T = s.n = None
        s.E[0] = F.avg_pool2d(s.E[0], 2)
        torch.cuda.empty_cache()
        A = load(*s.source)
        H, W = s.hh * 4, s.w * 4
        top = 65535.0 if A.dtype == np.uint16 else 255.0
        o = torch.zeros((1, 3, H, W), dtype=HALF, device=D)
        for y in range(0, H, 256):
            a = lin(T_(np.asarray(A[y : min(y + 256, H), :W]).astype(np.float32) / top)).permute(
                2, 0, 1
            )
            v = ((torch.arange(a.shape[1], device=D) + y + 0.5) / H * 2 - 1)[:, None].expand(
                a.shape[1], W
            )
            u = ((torch.arange(W, device=D) + 0.5) / W * 2 - 1)[None].expand(a.shape[1], W)
            o[0, :, y : y + 256] = (
                a
                * F.grid_sample(
                    s.ev, torch.stack([u, v], -1)[None].reshape(1, 1, -1, 2), align_corners=False
                ).reshape(1, *a.shape[1:])
            ).to(HALF)
        s.pyr[0] = o
        torch.cuda.empty_cache()

    def g(s, tex, x, y, mode="bilinear"):
        """Read a picture at metres: x to the right, y towards the head, 0 at the foremost point."""
        u = (x / s.S + s.cx + 0.5) / s.w * 2 - 1
        v = (s.y0 - y / s.S + 0.5) / s.hh * 2 - 1
        sh = x.shape
        r = F.grid_sample(
            tex if tex.dtype == HALF else tex.float(),
            torch.stack([u, v], -1)
            .reshape(1, 1, -1, 2)
            .to(tex.dtype if tex.dtype == HALF else torch.float32),
            mode=mode,
            align_corners=False,
        )
        return r[0, :, 0].float().reshape(-1, *sh)

    def close(s, tex, x, y, px=None):
        """The same reading with exact places: without them the skin seen from near breaks into blocks.
        Where one point of the picture covers many pixels it is read smoothly, by a cubic spline."""
        n, H, W = tex.shape[1:]
        flat = tex[0].reshape(n, -1)
        sh = x.shape
        u = ((x / s.S + s.cx + 0.5) * (W / s.w) - 0.5).reshape(-1)
        v = ((s.y0 - y / s.S + 0.5) * (H / s.hh) - 0.5).reshape(-1)

        def read(u, v, weights):
            i, j = torch.floor(u), torch.floor(v)
            a, b = weights(u - i), weights(v - j)
            first = 1 - len(a) // 2
            o = 0
            for q in range(len(a)):
                for p in range(len(a)):
                    ii, jj = i + p + first, j + q + first
                    ok = (ii >= 0) & (ii < W) & (jj >= 0) & (jj < H)
                    k = (jj.clamp(0, H - 1).long() * W + ii.clamp(0, W - 1).long()).long()
                    o = o + flat[:, k].float() * (a[p] * b[q] * ok)
            return o

        o = read(u, v, lambda t: (1 - t, t))
        if px is not None:
            r = (px / (s.S * s.w / W)).reshape(-1)
            w = ((0.55 - r) / 0.3).clamp(0, 1)
            m = w > 0
            if m.any():
                cubic = lambda t: (
                    (1 - t) ** 3 / 6,
                    (3 * t**3 - 6 * t**2 + 4) / 6,
                    (-3 * t**3 + 3 * t**2 + 3 * t + 1) / 6,
                    t**3 / 6,
                )
                o[:, m] = o[:, m] * (1 - w[m]) + read(u[m], v[m], cubic) * w[m]
        return o.reshape(-1, *sh)

    def sun(s, d):
        """Light on the floor and in the air for the sun in direction d (from the hall to the sun)."""
        s.d = torch.tensor(d, device=D, dtype=torch.float32)
        s.k = s.d[:2] / s.d[2]
        N = 4096 if D == "cuda" else 2048
        s.ex0, s.ey0, s.es = -50.0, s.home[1] - 32.0, 100.0 / N
        a = (torch.arange(N, device=D) + 0.5) * s.es
        s.E = [torch.zeros((1, 3, N, N), dtype=HALF, device=D)]
        s.Ez = torch.zeros((1, 1, N, N), dtype=HALF, device=D)
        s.R = 70 * SUN / s.es
        for j in range(0, N, 512):
            fy, fx = torch.meshgrid(s.ey0 + a[j : j + 512], s.ex0 + a, indexing="ij")
            z = torch.full_like(fx, s.zmax)
            st = s.zmax / 96
            run = torch.ones_like(fx, dtype=BOOL)
            for _ in range(96):
                q = s.g(s.h, fx + s.k[0] * (z - st), fy + s.k[1] * (z - st))[0]
                run &= q < z - st
                z = torch.where(run, z - st, z)
            lo, hi = z - st, z.clone()
            for _ in range(7):
                m = (lo + hi) / 2
                q = s.g(s.h, fx + s.k[0] * m, fy + s.k[1] * m)[0] < m
                hi = torch.where(q, m, hi)
                lo = torch.where(q, lo, m)
            z = hi
            ok = (z > 0.3) & ~run
            x, y = fx + s.k[0] * z, fy + s.k[1] * z
            c = (s.g(s.n, x, y) * s.d[:, None, None]).sum(0)
            thr = ((c - 0.50) / 0.42).clamp(0, 1) ** 1.5  # a hole in a thick shell shuts at a slant
            s.E[0][0, :, j : j + 512] = (deep(s.g(s.T, x, y)) * thr * ok).to(HALF)
            s.Ez[0, 0, j : j + 512] = torch.where(ok, z, 0).to(HALF)
        torch.cuda.empty_cache()
        half = F.avg_pool2d(s.E[0], 2)
        for r in (s.R / 6, s.R / 3, s.R / 2):
            n = int(r) + 1
            j = torch.arange(-n, n + 1, device=D).float()
            k = (r + 0.5 - (j[:, None] ** 2 + j[None] ** 2).sqrt()).clamp(0, 1)
            k = (k / k.sum())[None, None].to(HALF)
            s.E.append(torch.cat([F.conv2d(half[:, i : i + 1], k, padding=n) for i in range(3)], 1))
        # light thrown back by the floor onto the vault, one bounce
        f = F.avg_pool2d(s.E[3], N // 128).float()[0].permute(1, 2, 0).reshape(-1, 3) * float(s.d[2])
        cell = 100 / 64
        da = cell**2
        b = (torch.arange(64, device=D) + 0.5) * cell
        by, bx = torch.meshgrid(s.ey0 + b, s.ex0 + b, indexing="ij")
        fl = torch.stack([bx, by, 0 * bx], -1).reshape(-1, 3)
        keep = f.sum(1) > 1e-5
        f, fl = f[keep], fl[keep]
        gh, gw = s.hh // 16, s.w // 16
        hz = F.interpolate(s.h, size=(gh, gw), mode="area")[0, 0]
        nn = F.interpolate(s.n, size=(gh, gw), mode="area")[0]
        px = ((torch.arange(gw, device=D) + 0.5) * s.w / gw - 0.5 - s.cx) * s.S
        py = (s.y0 - (torch.arange(gh, device=D) + 0.5) * s.hh / gh + 0.5) * s.S
        p = torch.stack([px[None].expand(gh, gw), py[:, None].expand(gh, gw), hz], -1).reshape(-1, 3)
        nn = nn.permute(1, 2, 0).reshape(-1, 3)
        o = []
        for a in range(0, len(p), 512):
            v = p[a : a + 512, None] - fl[None]
            r2 = (v**2).sum(-1) + 4
            o.append(
                (
                    (v * nn[a : a + 512, None]).sum(-1).clamp(min=0)
                    * v[..., 2].clamp(min=0)
                    / r2**2
                    / math.pi
                    * da
                )
                @ f
            )
        torch.cuda.empty_cache()
        s.irr = torch.cat(o).reshape(gh, gw, 3).permute(2, 0, 1)[None]

    def light(s, x, y, z, n=2):
        """Sunlight at points in the hall: the blur of the sun's own width grows with the way
        from the hole."""
        fx, fy = x - s.k[0] * z, y - s.k[1] * z
        G = (
            torch.stack([(fx - s.ex0) / 50 - 1, (fy - s.ey0) / 50 - 1], -1)
            .reshape(1, 1, -1, 2)
            .to(HALF)
        )
        get = lambda t: F.grid_sample(t, G, align_corners=False)[0, :, 0].float()
        up = get(s.Ez)[0] - z.reshape(-1)
        r = (up.clamp(min=0) / float(s.d[2]) * SUN / s.es / s.R * 3).clamp(0, 2.999)
        if n == 2:
            a = get(s.E[1])
            c = a + (get(s.E[3]) - a) * ((r - 1) / 2).clamp(0, 1)
        else:
            L = torch.stack([get(e) for e in s.E])
            i = r.long()
            j = torch.arange(len(r), device=D).long()
            c = L[i, :, j].T * (1 - (r - i)) + L[i + 1, :, j].T * (r - i)
        return (c * (up > -0.05)).reshape(3, *x.shape)

    def hit(s, o, d, far, n=192):
        """First point where a ray leaves the hall through the vault."""
        t = torch.zeros_like(d[0])
        st = far / n
        run = torch.ones_like(t, dtype=BOOL)
        P = lambda t: (o[0] + d[0] * t, o[1] + d[1] * t, o[2] + d[2] * t)
        for _ in range(n):
            x, y, z = P(t + st)
            run &= s.g(s.h, x, y)[0] > z
            t = torch.where(run, t + st, t)
        lo, hi = t, t + st
        for _ in range(8):
            m = (lo + hi) / 2
            x, y, z = P(m)
            q = s.g(s.h, x, y)[0] > z
            lo = torch.where(q, m, lo)
            hi = torch.where(q, hi, m)
        return lo

    def look(s, x, y, px):
        """The skin and, as a fourth colour, the pits, as fine as one pixel of px metres can
        show them."""
        l = (torch.log2((px / s.S * 4).clamp(min=1))).clamp(0, 3.99)
        c = 0
        for i in range(5):
            w = (1 - (l - i).abs()).clamp(min=0)
            if float(w.max()) > 0:
                a = s.close(s.pyr[i], x, y, None if i > 1 else px)
                a = a if len(a) == 4 else torch.cat([a, s.close(s.pyr[1][:, 3:], x, y, px)])
                c = c + a * w
        return c

    def wall(s, x, y, dirv, px):
        """The real skin by the light thrown back from the floor, and the real pits lit from
        without. px: size of one pixel in metres."""
        c = s.look(x, y, px)
        cos = (dirv * s.d[:, None]).sum(0) if dirv.ndim == 2 else 0
        ang = torch.acos(cos.clamp(-1, 1))
        open_ = (
            s.day * (0.035 + 0.9 * torch.exp(-((ang / 0.4) ** 2)) + 5 * torch.exp(-((ang / 0.13) ** 2)))
            + 0.012
        )
        skin = c[:3] / s.skinw * s.g(s.irr, x, y) * s.skin
        pit = c[:3] * c[3:] / s.white * open_ * s.pit
        sl = s.close(s.slit, x, y, px) * open_ * 3 * s.pit
        return deep(skin + pit) + sl


def man_sdf(p, at, h=1.76):
    """One standing person in a long coat, feet at `at`, facing away. p: 3 x n metres."""
    q = torch.stack([p[0] - at[0], p[1] - at[1], p[2] - at[2]]) * (1.76 / h)

    def cone(a, b, ra, rb, sx=1.0, sy=1.0):
        k = torch.tensor([1 / sx, 1 / sy, 1.0], device=D)[:, None]
        A = torch.tensor(a, device=D)[:, None] * k
        Bb = torch.tensor(b, device=D)[:, None] * k
        ba = Bb - A
        pa = q * k - A
        t = ((pa * ba).sum(0) / (ba * ba).sum()).clamp(0, 1)
        return ((pa - ba * t).norm(dim=0) - (ra + (rb - ra) * t)) * min(sx, sy)

    smin = lambda a, b, k: torch.minimum(a, b) - k * ((k - (a - b).abs()).clamp(min=0) / k) ** 2 / 4
    o = cone([0.0, 0, 1.36], [0.0, 0, 0.60], 0.118, 0.165, 1.28, 0.85)  # coat
    o = smin(o, cone([-0.135, 0, 1.385], [0.135, 0, 1.385], 0.06, 0.06), 0.10)  # shoulders
    for e in (-1, 1):
        o = smin(o, cone([0.175 * e, 0, 1.36], [0.205 * e, 0.015, 0.84], 0.052, 0.038), 0.05)  # arms
        o = smin(o, cone([0.075 * e, 0, 0.62], [0.080 * e, 0, 0.06], 0.072, 0.045), 0.03)  # legs
        o = smin(
            o, cone([0.080 * e, -0.03, 0.03], [0.095 * e, 0.12, 0.03], 0.035, 0.035), 0.02
        )  # shoes
    o = smin(o, cone([0.0, 0, 1.40], [0.0, -0.01, 1.55], 0.05, 0.048), 0.05)
    return smin(o, cone([0.0, -0.012, 1.62], [0.0, 0.0, 1.66], 0.083, 0.088, 0.88, 1.1), 0.03)  # head


def slab(x, y, foot):
    """Joints of the floor: slabs of 3 m, half a joint along, as wide as 2 cm or half a pixel."""
    r = torch.floor(y / 3)
    u = torch.remainder(x + 1.5 * torch.remainder(r, 2), 3)
    v = torch.remainder(y, 3)
    w = 0.012 + foot * 0.5
    d = torch.minimum(torch.minimum(u, 3 - u), torch.minimum(v, 3 - v))
    return 1 - 0.75 * (1 - (d / w).clamp(0, 1)) * (0.012 / w).clamp(max=1) ** 0.6, (
        torch.sin(r * 12.99 + torch.floor((x + 1.5 * torch.remainder(r, 2)) / 3) * 78.23) * 43758.5
    ).frac().abs()


class Shot:
    """W x H picture. foc: focal length in heights of the picture. The horizon stays level."""

    def __init__(s, W, H, foc=0.7, pitch=16.0, steps=192, ss=1, air=0.024, gain=1.0, man=None):
        s.__dict__.update(locals())
        s.kept, s.moving = {}, False  # while the eye stands still the ways to the walls are found once

    def once(s, key, make):
        if s.W > 2000 or s.moving:
            return make()
        if key not in s.kept:
            s.kept[key] = make()
        return s.kept[key]

    def rays(s, i, j):
        p = math.radians(s.pitch)
        a = (i / s.W - 0.5) * s.W / s.H / s.foc
        b = (0.5 - j / s.H) / s.foc
        d = torch.stack([a, math.cos(p) - b * math.sin(p), math.sin(p) + b * math.cos(p)])
        return d / d.norm(dim=0)

    def tile(s, hall, x0, x1, y0, y1):
        H, ss = s.H, s.ss
        e = hall.eye
        o = [torch.tensor(float(v), device=D) for v in e]
        j, i = torch.meshgrid(
            (torch.arange((y1 - y0) * ss, device=D) + 0.5) / ss + y0,
            (torch.arange((x1 - x0) * ss, device=D) + 0.5) / ss + x0,
            indexing="ij",
        )
        sh = j.shape
        d = s.rays(i, j).reshape(3, -1)
        px = 1 / (H * s.foc * ss)
        far = 130.0
        t = s.once((x0, y0, 0), lambda: hall.hit(o, d, far))
        tf = torch.where(d[2] < -1e-4, e[2] / -d[2].clamp(max=-1e-4), 1e9)
        fl = tf < t
        end = torch.minimum(t, tf)
        P = [e[k] + d[k] * end for k in range(3)]
        C = torch.zeros_like(d)
        w = ~fl
        if w.any():
            C[:, w] = hall.wall(P[0][w], P[1][w], d[:, w], end[w] * px)
        if fl.any():
            x, y, df, tt = P[0][fl], P[1][fl], d[:, fl], end[fl]
            foot = tt * px / (-df[2]).clamp(min=0.02) * 0.5
            jn, sh_ = slab(x, y, foot)
            L = hall.light(x, y, torch.zeros_like(x), n=4) * float(hall.d[2])
            if s.man is not None:  # the person's shadow
                near = ((x - s.man[0]) ** 2 + (y - s.man[1]) ** 2) < 36
                if near.any():
                    q = torch.stack([x[near], y[near], torch.zeros_like(x[near]) + 0.01])
                    sd = hall.d[:, None]
                    tt_ = torch.zeros_like(q[0])
                    mn = torch.ones_like(tt_)
                    for _ in range(40):
                        v = man_sdf(q + sd * tt_, s.man)
                        mn = torch.minimum(mn, v / (tt_ * SUN * 2 + 0.004))
                        tt_ = tt_ + v.clamp(0.01, 0.5)
                    L[:, near] *= mn.clamp(0, 1)
            C[:, fl] = L * 0.5 * jn * (0.8 + 0.4 * sh_) * hall.floor
            r = df.clone()
            r[2] = -r[2]
            ro = [x, y, torch.zeros_like(x) + 0.02]
            rt = s.once((x0, y0, 1), lambda: hall.hit(ro, r, far, 128))
            R = [ro[k] + r[k] * rt for k in range(3)]
            fr = 0.4 * (0.04 + 0.96 * (1 - r[2].clamp(0, 1)) ** 5) * jn * (0.7 + 0.6 * sh_)
            C[:, fl] += hall.wall(R[0], R[1], r, (rt + tt) * px) * fr
            if s.man is not None:  # and the dark at the feet
                far_ = ((x - s.man[0]) / 0.42) ** 2 + ((y - s.man[1]) / 0.5) ** 2
                C[:, fl] *= 1 - 0.9 * torch.exp(-(far_**1.5))
        if s.man is not None:
            m = torch.tensor([s.man[0], s.man[1], s.man[2] + 0.9], device=D) - torch.tensor(
                e, device=D, dtype=torch.float32
            )
            dm = m.norm()
            near = (d * (m / dm)[:, None]).sum(0) > math.cos(1.25 / float(dm))
            if near.any():
                dd = d[:, near]
                t_ = torch.zeros_like(dd[0]) + dm - 1.4
                oo = torch.stack(o)[:, None]
                for _ in range(48):
                    v = man_sdf(oo + dd * t_, s.man)
                    t_ = t_ + v * 0.9
                got = (v < 0.004) & (t_ < dm + 1.4) & (t_ < end[near])
                if got.any():
                    ix = torch.nonzero(near)[:, 0][got]
                    q = (oo + dd * t_)[:, got]
                    eps = 0.006
                    ax = torch.eye(3, device=D) * eps
                    n = torch.stack(
                        [
                            man_sdf(q + ax[k][:, None], s.man) - man_sdf(q - ax[k][:, None], s.man)
                            for k in range(3)
                        ]
                    )
                    n = n / n.norm(dim=0)
                    # a dark body: the sun's own light where it falls, and
                    # softly the light of the sun's side
                    side = np.array([math.tanh(7 * float(hall.d[0])), 0.12, 0.3], np.float32)
                    side = torch.tensor(side / np.linalg.norm(side), device=D)
                    tint = hall.irr.mean(axis=(2, 3))[0]
                    tint = 0.4 + 0.6 * tint / (tint.max() + 1e-6)
                    k = (n * side[:, None]).sum(0).clamp(0, 1) ** 1.8
                    low = 0.35 + 0.65 * ((q[2] - 0.3) / 1.2).clamp(0, 1)
                    C[:, ix] = (
                        0.4
                        * hall.light(q[0], q[1], q[2], 4)
                        * (n * hall.d[:, None]).sum(0).clamp(min=0)
                        + hall.coat * hall.day * tint[:, None] * k * low
                    )
                    end[ix] = t_[got]
        end = end.reshape(1, 1, *sh)
        C = C.reshape(1, 3, *sh)
        if ss > 1:
            C, end = F.avg_pool2d(C, ss), F.avg_pool2d(end, ss)
        # the air: sunlight scattered towards the eye along the way
        j, i = torch.meshgrid(
            torch.arange(y1 - y0, device=D) + 0.5 + y0,
            torch.arange(x1 - x0, device=D) + 0.5 + x0,
            indexing="ij",
        )
        d = s.rays(i, j).reshape(3, -1)
        end = end.reshape(-1)
        g_ = 0.72
        cs = (d * hall.d[:, None]).sum(0)
        ph = (1 - g_ * g_) / (1 + g_ * g_ - 2 * g_ * cs) ** 1.5 * 0.16 + 0.05
        st = end / s.steps
        A = 0
        jit = (
            (52.9829189 * (0.06711056 * i + 0.00583715 * j).frac()).frac().reshape(-1)
        )  # an even grain, the same in every frame
        for k in range(s.steps):
            q = (k + jit) * st
            x, y, z = e[0] + d[0] * q, e[1] + d[1] * q, e[2] + d[2] * q
            A = A + hall.light(x, y, z) * hall.dust(x, y, z) * torch.exp(-q * 0.006)
        return C[0] + (A * st * ph * s.air).reshape(3, *i.shape)

    def draw(s, hall, e=1.0, step=0):
        step = step or (180 if s.W > 2000 else 420)
        o = np.zeros((s.H, s.W, 3), np.uint8)
        for y in range(
            0, s.H, step
        ):  # each strip goes to 8 bits at once: a great still never stands whole as floats
            Y = min(s.H, y + step)
            q = torch.zeros((3, Y - y, s.W))
            for x in range(0, s.W, step * 2):
                X = min(s.W, x + 2 * step)
                q[:, :, x:X] = s.tile(hall, x, X, y, Y).cpu()
            o[y:Y] = screen(q, e, y)
        return o

    def above(s, hall, e, skin, glow):
        """The same back from without: the photograph laid over the vault, its pits and its seam
        lit from within."""
        o, ss = np.zeros((s.H, s.W, 3), np.uint8), 2
        x0, y0, z0 = hall.eye
        for a in range(0, s.H, 270):
            b = min(s.H, a + 270)
            j, i = torch.meshgrid(
                (torch.arange((b - a) * ss, device=D) + 0.5) / ss + a,
                (torch.arange(s.W * ss, device=D) + 0.5) / ss,
                indexing="ij",
            )
            d = s.rays(i, j).reshape(3, -1)
            down = d[2] < -1e-4
            dz = torch.where(down, d[2], -1.0)
            t = ((hall.zmax - z0) / dz).clamp(min=0)
            floor = -z0 / dz
            end = torch.where(down, floor, 140.0)
            end = torch.minimum(end, t + 140)
            see = down if z0 > hall.zmax else torch.ones_like(t, dtype=BOOL)
            st = (end - t) / 224
            run = torch.ones_like(t, dtype=BOOL)
            under = lambda t: hall.g(hall.h, x0 + d[0] * t, y0 + d[1] * t)[0] >= z0 + d[2] * t
            for _ in range(224):
                run &= ~under(t + st)
                t = torch.where(run, t + st, t)
            lo, hi = t, t + st
            for _ in range(8):
                m = (lo + hi) / 2
                q = under(m)
                hi = torch.where(q, m, hi)
                lo = torch.where(q, lo, m)
            see = see & (~run | (down & (floor <= end + 1e-3)))
            t = torch.where(run, end, hi)
            x, y = x0 + d[0] * t, y0 + d[1] * t
            px = t / (s.H * s.foc * ss)
            c = hall.look(x, y, px)
            c = deep(c[:3] * c[3:] / hall.white) + hall.close(hall.slit, x, y, px) * 1.6
            f = lambda q: F.avg_pool2d((q * see).reshape(1, 3, (b - a) * ss, s.W * ss), ss)[0]
            p = f(hall.g(hall.photo, x, y)) * skin
            p = torch.where(p < 0.0031308, p * 12.92, 1.055 * p.clamp(min=1e-6) ** (1 / 2.4) - 0.055)
            c = 1 - (1 - tone(f(c) * glow, e)) * (1 - p.clamp(0, 1))
            o[a:b] = (c.permute(1, 2, 0).cpu().numpy() * 255 + 0.5).clip(0, 255).astype(np.uint8)
        return o


def tone(c, e=1.0):
    """Linear light to the screen: black stays black, bright light keeps its colour and rolls off."""
    c = c * e
    m = c.amax(0, keepdim=True).clamp(min=1e-6)
    g = (m / 0.45).clamp(max=1) ** 0.3
    c = c * g
    m = m * g
    k = 1 - torch.exp(-m)
    o = c / m * k
    o = o + (1 - o) * ((m - 1.5) / 14).clamp(0, 0.55)
    o = (o - 0.0012).clamp(min=0)
    return torch.where(o < 0.0031308, o * 12.92, 1.055 * o ** (1 / 2.4) - 0.055).clamp(0, 1)


def sunpath(H, noon=NOON):
    a, b = math.radians(H), math.radians(noon)
    return (math.sin(a), math.cos(a) * math.cos(b), math.cos(a) * math.sin(b))


def stand(h):
    """Where the person stands, at the foot of the noon blade, and where the eye is."""
    ya = (h.y0 - h.seam[0]) * h.S
    z = float(h.g(h.h, torch.tensor([0.0], device=D), torch.tensor([ya], device=D))[0, 0])
    y = float(ya - z / math.tan(math.radians(NOON)))
    h.man = (float((h.sx[h.seam[0]] - h.cx) * h.S), y - 1.6, 0.0)
    h.home = h.eye = (h.man[0] + 1.5, max(y - 22.5, -h.len + 7), 4.0)
    print("the seam begins %.0f m from the head, under a vault of %.0f m" % (-ya, z))


def dress(h, t=0.0):
    h.skin, h.pit, h.floor, h.coat, h.day = 1.1, 1.0, 1.6, 0.8, 1.0

    def dust(x, y, z):
        w = 2 * math.pi * t
        a = (
            torch.sin(x * 0.21 + 1.7 * torch.sin(y * 0.13 + w) + z * 0.17)
            + torch.sin(y * 0.29 - 1.3 * torch.sin(z * 0.19 - w) + x * 0.11)
            + torch.sin(z * 0.37 + torch.sin(x * 0.23 + w) * 1.9)
        )
        return (0.75 + 0.22 * a).clamp(min=0.1)

    h.dust = dust


FPS, SECS = 24, 20
IN, HALL, OUT, BACK = (
    2.0,
    6.2,
    15.4,
    19.6,
)  # seconds: the way in begins, the eye stands, the way out, the photograph


def day(h, u):
    """The hall at one hour of the day: u from -1 (sunrise) over 0 (noon) to 1 (sunset)."""
    t = (u + 1) / 2 - 0.345
    H = 82 * (0.14 * u + 0.86 * u * abs(u))
    f = min(1, (1 - abs(u)) / 0.2)
    f = f * f * (3 - 2 * f)
    dress(h, t)
    h.sun(sunpath(H))
    low = 1 - math.cos(math.radians(H)) ** 0.5
    k = (
        torch.tensor([1.0, 1 - 0.22 * low, 1 - 0.5 * low], device=D)[None, :, None, None].to(HALF) * f
    )  # a low sun is warmer
    h.E = [e * k for e in h.E]
    h.irr = h.irr * k.float()
    h.day = f
    return H


def ease(q):
    q = min(max(q, 0), 1)
    return q * q * q * (q * (6 * q - 15) + 10)


def flight(h, shot):
    """The way of the eye from high above the back, down along it, through it, to its place in the
    hall."""
    from scipy.interpolate import PchipInterpolator

    at = lambda x, y: float(h.g(h.h, torch.tensor([x], device=D), torch.tensor([y], device=D))[0, 0])
    x, y, z = h.home
    yc = max(y - 2.0, 4 - h.len)
    zs = at(x, yc)
    tall = 1.02 * max(h.hh, h.w * shot.H / shot.W) * h.S  # metres of the photograph from top to bottom
    keys = [  # when, x, y, height, pitch, focal length
        (0.00, (h.w / 2 - 0.5 - h.cx) * h.S, (h.y0 - h.hh / 2 + 0.5) * h.S, tall * 5.0, -90.0, 5.0),
        (0.40, x * 0.5, y + 6.0, zs + 62.0, -66.0, 0.95),
        (0.62, x, yc - 9.0, zs + 15.0, -30.0, 0.72),
        (0.76, x, yc, zs, -6.0, 0.70),
        (1.00, x, y, z, 16.0, 0.70),
    ]
    k = np.array(keys)
    k[:, [3, 5]] = np.log(k[:, [3, 5]])
    f = PchipInterpolator(k[:, 0], k[:, 1:])

    def go(q):
        v = f(q)
        return (float(v[0]), float(v[1]), float(np.exp(v[2]))), float(v[3]), float(np.exp(v[4]))

    a, b = 0.3, 1.0  # when the eye goes through the shell
    for _ in range(30):
        m = (a + b) / 2
        e = go(ease(m))[0]
        a, b = (m, b) if e[2] >= at(*e[:2]) else (a, m)
    h.through = a
    return go, at


def moment(h, shot, go, at, sec, e):
    """One picture of the film. The way out is the way in, backwards."""
    q = min((sec - IN) / (HALL - IN), (BACK - sec) / (BACK - OUT))
    q = min(max(q, 0), 1)
    h.eye, shot.pitch, shot.foc = go(ease(q))
    shot.moving = q < 1
    # in the thickness of the shell it is dark: the light sinks softly before it and comes back behind it
    way = (q - h.through) * (HALL - IN)
    dark = ease(min(q / 0.42, 1))  # the skin goes dark while the pits begin to shine
    if h.eye[2] >= at(*h.eye[:2]):
        fade = max(0.0, 1 - q / 0.62)
        return shot.above(h, e, (1 - dark) ** 2 + 0.10 * dark * fade, 0.30 * dark * ease(-way / 0.55))
    day(h, min(max((sec - (HALL + OUT) / 2 + 0.3) * 0.135, -0.84), 0.84))
    return shot.draw(h, e * ease(way / 0.48))


def words(img, lines):
    """Two lines of capitals at the lower edge; the ground under them sinks softly into the dark."""
    from PIL import Image, ImageDraw, ImageFont

    H, W = img.shape[:2]
    k = min(W / 1080, H / 1350)
    try:
        f = ImageFont.truetype("consola.ttf", max(9, round(34 * k)))
    except OSError:
        f = ImageFont.load_default(max(9, round(34 * k)))
    b = H - round(215 * k)  # only the last rows are touched
    top = (36 + 44 * len(lines)) * k
    t = np.clip((H - b - np.arange(H - b) - top) / (215 * k - top), 0, 1)[:, None, None]
    low = img[b:] * (0.22 + 0.78 * t * t * (3 - 2 * t)).astype(np.float32)
    p = Image.fromarray(low.astype(np.uint8))
    w = ImageDraw.Draw(p)
    for i, line in enumerate(lines):
        x = 36 * k
        for c in line:
            w.text(
                (x, p.height - (36 + 44 * (len(lines) - 1 - i)) * k),
                c,
                font=f,
                fill=(170,) * 3,
                anchor="ls",
            )
            x += f.getlength(c) + 0.06 * 34 * k
    img = img.copy() if not img.flags.writeable else img
    img[b:] = np.asarray(p)
    return img


MARKS = ("PITS, SEAM AND COLOURS CAPTURED.", "THE HALL, ITS HEIGHT AND LIGHT ARE INVENTED.")


def screen(c, e, seed=0):
    """To 8 bits, in strips; a grain of one level hides the steps in the dark but never lifts black."""
    H, W = c.shape[1:]
    o = np.zeros((H, W, 3), np.uint8)
    R = np.random.default_rng(seed)
    for y in range(0, H, 512):
        a = tone(c[:, y : y + 512], e).permute(1, 2, 0).numpy() * 255
        o[y : y + 512] = (
            (a + (R.random(a.shape[:2] + (1,), np.float32) - 0.0) * (a > 0.3))
            .clip(0, 255)
            .astype(np.uint8)
        )
    return o


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--master", required=True, help="the picture: tiff, npy, png or jpg")
    p.add_argument("--depth", required=True, help="its depth map, npy")
    p.add_argument("--outline", required=True, help="white where the animal is, black elsewhere")
    p.add_argument("--turn", type=int, default=0)
    p.add_argument("--out", required=True)
    p.add_argument("--size", type=int, default=1080, help="width of the film")
    p.add_argument("--still", type=int, default=6000, help="width of the still")
    p.add_argument(
        "--only",
        choices=["film", "still", "look"],
        help="look: eight small moments, to judge an animal first",
    )
    p.add_argument(
        "--part",
        type=int,
        default=10**6,
        help="draw at most so many frames now; start again for the rest",
    )
    p.add_argument("--moment", type=float, default=0.004, help="hour of the still, -1 to 1, noon is 0")
    p.add_argument("--expose", type=float, default=2.2)
    a = p.parse_args()
    os.makedirs(a.out, exist_ok=True)
    files = []
    if D == "cpu" and not a.only:
        print(
            "no torch with a card: only the still, 1,440 wide; "
            "--only film draws the film, in most of a day"
        )
        a.only, a.still = "still", 1440
    out = lambda n: (files.append(n), os.path.join(a.out, n))[1]
    W = a.size // 2 * 2 if a.only != "look" else 540
    H = W * 5 // 4 // 2 * 2
    if a.only != "still":
        h = Hall(a.master, a.depth, a.outline, a.turn)
        stand(h)
        shot = Shot(
            W, H, man=h.man, ss=1 if a.only == "look" else 2, steps=96 if a.only == "look" else 144
        )
        go, at = flight(h, shot)
        if a.only == "look":
            for i, sec in enumerate((0, 3.4, 4.0, 4.4, 5.0, 6.2, 10.5, 15.0)):
                o = moment(h, shot, go, at, sec, a.expose)
                cv2.imwrite(out("look-%d.jpg" % i), o[:, :, ::-1])
        else:
            import shutil

            n = FPS * SECS
            ff = shutil.which("ffmpeg")
            d = os.path.join(a.out, "frames")
            os.makedirs(d, exist_ok=True)
            left = a.part
            for i in range(n):
                f = os.path.join(d, "%04d.png" % i)
                if os.path.exists(f) or left <= 0:
                    continue  # it may be stopped and started again
                left -= 1
                o = moment(h, shot, go, at, i / FPS, a.expose)
                cv2.imwrite(f, words(o, MARKS)[:, :, ::-1])
            if len([f for f in os.listdir(d) if f.endswith(".png")]) < n:
                print("frames are missing yet: start again")
                return
            if ff:
                log = os.path.join(a.out, "passes")
                tags = "-colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart"
                for (
                    turn
                ) in "12":  # two passes: the photograph at the end stays as sharp as at the start
                    c = [ff, "-y", "-loglevel", "error", "-framerate", str(FPS)]
                    c += [
                        "-i",
                        os.path.join(d, "%04d.png"),
                        "-vf",
                        "scale=out_color_matrix=bt709:out_range=tv",
                    ]
                    c += "-c:v libx264 -preset slow -b:v 2300k -pix_fmt yuv420p".split() + tags.split()
                    c += ["-force_key_frames", str(BACK), "-pass", turn, "-passlogfile", log]
                    subprocess.run(c + [os.path.join(a.out, "cenotaph.mp4")], check=True)
                files.append("cenotaph.mp4")
                for f in os.listdir(a.out):
                    if f.startswith("passes"):
                        os.remove(os.path.join(a.out, f))
        num = dict(pits=h.count, metres_a_pixel=h.S / 4, seam_rows=[int(v) * 4 for v in h.seam])
        del h
        torch.cuda.empty_cache()
    if a.only in (None, "still"):
        h = Hall(a.master, a.depth, a.outline, a.turn)
        stand(h)
        day(h, a.moment)
        W = a.still // 4 * 4
        h.fine() if W > 2400 else None
        num = dict(pits=h.count, metres_a_pixel=h.S / 4, seam_rows=[int(v) * 4 for v in h.seam])
        o = Shot(W, W * 5 // 4, man=h.man, steps=320).draw(h, a.expose)
        del h
        torch.cuda.empty_cache()
        cv2.imwrite(out("cenotaph-large.jpg"), words(o, MARKS)[:, :, ::-1], [1, 92])
        v = min(2880, W)
        q = cv2.resize(o, (v, v * 5 // 4), interpolation=cv2.INTER_AREA)
        cv2.imwrite(out("cenotaph.jpg"), words(q, MARKS)[:, :, ::-1], [1, 90])
    import json

    json.dump(
        dict(files=files, marks=" ".join(MARKS), numbers=num),
        open(os.path.join(a.out, "made.json"), "w"),
        indent=1,
    )
    print("made", files)


if __name__ == "__main__":
    main()

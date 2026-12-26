"""The film of the marks: a sky of pits at full size, one meteor, then all of them, and the sky draws back into an animal."""

import os, shutil, subprocess, numpy as np, cv2

FPS, WD, HT = 30, 1080, 1920
T0, T1, HOLD, FADE, END = (
    5.4,
    14.6,
    17.0,
    20.2,
    24.0,
)  # seconds: rain begins, rain ends, animal goes, marks alone, last frame
LIN = lambda v: np.maximum(v, 0) ** 2.2
ease = lambda x: (lambda x: x * x * x * (x * (6 * x - 15) + 10))(np.clip(x, 0, 1))
blur = lambda v, s: cv2.GaussianBlur(v, (0, 0), s)


def healed(a, G, unit, step=512, pad=48):
    """strip by strip in linear light: the picture, and the same with every mark healed from its sides, grain borrowed from near by"""
    H, W = a.shape[:2]
    for y in range(0, H, step):
        u, d = max(0, y - pad), min(H, y + step + pad)
        p = LIN(np.asarray(a[u:d]).astype("f4") / unit)
        g = G[u:d].astype("f4") / 255
        if g.any():
            w = (g < 0.02).astype("f4")
            f = 0
            ww = 0
            for s, k in ((4, 1.0), (14, 1e-3)):
                f = f + blur(p * w[..., None], s) * k
                ww = ww + blur(w, s) * k
            f /= ww[..., None] + 1e-9
            r = np.clip((p + 2e-4) / (blur(p, 2.5) + 2e-4), 0.45, 2.2)
            m = np.zeros(w.shape, bool)
            q = np.ones_like(p)
            for dy, dx in ((23, 37), (-29, 31), (17, -43)):
                o = (np.roll(w, (dy, dx), (0, 1)) > 0) & ~m
                q[o] = np.roll(r, (dy, dx), (0, 1))[o]
                m |= o
            f *= q
            c = p + (f - p) * g[..., None]
        else:
            c = p
        yield y, p[y - u : y - u + step], c[y - u : y - u + step]


def opening(a, R, bars, body, unit):
    """where the film begins: a dark quiet place of the shell on which the longest sure marks lie"""
    H, W = a.shape[:2]
    h, w = HT, WD
    best = (-1,)
    C = np.array([p[0][len(p[0]) // 2] for p in R]) * 2
    L = np.array([(len(p[0]) * 3.0) ** 1.8 * p[2] * min(p[3] + 0.5, 2) for p in R]) * [
        p[1] > 1.3 * bars[int(p[3])] for p in R
    ]
    far = cv2.distanceTransform(
        cv2.copyMakeBorder(body.astype("u1"), 1, 1, 1, 1, cv2.BORDER_REPLICATE), cv2.DIST_L2, 5
    )[1:-1, 1:-1]
    edge = 0.05 * body.sum(1).max()
    small = np.asarray(a[::16, ::16]).max(2) / unit
    mid = np.mean(small[body[::8, ::8][: small.shape[0], : small.shape[1]]])
    for y in range(0, H - h, 160):
        for x in range(0, W - w, 160):
            b = far[y // 2 : (y + h) // 2 : 8, x // 2 : (x + w) // 2 : 8]
            if b.min() < edge:
                continue
            q = (np.abs(C[:, 0] - x - w / 2) < 0.36 * w) & (np.abs(C[:, 1] - y - h / 2) < 0.36 * h)
            l = np.sort(L[q])[::-1]
            s = small[y // 16 : (y + h) // 16, x // 16 : (x + w) // 16]
            v = (l[:3].sum() + 0.05 * l[3:60].sum()) * np.exp(
                -2.5 * s.mean() / mid
                - 60 * (s > 0.75).mean()
                - 2 * max(0, max(blur(s, 1).mean(0).max(), blur(s, 1).mean(1).max()) / s.mean() - 1.6)
            )
            if v > best[0]:
                best = (v, y, x, np.nonzero(q)[0][np.argsort(-L[q])[:12]])
    if len(best) < 3:
        return (H - h) // 2, (W - w) // 2, []
    pick = []
    for i in best[3]:
        if all(np.hypot(*(C[i] - C[j])) > 300 for j in pick):
            pick.append(int(i))
    return best[1], best[2], pick[:3]


def film(a, R, bars, body, mask, lay, words, curve, n, out, only=None):
    unit = 65535.0 if a.dtype == np.uint16 else 255.0
    H, W = a.shape[:2]
    oy, ox, hero = opening(a, R, bars, body, unit)
    print("opening", oy, ox, hero)
    I, K, A, S, G = lay(a, R)
    N = len(R)
    rng = np.random.default_rng(5)
    ln = np.array([len(p[0]) * 3.0 for p in R], "f4")
    rank = np.argsort(np.argsort(rng.random(N) + 0.25 * np.argsort(np.argsort(ln)) / N))
    u = (rank + 1.0) / N
    born = np.maximum(T1 - 0.6 + 2.2 * np.log(u), T0 + rng.random(N) * 0.8)
    dur = np.clip(ln / 700, 0.14, 0.9)
    for i, (t, d) in zip(hero, ((0.8, 1.2), (2.9, 1.0), (4.1, 0.9))):
        born[i] = t
        dur[i] = d
    star = np.where([p[1] > bars[int(p[3])] for p in R], 1.0, 0.3)
    star[hero] = 3.0
    way = rng.random(N) < 0.5
    f = S / 255.0
    f = np.where(way[K], 1 - f, f)
    tp = (born[K] + dur[K] * f).astype("f4")
    del f, S
    sure = np.array([p[1] > bars[int(p[3])] for p in R])[K]
    B8 = (A * np.minimum(star[K], 1)).astype("u1")
    big = np.isin(K, hero)
    ms = np.zeros(H * W, "u1")
    np.maximum.at(ms, I[sure], A[sure])
    ms = ms.reshape(H, W)
    o = np.lexsort((tp, I))
    I, A, G, tp, big = I[o], B8[o], G[o], tp[o], big[o]
    st = np.nonzero(np.r_[True, I[1:] != I[:-1]])[0]
    del o, K, sure, B8
    A, G = np.maximum.reduceat(A, st), np.maximum.reduceat(G, st)
    I, tp, big = I[st], tp[st], big[st]
    k = G > 0
    I, A, G, tp, big = I[k], A[k], G[k], tp[k], big[k]
    del k, st
    g = np.zeros(H * W, "u1")
    g[I] = G
    g = g.reshape(H, W)
    del G
    # canvases, each half the size of the one before; the full-size one only round the opening
    px = 700
    by, bx = max(0, oy - px), max(0, ox - px)
    B = (by, min(H, oy + HT + px), bx, min(W, ox + WD + px))
    L = [np.zeros((B[1] - by, B[3] - bx, 3), "f4")]
    h8, w8 = H // 8, W // 8
    L += [np.zeros((h8 * 8 // 2**l, w8 * 8 // 2**l, 3), "f4") for l in (1, 2, 3)]
    Q = [np.zeros_like(v) for v in L]  # Q: the marks alone
    D = np.empty((len(I), 3), "f4")
    F = np.empty((len(I), 3), "f2")  # what a mark adds to the skin, and its light while it is new
    bright = []
    half = lambda v: v.reshape(v.shape[0] // 2, 2, v.shape[1] // 2, 2, 3).mean((1, 3))
    for y, p, c in healed(a, g, unit):
        i0, i1 = np.searchsorted(I, (y * W, (y + len(p)) * W))
        j = I[i0:i1] - y * W
        D[i0:i1] = (p - c).reshape(-1, 3)[j]
        r0, r1 = max(y, B[0]), min(y + len(p), B[1])
        if r1 > r0:
            L[0][r0 - by : r1 - by] = c[r0 - y : r1 - y, bx : B[3]]
        mx = np.maximum(p.max(2, keepdims=True), 1e-6)
        lit = np.minimum(p * mx ** (curve - 1), 1)
        F[i0:i1] = lit.reshape(-1, 3)[j]
        m = lit * (ms[y : y + len(p), :, None] / 255.0).astype("f4") ** 2.2
        e = min(y + len(p), h8 * 8) - y
        if e <= 0:
            continue
        c, m = c[:e, : w8 * 8], m[:e, : w8 * 8]
        for l in (1, 2, 3):
            c, m = half(c), half(m)
            L[l][y >> l : (y + e) >> l] = c
            if l == 2:
                v = m.max(2)
                bright.append(v[v > 1e-4])
    v = np.concatenate(bright)
    gain = float(np.clip(0.5 / np.percentile(v, 88), 1, 8)) if len(v) else 1.0
    print("gain", gain)
    one = (ms.reshape(-1)[I] / 255.0).astype("f4") ** 2.2
    del g, ms, v, bright
    o = np.argsort(tp, kind="stable")
    one = one[o]
    I, A, tp, D, F = I[o], (A[o] / 255.0 * np.where(big[o], 2.5, 1)).astype("f4"), tp[o], D[o], F[o]
    iy, ix = (I // W).astype("i4"), (I % W).astype("i4")
    del I, o
    wp = np.zeros(len(tp), "f4")
    lo = there = 0
    flat = [v.reshape(-1, 3) for v in L]
    only_ = [v.reshape(-1, 3) for v in Q]

    def update(t, z):
        nonlocal lo, there
        hi = np.searchsorted(tp, t, "right")
        s = slice(lo, hi)
        if hi > lo:
            w = A[s] * (1.8 + 1.6 * (z - 1)) * np.exp(-(t - tp[s]) / 0.33)
            w[w < 0.03] = 0
            new = np.arange(lo, hi) >= there
            k = np.nonzero(new | (w != wp[s]))[0]
            dw = (w[k] - wp[s][k])[:, None] * F[s][k]
            dw[new[k]] += D[s][k][new[k]]
            there = hi
            wp[s] = w
            y, x = iy[s][k], ix[s][k]
            e = np.where(new[k], one[s][k], 0)[:, None] * F[s][k]
            q = (y >= B[0]) & (y < B[1]) & (x >= B[2]) & (x < B[3])
            np.add.at(flat[0], (y[q] - by) * L[0].shape[1] + x[q] - bx, dw[q])
            q &= new[k]
            np.add.at(only_[0], (y[q] - by) * L[0].shape[1] + x[q] - bx, e[q])
            for l in (1, 2, 3):
                yy, xx = y >> l, x >> l
                q = (yy < L[l].shape[0]) & (xx < L[l].shape[1])
                np.add.at(flat[l], yy[q] * L[l].shape[1] + xx[q], dw[q] / 4**l)
                q &= new[k]
                np.add.at(only_[l], yy[q] * L[l].shape[1] + xx[q], e[q] / 4**l)
        lo = min(np.searchsorted(tp, t - 2.0, "right"), hi)

    cut = mask[-2:].any()
    s1 = max(W / WD, H / HT)
    c1 = np.array([W / 2, H - HT * s1 / 2 if cut else H / 2])
    c0 = np.array([ox + WD / 2, oy + HT / 2.0])
    ys, xs = np.nonzero(body.any(1))[0] * 2, np.nonzero(body.any(0))[0] * 2
    s2 = min(s1, max(1.1 * (xs[-1] - xs[0]) / WD, 1.16 * (ys[-1] - ys[0]) / HT, 3.6))
    c2 = np.array([(xs[0] + xs[-1]) / 2.0, (ys[0] + ys[-1]) / 2.0 - 0.02 * HT * s2])
    c2 = c1 * (s2 > 0.93 * s1) + c2 * (s2 <= 0.93 * s1)
    s2 = s1 if s2 > 0.93 * s1 else s2

    def camera(t):
        if t > HOLD - 1:  # the animal goes, and the eye comes nearer to what is left
            k = ease((t - HOLD + 1) / (END - HOLD + 0.4))
            return np.exp(np.log(s1) * (1 - k) + np.log(s2) * k), c1 * (1 - k) + c2 * k
        k = ease((t - 4.6) / (T1 - 4.6))
        s = np.exp(np.log(s1) * k * (1 - 0.0) + 0.012 * min(t, 4.6 + 1) * (1 - k))
        w = (s - 1) / (s1 - 1)
        return s, c0 * (1 - w) + c1 * w

    def view(P, s, c, first=0):
        z = max(np.log2(s), first)
        l = min(int(z), 3)
        fr = min(z - l, 1)
        fr = np.clip((fr - 0.25) / 0.75, 0, 1)
        im = 0
        for q, wt in ((l, 1 - fr), (min(l + 1, 3), fr)):
            if wt <= 0:
                continue
            k = 2.0**q
            oy_, ox_ = (by, bx) if q == 0 else (0, 0)
            m = np.array(
                [
                    [s / k, 0, (c[0] - WD / 2 * s - ox_ + 0.5 * s) / k - 0.5],
                    [0, s / k, (c[1] - HT / 2 * s - oy_ + 0.5 * s) / k - 0.5],
                ],
                "f8",
            )
            im = im + wt * cv2.warpAffine(
                P[q],
                m,
                (WD, HT),
                flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                borderMode=cv2.BORDER_CONSTANT,
            )
        return im

    lut = 255 * (np.arange(4097) / 4096.0) ** (2 / 2.2) + 0.5

    def frame(t):
        s, c = camera(t)
        update(t, s)
        im = view(L, s, c)
        f = float(ease((t - HOLD) / (FADE - HOLD)))
        g = 0.93 + 0.07 * float(ease((t - 6) / 7))
        im = np.maximum(im, 0)
        if g < 1:
            im = cv2.pow(im, g)
        lit = max(
            f, 0.8 * float(ease((t - 5) / (T1 - 5.5))) * (1 - 0.9 * float(ease((t - T1) / 1.9)))
        )  # the marks light up as they fall, then rest
        if lit > 0:
            im = im * (1 - f) ** 1.5 + view(Q, s, c) * (gain * lit)
        x = np.sqrt(np.clip(im, 0, 1))
        r = np.clip(lut[(x * 4096 + 0.5).astype("i4")], 0, 255).astype("u1")
        k = float(ease((t - FADE + 0.2) / 1.2))
        if k > 0:
            words(r, f"{n:,}".replace(",", " ") + " MARKS, SEEN BY ONE LAMP", 26, 96, v=int(190 * k))
            words(r, "THE ORDER IS OURS. PHOTOGRAPH CAPTURED, MOTION COMPUTED", 15, 140, v=int(120 * k))
        return r

    if only:
        for t in only:
            cv2.imwrite(os.path.join(out, f"f{t:05.2f}.png"), frame(t)[..., ::-1])
        return
    ff = shutil.which("ffmpeg")
    fn = os.path.join(out, "touched.mp4")
    sheet = []
    raw = os.path.join(out, "touched-raw.mkv")
    if ff:
        pipe = subprocess.Popen(
            [
                ff,
                "-y",
                "-loglevel",
                "error",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "-s",
                f"{WD}x{HT}",
                "-r",
                str(FPS),
                "-i",
                "-",
                "-c:v",
                "libx264rgb",
                "-threads",
                "4",
                "-preset",
                "ultrafast",
                "-crf",
                "8",
                raw,
            ],
            stdin=subprocess.PIPE,
        )
    else:
        os.makedirs(os.path.join(out, "frames"), exist_ok=True)
    pick = [int(FPS * t) for t in (0.5, 1.8, 6.5, 9.5, 11.5, 13, 16.5, 18.8, 23)]
    for i in range(int(FPS * END)):
        r = frame(i / FPS)
        if ff:
            pipe.stdin.write(r.tobytes())
        else:
            cv2.imwrite(os.path.join(out, "frames", f"{i:05d}.png"), r[..., ::-1])
        if i in pick:
            sheet.append(cv2.resize(r, (405, 720), interpolation=cv2.INTER_AREA))
    if ff:  # twice over the film, so that it stays under 6 MB and spends them where the marks fall
        pipe.stdin.close()
        pipe.wait()
        for n_ in ("1", "2"):
            subprocess.run(
                [
                    ff,
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    raw,
                    "-vf",
                    "scale=out_color_matrix=bt709:out_range=tv",
                    "-c:v",
                    "libx264",
                    "-threads",
                    "4",
                    "-preset",
                    "slow",
                    "-b:v",
                    str(int(5.6e6 * 8 / END)),
                    "-pass",
                    n_,
                    "-passlogfile",
                    os.path.join(out, "pass"),
                    "-pix_fmt",
                    "yuv420p",
                    "-colorspace",
                    "bt709",
                    "-color_primaries",
                    "bt709",
                    "-color_trc",
                    "bt709",
                    "-movflags",
                    "+faststart",
                ]
                + (["-f", "null", os.devnull] if n_ == "1" else [fn]),
                check=True,
            )
        for f in (raw, os.path.join(out, "pass-0.log"), os.path.join(out, "pass-0.log.mbtree")):
            if os.path.exists(f):
                os.remove(f)
    cv2.imwrite(os.path.join(out, "frames.jpg"), np.hstack(sheet)[..., ::-1], [1, 88])

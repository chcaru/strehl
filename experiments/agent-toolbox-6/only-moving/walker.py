"""The animal that is there only while it moves: its limbs, its sparks, its gait, and dust to hide it in.

Lengths are in heights of the animal, from the middle of its body, y down, the head towards -y.
Every point of dust is thrown without regard to any other (a Poisson field). A part of the animal carries such a
field of its own, and hides by its centre whatever lies beneath. Turning, moving and a twist that depends only
on the distance from its pivot all keep areas, so the field that is left is again a Poisson field of the same
density, in every pose: a single frame holds nothing of the animal at all.
"""

import math
import cv2, numpy as np

TAU = 2 * math.pi
STRIDE, BEAT, STAND, ROCK = (
    0.115,
    1.25,
    0.58,
    math.radians(3),
)  # a step's length; its time; the share a foot stands; the body's rocking
SPEED = STRIDE / STAND / BEAT  # heights a second


def lin(x):
    x = np.asarray(x, np.float32)
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def parts(mask, size=1000):
    """Body and limbs from the outline alone. A limb is what is thinner than a fifth of the body and sticks out."""
    ys, xs = np.where(mask)
    y0, y1 = np.percentile(ys, [0.02, 99.98])
    x0, x1 = np.percentile(xs, [0.02, 99.98])
    k = size / (y1 - y0)
    e = 40
    M = np.float32([[k, 0, e - x0 * k], [0, k, e - y0 * k]])
    w, h = int((x1 - x0) * k) + 2 * e, size + 2 * e
    m = cv2.warpAffine(mask.astype(np.uint8) * 255, M, (w, h), flags=cv2.INTER_AREA) > 127
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    m = lab == 1 + st[1:, 4].argmax()
    disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
    m = cv2.morphologyEx(
        cv2.morphologyEx(m.astype(np.uint8), cv2.MORPH_CLOSE, disc(4)), cv2.MORPH_OPEN, disc(3)
    )  # hairs are finer than dust
    wide = 2 * cv2.distanceTransform(m, cv2.DIST_L2, 5).max()
    r = int(wide / 10)
    body = cv2.morphologyEx(m, cv2.MORPH_OPEN, disc(r))
    n, lab, st, _ = cv2.connectedComponentsWithStats(body)
    body = (lab == 1 + st[1:, 4].argmax()).astype(np.uint8)
    by, bx = np.where(body)
    cx, cy = bx.mean(), by.mean()
    rest = m & ~body & 1
    rest = cv2.morphologyEx(rest, cv2.MORPH_OPEN, disc(2))
    yy, xx = np.mgrid[:h, :w]
    near = cv2.dilate(body, disc(4))
    limbs = []
    left = m & ~body & 1
    n, lab, st, _ = cv2.connectedComponentsWithStats(rest)
    pieces = []
    for i in range(1, n):
        a = lab == i
        s = a & (xx < cx)
        both = min(s.sum(), a.sum() - s.sum()) > 0.2 * a.sum() and (a & (near > 0)).sum() > 20
        for q in [s, a & ~s] if both else [a]:
            pieces.append(q)  # claws that touch are parted at the middle
    for a in pieces:
        t = a & (near > 0)
        if t.sum() < 3:
            continue
        c, tl, ts, tc = cv2.connectedComponentsWithStats(t.astype(np.uint8))
        j = 1 + ts[1:, 4].argmax()
        root = tc[j]
        d = np.hypot(xx - root[0], yy - root[1]) * a
        f = np.unravel_index(d.argmax(), d.shape)
        L = d.max()
        if L < 0.1 * size:
            continue
        limbs.append(
            dict(
                m=a.astype(np.uint8),
                root=root,
                foot=np.array([f[1], f[0]], float),
                L=L,
                area=int(a.sum()),
                side=int(root[0] > cx),
                wide=max(8.0, ts[j, 4] ** 0.5 * 1.5, ts[j, 2], ts[j, 3]),
            )
        )
    for l in limbs:
        left &= ~l["m"] & 1
    body |= left  # tips and corners stay with the body
    P = [dict(m=body, kind="body", root=np.array([cx, cy]), foot=np.array([cx, cy]), L=1.0, ph=0.0)]
    for side in (0, 1):
        q = sorted((l for l in limbs if l["side"] == side), key=lambda l: -l["area"])
        legs = sorted(q[:3], key=lambda l: l["root"][1])
        for i, l in enumerate(legs):
            l.update(kind="leg", ph=((i + side) % 2) / 2, first=i == 0)
        for l in q[3:]:
            l.update(kind="feeler", ph=0.3 * side, first=False)
        P += q
    for l in P[1:]:  # a limb goes on beneath the body, so that it may slide
        u = l["foot"] - l["root"]
        into = np.array([cx, cy + 0.6 * (l["root"][1] - cy)]) - l["root"]
        into /= np.hypot(*into)
        z = l["m"].copy()
        cv2.line(
            z,
            tuple(int(v) for v in l["root"]),
            tuple(int(v) for v in l["root"] + into * 0.09 * size),
            1,
            int(min(l["wide"], 0.05 * size)),
        )
        l["m"] = l["m"] | (z & body)
    bits = np.zeros((h, w), np.uint16)
    for i, l in enumerate(P):
        bits |= l.pop("m").astype(np.uint16) << i
        ys, xs = np.where(bits >> i & 1)
        l["box"] = [
            (xs.min() - cx) / size,
            (ys.min() - cy) / size,
            (xs.max() + 1 - cx) / size,
            (ys.max() + 1 - cy) / size,
        ]
        l["root"] = (l["root"] - [cx, cy]) / size
        l["foot"] = (l["foot"] - [cx, cy]) / size
        l["L"] = l["L"] / size
    return dict(bits=bits, at=(cx, cy), size=size, parts=P, half=(w / 2 - e) / size)


def sparks(pic, mask, count=400, side=32, seed=5, want=(14, 200)):
    """Glints as they are, at full size: each is cut along its own edge out of the finished picture and laid on black."""
    rng = np.random.default_rng(seed)
    H, W = pic.shape[:2]
    top = np.iinfo(pic.dtype).max
    k = H / mask.shape[0]
    out, deep = [], []
    ys, xs = np.where(cv2.erode(mask.astype(np.uint8), np.ones((9, 9))))
    T = 256
    R = side // 2
    tries = 0
    while len(out) < 1.7 * count and tries < 2500:
        tries += 1
        i = rng.integers(len(ys))
        y, x = int(ys[i] * k) - T // 2, int(xs[i] * k) - T // 2
        if y < 0 or x < 0 or y + T > H or x + T > W:
            continue
        a = np.asarray(pic[y : y + T, x : x + T, :3]).astype(np.float32) / top
        g = a.max(2)
        s = cv2.GaussianBlur(g, (0, 0), 0.8)
        base = cv2.blur(cv2.erode(s, np.ones((13, 13))), (13, 13))
        up = s - base
        pk = (up == cv2.dilate(up, np.ones((9, 9)))) & (s > 0.42) & (up > 0.3)
        pk[: R + 1] = pk[-R - 1 :] = 0
        pk[:, : R + 1] = pk[:, -R - 1 :] = 0
        q = np.argwhere(pk)
        rng.shuffle(q)
        for py, px in q[:3]:
            c = slice(py - R, py + R), slice(px - R, px + R)
            lift = up[c]
            on = (lift > 0.5 * lift[R, R]).astype(np.uint8)
            n, lab, st, _ = cv2.connectedComponentsWithStats(on, connectivity=4)
            j = lab[R, R]
            area = st[j, 4]
            x0, y0, bw, bh = st[j, :4]
            if (
                not want[0] <= area <= want[1]
                or min(x0, y0) < 3
                or max(x0 + bw, y0 + bh) > side - 3
                or area < 0.3 * bw * bh
            ):
                continue
            z = cv2.GaussianBlur(
                cv2.dilate((lab == j).astype(np.float32), np.ones((3, 3))), (0, 0), 0.7
            )
            p = lin(a[c]) * z[..., None]
            m = p.sum(2)
            cy, cx = (
                (m * np.arange(side)[:, None]).sum() / m.sum(),
                (m * np.arange(side)).sum() / m.sum(),
            )
            p = cv2.warpAffine(
                p,
                np.float32([[1, 0, R - 0.5 - cx], [0, 1, R - 0.5 - cy]]),
                (side, side),
                flags=cv2.INTER_CUBIC,
            )
            p = np.clip(p, 0, None)
            p[[0, -1]] = 0
            p[:, [0, -1]] = 0
            p /= p.max()
            p = np.clip(1.25 * p * p.max(2, keepdims=True) ** 0.8, 0, 1)
            v = p.reshape(-1, 3).sum(0)
            out.append(p)
            deep.append((v.max() - v.min()) / v.max())
    if len(out) < 60:
        return None
    out = np.stack(out)[np.argsort(deep)[-count:]]
    rng.shuffle(out)  # the deepest coloured of them, in no order
    return out * (0.07 + 0.93 * rng.random(len(out)) ** 2.5)[:, None, None, None].astype(
        np.float32
    )  # few bright and many faint, as in any sky


# The gait. The path is a slow bend; a standing foot stays on its spot of the ground, and the leg follows it.
def bodyat(s, w):
    """Place and heading at walked time s: w = [x0, y0, course, bend, phase]."""
    x0, y0, c, A, f = w
    y = SPEED * s
    q = 2.1
    x = A * (math.sin(q * y + f) - math.sin(f))
    g = A * q * math.cos(q * y + f)
    a = c + math.atan(g) + ROCK * math.sin(TAU * s / BEAT)
    x += 0.006 * math.sin(TAU * s / BEAT + 1)
    return x0 + x * math.cos(c) + y * math.sin(c), y0 + x * math.sin(c) - y * math.cos(c), a


def onto(B, p):
    c, s = math.cos(B[2]), math.sin(B[2])
    return B[0] + c * p[0] - s * p[1], B[1] + s * p[0] + c * p[1]


def off(B, p):
    c, s = math.cos(B[2]), math.sin(B[2])
    x, y = p[0] - B[0], p[1] - B[1]
    return c * x + s * y, -s * x + c * y


def ease(u):
    u = min(1, max(0, u))
    return u * u * (3 - 2 * u)


def pose(P, s, w, twitch=0):
    """For each part: slide x, slide y, twist at the root, twist more at the foot."""
    B = bodyat(s, w)
    out = []
    for l in P:
        if l["kind"] == "body":
            out.append((0, 0, 0, 0))
            continue
        if l["kind"] == "feeler":
            a = 0.1 * math.sin(TAU * (s / 1.7 + l["ph"])) + 0.22 * twitch
            out.append((0, 0, a * 0.4, a))
            continue
        u = s / BEAT + l["ph"]
        n = math.floor(u)
        u -= n
        foot = l["foot"]

        def stood(n, s):
            return off(bodyat(s, w), onto(bodyat((n + STAND / 2 - l["ph"]) * BEAT, w), foot))

        if u < STAND:
            f = stood(n, s)
        else:
            a, b = stood(n, (n + STAND - l["ph"]) * BEAT), stood(n + 1, (n + 1 - l["ph"]) * BEAT)
            v = ease((u - STAND) / (1 - STAND))
            up = 0.03 * math.sin(math.pi * v)
            f = [a[i] + (b[i] - a[i]) * v - up * (foot[i] - l["root"][i]) for i in (0, 1)]
        d = [f[0] - foot[0], f[1] - foot[1]]
        r = [(foot[0] - l["root"][0]) / l["L"], (foot[1] - l["root"][1]) / l["L"]]
        along = d[0] * r[0] + d[1] * r[1]
        th = (-d[0] * r[1] + d[1] * r[0]) / l["L"]
        th = math.asin(max(-0.9, min(0.9, th)))
        along += l["L"] * (1 - math.cos(th))
        if l.get("first"):
            th += twitch * (0.16 if l["side"] else -0.16)
        out.append((along * r[0], along * r[1], th * 0.7, th))
    return B, out


class Dust:
    """The ground's field and each part's own, thrown once; then asked which grains can be seen in a pose."""

    def __init__(s, A, grains, frame, kinds, seed=1, animal=True):
        s.A, s.rng = A, np.random.default_rng(seed)
        r = s.rng
        x0, y0, x1, y1 = frame
        n = r.poisson((x1 - x0) * (y1 - y0) * grains**2)
        s.sets = [
            (-1, r.uniform((x0, y0), (x1, y1), (n, 2)), r.uniform(0, TAU, n), r.integers(kinds, size=n))
        ]
        s.animal = animal
        for i, l in enumerate(A["parts"]):
            b = l["box"]
            n = r.poisson((b[2] - b[0]) * (b[3] - b[1]) * grains**2)
            p = r.uniform(b[:2], b[2:], (n, 2))
            k = s.has(i, p)
            s.sets.append((i, p[k], r.uniform(0, TAU, n)[k], r.integers(kinds, size=n)[k]))

    def has(s, i, p):
        b = s.A["bits"]
        x = np.floor(p[:, 0] * s.A["size"] + s.A["at"][0]).astype(int)
        y = np.floor(p[:, 1] * s.A["size"] + s.A["at"][1]).astype(int)
        ok = (x >= 0) & (y >= 0) & (x < b.shape[1]) & (y < b.shape[0])
        o = np.zeros(len(p), bool)
        o[ok] = b[y[ok], x[ok]] >> i & 1
        return o

    def seen(s, B, Q):
        P = s.A["parts"]
        c, si = math.cos(B[2]), math.sin(B[2])
        pos, ang, kind, whose = [], [], [], []
        for i, p, a, k in s.sets:
            if i < 0:
                g = p
                q = (p - B[:2]) @ np.array([[c, -si], [si, c]])
                a = a.copy()
            else:
                if not s.animal:
                    continue
                r = P[i]["root"]
                d = p - r
                t = Q[i][2] + (Q[i][3] - Q[i][2]) * np.hypot(*d.T) / P[i]["L"]
                q = (
                    np.stack(
                        [
                            np.cos(t) * d[:, 0] - np.sin(t) * d[:, 1],
                            np.sin(t) * d[:, 0] + np.cos(t) * d[:, 1],
                        ],
                        1,
                    )
                    + r
                    + Q[i][:2]
                )
                g = q @ np.array([[c, si], [-si, c]]) + B[:2]
                a = a + t + B[2]
            see = np.ones(len(p), bool)
            if s.animal:
                for j in range(
                    0, len(P) if i < 0 else i
                ):  # the body lies above, then the limbs in their order
                    r = P[j]["root"]
                    d = q - r - Q[j][:2]
                    t = -(Q[j][2] + (Q[j][3] - Q[j][2]) * np.hypot(*d.T) / P[j]["L"])
                    see &= ~s.has(
                        j,
                        np.stack(
                            [
                                np.cos(t) * d[:, 0] - np.sin(t) * d[:, 1],
                                np.sin(t) * d[:, 0] + np.cos(t) * d[:, 1],
                            ],
                            1,
                        )
                        + r,
                    )
            pos.append(g[see])
            ang.append(a[see])
            kind.append(k[see])
            whose.append(np.full(see.sum(), i))
        return tuple(np.concatenate(v) for v in (pos, ang, kind, whose))


class Glass:
    """Lays grains on a picture of W x H, `px` pixels to a height of the animal; the brighter wins where two meet."""

    def __init__(s, stamps, W, H, px, scale, angles=24, sub=4):
        s.W, s.H, s.px, s.a, s.sub = W, H, px, angles, sub
        n, S = stamps.shape[:2]
        s.r = r = int(math.ceil(S * scale / 2)) + 1
        d = 2 * r
        s.bank = np.zeros((n, angles, sub, sub, d, d, 3), np.uint8)
        for i in range(n):
            for a in range(angles):
                c, si = math.cos(TAU * a / angles), math.sin(TAU * a / angles)
                z = 1 / scale / 4
                o = (S - 1) / 2
                e = (4 * d - 1) / 2
                big = cv2.warpAffine(
                    stamps[i],
                    np.float32(
                        [[c * z, si * z, o - (c + si) * z * e], [-si * z, c * z, o - (c - si) * z * e]]
                    ),
                    (4 * d, 4 * d),
                    flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                )
                for y in range(sub):
                    for x in range(sub):
                        f = cv2.resize(
                            np.roll(big, (y, x), (0, 1)), (d, d), interpolation=cv2.INTER_AREA
                        )
                        s.bank[i, a, y, x] = (
                            np.where(
                                f <= 0.0031308,
                                f * 12.92,
                                1.055 * np.maximum(f, 1e-9) ** (1 / 2.4) - 0.055,
                            )
                            * 255
                            + 0.5
                        )

    def lay(s, seen, cx=0, cy=0, on=None):
        r = s.r
        f = np.zeros((s.H + 4 * r, s.W + 4 * r, 3), np.uint8) if on is None else on
        p, a, k = seen[:3]
        q = np.round(((p - [cx, cy]) * s.px + [s.W / 2, s.H / 2]) * s.sub).astype(int)
        w, u = q // s.sub, q % s.sub
        ok = (w[:, 0] > -r) & (w[:, 1] > -r) & (w[:, 0] < s.W + r) & (w[:, 1] < s.H + r)
        a = np.round(a / TAU * s.a).astype(int) % s.a
        B = s.bank
        for x, y, ux, uy, b, n in zip(
            *(v[ok].tolist() for v in (w[:, 0], w[:, 1], u[:, 0], u[:, 1], a, k))
        ):
            z = f[y + r : y + 3 * r, x + r : x + 3 * r]
            np.maximum(z, B[n, b, uy, ux], out=z)
        return f if on is not None else f[2 * r : -2 * r, 2 * r : -2 * r]

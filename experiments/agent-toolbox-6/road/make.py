"""The road it was made for: the one road on which a body that is not round rolls with its middle dead level. A loop.

  python make.py --master P [--outline M] [--other P2 [--other-outline M2]] [--turn N] --out FOLDER [--only film,still] [--look 1,4,9]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black. M: a picture, white where the animal is.
P2, M2: another animal, for the second half: it is set on the same road, and lurches. Without an outline the animal is
the largest thing that is brighter than the ground.
Nothing is set by hand for one animal. numpy, cv2, scipy, PIL, tifffile. ffmpeg as a program makes the film; without it
the frames are left as pictures.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
from scipy.interpolate import PchipInterpolator
from scipy.ndimage import gaussian_filter1d

cv2.setNumThreads(4)

FPS, W, H, SS = 60, 1080, 1350, 2  # SS: every frame is drawn twice as large, then made smaller
LONG = 770  # units of the world: the length of each body without its legs; the view is then as close as the frame allows
PACE = 265  # units a second, the mean of every animal
N = 3600  # directions in which a body is measured
ON = 900  # units that an animal rolls on when it is out of the picture
LIMIT = 5.8e6  # bytes of the film and of the small still
INK = (205, 205, 205)
WORDS = "PHOTOGRAPHS CAPTURED, ROAD AND ROLLING COMPUTED."
ONE, TWO = "LEGS LEFT OUT.", "LEGS LEFT OUT. BOTH BEETLES AT ONE LENGTH."
FOOT = 122  # px at the foot of the frame that are kept for the words
CUT = "The frame cuts this animal: there the wheel has a flat side that is the frame's and not the animal's."
LEG = "The frame cuts a leg or a feeler of this animal; those are left out, so the wheel is still its own."
TAU = 2 * np.pi


# ---------------------------------------------------------------- picture in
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


def opened(path, turn):
    if not os.path.isfile(path):
        lacks("the file named by --master, --outline or --other")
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


def largest(m):
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
    if n < 2:
        lacks("an animal that is brighter than its ground")
    return (lab == 1 + np.argmax(st[1:, 4])).astype(np.uint8)


def opening(m, r):
    r = int(round(r))
    return largest(
        cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(2, (2 * r + 1, 2 * r + 1)))
    )


def spoke(b, c, n=N):
    """Distance from c to the outermost edge of the body b, for n directions. Direction 0 is down, a quarter turn is right."""
    a = np.arange(n) * TAU / n
    y, x = np.nonzero(b)
    R = np.arange(0, np.hypot(x - c[0], y - c[1]).max() + 4, 0.25 if n == N else 1)
    r = np.empty(n)
    f = cv2.GaussianBlur(b.astype(np.float32), (0, 0), 1)
    for i in range(0, n, 300):
        s = a[i : i + 300, None]
        v = (
            cv2.remap(
                f,
                (c[0] + R * np.sin(s)).astype(np.float32),
                (c[1] + R * np.cos(s)).astype(np.float32),
                1,
            )
            > 0.5
        )
        r[i : i + 300] = R[len(R) - 1 - np.argmax(v[:, ::-1], 1)]
    return gaussian_filter1d(r, n / 900 + 0.3, mode="wrap")


def without_stubs(r, b, whole, c, ax):
    """Where a leg was taken off, on the flanks, the edge runs on from its two sides: no stub is left. It only ever goes in."""
    ring = cv2.dilate(b, cv2.getStructuringElement(2, (13, 13))) & whole & (1 - b)
    y, x = np.nonzero(cv2.morphologyEx(ring, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)))
    off = np.zeros(len(r), bool)
    off[(np.arctan2(x - c[0], y - c[1]) % TAU / TAU * len(r)).astype(int) % len(r)] = True
    a = np.arange(len(r)) * TAU / len(r)
    along = abs(np.sin(a) * ax[0] + np.cos(a) * ax[1])

    def wider(m, degrees):
        w = round(len(r) * degrees / 360)
        return np.convolve(np.r_[m[-w:], m, m[:w]], np.ones(2 * w + 1), "valid") > 0

    # wide in the middle of the flank, narrow at the shoulders; head and tail stay as they are
    off = (wider(off & (along < 0.6), 5) | wider(off, 1.6)) & (along < 0.91)
    if off.all() or not off.any():
        return r
    n, i = len(r), np.arange(len(r))
    keep = np.nonzero(~off)[0][:: max(1, len(r) // 720)]
    line = PchipInterpolator(np.r_[keep - n, keep, keep + n], np.tile(r[keep], 3))(i)
    soft = gaussian_filter1d(np.where(off, np.minimum(r, line), r), n / 500, mode="wrap")
    near = np.clip(gaussian_filter1d(off.astype(float), n / 300, mode="wrap") * 2, 0, 1)
    return r + (soft - r) * near


class Animal:
    """A body without its legs, `long` pixels in length: its picture, its middle (the hub), its edge around the hub."""

    def __init__(s, master, outline, turn, long):
        P = opened(master, turn)
        if P.ndim != 3 or P.dtype not in (np.uint8, np.uint16):
            lacks("a colour picture of 8 or 16 bits")
        full = np.iinfo(P.dtype).max
        k = max(1, P.shape[0] // 1400)
        if outline:
            M = np.asarray(opened(outline, turn))
            M = (M.max(2) if M.ndim == 3 else M) > 0
        else:
            M = np.asarray(P[::k, ::k, :3]).max(2) > 0.02 * full
        g = 1400 / M.shape[0]
        M = cv2.resize(M.astype(np.float32), None, fx=g, fy=g, interpolation=cv2.INTER_AREA) > 0.5
        if M.mean() < 0.002 or M.mean() > 0.8:
            lacks("one whole animal on a true black ground, or its outline")
        M = largest(M)
        rows, cols = np.nonzero(M)
        cut = M[0].any() or M[-1].any() or M[:, 0].any() or M[:, -1].any()
        tall, broad = M.shape
        e = 9 if outline else 21
        M = cv2.morphologyEx(
            cv2.copyMakeBorder(M, e, e, e, e, cv2.BORDER_CONSTANT),
            cv2.MORPH_CLOSE,
            cv2.getStructuringElement(2, (e, e)),
        )[e:-e, e:-e]
        n, lab, st, _ = cv2.connectedComponentsWithStats(
            1 - M, connectivity=4
        )  # dark places inside are body too, if they are small
        for j in range(1, n):
            if st[j, 4] < 0.03 * M.sum():
                M[lab == j] = 1
        # legs and feelers go: only what a disc fills is body; at the two ends a small disc, so that head and tail stay
        M = cv2.copyMakeBorder(M, 40, 40, 40, 40, cv2.BORDER_CONSTANT)
        thick = cv2.distanceTransform(M, 2, 5).max()
        A, B = opening(M, 0.5 * thick), opening(M, 0.15 * thick)
        y, x = np.nonzero(A)
        c = np.array([x.mean(), y.mean()])
        ax = np.linalg.eigh(np.cov(np.stack([x, y])))[1][:, 1]
        # the last stumps of legs on the flanks are short along the body: a rod laid along it does not fit into them
        e = np.ptp((x - c[0]) * ax[0] + (y - c[1]) * ax[1])
        q = ax * 0.085 * e
        m = int(0.09 * e) + 2
        rod = np.zeros((2 * m + 1,) * 2, np.uint8)
        cv2.line(rod, *(tuple(int(round(m + k * w)) for w in q) for k in (-1, 1)), 1)
        A &= cv2.dilate(
            largest(cv2.morphologyEx(A, cv2.MORPH_OPEN, rod)),
            cv2.getStructuringElement(2, (2 * int(0.0035 * e + 0.5) + 1,) * 2),
        )
        yy, xx = np.mgrid[: M.shape[0], : M.shape[1]]
        u, v = (xx - c[0]) * ax[0] + (yy - c[1]) * ax[1], (yy - c[1]) * ax[0] - (xx - c[0]) * ax[1]
        b = largest(A | (B & (abs(v) < 0.45 * abs(u))))
        y, x = np.nonzero(b)
        c = np.array([x.mean(), y.mean()])
        u = (x - c[0]) * ax[0] + (y - c[1]) * ax[1]
        size = np.ptp(u) + 1
        flat = x.min() < 43 or y.min() < 43 or x.max() > 36 + broad or y.max() > 36 + tall
        # the hub: the point of the long axis nearest to the middle of the body at which nothing of it cuts the road
        for d in sorted(np.arange(-0.3, 0.3, 0.01), key=abs):
            hub = c + ax * d * size
            if overlap(spoke(b, hub, N // 4)) < -0.002 * size:
                continue
            r = without_stubs(spoke(b, hub), b, M, hub, ax)
            if overlap(r) > -0.0004 * size:
                break
        else:
            lacks("a body whose road it can pass; this one is too long and thin")
        s.off, f = abs(d), long / size
        s.note = CUT if cut and flat else LEG if cut else None
        s.r = r * f
        rr = np.hypot(x - hub[0], y - hub[1]) * f
        s.k2 = float((rr**2).mean())
        s.x, s.y = road(s.r)
        s.P = s.x[-1]
        s.source = P, full, hub, f, long, x, y

    def paint(s, fine):
        """The picture, `fine` px for one unit: small bands of the master, averaged as light."""
        P, full, hub, f, long, x, y = s.source
        q = P.shape[0] / 1400
        g = f * fine
        s.fine = fine
        x0, x1, y0, y1 = x.min() - 6, x.max() + 7, y.min() - 6, y.max() + 7
        X0, X1, Y0, Y1 = (
            int(np.clip((v - 40) * q, 0, L))
            for v, L in ((x0, P.shape[1]), (x1, P.shape[1]), (y0, P.shape[0]), (y1, P.shape[0]))
        )
        k = max(1, int(q / g))
        out = []
        for i in range(Y0, Y1 - k + 1, k * 64):
            a = linear(np.asarray(P[i : min(i + k * 64, Y1), X0:X1, :3], np.float32) / full)
            h, w = a.shape[0] // k, a.shape[1] // k
            if h:
                out.append(a[: h * k, : w * k].reshape(h, k, w, k, 3).mean((1, 3)))
        a = np.vstack(out)
        to = (round(a.shape[1] * k * g / q), round(a.shape[0] * k * g / q))
        s.im = bytes8(
            cv2.resize(a, to, interpolation=cv2.INTER_AREA if to[0] < a.shape[1] else cv2.INTER_CUBIC)
        )
        s.hub = np.array([(hub[0] - 40) * q - X0, (hub[1] - 40) * q - Y0]) * g / q
        yy, xx = np.mgrid[: to[1], : to[0]].astype(np.float32)
        xx -= s.hub[0]
        yy -= s.hub[1]
        rim = np.interp(np.arctan2(xx, yy) % TAU, np.arange(N + 1) * TAU / N, np.r_[s.r, s.r[0]]) * fine
        s.al = (np.clip(rim - np.hypot(xx, yy) + 0.5 + 0.0008 * long * fine, 0, 1) * 255).astype(
            np.uint8
        )


# ---------------------------------------------------------------- the road and the rolling
def road(r):
    """The whole of the rule: turn by a little; go on by the spoke that points down, times that little; the road lies one spoke below."""
    return np.r_[0, np.cumsum((r + np.roll(r, -1)) / 2 * TAU / len(r))], np.r_[r, r[0]]


def overlap(r):
    """How deep the body would cut into its own road anywhere, in all positions (0: nowhere)."""
    x, y = road(r)
    n = len(r)
    a = np.arange(n) * TAU / n
    low = 0
    for i in range(0, n, 6):
        low = min(
            low, (np.interp((x[i] + r * np.sin(a - a[i])) % x[-1], x, y) - r * np.cos(a - a[i])).min()
        )
    return low


def even(x, y, ds):
    """A line in points of equal steps, the direction of the line at each, and the step."""
    s = np.r_[0, np.cumsum(np.hypot(np.diff(x), np.diff(y)))]
    n = round(s[-1] / ds)
    q = np.arange(n) * s[-1] / n
    return np.interp(q, s, x), np.interp(q, s, y), s[-1] / n


def blind(body, way, turns, first=0.0, tol=0.4):
    """Rolls a body along a road by touch alone. It is told the two lines and nothing of how the road was made. Turn by a tenth of a
    degree; the touch runs on, by as much edge as road (no slip), to where the two lines have one direction, or stays where it is if there
    is no such place close by; if the body now cuts the road somewhere else, that place becomes the touch. Gives angle, x and height of the hub, x and height of the touch."""
    a = np.arange(N + 1) * TAU / N
    r = np.r_[body.r, body.r[0]]
    bx, by, db = even(r * np.sin(a), r * np.cos(a), 0.4)
    wx, wy, _ = even(way.x, way.y, db)
    nb, nw, P = len(bx), len(wx), way.P
    far = lambda j: wx[j % nw] + P * (j // nw)
    on = lambda x: round(np.interp(x % P, wx, np.arange(nw))) + nw * int(x // P)
    tb = np.arctan2(np.roll(by, -2) - np.roll(by, 2), np.roll(bx, -2) - np.roll(bx, 2))
    dx = np.roll(wx, -2) - np.roll(wx, 2)
    dx[dx < 0] += P
    tw = np.arctan2(np.roll(wy, -2) - np.roll(wy, 2), dx)
    i, j, ahead, out, changes = (
        0,
        on(first),
        np.arange(int(3 * TAU / N * np.hypot(body.r, np.gradient(body.r, TAU / N)).max() / db) + 3),
        [],
        [0, 0.0],
    )
    for k in range(int(turns * N) + 1):
        f = k * TAU / N
        c, s = np.cos(f), np.sin(f)
        F = (tb[(i + ahead) % nb] + f - tw[(j + ahead) % nw] + np.pi) % TAU - np.pi
        z = np.nonzero((F[:-1] * F[1:] <= 0) & (abs(F[:-1]) < 0.5))[0]
        z = z[0] if len(z) and abs(F[0]) > 1e-9 else 0
        i, j = i + z, j + z
        px, py = bx * c - by * s, bx * s + by * c
        hx, hy = far(j) - px[i % nb], wy[j % nw] - py[i % nb]
        q = (px + hx) % P
        gap = (np.interp(q, wx, wy, period=P) - py - hy) * np.interp(q, wx, np.cos(tw), period=P)
        m = int(np.argmin(gap))
        if gap[m] < -tol:
            i, j = m, on(px[m] + hx)
            u, v = far(j) - px[i], wy[j % nw] - py[i]
            changes[0] += 1
            changes[1] += float(np.hypot(u - hx, v - hy))
            hx, hy = u, v
        out.append((f, hx, hy, far(j), wy[j % nw]))
    return np.array(out), changes


def clock(p, body, way):
    """When it is where: no push and no brake. Slow where the hub is far from the touch or high, quick where it is near or low."""
    lift = -p[:, 2]
    arm = (p[:, 1] - p[:, 3]) ** 2 + (p[:, 2] - p[:, 4]) ** 2
    spare = np.ptp(p[:, 2]) * 0.15 + LONG * 0.05
    w = gaussian_filter1d(np.sqrt((lift.max() - lift + spare) / (body.k2 + arm)), 12)
    t = np.r_[0, np.cumsum(2 / (w[1:] + w[:-1]))]
    return t * (p[-1, 1] - p[0, 1]) / PACE / t[-1]


def soft(x, a, b, s=100):
    """x, held between a and b, with round corners."""
    g = lambda v: s * np.logaddexp(0, v / s)
    return a + g(x - a) - g(x - b)


class Ride:
    """One animal on the road, from beyond the left edge to beyond the right."""

    def __init__(s, body, way, start, t0, turns):
        s.body = body
        s.p = blind(body, way, turns, start)[0]
        s.t = clock(s.p, body, way) + t0

    def at(s, t):
        return [np.interp(t, s.t, s.p[:, i]) for i in range(5)]


# ---------------------------------------------------------------- drawing
def lettering(im, second):
    """What is invented stands in the picture: two lines, bottom left, 32 px at a width of 1080, spaced 0.06 em."""
    h, w = im.shape[:2]
    k = w / 1080 if h >= w else h / 1350
    font = None
    for name in ("consola.ttf", "DejaVuSansMono.ttf", "Menlo.ttc"):
        try:
            font = ImageFont.truetype(name, 32 * k)
            break
        except OSError:
            pass
    font = font or ImageFont.load_default(32 * k)
    deep = round(FOOT * k)
    foot = im[h - deep :]
    dark = np.clip(
        np.arange(deep) / (16 * k), 0, 1
    )  # the ground under the words fades to black, without an edge
    foot[:] = (foot * (1 - dark * dark * (3 - 2 * dark))[:, None, None]).astype(np.uint8)
    strip = Image.new("L", (w, deep), 0)
    pen = ImageDraw.Draw(strip)
    for text, up in ((WORDS, 80), (second, 36)):
        x = 36 * k
        for c in text:
            pen.text((x, deep - up * k), c, font=font, fill=170, anchor="ls")
            x += font.getlength(c) + 0.06 * 32 * k
    foot[:] = np.maximum(foot, np.asarray(strip)[..., None])


def draw(way, cam, on, eye, to, more=1, words=None):
    """`on`: a list of (body, angle, x, height of the hub). `eye`: px for one unit, row of the ruled line. `to`: width and height in px.
    Drawn `more` times as large, then made smaller."""
    S = 4
    w, h = to
    z = eye[0] * more
    level = eye[1] / eye[0]
    left = cam - w / eye[0] / 2
    im = np.zeros((h * more, w * more, 3), np.uint8)
    ww = im.shape[1]
    px = w / 1080 * more
    if w > 1080:
        px *= 0.55  # a wall picture: finer lines
    T = lambda x, y: np.round(
        np.stack([(np.asarray(x) - left) * z, (np.asarray(y) + level) * z], -1) * 2**S
    ).astype(np.int32)
    th = lambda k: max(1, round(k * px))
    a = T([left - 9, left + w / eye[0] + 9], [0, 0])
    cv2.line(im, a[0], a[1], (150, 150, 150), th(1.5), cv2.LINE_AA, S)  # the ruled line
    for body, f, x, y in on:
        A = cv2.getRotationMatrix2D((0, 0), -np.degrees(f), z / body.fine)
        c = A[:, :2] @ body.hub
        A[:, 2] = [(x - left) * z - c[0], (y + level) * z - c[1]]
        R = body.r.max() * z + 4
        x0, x1 = int(max(0, (x - left) * z - R)), int(min(ww, (x - left) * z + R))
        y0, y1 = int(max(0, (y + level) * z - R)), int(min(im.shape[0], (y + level) * z + R))
        if x1 <= x0:
            continue
        A[:, 2] -= [x0, y0]
        box = (x1 - x0, y1 - y0)
        pic, al = (
            cv2.warpAffine(body.im, A, box, flags=cv2.INTER_CUBIC),
            cv2.warpAffine(body.al, A, box, flags=cv2.INTER_LINEAR),
        )
        v = im[y0:y1, x0:x1]
        al = al[..., None].astype(np.uint16)
        v[:] = ((v * (255 - al) + pic * al + 127) // 255).astype(np.uint8)
    x = np.arange(left - 4, left + w / eye[0] + 4, 0.5)
    cv2.polylines(
        im,
        [T(x, np.interp(x % way.P, way.x, way.y) + 1.2 * px / z)],
        False,
        INK,
        th(2.5),
        cv2.LINE_AA,
        S,
    )
    for body, f, x, y in on:
        for r, g in ((7.5, 0), (5, 255)):
            cv2.circle(im, T(x, y), round(r * px * 2**S), (g, g, g), -1, cv2.LINE_AA, S)
    im = cv2.resize(im, to, interpolation=cv2.INTER_AREA) if more > 1 else im
    if words:
        lettering(im, words)
    return im


def closest(own, other):
    """The closest view in which nothing leaves the frame above or below: px for one unit, and the row of the ruled line."""
    up, down, wide, a = own.r.max(), own.y.max(), own.r.max(), np.arange(N) * TAU / N
    if other:
        wide = max(wide, other.r.max())
        top = np.array([(-other.r * np.cos(a - f)).max() for f in a[::20]])
        p = blind(other, own, 3)[0][::20]
        up = max(up, (top[np.arange(len(p)) % len(top)] - p[:, 2]).max())
    room = H - 24 - FOOT
    k = min(room / (up + down), (W / 2 - 14) / wide)
    return k, 24 + up * k + (room - (up + down) * k) / 2


def after(a, b, ahead=0.0):
    """The least time after which ride b may begin, so that the two animals, with a's lead of `ahead`, never touch, and a is out of
    the picture when b has come to its middle."""
    room = a.body.r.max() + max(b.body.r.max(), W / 2) + 12
    tb = b.t - b.t[0]
    for d in np.arange(0, a.t[-1] - a.t[0], 1 / FPS):
        t = a.t[0] + d + tb
        both = t <= a.t[-1]
        if (np.interp(t[both], a.t, a.p[:, 1]) - ahead - b.p[both, 1]).min() > room:
            return a.t[0] + d
    return a.t[-1]


def plan(own, other):
    """The whole film: rides, camera, length. After the last frame comes the first: the camera has gone on by whole roads."""
    out = W / 2 + own.r.max() + 20
    rides = []
    follow = 1500 if other else np.ceil(1500 / own.P) * own.P
    C = [out, out + follow]
    rides.append(Ride(own, own, 0, 0, (2 * out + follow + ON) / own.P + 0.02))
    T = np.interp(2 * out + follow, rides[0].p[:, 1], rides[0].t) + 0.5
    if other:
        o2 = W / 2 + other.r.max() + 40
        ends = np.ceil((C[1] + 0.75 * own.P - C[0]) / own.P) * own.P + C[0]
        C.append(ends)
        start = C[1] - o2
        r = Ride(other, own, start, 0, (ends + o2 + ON - start) / other.P * 1.25)
        rides.append(r)
        k = np.searchsorted(r.p[:, 1], ends + o2 + ON)
        r.p, r.t = r.p[: k + 1], r.t[: k + 1]
        r.t = r.t + after(rides[0], r)
        T = after(r, rides[0], C[-1] - C[0])
    n = round(T * FPS)

    def cam(t):
        c = C[0]
        for r, a, b in zip(rides, C, C[1:]):
            x = np.interp(
                t, r.t, gaussian_filter1d(r.p[:, 1], N / 10, mode="nearest"), left=-1e5, right=1e6
            )
            c += soft(x, a, b) - a
        return c

    begin = int(
        np.interp(TAU, rides[0].p[:, 0], rides[0].t) * FPS
    )  # it opens with the animal upright, as photographed
    return rides, cam, n, C, begin


def scene(plan_, i):
    """What stands in frame i. Every ride is looked at now, one loop earlier and one later."""
    rides, cam, n, C, begin = plan_
    t = ((i + begin) % n) / FPS
    T = n / FPS
    D = C[-1] - C[0]
    on = []
    c = cam(t) + (cam(t + T) - D - C[0]) + (cam(t - T) - C[0])
    for r in rides:
        for k in (-1, 0, 1):
            if r.t[0] <= t + k * T <= r.t[-1]:
                f, x, y = r.at(t + k * T)[:3]
                on.append((r.body, f, x - k * D, y))
    return c, on


# ---------------------------------------------------------------- film and still
def ffmpeg(*a, **k):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", *map(str, a)], **k)


def film(own, pl, eye, out, sheet=None):
    n = pl[2]
    get = lambda i: draw(own, *scene(pl, i), eye, (W, H), SS, TWO if len(pl[0]) > 1 else ONE)
    if sheet:
        return [get(round(s * FPS)) for s in sheet]
    if not shutil.which("ffmpeg"):
        os.makedirs(out + "-frames", exist_ok=True)
        for i in range(n):
            cv2.imwrite(f"{out}-frames/{i:04d}.png", get(i)[..., ::-1])
        return print("no ffmpeg: the frames are left as pictures")
    raw = out + "-raw.mkv"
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
        8,
        "-threads",
        4,
        raw,
        stdin=subprocess.PIPE,
    )
    for i in range(n):
        ff.stdin.write(get(i).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg failed")
    rate = int(LIMIT * 0.98 * 8 / (n / FPS))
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
        "-tune",
        "film",
        "-threads",
        4,
        "-b:v",
        rate,
        "-passlogfile",
        out + "-pass",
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
    for e in ("-pass-0.log", "-pass-0.log.mbtree", "-raw.mkv"):
        os.path.exists(out + e) and os.remove(out + e)


def still(pair, way, out):
    """A wall picture: two roads of the length of two turns, above the animal on its own, below the other one."""
    z = 3000 / way.P
    rows = []
    for b in pair:
        p = blind(b, way, 4.1 * way.P / b.P * (1 if b is pair[0] else 1.2), -2 * way.P)[0]
        k = (p[:, 1] > 0) & (p[:, 1] < 2 * way.P)
        b.paint(z)
        top = b.r.max() + max(0, -p[k, 2].min()) + 40
        poses = [(b, *p[np.argmax(p[:, 1] >= x)][:3]) for x in np.array([1, 3, 5]) / 3 * way.P]
        rows.append(draw(way, way.P, poses, (z, top * z), (6000, round((top + way.y.max() + 50) * z))))
    tall = sum(len(r) for r in rows)
    foot = max(FOOT * tall / (1350 - FOOT), 0) if tall < 6000 else FOOT * 6000 / 1080
    im = np.vstack(rows + [np.zeros((round(foot), 6000, 3), np.uint8)])
    lettering(im, TWO if len(pair) > 1 else ONE)
    cv2.imwrite(out + "-still.jpg", im[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, 92])


# ---------------------------------------------------------------- the check
def numbers(own, other):
    """By touch alone, no formula: does the middle stay level, and is as much edge used up as road?"""
    out = {}
    for name, b in (("own", own), ("control: another animal, same road", other)):
        if not b:
            continue
        p, changes = blind(b, own, 1 if b is own else 3)
        hub = p[:, 2]
        out[name] = {
            "hub leaves the line, up and down, % of the length": [
                round(100 * float(v) / LONG, 4) for v in (-hub.min(), hub.max())
            ],
            "touch beside the plumb line, worst, %": round(
                100 * float(abs(p[:, 1] - p[:, 3]).max()) / LONG, 2
            ),
            "longest step of the hub in a tenth of a degree, px": round(
                float(np.hypot(np.diff(p[:, 1]), np.diff(hub)).max()), 2
            ),
            "slip where the touch changes, sum of a turn, % of the way": round(
                100 * changes[1] / float(p[-1, 1] - p[0, 1]), 2
            ),
        }
        if b is own:
            gone = p[-1, 1]
    rim = float(
        np.hypot(
            *np.diff(
                np.stack(
                    [
                        np.r_[own.r, own.r[0]] * np.sin(np.arange(N + 1) * TAU / N),
                        np.r_[own.r, own.r[0]] * np.cos(np.arange(N + 1) * TAU / N),
                    ]
                )
            )
        ).sum()
    )
    way = float(np.hypot(np.diff(own.x), np.diff(own.y)).sum())
    out["one turn, edge and road, px"] = [round(rim, 2), round(way, 2)]
    out["after one turn by touch it has gone, and one road is, px"] = [
        round(float(gone), 2),
        round(float(own.P), 2),
    ]
    out["hub beside the middle of the body, % of the length"] = round(100 * own.off, 1)
    return out


if __name__ == "__main__":
    A = argparse.ArgumentParser()
    A.add_argument("--master", required=True)
    A.add_argument("--outline")
    A.add_argument("--other")
    A.add_argument("--other-outline")
    A.add_argument("--turn", type=int, default=0)
    A.add_argument("--out", required=True)
    A.add_argument("--only", default="film,still")
    A.add_argument("--look")
    o = A.parse_args()
    os.makedirs(o.out, exist_ok=True)
    to = os.path.join(o.out, "road")
    own = Animal(o.master, o.outline, o.turn, LONG)
    other = Animal(o.other, o.other_outline, 0, LONG) if o.other else None
    notes = [
        f"{who}: {b.note}" for who, b in (("the animal", own), ("the other", other)) if b and b.note
    ]
    for note in notes:
        print(note, flush=True)
    found = numbers(own, other)
    print(json.dumps(found, indent=1), flush=True)
    pl = plan(own, other)
    eye = closest(own, other)
    print(
        "seconds",
        round(pl[2] / FPS, 2),
        "body in px",
        round(LONG * eye[0]),
        "ruled line at",
        round(eye[1]),
        flush=True,
    )
    if "still" in o.only and not o.look:  # for the phone: upright, the tail in its own place
        k = (H - 70 - FOOT) / (own.r.max() + own.r[0])
        own.paint(k * SS)
        cv2.imwrite(
            to + "-still-phone.jpg",
            draw(own, own.P, [(own, TAU, own.P, 0)], (k, 60 + own.r.max() * k), (W, H), SS, ONE)[
                ..., ::-1
            ],
            [cv2.IMWRITE_JPEG_QUALITY, 95],
        )
    for b in (own, other):
        b and b.paint(eye[0] * SS)
    if o.look:
        t = film(own, pl, eye, to, [float(v) for v in o.look.split(",")])
        cv2.imwrite(
            to + "-look.jpg",
            np.vstack([np.hstack(t[i : i + 4]) for i in range(0, len(t) // 4 * 4, 4)])[..., ::-1],
        )
        sys.exit()
    if "film" in o.only:
        film(own, pl, eye, to)
    if "still" in o.only:
        still([b for b in (own, other) if b], own, to)
    files = sorted(
        f
        for f in os.listdir(o.out)
        if f in ("road.mp4", "road-still.jpg", "road-still-phone.jpg", "road-frames")
    )
    json.dump(
        {
            "files": files,
            "marks": f"{WORDS} {TWO if other else ONE}",
            "notes": notes,
            "numbers": found,
        },
        open(os.path.join(o.out, "made.json"), "w"),
        indent=1,
    )
    print(*files, sep="\n")

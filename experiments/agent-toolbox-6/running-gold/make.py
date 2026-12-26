"""The gold that runs and never leaves: a beetle stands still, and the skin of its wing cases pours down its back for ever.

  python make.py --master P --places J [--outline M] [--turn N] --out FOLDER [--look] [--check]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black, head up. J: a places.json with three places of
the upright master, {"left_shoulder": [x, y], "shield_tip": [x, y], "right_shoulder": [x, y]}: under the line through them
the skin runs. M: a picture, white where the animal is. No number is set by hand for one animal. numpy, cv2, scipy, PIL,
tifffile; ffmpeg as a program makes the film, without it the frames are left as pictures.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2

cv2.setNumThreads(4)

W, H, FPS = 1080, 1350, 30
WIDE = 1.06  # width of the view in widths of the body
STEP = 1  # shown pixels a frame, straight down: whole pixels, so that the grain is never resampled
LENGTH = 720  # frames of the loop: the skin has come round after STEP * LENGTH pixels
LIGHT = 14  # the light and colour wider than this many pixels stand still, the grain under it runs
FLOOR = 0.02  # added to the light before the logarithm
M = 96  # margin round the view
FOOT = 40  # black rows under the picture, for the one line
LIMIT = 5.8e6  # bytes of the film
WORDS = "PHOTOGRAPH CAPTURED, MOTION COMPUTED"
PLACES = ("left_shoulder", "shield_tip", "right_shoulder")


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def opened(path, turn=0):
    if not path or not os.path.exists(path):
        lacks("the file " + str(path))
    e = path.lower().rsplit(".", 1)[-1]
    if e == "npy":
        a = np.load(path, mmap_mode="r")
    elif e in ("tif", "tiff"):
        import tifffile

        try:
            a = tifffile.memmap(path, mode="r")
        except ValueError:
            a = tifffile.imread(path)
    else:
        a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if a is not None and a.ndim == 3:
            a = a[..., 2::-1]
    if a is None:
        lacks("a picture that can be read: " + path)
    return np.rot90(a, turn) if turn % 4 else a


def full(a):
    return 65535.0 if a.dtype == np.uint16 else 255.0 if a.dtype == np.uint8 else 1.0


def reduced(a, x0, y0, w, h, W, H):
    """The window (x0, y0, w, h) of a, reduced to W x H by area, strip by strip. Outside of a it is black."""
    out = np.zeros((H, W) + a.shape[2:], np.float32)
    n = 90
    for r in range(0, H, n):
        m = min(n, H - r)
        ya, yb = y0 + r * h / H, y0 + (r + m) * h / H
        ia, ib = int(np.floor(ya)), int(np.ceil(yb))
        ja, jb = int(np.floor(x0)), int(np.ceil(x0 + w))
        s = np.zeros((ib - ia, jb - ja) + a.shape[2:], np.float32)
        cy, cx = max(ia, 0), max(ja, 0)
        dy, dx = min(ib, a.shape[0]), min(jb, a.shape[1])
        if dy > cy and dx > cx:
            s[cy - ia : dy - ia, cx - ja : dx - ja] = a[cy:dy, cx:dx]
        k = W / w
        g = max(0, 0.45 / k - 0.3)
        if g > 0.3:
            s = cv2.GaussianBlur(s, (0, 0), g)
        yy = ((np.arange(m) + 0.5) / k + ya - ia - 0.5).astype(np.float32)
        xx = ((np.arange(W) + 0.5) / k + x0 - ja - 0.5).astype(np.float32)
        out[r : r + m] = cv2.remap(
            s, *np.meshgrid(xx, yy), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE
        )
    return out


def disc(r):
    r = max(1, int(r))
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def bright(c):
    return c @ np.float32([0.30, 0.55, 0.15])


# ---------------------------------------------------------------- where to look, and which way it runs
def view(m, outline):
    """The view: as wide as the body and a little more, where the skin has most relief. In parts of the master."""
    h, w = m.shape[:2]
    k = 700 / w
    s = reduced(m, 0, 0, w, h, 700, round(h * k)) / full(m)
    Y = bright(s)
    if outline is not None:
        o = (
            cv2.resize(
                (np.asarray(outline[..., 0] if outline.ndim == 3 else outline) > 0).astype(np.float32),
                Y.shape[::-1],
                interpolation=cv2.INTER_AREA,
            )
            > 0.5
        )
    else:
        o = (cv2.GaussianBlur(Y, (0, 0), 3) > 0.02).astype(np.uint8)
        o = cv2.morphologyEx(o, cv2.MORPH_CLOSE, disc(12))
        n, l, st, _ = cv2.connectedComponentsWithStats(o)
        if n < 2:
            lacks("an animal on black")
        o = l == 1 + np.argmax(st[1:, 4])
    e = len(o) // 25
    o = o.copy()
    o[-e:] |= o[-e - 1]  # an animal cut by the lower edge goes on below it
    p = 400
    o = np.pad(o.astype(np.uint8), p, mode="edge")
    r = cv2.distanceTransform(np.pad(o[p:-p, p:-p], 1), cv2.DIST_L2, 5).max()
    body = cv2.morphologyEx(o, cv2.MORPH_OPEN, disc(0.85 * r))[p:-p, p:-p]
    x = np.nonzero(body.sum(0) > 0.1 * body.sum(0).max())[0]
    bw = x[-1] - x[0]
    vw = min(WIDE * bw, 700)
    vh = vw * H / W
    x0 = np.clip((x[0] + x[-1] - vw) / 2, 0, 700 - vw)
    d = abs(Y - cv2.GaussianBlur(Y, (0, 0), 3)) * body
    row = np.concatenate([[0], np.cumsum(d.sum(1))])
    n = int(vh)
    ys = range(0, max(1, len(row) - n))
    got = np.array([row[min(y + n, len(row) - 1)] - row[y] for y in ys])
    y0 = int(np.argmax(got))
    if len(ys) == 1:
        y0 = (len(row) - n) / 2
    return [v / k for v in (x0, y0, vw, vh)], body


def fields(m, outline, places):
    (x0, y0, w, h), body = view(m, outline)
    k = w / W
    pad = M * k
    box = (x0 - pad, y0 - pad, w + 2 * pad, h + 2 * pad)
    size = (W + 2 * M, H + 2 * M)
    c = np.clip(reduced(m, *box, *size) / full(m), 0, 1)
    q = body.shape[1] / m.shape[1]
    b = np.clip(reduced(body.astype(np.float32), *[v * q for v in box], *size), 0, 1)
    at = [((places[n][0] - box[0]) / k, (places[n][1] - box[1]) / k) for n in PLACES]
    return c, b, at, dict(view=[round(v) for v in (x0, y0, w, h)], reduced=round(k, 2))


def path(cost):
    """The cheapest way from the top row to the bottom row, a step aside at most in each row."""
    c = cost.astype(np.float64).copy()
    n = c.shape[1]
    for y in range(1, len(c)):
        p = np.pad(c[y - 1], 1, constant_values=1e18)
        c[y] += np.minimum(np.minimum(p[:-2], p[2:]) + 0.02, p[1:-1])
    x = [int(np.argmin(c[-1]))]
    for y in range(len(c) - 2, -1, -1):
        a = max(0, x[-1] - 1)
        x.append(a + int(np.argmin(c[y, a : x[-1] + 2])))
    return np.array(x[::-1])


class Pour:
    """The light of the photograph is split in two. What is wide, the shine and the colour of the form, stands still. The
    grain, evened to one strength, is a sheet that slides down and comes in again at the top; each place gives it its own
    strength and light back. Shield, legs, seam and outline are the photograph and nothing else."""

    def __init__(s, c, b, at):
        h, w = c.shape[:2]
        yy, xx = np.mgrid[:h, :w].astype(np.float32)
        B = lambda a, q: cv2.GaussianBlur(a, (0, 0), q)
        (lx, ly), (tx, ty), (rx, ry) = at
        top = np.interp(np.arange(w), [lx, tx, rx], [ly, ty, ry]).astype(np.float32)
        below = yy - top[None]
        inside = (cv2.erode((b > 0.5).astype(np.uint8), disc(2)) > 0) & (below > 0)
        far = cv2.distanceTransform(cv2.erode((b > 0.5).astype(np.uint8), disc(2)), cv2.DIST_L2, 5)
        # the seam: from the tip of the shield down, the line that stands out most from what lies beside it
        Y = np.log(bright(c) + FLOOR)
        y0 = int(ty) + 6
        v = cv2.GaussianBlur(Y, (0, 0), sigmaX=1.5, sigmaY=14)
        u = abs(v - cv2.GaussianBlur(v, (0, 0), sigmaX=9, sigmaY=1))
        r = 40
        xa = int(tx) - r
        line = np.full(h, tx, np.float32)
        line[y0:] = xa + path(-u[y0:, xa : xa + 2 * r] / u[y0:, xa : xa + 2 * r].mean())
        side = abs(xx - line[:, None])
        s.k = np.minimum(
            np.minimum(ease((far - 7) / 14), ease(below / 12)), ease((side - 6) / 7)
        ).astype(np.float32)
        # light that stands, grain that runs
        on = (inside & (side > 7)).astype(np.float32)
        L = np.log(c + FLOOR)
        n = np.maximum(B(on, LIGHT), 1e-3)
        S = np.stack([B(L[..., i] * on, LIGHT) / n for i in range(3)], 2)
        G = L - S
        E = np.sqrt(B((G**2).mean(2) * on, LIGHT * 2.2) / np.maximum(B(on, LIGHT * 2.2), 1e-3) + 1e-4)
        T = G / E[..., None]
        # what is not skin (the seam, the ground), or is burnt out to a white shine, is filled from beside it, or from higher up
        good = inside & (side > 13) & (far > 32)
        plain = B(c.min(2), 8) > 0.4
        s.plain = float(plain[good].mean())
        good &= cv2.dilate(plain.astype(np.uint8), disc(16)) == 0
        shift = 34
        for sg, half in (
            (110, xx < w / 2),
            (-110, xx >= w / 2),
        ):  # the flanks: from further in, blended over eight pixels
            w2 = ease((far - 32) / 8)[..., None]
            use = half & (far < 40) & np.roll(good, -sg, 1)
            T[use] = ((T * w2 + np.roll(T, -sg, 1) * (1 - w2)) / np.sqrt(w2**2 + (1 - w2) ** 2))[use]
            good = good | use
        for dy, dx in (
            (0, shift),
            (0, -shift),
            (0, 2 * shift),
            (0, -2 * shift),
            (-190, 0),
            (-190, shift),
            (-380, 0),
            (-190, -shift),
            (190, 0),
            (-380, 60),
            (-380, -60),
            (0, 110),
            (0, -110),
            (0, 170),
            (0, -170),
            (190, 110),
            (190, -110),
        ):
            if good.all():
                break
            g2 = np.roll(good, (-dy, -dx), (0, 1))
            use = ~good & g2
            T[use] = np.roll(T, (-dy, -dx), (0, 1))[use]
            good = good | use
        w1 = ease((side - 13) / 5)[..., None]
        near = (side < 18) & inside & np.roll(inside & (side > 13), (0, -shift), (0, 1))
        T[near] = (
            (T * w1 + np.roll(T, (0, -shift), (0, 1)) * (1 - w1)) / np.sqrt(w1**2 + (1 - w1) ** 2)
        )[near]
        s.filled = float(good.mean())
        T[~good] = 0
        # one sheet of a whole loop's height, closed top to bottom along the line where both ends agree best
        P = STEP * LENGTH
        V = 90
        a = int(max(ly, ty, ry)) + 14
        a = min(a, h - P - V - 1)
        one, two = T[a : a + V], T[a + P : a + P + V]
        d = B(((one - two) ** 2).sum(2), 1.5)
        cutline = path(d.T)
        m = ease((np.arange(V)[:, None] - cutline[None] + 2.5) / 5)[..., None].astype(np.float32)
        sheet = T[a : a + P].copy()
        sheet[:V] = two * (1 - m) + one * m
        s.sheet, s.a = sheet, a
        cutout = slice(M, -M), slice(M, -M)
        s.S, s.E, s.k, s.c = S[cutout], E[cutout][..., None], s.k[cutout][..., None], c[cutout]
        s.sheet = sheet[:, M:-M]
        s.seam = line[M:-M] - M

        v = [s.place(s.raw(i)) for i in range(0, LENGTH, LENGTH // 24)]
        s.steady = [np.mean([q[n] for q in v], 0) for n in (0, 1)]

    def raw(s, i):
        rows = (np.arange(H) + M - s.a - STEP * i) % len(s.sheet)
        o = np.exp(np.minimum(s.S + s.E * s.sheet[rows], 0.25)) - FLOOR
        return np.maximum(s.c * (1 - s.k) + o * s.k, 0)

    def place(s, o):
        """Light and contrast place by place: mean and spread of the brightness in a round window."""
        Y = bright(o)
        B = lambda a: cv2.GaussianBlur(
            cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 5
        )
        a = B(Y)
        return a, np.sqrt(np.maximum(B(Y * Y) - a * a, 0) + 1e-6)

    def frame(s, i):
        o = s.raw(i)
        a, e = s.place(o)
        up = lambda q: cv2.resize(q, (W, H), interpolation=cv2.INTER_LINEAR)
        Y = bright(o)  # each place keeps its light and its contrast
        Y2 = np.maximum(up(s.steady[0]) + (Y - up(a)) * up(np.clip(s.steady[1] / e, 0.6, 1.6)), 0)
        o *= 1 + (np.minimum((Y2 + 1e-3) / (Y + 1e-3), 3)[..., None] - 1) * (s.k > 0) * s.k
        m = np.maximum(o.max(2, keepdims=True), 1)
        return (np.clip(o / m, 0, 1) * 255 + 0.5).astype(np.uint8)


# ---------------------------------------------------------------- the film
def line():
    t = np.zeros((FOOT, W, 3), np.uint8)
    cv2.putText(t, WORDS, (16, FOOT - 14), cv2.FONT_HERSHEY_PLAIN, 1, (150, 150, 150), 1, cv2.LINE_AA)
    return t


def ffmpeg(*a, **k):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error"] + [str(x) for x in a], **k)


def film(p, out, frames, limit=LIMIT):
    foot = line()

    def draw(i):
        f = p.frame(i)
        f[-FOOT:] = foot
        return f

    if not shutil.which("ffmpeg"):
        os.makedirs(out + "-frames", exist_ok=True)
        for i in frames:
            cv2.imwrite(f"{out}-frames/{i:04d}.png", draw(i)[..., ::-1])
        return print("no ffmpeg: the frames are left as pictures")
    raw = out + "-raw.mkv"
    f = ffmpeg(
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
        4,
        "-threads",
        4,
        raw,
        stdin=subprocess.PIPE,
    )
    for i in frames:
        f.stdin.write(draw(i).tobytes())
    f.stdin.close()
    bad = f.wait()
    log = out + "-pass"
    tags = "color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    same = [
        "-i",
        raw,
        "-vf",
        "scale=out_color_matrix=bt709:out_range=tv,setparams=" + tags,
        "-c:v",
        "libx264",
        "-preset",
        "slow",
        "-aq-mode",
        3,
        "-refs",
        5,
        "-bf",
        4,
        "-g",
        900,
        "-threads",
        6,
        "-b:v",
        int(limit * 0.985 * 8 / (len(frames) / FPS)),
        "-passlogfile",
        log,
        "-pix_fmt",
        "yuv420p",
        "-colorspace",
        "bt709",
        "-map_metadata",
        -1,
    ]
    for n, to in ((1, ["-f", "null", "-"]), (2, ["-movflags", "+faststart", out + ".mp4"])):
        bad = bad or ffmpeg(*same, "-pass", n, *to).wait()
    for e in (log + "-0.log", log + "-0.log.mbtree", raw):
        os.path.exists(e) and os.remove(e)
    if bad:
        raise SystemExit("ffmpeg failed")


# ---------------------------------------------------------------- the check, on the compressed film
def seen(path):
    f = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray", "-"],
        stdout=subprocess.PIPE,
    )
    while len(b := f.stdout.read(W * H)) == W * H:
        yield np.frombuffer(b, np.uint8).reshape(H, W)
    f.wait()


def breath(g, n=90):
    """How far light and contrast swing in each block through the film: largest less smallest, in per cent of the mean."""
    g = list(g)[::3]
    v = np.array(
        [
            [
                (b.mean(), b.std())
                for y in range(0, H - n - FOOT, n)
                for x in range(0, W, n)
                for b in [f[y : y + n, x : x + n].astype(np.float32)]
            ]
            for f in g
        ]
    )
    v = v[:, v[..., 0].mean(0) > 12]
    s = 100 * np.ptp(v, 0) / v.mean(0)
    w = v.mean(1)
    w = 100 * np.ptp(w, 0) / w.mean(0)
    return dict(
        zip(
            (
                "light, middle block",
                "contrast, middle block",
                "light, worst block in 20",
                "contrast, worst block in 20",
                "light, all blocks together",
                "contrast, all blocks together",
            ),
            [round(float(q), 1) for q in (*np.median(s, 0), *np.quantile(s, 0.95, 0), *w)],
        )
    )


def flow(g, on=None):
    """The motion an optical flow program sees from frame to frame. It knows nothing of the grain."""
    F = (
        sum(
            cv2.calcOpticalFlowFarneback(a, b, None, 0.5, 4, 41, 3, 7, 1.5, 0) for a, b in zip(g, g[1:])
        )
        / (len(g) - 1)
        * FPS
    )
    m = cv2.GaussianBlur(g[0].astype(np.float32), (0, 0), 20) > 20
    m[-FOOT - 20 :] = False
    if on is not None:
        m &= on > 0.9
    x, y = F[..., 0][m], F[..., 1][m]
    return dict(
        down_px_a_second=round(float(np.median(y)), 1),
        sideways=round(float(np.median(x)), 1),
        share_within_30_degrees_of_down=round(float((y > np.hypot(x, y) * 0.866).mean()), 3),
    )


def check(p, path):
    g = list(seen(path))
    k = p.k[..., 0]
    f0 = p.frame(0)
    still = k == 0
    on = cv2.erode((k > 0.95).astype(np.uint8), disc(12))
    r = {
        "flow, the film": flow(g[:41], on),
        "control, the film stopped": flow([g[0]] * 9, on),
        "control, the film run backwards": flow(g[40::-1], on),
        "breath, the film": breath(g),
        "where it closes, mean step of 255, and the step before": [
            round(float(abs(g[i].astype(float) - g[j]).mean()), 2) for i, j in ((0, -1), (-1, -2))
        ],
        "what stands": dict(
            share_of_the_view=round(float(still.mean()), 3),
            bytes_that_change=int(sum((p.frame(i)[still] != f0[still]).sum() for i in (180, 360, 540))),
        ),
    }
    for n, w in r.items():
        print(n, w)
    return r


if __name__ == "__main__":
    A = argparse.ArgumentParser()
    for n in ("master", "places", "outline", "out"):
        A.add_argument("--" + n, required=n in ("master", "out"))
    A.add_argument("--turn", type=int, default=0)
    A.add_argument("--look", action="store_true")
    A.add_argument("--check", action="store_true")
    o = A.parse_args()
    if not o.places or not os.path.exists(o.places):
        lacks("three named places (--places): " + ", ".join(PLACES))
    J = json.load(open(o.places))
    if any(n not in J for n in PLACES):
        lacks("the places " + ", ".join(PLACES))
    m = opened(o.master, o.turn)
    os.makedirs(o.out, exist_ok=True)
    to = os.path.join(o.out, "running-gold")
    c, b, at, numbers = fields(m, opened(o.outline, o.turn) if o.outline else None, J)
    p = Pour(c, b, at)
    print(numbers, "skin found for", round(p.filled, 3), "burnt out", round(p.plain, 4))
    if o.look:
        for i in (0, LENGTH // 4, LENGTH // 2):
            cv2.imwrite(f"{to}-look{i}.png", p.frame(i)[..., ::-1])
        cv2.imwrite(to + "-k.png", (p.k * 255).astype(np.uint8))
        cv2.imwrite(to + "-sheet.png", np.clip(p.sheet * 45 + 128, 0, 255).astype(np.uint8)[..., ::-1])
        sys.exit()
    film(p, to, range(LENGTH))
    if o.check:
        numbers["check"] = check(p, to + ".mp4")
    numbers.update(seconds=round(LENGTH / FPS, 2), speed_px_a_second=STEP * FPS)
    json.dump(
        {
            "files": sorted(f for f in os.listdir(o.out) if f.startswith("running-gold")),
            "marks": WORDS.lower(),
            "numbers": numbers,
        },
        open(os.path.join(o.out, "made.json"), "w"),
        indent=1,
        default=float,
    )

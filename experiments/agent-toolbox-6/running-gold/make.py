"""The gold that runs and never leaves: one photograph of a sculptured back, whose light pours for ever and gets nowhere.

  python make.py --master P --depth D [--outline M] [--turn N] --out FOLDER [--look] [--check]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black, head up. D: a depth map laid over it by its
shape, larger = nearer (--far-is-large if not). M: a picture, white where the animal is. Nothing is set by hand for one
animal. numpy, cv2, scipy, PIL, tifffile; ffmpeg as a program makes the film, without it the frames are left as pictures.
"""
import os
os.environ.setdefault("OPENBLAS_NUM_THREADS", "4"); os.environ.setdefault("OMP_NUM_THREADS", "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2, scipy.fft as sf
cv2.setNumThreads(4)

W, H, FPS = 1080, 1350, 30
WIDE = 1.10                    # width of the view in widths of the body
WAVES = [(32, 1), (16, 2)]     # length of the grain in shown pixels, turns for one turn of the longest: one speed for both
TURN = 40                      # frames of one turn of the longest grain
STRENGTH = .9                  # how much of the grain runs
STILL, START, TURNS, AFTER = 45, 48, 9, 120       # frames: the photograph, gathering speed, turns at speed, the photograph again
LIMIT = 5.8e6                  # bytes of the film
WORDS = ["NO PIT MOVES", "PHOTOGRAPH CAPTURED", "MOTION COMPUTED"]
TILT = 50                      # degrees the animal is stood up for the pour: 0 lies flat, 90 stands on its tail
M = 96                         # margin round the view for the filters


def lacks(what):
    print("LACKS: it needs " + what); sys.exit(3)


def opened(path, turn=0):
    if not path or not os.path.exists(path): lacks("the file " + str(path))
    e = path.lower().rsplit(".", 1)[-1]
    if e == "npy": a = np.load(path, mmap_mode="r")
    elif e in ("tif", "tiff"):
        import tifffile
        try: a = tifffile.memmap(path, mode="r")
        except ValueError: a = tifffile.imread(path)
    else:
        a = cv2.imread(path, cv2.IMREAD_UNCHANGED)
        if a is not None and a.ndim == 3: a = a[..., 2::-1]
    if a is None: lacks("a picture that can be read: " + path)
    return np.rot90(a, turn) if turn % 4 else a


def full(a): return 65535. if a.dtype == np.uint16 else 255. if a.dtype == np.uint8 else 1.


def reduced(a, x0, y0, w, h, W, H):
    """The window (x0, y0, w, h) of a, reduced to W x H by area, strip by strip. Outside of a it is black."""
    out = np.zeros((H, W) + a.shape[2:], np.float32); n = 90
    for r in range(0, H, n):
        m = min(n, H - r); ya, yb = y0 + r * h / H, y0 + (r + m) * h / H; ia, ib = int(np.floor(ya)), int(np.ceil(yb)); ja, jb = int(np.floor(x0)), int(np.ceil(x0 + w))
        s = np.zeros((ib - ia, jb - ja) + a.shape[2:], np.float32); cy, cx = max(ia, 0), max(ja, 0); dy, dx = min(ib, a.shape[0]), min(jb, a.shape[1])
        if dy > cy and dx > cx: s[cy - ia:dy - ia, cx - ja:dx - ja] = a[cy:dy, cx:dx]
        k = W / w; g = max(0, .45 / k - .3)
        if g > .3: s = cv2.GaussianBlur(s, (0, 0), g)
        yy = ((np.arange(m) + .5) / k + ya - ia - .5).astype(np.float32); xx = ((np.arange(W) + .5) / k + x0 - ja - .5).astype(np.float32)
        out[r:r + m] = cv2.remap(s, *np.meshgrid(xx, yy), cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
    return out


def disc(r): r = max(1, int(r)); return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))


def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


def bright(c): return c @ np.float32([.30, .55, .15])


# ---------------------------------------------------------------- where to look, and which way it runs
def view(m, outline):
    """The view: as wide as the body and a little more, where the skin has most relief. In parts of the master."""
    h, w = m.shape[:2]; k = 700 / w; s = reduced(m, 0, 0, w, h, 700, round(h * k)) / full(m); Y = bright(s)
    if outline is not None: o = cv2.resize((np.asarray(outline[..., 0] if outline.ndim == 3 else outline) > 0).astype(np.float32), Y.shape[::-1], interpolation=cv2.INTER_AREA) > .5
    else:
        o = (cv2.GaussianBlur(Y, (0, 0), 3) > .02).astype(np.uint8); o = cv2.morphologyEx(o, cv2.MORPH_CLOSE, disc(12)); n, l, st, _ = cv2.connectedComponentsWithStats(o)
        if n < 2: lacks("an animal on black")
        o = l == 1 + np.argmax(st[1:, 4])
    p = 200; o = np.pad(o.astype(np.uint8), p, mode="edge"); r = cv2.distanceTransform(np.pad(o[p:-p, p:-p], 1), cv2.DIST_L2, 5).max()
    body = cv2.morphologyEx(o, cv2.MORPH_OPEN, disc(.55 * r))[p:-p, p:-p]
    x = np.nonzero(body.sum(0) > .1 * body.sum(0).max())[0]; bw = x[-1] - x[0]; vw = min(WIDE * bw, 700); vh = vw * H / W; x0 = np.clip((x[0] + x[-1] - vw) / 2, 0, 700 - vw)
    d = abs(Y - cv2.GaussianBlur(Y, (0, 0), 3)) * body; row = np.concatenate([[0], np.cumsum(d.sum(1))]); n = int(vh)
    ys = range(0, max(1, len(row) - n)); got = np.array([row[min(y + n, len(row) - 1)] - row[y] for y in ys]); y0 = int(np.argmax(got))
    if len(ys) == 1: y0 = (len(row) - n) / 2
    return [v / k for v in (x0, y0, vw, vh)], body


def fields(m, depth, outline, far):
    (x0, y0, w, h), body = view(m, outline); k = w / W; pad = M * k; box = (x0 - pad, y0 - pad, w + 2 * pad, h + 2 * pad); size = (W + 2 * M, H + 2 * M)
    c = np.clip(reduced(m, *box, *size) / full(m), 0, 1)
    at = lambda a: reduced(a, *[v * q for v, q in zip(box, (a.shape[1] / m.shape[1], a.shape[0] / m.shape[0]) * 2)], *size)
    b = np.clip(at(body.astype(np.float32)), 0, 1); d = at(np.asarray(depth, np.float32)); on = ((d > 0) & (b > .5)).astype(np.float32)
    if on[M:-M, M:-M].mean() < .1: lacks("a depth map of this animal")
    if far: d = d.max() - d
    # the form without its pits: a normalised blur inside the body, twice, the second time without what stood out
    B = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
    f = B(d * on, 40) / np.maximum(B(on, 40), 1e-3); e = abs(d - f) * on; on2 = on * (e < 2 * np.sqrt((e * e).sum() / on.sum()))
    f = B(d * on2, 34) / np.maximum(B(on2, 34), 1e-3)
    gy, gx = np.gradient(f); s = np.hypot(gx, gy); q = np.quantile(s[on > 0], .9); gx, gy = gx / q, gy / q     # steep places lie at 45 degrees
    n = np.stack([-gx, -gy, np.ones_like(gx)], 2); n /= np.linalg.norm(n, axis=2, keepdims=True); a = np.radians(TILT); G = np.array([0, np.sin(a), -np.cos(a)])
    g = G[:2] - (n @ G)[..., None] * n[..., :2]; g = np.stack([B(g[..., i].astype(np.float32), 12) for i in (0, 1)], 2); way = np.arctan2(g[..., 1], g[..., 0])
    return c, b, way, dict(view=[round(v) for v in (x0, y0, w, h)], reduced=round(k, 2))


# ---------------------------------------------------------------- the grain, split by length and by the way it lies
def grain(L, way, K=8):
    """For each length of grain one complex picture: its real part is the grain that may run, its angle the phase. A
    ridge is turned by the part of the flow that crosses it: what lies along the flow is left as it is."""
    h, w = L.shape; fy = sf.fftfreq(h)[:, None]; fx = sf.fftfreq(w)[None]; r = np.hypot(fx, fy); r[0, 0] = 1e-6; t = np.arctan2(fy, fx); F = sf.fft2(L, workers=4); out = []
    for lam, _ in WAVES:
        o = np.clip(abs(np.log2(r * lam)), 0, 1); rad = np.cos(np.pi / 2 * o) ** 2; A = np.zeros(L.shape, np.complex64); R = np.zeros(L.shape, np.float32)
        for k in range(2 * K):
            a = np.pi * k / K; d = np.angle(np.exp(1j * (t - a))); ang = np.where(abs(d) < np.pi / 2, np.cos(d), 0) ** (K - 1)
            z = sf.ifft2(F * rad * ang, workers=4).astype(np.complex64); R += z.real; A += z * np.clip(np.cos(way - a), 0, 1) ** 2
        out.append((A, R))
    # the angular windows add up to a constant over a half circle; 2 gives the full real part from one half of the plane
    s = sum(np.cos(np.pi * k / K) ** (K - 1) for k in range(-K // 2 + 1, K // 2)); return [2 * A / s for A, _ in out], sum(R for _, R in out) / s


class Pour:
    def __init__(s, c, b, way):
        s.c = c; Y = bright(c); s.L = np.log(Y + .035); s.Y = Y; s.way = way
        inside = cv2.erode((b > .5).astype(np.uint8), disc(3)); s.far = cv2.distanceTransform(inside, cv2.DIST_L2, 5)
        stand = ease(s.far / 40)                                                             # the outline stands like stone
        hot = ease((cv2.GaussianBlur(Y, (0, 0), 1) - np.quantile(Y[b > .5], .90)) / .25)      # the brightest tenth is held back
        s.k = (STRENGTH * stand * (1 - .5 * hot)).astype(np.float32); s.A, s.G = grain(s.L, way); s.A = [A * s.k for A in s.A]
        cut = slice(M, -M), slice(M, -M); s.c = c[cut]; s.k = s.k[cut]; s.way = way[cut]; s.Y = Y[cut]; s.A = [A[cut] for A in s.A]; s.b = b[cut]; s.G = s.G[cut]; s.E = cv2.GaussianBlur(s.G ** 2, (0, 0), 14) + 1e-4

    def frame(s, turns):
        d = sum((A * (np.exp(-2j * np.pi * ((n * turns) % 1)) - 1)).real for A, (_, n) in zip(s.A, WAVES)).astype(np.float32)
        q = s.G + d; d = q * (1 + np.minimum(s.k, 1) * (np.clip(np.sqrt(s.E / (cv2.GaussianBlur(q * q, (0, 0), 14) + 1e-4)), 1, 1.6) - 1)) - s.G       # no frame has less relief than the photograph
        Y2 = np.maximum((s.Y + .035) * np.exp(d) - .035, 0); g = (Y2 + 1e-4) / (s.Y + 1e-4); o = s.c * np.minimum(g, 6)[..., None]
        m = np.maximum(o.max(2, keepdims=True), 1); return (np.clip(o / m, 0, 1) * 255 + .5).astype(np.uint8)


def turns_at(i):
    """Frame number to turns of the longest grain. It gathers speed, runs, and stops dead on a whole turn: the photograph."""
    u = i - STILL; end = START // 2 + TURNS * TURN
    return 0. if u <= 0 or u >= end else (u * u / (2 * START) if u < START else u - START / 2) / TURN


LENGTH = STILL + START // 2 + TURNS * TURN + AFTER


def pit(p):
    """The pit for the cross: the hollow that stands out most near the middle of the left half, where the light runs."""
    B = lambda s: cv2.GaussianBlur(p.Y, (0, 0), s); d = B(9) - B(3); y, x = np.mgrid[:H, :W]
    d = np.where((p.k > .5 * STRENGTH) & (np.hypot(x - .31 * W, y - .52 * H) < .13 * W), d, -9); return np.unravel_index(np.argmax(d), d.shape)[::-1]


def marks(p):
    a = np.zeros((H, W), np.float32); dark = a.copy(); x, y = pit(p); r0, r1 = 17, 84
    for q, v, e in ((dark, 1, 1), (a, .95, 0)):                                              # two pixels wide, a dark pixel on each side
        for o in (slice(-r1, -r0), slice(r0 + 1, r1 + 1)):
            u = slice(y - e, y + 2 + e); q[u, x + o.start:x + o.stop] = v; u = slice(x - e, x + 2 + e); q[y + o.start:y + o.stop, u] = v
    t = np.zeros((H, W), np.uint8); f = cv2.FONT_HERSHEY_PLAIN; w = max(cv2.getTextSize(s, f, 1, 1)[0][0] for s in WORDS); h = 20 * len(WORDS)
    corner = min(((p.Y[yy:yy + h, xx:xx + w].mean() + 1e-3 * j, xx, yy) for j, (xx, yy) in enumerate(((26, H - 22 - h), (W - 26 - w, H - 22 - h), (26, 22), (W - 26 - w, 22)))))
    for j, s in enumerate(WORDS):
        xx = corner[1] if corner[1] < W / 2 else W - 26 - cv2.getTextSize(s, f, 1, 1)[0][0]
        cv2.putText(t, s, (xx, corner[2] + 15 + 20 * j), f, 1, 255, 1, cv2.LINE_AA)
    return np.maximum(a, t / 255. * .62)[..., None], 1 - .55 * dark[..., None], (int(x), int(y))


def ffmpeg(*a, **k): return subprocess.Popen(["ffmpeg", "-y", "-v", "error"] + [str(x) for x in a], **k)


def film(p, out, frames, limit=LIMIT, stop=0):
    """Two passes, so that the film stays under its limit. The photograph at the start and the photograph at the stop each
    begin with a whole picture of their own, of one quality: sharp, and nothing jerks where the film closes."""
    a, dark, at = marks(p); a = a.astype(np.float32); raw = out + "-raw.mkv"
    draw = lambda t: (p.frame(t) * dark * (1 - a) + 236 * a + .5).astype(np.uint8)
    if not shutil.which("ffmpeg"):
        os.makedirs(out + "-frames", exist_ok=True)
        for i, t in enumerate(frames): cv2.imwrite(f"{out}-frames/{i:04d}.png", draw(t)[..., ::-1])
        print("no ffmpeg: the frames are left as pictures"); return at
    f = ffmpeg("-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", FPS, "-i", "-", "-c:v", "libx264rgb", "-preset", "ultrafast", "-crf", 4, "-threads", 4, raw, stdin=subprocess.PIPE)
    for t in frames: f.stdin.write(draw(t).tobytes())
    f.stdin.close(); bad = f.wait(); log = out + "-pass"; tags = "color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv"
    same = ["-i", raw, "-vf", "scale=out_color_matrix=bt709:out_range=tv,setparams=" + tags, "-c:v", "libx264", "-preset", "veryslow", "-aq-mode", 3, "-refs", 5, "-bf", 6, "-g", 900, "-deblock", "-1:-1", "-threads", 6,
            "-b:v", int(limit * .985 * 8 / (len(frames) / FPS)), "-passlogfile", log, *(["-force_key_frames", f"{stop / FPS:.4f}", "-x264-params", f"zones=0,{STILL - 1},b=2.2/{stop},{len(frames) - 1},b=2.2"] if stop else []), "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-map_metadata", -1]
    for n, to in ((1, ["-f", "null", "-"]), (2, ["-movflags", "+faststart", out + ".mp4"])): bad = bad or ffmpeg(*same, "-pass", n, *to).wait()
    for e in (log + "-0.log", log + "-0.log.mbtree", raw): os.path.exists(e) and os.remove(e)
    if bad: raise SystemExit("ffmpeg failed")
    return at


# ---------------------------------------------------------------- the check, on the compressed film
def seen(path):
    f = subprocess.Popen(["ffmpeg", "-v", "error", "-i", path, "-f", "rawvideo", "-pix_fmt", "gray", "-"], stdout=subprocess.PIPE)
    while len(b := f.stdout.read(W * H)) == W * H: yield np.frombuffer(b, np.uint8).reshape(H, W)
    f.wait()


def flow(p, g):
    """The motion an optical flow program sees from frame to frame, laid along the way of the pour. It knows nothing of the grain."""
    F = sum(cv2.calcOpticalFlowFarneback(a, b, None, .5, 3, 25, 3, 5, 1.1, 0) for a, b in zip(g, g[1:])) / (len(g) - 1)
    on = (p.k > .5 * STRENGTH) & (p.Y > .06); v = (F[..., 0] * np.cos(p.way) + F[..., 1] * np.sin(p.way))[on] * FPS
    return dict(px_a_second=round(float(np.median(v)), 2), share_with_the_pour=round(float((v > 0).mean()), 3))


def pits(p, first, later, n=300, r=20, reach=26):
    """Every strong pit of the first frame, looked for again in later frames: how far away does its likeness lie?"""
    B = lambda s: cv2.GaussianBlur(p.Y, (0, 0), s); d = B(9) - B(3); top = (d == cv2.dilate(d, disc(9))) & (p.k > .5 * STRENGTH); top[:r + reach] = top[-r - reach:] = False; top[:, :r + reach] = top[:, -r - reach:] = False
    ys, xs = np.nonzero(top); o = np.argsort(-d[ys, xs])[:n]; res = []
    for g in later:
        for y, x in zip(ys[o], xs[o]):
            c = cv2.matchTemplate(g[y - r - reach:y + r + reach + 1, x - r - reach:x + r + reach + 1], first[y - r:y + r + 1, x - r:x + r + 1], cv2.TM_CCOEFF_NORMED)
            j, i = np.unravel_index(np.argmax(c), c.shape); res.append((np.hypot(j - reach, i - reach), (i - reach) * np.cos(p.way[y, x]) + (j - reach) * np.sin(p.way[y, x])))
    a = np.array(res).reshape(len(later), -1, 2); return a, len(o)


def check(p, path):
    a = STILL + START; g = {}; want = set(range(a, a + TURN + 1)) | {0} | set(range(LENGTH - 25, LENGTH)) | set(range(STILL, LENGTH, 7)) | {STILL + START // 2 + k * TURN for k in (1, TURNS - 1)}
    for i, x in enumerate(seen(path)):
        if i in want: g[i] = x.copy()
    run = [g[i] for i in range(a, a + TURN + 1)]; r = {"the film, running": flow(p, run), "control, phases stopped": flow(p, [g[i] for i in range(LENGTH - 25, LENGTH)])}
    p.A = [np.conj(A) for A in p.A]; tmp = path[:-4] + "-back"; film(p, tmp, [i / TURN for i in range(TURN + 1)], LIMIT * TURN / (TURNS * TURN)); p.A = [np.conj(A) for A in p.A]
    r["control, direction turned"] = flow(p, list(seen(tmp + ".mp4"))); os.remove(tmp + ".mp4")
    late = [i for i in sorted(g) if i > STILL and i < STILL + START // 2 + TURNS * TURN]; d, n = pits(p, g[0], [g[i] for i in late]); m = np.median(d[..., 0], 1)
    whole = [STILL + START // 2 + k * TURN for k in (1, TURNS - 1)]; e, _ = pits(p, g[0], [g[i] for i in whole]); early, end = (d[[a <= i < b for i in late]] for a, b in ((0, whole[0]), (whole[1], LENGTH)))
    r["pits"] = dict(pits=n, frames=len(late), median_away_px=round(float(np.median(d[..., 0])), 2), worst_frame_median_px=round(float(m.max()), 2), within_3_px=round(float((d[..., 0] <= 3).mean()), 4),
        drift_with_the_pour_first_turn_px=round(float(early[..., 1].mean()), 2), drift_last_turn_px=round(float(end[..., 1].mean()), 2),
        after_one_turn_and_after_all_but_one_within_1_px=[round(float((q[:, 0] <= 1).mean()), 4) for q in e])
    v = WAVES[0][0] * FPS / TURN; y, x = np.mgrid[:H, :W].astype(np.float32); q = v * 1.
    moved = cv2.remap(g[0], (x - q * np.cos(p.way)).astype(np.float32), (y - q * np.sin(p.way)).astype(np.float32), cv2.INTER_LINEAR); d, _ = pits(p, g[0], [moved])
    r["control, one second of true motion"] = dict(speed_px_a_second=v, median_away_px=round(float(np.median(d[..., 0])), 2), within_3_px=round(float((d[..., 0] <= 3).mean()), 4))
    f0, still = p.frame(0), p.k == 0; r["stone"] = dict(share_of_the_view=round(float(still.mean()), 3), bytes_that_change=int(sum((p.frame(t)[still] != f0[still]).sum() for t in (.13, .37, .5, .81))))
    r["frame after the last whole turn is the photograph, bytes that differ"] = int((p.frame(turns_at(LENGTH - AFTER)) != f0).sum())
    r["where it closes, first frame against last, mean of 255"] = round(float(abs(g[0].astype(float) - g[LENGTH - 1]).mean()), 2)
    for k, w in r.items(): print(k, w)
    return r


if __name__ == "__main__":
    A = argparse.ArgumentParser()
    for n in ("master", "depth", "outline", "out"): A.add_argument("--" + n, required=n in ("master", "out"))
    A.add_argument("--turn", type=int, default=0); A.add_argument("--far-is-large", action="store_true"); A.add_argument("--look", action="store_true"); A.add_argument("--check", action="store_true")
    o = A.parse_args(); os.makedirs(o.out, exist_ok=True); to = os.path.join(o.out, "running-gold")
    if not o.depth: lacks("a depth map (--depth)")
    m = opened(o.master, o.turn); c, b, way, numbers = fields(m, opened(o.depth, o.turn), opened(o.outline, o.turn) if o.outline else None, o.far_is_large)
    p = Pour(c, b, way); print(numbers)
    if o.look:
        for i, t in enumerate((0, .15, .3, .5, .7)): cv2.imwrite(f"{to}-look{i}.png", p.frame(t)[..., ::-1])
        im = p.frame(0).copy()
        for y in range(30, H, 60):
            for x in range(30, W, 60):
                if p.k[y, x] > .1: cv2.arrowedLine(im, (x, y), (int(x + 30 * np.cos(p.way[y, x])), int(y + 30 * np.sin(p.way[y, x]))), (255, 255, 255), 1, cv2.LINE_AA)
        cv2.imwrite(to + "-way.png", im[..., ::-1]); cv2.imwrite(to + "-k.png", p.k * 255); sys.exit()
    if not o.check or not os.path.exists(to + ".mp4"): numbers["cross on the pit at"] = film(p, to, [turns_at(i) for i in range(LENGTH)], stop=LENGTH - AFTER)
    if o.check: numbers["check"] = check(p, to + ".mp4")
    numbers.update(seconds=round(LENGTH / FPS, 2), speed_px_a_second=WAVES[0][0] * FPS / TURN)
    json.dump({"files": sorted(f for f in os.listdir(o.out) if f.startswith("running-gold")), "marks": "no pit moves; photograph captured, motion computed", "numbers": numbers},
              open(os.path.join(o.out, "made.json"), "w"), indent=1, default=float)

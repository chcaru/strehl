"""In nine places at once: one photograph on black, let go as a free quantum wave. A film that closes, and a still.

  python make.py --master P [--outline M] [--turn N] --out FOLDER [--only film,still] [--check] [--look 0,3.5,8]

P: .tif, .npy or .png, 8 or 16 bit, sRGB as displayed, any size, on black. M: a picture, white where the animal is.
Nothing is set by hand for one animal. numpy, cv2, scipy and tifffile; torch with a graphics card makes it quick
(NO_CARD=1 leaves it out); ffmpeg as a program makes the film, without it the frames are left as pictures.
"""

import os

os.environ.setdefault("OPENBLAS_NUM_THREADS", "4")
os.environ.setdefault("OMP_NUM_THREADS", "4")
import argparse, json, shutil, subprocess, sys
import numpy as np, cv2

cv2.setNumThreads(4)

BOX = 3.2  # side of the box in animals: at 1/3 nine stand clear of each other
FPS, W, H = 30, 1080, 1350
STOPS = [(0.0, 0, 1), (7.4, 1, 7), (11.4, 1, 5), (15.2, 1, 3), (20.6, 1, 2)]  # second, p, q: time = p/q
REST = 1.0  # seconds of the plain photograph, shared by the end and the beginning
E0 = lambda q: 1.2e-7 if q < 3 else 9e-7  # nearest a stop comes: under this nothing is seen to move
E1 = lambda q: (
    2.2e-3 / max(1, q / 2) ** 1.25
)  # how far the film follows the wave from a stop: beyond is storm, left out
MELT = 0.30  # seconds, half the dissolve from the storm after one stop to the storm before the next
LIMIT = 5.8e6  # bytes of the film and of the light still
FILM = "PHOTOGRAPH CAPTURED, MOTION COMPUTED"
STILL = "PHOTOGRAPH CAPTURED, INTERFERENCE COMPUTED"


# ---------------------------------------------------------------- where the sums are done
class Plain:
    name = "processor"

    def __init__(s):
        import scipy.fft as f

        s.f = f

    def put(s, a):
        return a

    def get(s, a):
        return a

    def fft(s, a, n):
        return s.f.fft(a, n=n, axis=-1, workers=4)

    def ifft(s, a):
        return s.f.ifft(a, axis=-1, workers=4)


class Card(Plain):
    name = "card"

    def __init__(s):
        import torch

        s.t = torch
        if not torch.cuda.is_available():
            raise ImportError
        torch.cuda.set_per_process_memory_fraction(0.1)

    def put(s, a):
        return s.t.from_numpy(np.ascontiguousarray(a)).cuda()

    def get(s, a):
        return a.cpu().numpy()

    def fft(s, a, n):
        return s.t.fft.fft(a, n=n)

    def ifft(s, a):
        return s.t.fft.ifft(a)


def engine():
    if not os.environ.get("NO_CARD"):
        try:
            return Card()
        except ImportError:
            pass
    return Plain()


# ---------------------------------------------------------------- picture in, picture out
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


def keep_hue(l):
    """Too much light keeps its hue; only far over the top does it go a little to white."""
    m = np.maximum(l.max(-1, keepdims=True), 1)
    l = l / m
    return l + (1 - l) * (1 - 1 / m) * 0.22


def toe(l, k):
    """In the storm the faint haze between the glitter falls to black. k = 0 at every stop: nothing is changed there."""
    m = l.max(-1, keepdims=True)
    return l * (m / (m + 0.02 * k + 1e-9))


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


def animal(master, outline, turn, size):
    """Amplitude (root of linear light) of the animal alone, its longer side `size` pixels."""
    P = opened(master, turn)
    if P.ndim != 3 or P.dtype not in (np.uint8, np.uint16):
        lacks("a colour picture of 8 or 16 bits")
    full = np.iinfo(P.dtype).max
    if outline:
        M = np.asarray(opened(outline, turn))
        M = (M.max(2) if M.ndim == 3 else M) > 0
    else:
        s = max(1, P.shape[0] // 2000)
        M = (np.asarray(P[::s, ::s]).max(2) > 0.03 * full).astype(np.uint8)
        n, lab, st, _ = cv2.connectedComponentsWithStats(M, connectivity=8)
        if n < 2:
            lacks("an animal that is brighter than its ground")
        M = lab == 1 + np.argmax(st[1:, 4])
    if M.mean() < 0.002 or M.mean() > 0.8:
        lacks("one whole animal on a true black ground, or its outline")
    M = M.astype(np.uint8)
    r = P.shape[0] / M.shape[0]
    ys, xs = np.where(M)
    my, mx, ny, nx = ys.min(), xs.min(), ys.max() + 1, xs.max() + 1
    y0, x0, y1, x1 = (
        int(my * r),
        int(mx * r),
        min(int(ny * r), P.shape[0]),
        min(int(nx * r), P.shape[1]),
    )
    k = max(1, int(max(y1 - y0, x1 - x0) / size))
    rows = []
    for y in range(y0, y1 - k + 1, k * 64):  # small bands: the picture is never whole in memory
        b = linear(np.asarray(P[y : min(y + k * 64, y1), x0:x1, :3], np.float32) / full)
        h, w = b.shape[0] // k, b.shape[1] // k
        if h:
            rows.append(b[: h * k, : w * k].reshape(h, k, w, k, 3).mean((1, 3)))
    a = np.vstack(rows)
    f = size / max(a.shape[:2])
    a = cv2.resize(
        a,
        (round(a.shape[1] * f), round(a.shape[0] * f)),
        interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_CUBIC,
    )
    m = cv2.resize(
        cv2.dilate(M, np.ones((5, 5)))[my:ny, mx:nx].astype(np.float32),
        a.shape[1::-1],
        interpolation=cv2.INTER_LINEAR,
    )
    return np.sqrt(np.clip(a, 0, 1) * np.clip(m * 2, 0, 1)[..., None])


# ---------------------------------------------------------------- the wave
class Wave:
    """All of the physics: each plane wave turns by k squared times the time. Period 1. Nothing is added or lost.
    Rows and columns do not know of each other, so the wave runs along the rows and then, strip by strip, along the
    columns: the whole field never stands in memory. Place 0 of the grid is the corner of the animal."""

    def __init__(s, a, N, on, real=np.float32):
        s.N, s.on, s.cplx, (s.h, s.w) = (
            N,
            on,
            np.complex64 if real == np.float32 else np.complex128,
            a.shape[:2],
        )
        s.A = [on.put(a[..., c].astype(real)) for c in range(3)]
        s.k2 = np.fft.fftfreq(N, 1 / N) ** 2

    def rows(s, t, c):
        p = s.on.put(np.exp(-2j * np.pi * np.mod(s.k2 * t, 1.0)).astype(s.cplx))
        return s.on.ifft(s.on.fft(s.A[c], s.N) * p), p

    def strip(s, X, p):
        """Light in the columns of X: [column, row]."""
        v = s.on.ifft(s.on.fft(X.T, s.N) * p)
        return v.real**2 + v.imag**2

    def seen(s, eye, t, c, step=600):
        """The light through the camera: rows of the film x columns of the film."""
        Ay, Ax, use = eye
        X, p = s.rows(t, c)
        out = 0
        for j in range(0, len(use), step):
            u = use[j : j + step]
            out = out + Ay @ (Ax[:, u] @ s.strip(X[:, u], p)).T
        return out


# ---------------------------------------------------------------- the film
def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * x * (x * (6 * x - 15) + 10)


def clock(s):
    """Film second to [(time of the wave, share, place looked at)]. After a stop time grows by ratio, before the next
    it shrinks by ratio. In the storm half way the light of the two is mixed, and there the view may change place."""
    if s <= 0:
        return [(0.0, 1.0, 0)]
    for i, ((sa, pa, qa), (sb, pb, qb)) in enumerate(zip(STOPS, STOPS[1:])):
        if s < sb:
            mid = sa + (sb - sa) * (0.60 if pa == 0 else 0.5)
            w = float(ease((s - mid) / (2 * MELT) + 0.5))
            t = pa / qa + E0(qa) * (E1(qa) / E0(qa)) ** ((s - sa) / (mid - sa))
            r = pb / qb - E0(qb) * (E1(qb) / E0(qb)) ** ((sb - s) / (sb - mid))
            c = 0.5 * (i == len(STOPS) - 2)
            return [x for x in ((t, 1 - w, 0), (r, w, c)) if x[1] > 0]
    return [(0.5, 1.0, 0.5)]


def storm(s):
    """0 at a stop, 1 in the storm."""
    return max(
        w * np.log10(np.clip(min(abs(t - p / q) / E1(q) for _, p, q in STOPS) * 100, 1, 100)) / 2
        for t, w, _ in clock(s)
    )


def camera(s, near):
    """Width of the view in animals."""
    S = [x[0] for x in STOPS]
    keys = [
        (0, near),
        (0.12 * S[1], near),
        (0.52 * S[1], 2.2),
        (0.70 * S[1], 1.45),
        (S[1] - 0.3, 1.55),
        (S[1] + 1.2, BOX),
        (S[3] + 0.6, BOX),
        (S[4] - 1.5, near * 1.10),
        (S[4], near),
        (S[4] + 9, near),
    ]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if a <= s <= b:
            return va * (vb / va) ** ease((s - a) / (b - a))


def lens(on, N, n, centre, step, soft):
    """Rows: pixels of the film. Columns: the grid. A cubic, widened when it shrinks. Outside the one box: nothing."""
    x = centre + (np.arange(n) - (n - 1) / 2) * step
    wide = max(step * soft, 1)
    r = int(np.ceil(2 * wide)) + 1
    j = np.floor(x).astype(int)[:, None] + np.arange(-r, r + 1)[None]
    d = abs(j - x[:, None]) / wide
    w = np.where(
        d < 1, 1.5 * d**3 - 2.5 * d**2 + 1, np.where(d < 2, -0.5 * d**3 + 2.5 * d**2 - 4 * d + 2, 0)
    )
    w /= w.sum(1, keepdims=True)
    w *= (abs(x - centre) <= N / 2)[:, None]
    A = np.zeros((n, N), np.float32)
    np.add.at(A, (np.arange(n)[:, None], j % N), w)
    return A


def ffmpeg(*a, **k):
    return subprocess.Popen(["ffmpeg", "-y", "-v", "error", *map(str, a)], **k)


def film(a, out, on, sheet=None):
    N = 4200
    wave = Wave(a, N, on)
    size = max(a.shape[:2])
    near = max(a.shape[1] / 0.90, a.shape[0] / 0.87 * W / H) / size
    n = round((STOPS[-1][0] + REST) * FPS)
    secs = np.arange(n) / FPS - REST / 2

    def view(s, take, half=1.4):
        """One frame: the mean light over a little time, the middle weighing most, so that glitter shimmers and does not fizz."""
        st = camera(max(0, s), near) * size / W
        soft = 1 + 0.55 * storm(s)
        im = [0, 0, 0]
        eye = {}
        d = (np.arange(take) + 0.5) / take * 2 - 1
        hann = np.cos(d * np.pi / 2) ** 2
        hann /= hann.sum()
        if s <= 0 or s >= STOPS[-1][0]:
            d, hann = [0], [1]
        for x, wx in zip(d, hann):
            for t, share, c in clock(s + x * half / FPS):
                if c not in eye:
                    Ay, Ax = (
                        lens(on, N, H, c * N + wave.h // 2, st, soft),
                        lens(on, N, W, c * N + wave.w // 2, st, soft),
                    )
                    eye[c] = on.put(Ay), on.put(Ax), on.put(np.nonzero(abs(Ax).max(0) > 0)[0])
                for ch in range(3):
                    im[ch] = im[ch] + wave.seen(eye[c], t, ch) * float(wx * share)
        return np.clip(np.stack([on.get(x) for x in im], 2), 0, None)

    # exposure: every frame as bright as the photograph; at a stop exactly one copy's light becomes the photograph's
    p = np.array([np.quantile(view(s, 3).max(2)[::4, ::4], 0.985) for s in secs[::3]])
    lg = -np.log(np.interp(np.arange(n), np.arange(n)[::3], p) + 1e-6)
    g = np.exp(-0.5 * (np.arange(-24, 25) / 7) ** 2)
    g /= g.sum()
    slow = lambda v: np.convolve(np.pad(v, 24, "edge"), g, "valid")
    lg = slow(lg)
    at = [np.argmin(abs(secs - s)) for s, _, _ in STOPS]
    want = [np.log(q * q if q % 2 else (q / 2) ** 2) for _, _, q in STOPS]
    gain = np.exp(lg + np.interp(np.arange(n), at, [w - lg[i] for w, i in zip(want, at)]))
    gain *= 1 - 0.38 * slow(
        [storm(s) for s in secs]
    )  # a full frame needs less light than a lone animal
    gain[(secs <= 0) | (secs >= STOPS[-1][0])] = 1

    words = np.zeros((H, W), np.uint8)
    tw = cv2.getTextSize(FILM, cv2.FONT_HERSHEY_PLAIN, 1.05, 1)[0][0]
    cv2.putText(words, FILM, ((W - tw) // 2, H - 26), cv2.FONT_HERSHEY_PLAIN, 1.05, 255, 1, cv2.LINE_AA)

    def frame(i):
        s = secs[i]
        k = 0.45 * (1 - ease((s - 0.8) / 1.2) + ease((s - STOPS[-1][0] + 1.2) / 1.0))
        return np.maximum(
            bytes8(keep_hue(toe(view(s, 24 if on.name == "card" else 8) * gain[i], storm(s)))),
            (words * k).astype(np.uint8)[..., None],
        )

    if sheet:
        return [
            cv2.resize(frame(np.argmin(abs(secs - s))), (W // 2, H // 2), interpolation=cv2.INTER_AREA)
            for s in sheet
        ]
    if not shutil.which("ffmpeg"):
        os.makedirs(out + "-frames", exist_ok=True)
        for i in range(n):
            cv2.imwrite(f"{out}-frames/{i:04d}.png", frame(i)[..., ::-1])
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
        6,
        "-threads",
        4,
        raw,
        stdin=subprocess.PIPE,
    )
    for i in range(n):
        ff.stdin.write(frame(i).tobytes())
    ff.stdin.close()
    bad = ff.wait()
    encode(raw, out, n / FPS)
    os.remove(raw)
    if bad:
        raise SystemExit("ffmpeg failed")


def encode(raw, out, seconds):
    """Two passes, so that the still moments get the bytes and the film stays under its limit. The photograph at the end
    begins with a whole picture of its own and gets more bytes: as sharp as the first, so nothing jerks where it closes."""
    log = out + "-pass"
    rate = LIMIT * 0.985 * 8 / seconds
    last = seconds - REST / 2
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
        "-aq-mode",
        3,
        "-threads",
        6,
        "-b:v",
        int(rate),
        "-force_key_frames",
        f"{last:.3f}",
        "-x264-params",
        f"zones={round(last * FPS)},{round(seconds * FPS) - 1},b=4",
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
        if ffmpeg(*same, "-pass", n, *to).wait():
            raise SystemExit("ffmpeg failed")
    for e in ("-0.log", "-0.log.mbtree"):
        os.path.exists(log + e) and os.remove(log + e)


# ---------------------------------------------------------------- the still
def still(a, out, on, N, p=2, q=7, columns=5):
    """The instant 2/7. The animal overlaps itself, and wave on wave: some heads are born bright, some dark."""
    wave = Wave(a, N, on)
    w = columns * N // q
    h = w * 5 // 4
    edge = w // 24
    iy, ix = ((np.arange(-(n // 2), n - n // 2) + m // 2) % N for n, m in ((h, wave.h), (w, wave.w)))
    iy = on.put(iy)
    im = np.zeros((h + 2 * edge, w + 2 * edge, 3), np.uint8)
    X = [wave.rows(p / q, c) for c in range(3)]
    for x in range(0, w, 300):
        cols = on.put(ix[x : x + 300])
        L = np.stack([on.get(wave.strip(v[:, cols], turn)[:, iy]).T for v, turn in X], 2) * q * q
        im[edge : edge + h, edge + x : edge + x + L.shape[1]] = bytes8(keep_hue(L))
    k = w / 3000
    text = f"{STILL}     {p}/{q}"
    tw = cv2.getTextSize(text, cv2.FONT_HERSHEY_PLAIN, k, 2)[0][0]
    cv2.putText(
        im,
        text,
        ((im.shape[1] - tw) // 2, im.shape[0] - int(edge * 0.42)),
        cv2.FONT_HERSHEY_PLAIN,
        k,
        (120, 120, 120),
        2,
        cv2.LINE_AA,
    )
    cv2.cvtColor(im, cv2.COLOR_RGB2BGR, dst=im)
    cv2.imwrite(out + "-still-full.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 93])
    s = 3000 / im.shape[1]
    im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    for ql in range(92, 60, -3):
        cv2.imwrite(out + "-still.jpg", im, [cv2.IMWRITE_JPEG_QUALITY, ql])
        if os.path.getsize(out + "-still.jpg") < LIMIT:
            break


# ---------------------------------------------------------------- the check
def check(a, on, N=1260):
    wave = Wave(a, N, on, np.float64)
    h, w = wave.h, wave.w
    first = np.zeros((N, N, 3))
    first[:h, :w] = a.astype(np.float64) ** 2
    found = {}
    for t, shift, n, note in (
        (1.0, 0, 1, "whole period"),
        (0.5, N // 2, 1, "half a period, half a box away"),
        (1 / 3, 0, 9, "a third: one of nine, times 9"),
        (1.0001, 0, 1, "CONTROL 1.0001 periods"),
        (0.34, 0, 9, "CONTROL .34 for a third"),
    ):
        l = np.stack([on.get(wave.strip(*wave.rows(t, c))).T for c in range(3)], 2)
        got, ref = np.roll(l, (-shift, -shift), (0, 1)) * n, first
        if n == 9:
            got, ref = got[:h, :w], first[:h, :w]
        d = abs(bytes8(got).astype(int) - bytes8(ref))
        found[note] = round(100 * float((d.max(2) > 0).mean()), 4)
        print(
            f"{note:32s} pixels that differ {found[note]:8.4f} %   worst {d.max():3d} of 255   light kept to {abs(l.sum() / first.sum() - 1):.1e}"
        )
    return found


if __name__ == "__main__":
    A = argparse.ArgumentParser()
    A.add_argument("--master", required=True)
    A.add_argument("--outline")
    A.add_argument("--turn", type=int, default=0)
    A.add_argument("--out", required=True)
    A.add_argument("--only", default="film,still")
    A.add_argument("--check", action="store_true")
    A.add_argument("--look")
    o = A.parse_args()
    os.makedirs(o.out, exist_ok=True)
    to = os.path.join(o.out, "nine-places")
    on = engine()
    numbers = {"sums on": on.name}
    get = lambda N: animal(o.master, o.outline, o.turn, round(N / BOX))
    if o.check:
        numbers["pixels that differ, per cent"] = check(get(1260), on)
    if o.look:
        t = film(get(4200), to, on, [float(x) for x in o.look.split(",")])
        c = min(5, len(t))
        t += [t[0] * 0] * (-len(t) % c)
        cv2.imwrite(
            to + "-look.jpg",
            np.vstack([np.hstack(t[i : i + c]) for i in range(0, len(t), c)])[..., ::-1],
        )
        sys.exit()
    if "film" in o.only:
        film(get(4200), to, on)
    if "still" in o.only:
        still(get(8400), to, on, 8400)
    files = sorted(f for f in os.listdir(o.out) if f.startswith("nine-places"))
    numbers.update(
        seconds=STOPS[-1][0] + REST, places={"1/7": 49, "1/5": 25, "1/3": 9, "1/2": 1}, box=BOX
    )
    json.dump(
        {"files": files, "marks": "photograph captured, motion computed", "numbers": numbers},
        open(os.path.join(o.out, "made.json"), "w"),
        indent=1,
    )
    print(*files, sep="\n")

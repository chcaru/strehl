"""One stroke, nine hundred brushes: a page where every glint of the animal draws what the finger draws.

python make.py --planes planes.npy --master finished.tiff [--depth depth.npy] [--turn 0] --out folder [--name brushes]

--planes: all planes of one window as the camera saw them, linear, [plane, down, across, colour], npy; the plane number
rises along the focus. --master: the finished picture (tiff, npy, png or jpg, display RGB) that holds the window; the
window is found in it. --depth: the depth of the finished picture in plane numbers, made by another program: only the
check uses it. --turn: quarter turns to the left that stand all files upright. --what page,check: what to make.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import argparse, base64, io, json, math, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from scipy.ndimage import maximum_filter, minimum_filter

cv2.setNumThreads(4)
Image.MAX_IMAGE_PIXELS = None
MARK = "every plane captured, stroke computed"
LAYERS, TILE, SHEETS, POWER, EDGE = (
    64,
    640,
    4,
    4,
    0.42,
)  # layers in the page, their mean side, sheets, power of the sum, soft rim


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def to_linear(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def to_display(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055)


def soft(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def small(a, w, h):
    return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)


def read(path):
    p = str(path).lower()
    if p.endswith(".npy"):
        return np.load(path, mmap_mode="r")
    if p.endswith((".tif", ".tiff")):
        import tifffile

        try:
            return tifffile.memmap(path, mode="r")
        except ValueError:
            return tifffile.imread(path)
    return np.asarray(Image.open(path))


class Window:
    """The planes, their own merge, the height of the skin, the place in the finished picture and its colours."""

    def __init__(s, planes, master, turn=0):
        a = read(planes)
        if a.ndim != 4 or a.shape[3] != 3 or len(a) < 24:
            lacks("24 planes or more of one window, [plane, down, across, colour]")
        s.a = np.rot90(a, turn, (1, 2))
        s.n, s.h, s.w = s.a.shape[:3]
        m = read(master)
        if m.ndim != 3 or m.shape[2] < 3:
            lacks("a finished picture in colour")
        s.m = np.rot90(m[..., :3], turn)
        s.top = np.iinfo(m.dtype).max if m.dtype.kind == "u" else 1
        s.unit = max(
            float(np.asarray(s.a[k, ::3, ::3], np.float32).max())
            for k in range(0, s.n, max(1, s.n // 12))
        )
        s.merge()
        s.whole = np.maximum(
            s.whole - np.percentile(s.whole[::3, ::3], 0.5, (0, 1)).astype(np.float32), 0
        )
        s.find()
        s.colours()

    def plane(s, k):
        return np.ascontiguousarray(s.a[k]).astype(np.float32) / s.unit

    def merge(s):
        """One pass: each place from the planes that are sharp there; and which plane that is."""
        total = np.zeros((s.h, s.w), np.float32)
        s.whole = np.zeros((s.h, s.w, 3), np.float32)
        q = 4
        hh, ww = s.h // q, s.w // q
        best = np.full((hh, ww), -1, np.float32)
        s.z = best.copy()
        sumz = np.zeros((hh, ww), np.float64)
        for k in range(s.n):
            p = s.plane(k)
            g = p.sum(2)
            e = (soft(g, 0.8) - soft(g, 2.2)) ** 2
            f = soft(e, 2.5)
            f = (f / 1e-7) ** 2 + 1e-9
            total += f
            s.whole += p * f[..., None]
            c = soft(small(e, ww, hh), 3)
            up = c > best
            best[up] = c[up]
            s.z[up] = k
            sumz += c
        s.whole /= total[..., None]
        s.sure = best / (sumz / s.n + 1e-20)  # how much the best plane stands out
        w = np.clip(s.sure - 2, 0, 6).astype(np.float32) * np.sqrt(best)
        z = s.z.copy()
        for _ in range(4):  # the skin: a smooth sheet, strays left out
            b = soft(w, 12) + 1e-12
            sheet = soft(w * z, 12) / b
            w = w * np.exp(-(((z - sheet) / 14) ** 2))
        s.sheet = sheet
        ok = w > np.percentile(w, 40)
        s.lo, s.hi = np.percentile(s.z[ok], [2, 98])
        m = 0.3 * (s.hi - s.lo) + 6
        s.k0, s.k1 = max(0, s.lo - m), min(s.n - 1, s.hi + m)
        print("skin from plane", s.lo, "to", s.hi, "used", round(s.k0, 1), round(s.k1, 1), "of", s.n)

    def find(s):
        """Where the window lies in the finished picture, and how many of its pixels make one of the window."""
        g = lambda a: np.log(
            np.maximum(a, 0).astype(np.float32) + np.float32(0.02 * np.percentile(a, 99))
        )
        c = 8
        H, W = s.m.shape[:2]
        best = (-2,)
        M = g(small(np.asarray(s.m[::2, ::2, 1]), W // c, H // c))
        t = s.whole[..., 1]
        for k in (1, 2, 3, 4):
            w, h = round(s.w * k / c), round(s.h * k / c)
            if h > M.shape[0] or w > M.shape[1]:
                continue
            r = cv2.matchTemplate(M, g(small(t, w, h)), cv2.TM_CCOEFF_NORMED)
            _, v, _, at = cv2.minMaxLoc(r)
            best = max(best, (v, k, at[0] * c, at[1] * c))
        v, k, x, y = best
        if v < 0.5:
            lacks(f"a finished picture that holds this window (best likeness {v:.2f})")
        i, j, r = s.w * k // 4, s.h * k // 4, 2 * c
        big = cv2.resize(t, (s.w * k, s.h * k))[j : 3 * j, i : 3 * i]
        ya, xa = max(0, y + j - r), max(0, x + i - r)
        near = np.asarray(s.m[ya : y + 3 * j + r, xa : x + 3 * i + r, 1])
        _, v, _, at = cv2.minMaxLoc(cv2.matchTemplate(g(near), g(big), cv2.TM_CCOEFF_NORMED))
        s.k, s.x, s.y, s.like = k, xa + at[0] - i, ya + at[1] - j, v
        a = np.zeros((s.h * k, s.w * k, 3), np.float32)
        y0, x0 = max(0, s.y), max(0, s.x)
        c = np.asarray(s.m[y0 : s.y + s.h * k, x0 : s.x + s.w * k])
        a[y0 - s.y : y0 - s.y + c.shape[0], x0 - s.x : x0 - s.x + c.shape[1]] = to_linear(
            c.astype(np.float32) / s.top
        )
        s.finished = a
        print("found in the picture at", s.x, s.y, "times", k, "likeness", round(v, 3))

    def colours(s):
        """The matrix that turns the camera's light into the finished picture's colours. How bright each place is stays free:
        a merge and a finished picture agree on colour, not on brightness."""
        f = small(s.finished, s.w, s.h)
        x, y = soft(s.whole, 2)[::3, ::3].reshape(-1, 3), soft(f, 2)[::3, ::3].reshape(-1, 3)
        ok = (y.max(1) < 0.85) & (y.max(1) > np.percentile(y.max(1), 60))
        x, y = x[ok].astype(np.float64), y[ok].astype(np.float64)
        M0 = M = np.diag(np.median(y / (x + 1e-9), 0))
        y = y / np.linalg.norm(y, axis=1, keepdims=True)
        for _ in range(60):
            v = x @ M
            k = np.maximum((v * y).sum(1), 0) / ((v * v).sum(1) + 1e-12)
            q = x * k[:, None]
            g = q.T @ q
            r = 0.003 * np.trace(g) / 3
            M = np.linalg.solve(
                g + r * np.eye(3), q.T @ y + r * M0 / np.linalg.norm(M0) * np.linalg.norm(M)
            )
            M *= np.linalg.norm(M0) / np.linalg.norm(M)
        v = np.maximum(x @ M, 0)
        c = (v * y).sum(1) / (np.linalg.norm(v, axis=1) + 1e-12)
        s.M = M.astype(np.float32)
        print(
            "colours",
            np.round(s.M, 2).tolist(),
            "degrees off",
            np.round(np.degrees(np.arccos(np.clip(np.percentile(c, [50, 20]), 0, 1))), 1),
        )

    def even(s):
        """How much each region was lifted or held back when the picture was finished: the strokes keep to it."""
        lum = lambda a: soft(small(a, s.tw, s.th).max(2), 0.06 * TILE)
        a, b = lum(np.maximum(s.whole @ s.M, 0)), lum(s.finished)
        e = (b + 0.02 * b.max()) / (a + 0.02 * a.max())
        s.expose = np.clip(e / np.median(e), 0.15, 6).astype(np.float32)

    def layers(s):
        """The light of each layer without its broad haze, as 0..1 in the picture's colours; dimmed towards the window's rim."""
        f = math.sqrt(TILE * TILE / (s.h * s.w))
        s.th, s.tw = th, tw = round(s.h * f / 2) * 2, round(s.w * f / 2) * 2
        r = round(TILE * 0.05) | 1
        s.rim = rim(th, tw)
        s.even()
        s.raw = {}
        have = {}

        def one(k):
            if k not in have:
                q = small(s.plane(k), tw, th)
                s.raw[k] = q.sum(2)
                b = soft(minimum_filter(q, (r, r, 1)), r / 2)
                for o in [o for o in have if o < k - 1]:
                    del have[o]
                have[k] = (
                    np.maximum(np.maximum(q - b, 0) @ s.M, 0).astype(np.float32)
                    * (s.rim * s.expose)[..., None]
                )
            return have[k]

        out = np.zeros((LAYERS, th, tw, 3), np.float16)
        for i, k in enumerate(np.linspace(s.k0, s.k1, LAYERS)):
            j = min(int(k), s.n - 2)
            out[i] = (1 - k + j) * one(j) + (k - j) * one(j + 1)
        s.peak = float(
            np.percentile(out[LAYERS // 4 : 3 * LAYERS // 4, ::3, ::3].max(-1).astype(np.float32), 99.6)
        )
        s.L = np.zeros(out.shape, np.uint8)
        for i in range(LAYERS):
            s.L[i] = np.sqrt(np.clip(out[i].astype(np.float32) / s.peak, 0, 1)) * 255 + 0.5
        print("layers", s.L.shape, "white at", round(s.peak, 4))


def rim(h, w):
    """1 in the middle, 0 at the rim: no straight side and no corner to be seen."""
    y, x = np.ogrid[-1 : 1 : h * 1j, -1 : 1 : w * 1j]
    u = np.clip((1 - (abs(x) ** 3 + abs(y) ** 3) ** (1 / 3)) / EDGE, 0, 1)
    return (u * u * (3 - 2 * u)).astype(np.float32)


def spiral(t):
    a = 7.5 * t - 0.6
    r = 0.024 + 0.117 * t
    return r * math.cos(a) - 0.024 * math.cos(0.6), r * math.sin(a) + 0.024 * math.sin(0.6)


def brush(L, path, n=300, pad=0.2, rise=None):
    """The same sum as in the page, in plain numbers: layer after layer, moved along the path, added as a power."""
    N, h, w = L.shape[:3]
    p = round(pad * w)
    r = p if rise is None else round(rise * w)
    o = np.zeros((h + 2 * r, w + 2 * p, 3), np.float32)
    for i in range(n):
        t = (i + 0.5) / n
        k = t * (N - 1)
        j = min(int(k), N - 2)
        f = k - j
        q = cv2.addWeighted(L[j], 1 - f, L[j + 1], f, 0, dtype=cv2.CV_32F) / 255
        x, y = path(t)
        o += taper(t) * cv2.warpAffine(
            q, np.float32([[1, 0, p + x * w], [0, 1, r + y * w]]), (w + 2 * p, h + 2 * r)
        ) ** (2 * POWER)
    return (o / n) ** (1 / POWER)


def taper(t):
    u = min(1, min(t, 1 - t) / 0.16)
    return (u * u * (3 - 2 * u)) ** 2


def webp(a, q):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "WEBP", quality=q, method=5)
    return b.getvalue()


def data(b, kind="image/webp"):
    return f"data:{kind};base64," + base64.b64encode(b).decode()


def page(s, out, limit=5.9e6):
    side = math.isqrt(LAYERS // SHEETS)
    th, tw = s.th, s.tw
    k = min(1, 2000 / max(s.finished.shape[1], 0.5 * s.finished.shape[0]))
    H, W = (round(v * k) for v in s.finished.shape[:2])
    fin = small(s.finished, W, H) * rim(H, W)[..., None]
    fin = (to_display(fin) * 255 + 0.5).astype(np.uint8)
    sheets = [
        np.vstack(
            [np.hstack([s.L[i * side * side + r * side + c] for c in range(side)]) for r in range(side)]
        )
        for i in range(SHEETS)
    ]
    for q in range(93, 40, -4):
        pic = webp(fin, q)
        sh = [webp(a, q - 5) for a in sheets]
        size = (len(pic) + sum(map(len, sh))) * 4 / 3
        print("quality", q, "picture", len(pic) // 1000, "planes", sum(map(len, sh)) // 1000, "KB")
        if size < limit - 40000:
            break
    g = brush(s.L, spiral)
    gain = 2.6 / float(np.percentile(g.max(-1), 99))
    z = np.clip((small(s.sheet, 64, 64) - s.k0) / (s.k1 - s.k0), 0, 1)
    z = (z * 255 + 0.5).astype(np.uint8)
    K = dict(w=tw, h=th, n=LAYERS, side=side, gain=round(gain, 3), power=POWER)
    html = (
        (Path(__file__).parent / "page.html")
        .read_text(encoding="utf-8")
        .replace("/*CONFIG*/null", json.dumps(K))
        .replace("/*MARK*/", MARK)
    )
    html = (
        html.replace("/*PICTURE*/", data(pic))
        .replace("/*SKIN*/", base64.b64encode(z.tobytes()).decode())
        .replace("/*SHEETS*/", '","'.join(map(data, sh)))
    )
    out.write_text(html, encoding="utf-8", newline="\n")
    print(out.name, W, H, "gain", round(gain, 2), round(out.stat().st_size / 1e6, 2), "MB")
    return [out]


def check(s, depth, turn):
    """Straight strokes, each of one bright glint with its neighbours cut away. Where is the ribbon finest across, and is that the plane
    at which the captured shots, each by itself, show that glint at its brightest? And how far is it from the skin's depth?"""
    r = 24
    ks = sorted(s.raw)
    raw = np.stack([s.raw[k] for k in ks])
    peak = raw.max(0)
    best = raw.argmax(0)
    P, Q, Z, lone = [], [], [], []
    yy, xx = np.mgrid[-r : r + 1, -r : r + 1]
    ring = (np.hypot(yy, xx) > 0.4 * r) & (np.hypot(yy, xx) < r)
    for y, x in zip(
        *np.where((peak == maximum_filter(peak, r)) & (s.rim > 0.3) & (s.L.max(-1).max(0) > 60))
    ):  # alone: dark all round it in its own best shot
        if r <= y < s.th - r and r <= x < s.tw - r:
            lone.append(
                (
                    float(
                        np.percentile(raw[best[y, x]][y - r : y + r + 1, x - r : x + r + 1][ring], 98)
                        / peak[y, x]
                    ),
                    y,
                    x,
                )
            )
    lone = [v[1:] for v in sorted(lone) if v[0] < 0.35][:100]
    if depth:
        d = np.rot90(read(depth), turn)
        f = d.shape[0] / s.m.shape[0]
    near = np.clip((r - np.hypot(yy, xx)) / 6, 0, 1)[None, ..., None]
    w = 2 * r + 1
    long = 0.55 * s.tw / w
    pad = long / 2 + 0.1
    p = round(pad * w)
    for y, x in lone:
        g = soft(
            brush(
                (s.L[:, y - r : y + r + 1, x - r : x + r + 1] * near).astype(np.uint8),
                lambda t: (long * (t - 0.5), 0),
                240,
                pad,
                0,
            ).max(-1),
            0.6,
        )  # the ribbon lies along x
        ts = np.linspace(0.08, 0.92, 200)
        v = cv2.remap(
            g,
            np.tile((p + r + long * (ts - 0.5) * w)[None], (w, 1)).astype(np.float32),
            np.tile(np.arange(w)[:, None], (1, 200)).astype(np.float32),
            1,
        )
        fine = (np.diff(v, axis=0) ** 2).sum(0) / ((v**2).sum(0) + 1e-9)
        fine[v.max(0) < 0.4 * v.max()] = 0
        i = int(soft(fine.astype(np.float32)[None], 3)[0].argmax())
        c = [float(s.raw[k][y - 1 : y + 2, x - 1 : x + 2].max()) for k in ks]
        P.append(s.k0 + ts[i] * (s.k1 - s.k0))
        Q.append(ks[int(np.argmax(c))])
        z = 0
        if depth:
            Y, X = (s.y + (y + 0.5) / s.th * s.h * s.k) * f, (s.x + (x + 0.5) / s.tw * s.w * s.k) * f
            c = np.asarray(d[max(0, int(Y) - 1) : int(Y) + 2, max(0, int(X) - 1) : int(X) + 2]).ravel()
            c = c[c > 0]
            z = float(np.median(c)) if c.size else 0
        Z.append(z)
    P, Q, Z = map(np.array, (P, Q, Z))
    w = np.random.default_rng(1).permutation(len(P))
    e = lambda a, b: round(float(np.median(np.abs(a - b))), 2)
    R = dict(glints=len(P))
    if len(P) > 7:
        R.update(
            pinch_off_in_planes=e(P, Q),
            control_glints_swapped=e(P, Q[w]),
            control_planes_reversed=e(P, s.k0 + s.k1 - Q),
            likeness=round(float(np.corrcoef(P, Q)[0, 1]), 2),
        )
    if (Z > 0).sum() > 7:
        q = Z > 0
        R.update(pinch_off_the_skin=e(P[q], Z[q]))
    print(json.dumps(R))
    return R


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--planes", required=True)
    p.add_argument("--master", required=True)
    p.add_argument("--depth")
    p.add_argument("--turn", type=int, default=0)
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="brushes")
    p.add_argument("--what", default="page,check")
    o = p.parse_args()
    s = Window(o.planes, o.master, o.turn)
    s.layers()
    d = Path(o.out)
    d.mkdir(parents=True, exist_ok=True)
    files = page(s, d / f"{o.name}.html") if "page" in o.what else []
    R = check(s, o.depth, o.turn) if "check" in o.what else {}
    made = dict(
        files=[f.name for f in files],
        marks=MARK,
        numbers=dict(
            planes=s.n,
            planes_used=[round(s.k0, 1), round(s.k1, 1)],
            skin=[float(s.lo), float(s.hi)],
            place=[int(s.x), int(s.y), int(s.k)],
            likeness_of_place=round(s.like, 3),
            **R,
        ),
    )
    (d / "made.json").write_text(json.dumps(made, indent=1) + "\n", encoding="utf-8", newline="\n")

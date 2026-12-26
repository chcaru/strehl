"""Only there while it moves: a page of gold dust in which a whole beetle walks, and is gone the moment it stops.

python make.py --master finished.tiff [--outline outline.png] [--turn 0] --out folder [--name only-moving]

--master: tiff, npy, png or jpg, display RGB, the animal cut out on a true black ground, seen from above.
--outline: white where the animal is, any size, the same framing. --turn: quarter turns to the left that stand
the file upright, head up. --what page,check,film,seen: what to make, the first two unless told: the page; the
frozen frames against dust with no animal in it; a film of 19 s (asks for the ffmpeg program; without it, the
frames); and a still of the movement of a third of a second, since a still of the page shows only dust.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import argparse, base64, io, json, math, shutil, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
from walker import *

cv2.setNumThreads(4)
Image.MAX_IMAGE_PIXELS = None
MARK = "colours captured. walk, and place and light of each spark, computed"
GRAINS, GRAIN, SIDE, ROW = (
    165,
    0.00046,
    32,
    32,
)  # grains to a height of the animal; size of a spark against that height; stamps


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def shown(f):
    return np.where(f <= 0.0031308, f * 12.92, 1.055 * np.maximum(f, 1e-9) ** (1 / 2.4) - 0.055)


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


def animal(master, outline, turn):
    a = read(master)
    if a.ndim != 3 or a.shape[2] < 3:
        lacks("a finished picture in colour")
    a = np.rot90(a[..., :3], turn)
    k = max(1, a.shape[0] // 2100)
    top = np.iinfo(a.dtype).max if a.dtype.kind == "u" else 1
    if outline:
        m = np.asarray(read(outline))
        m = np.rot90(m if m.ndim == 2 else m[..., 0], turn)
        m = m > 0.5 * m.max()
    else:
        q = np.asarray(a[::k, ::k]).max(2).astype(np.float32) / top
        rim = np.concatenate([q[:9].ravel(), q[-9:].ravel(), q[:, :9].ravel(), q[:, -9:].ravel()])
        if np.median(rim) > 0.012:
            lacks("the animal cut out on a true black ground, or an outline of it")
        m = (
            cv2.morphologyEx((q > 0.04).astype(np.uint8), cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
            > 0
        )
    if not 0.02 < m.mean() < 0.9:
        lacks("one animal with black all round it")
    A = parts(m)
    legs = sum(l["kind"] == "leg" for l in A["parts"])
    if legs < 2:
        lacks("legs that stand out from the body; it found %d" % legs)
    S = sparks(a, m, ROW * ROW, SIDE)
    if S is None:
        lacks("a skin with glints of its own, sharp and brighter than what lies round them")
    return A, S


def png(a):
    b = io.BytesIO()
    Image.fromarray(a).save(b, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def page(A, S, out):
    n = len(S)
    rows = math.ceil(n / ROW)
    g = np.zeros((rows * ROW, SIDE, SIDE, 3), np.float32)
    g[:n] = S
    g = (
        shown(
            g.reshape(rows, ROW, SIDE, SIDE, 3)
            .transpose(0, 2, 1, 3, 4)
            .reshape(rows * SIDE, ROW * SIDE, 3)
        )
        * 255
        + 0.5
    ).astype(np.uint8)
    b = A["bits"]
    bits = np.stack([b & 255, b >> 8, b * 0], 2).astype(np.uint8)
    d = np.arange(SIDE) - (SIDE - 1) / 2
    far = np.hypot(d[:, None], d[None])
    rad = [float(round((far * (s.max(2) > 0.004)).max() + 0.7, 1)) for s in S]
    P = [
        {
            k: (v.tolist() if isinstance(v, np.ndarray) else v)
            for k, v in l.items()
            if k in ("kind", "root", "foot", "L", "ph", "side", "first", "box")
        }
        for l in A["parts"]
    ]
    for l in P:
        l["box"] = [float(v) for v in l["box"]]
        l["L"] = float(l["L"])
    K = dict(
        parts=P,
        size=A["size"],
        at=[float(v) for v in A["at"]],
        half=float(A["half"]),
        radius=rad,
        side=SIDE,
        row=ROW,
        grains=GRAINS,
        scale=GRAIN,
        stride=STRIDE,
        beat=BEAT,
        stand=STAND,
        rock=ROCK,
    )
    t = (
        (Path(__file__).parent / "page.html")
        .read_text(encoding="utf-8")
        .replace("/*CONFIG*/null", json.dumps(K))
        .replace("/*MARK*/", MARK)
        .replace("/*SPARKS*/", png(g))
        .replace("/*BITS*/", png(bits))
    )
    out.write_text(t, encoding="utf-8", newline="\n")
    print(out.name, n, "sparks", round(out.stat().st_size / 1e6, 2), "MB")
    return [out]


# The film, and the still of the movement. Clock: what the animal does at each moment of the film.
ACTS = [
    ("walk", 7.0),
    ("still", 2.4),
    ("feel", 0.85),
    ("walk", 8.7),
]  # in from below, out above: the loop closes on bare dust
WAY, FRAME = [-0.05, 1.16, 0.04, 0.05, 2.6], (1080, 1350, 930)


def clock(fps):
    walk = 0
    go = 0
    for what, secs in ACTS:
        go = 0
        for i in range(round(secs * fps)):
            t = (i + 1) / round(secs * fps)
            u = min(1, i / fps / 0.3)
            if what == "walk":
                go = u
                walk += go / fps
            yield (
                what,
                walk,
                math.sin(math.pi * t) ** 2 * (1 + 0.35 * math.sin(TAU * 1.5 * t))
                if what == "feel"
                else 0,
            )


def film(A, S, out, fps=30, limit=5.9e6):
    W, H, px = FRAME
    G = Glass(S[:360], W, H, px, px * GRAIN, 16, 3)
    D = Dust(
        A,
        GRAINS,
        (-W / px / 2 - 0.02, -H / px / 2 - 0.02, W / px / 2 + 0.02, H / px / 2 + 0.02),
        360,
        3,
    )
    T = list(clock(fps))
    tmp = out.with_name(out.stem + "-frames")
    tmp.mkdir(exist_ok=True)
    last = None
    cuts = []
    sheet = []
    back = []
    keep = {int(v * fps) for v in (3.2, 6.7, 8.5, 9.8, 13)}
    for i, (what, s, tw) in enumerate(T):
        if (what, s, tw) != last or f is None:
            f = G.lay(D.seen(*pose(A["parts"], s, WAY, tw)))
        if i and what == "still" and T[i - 1][0] != "still":
            cuts.append(i / fps)
        last = what, s, tw
        cv2.imwrite(str(tmp / f"{i:04d}.png"), f[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 1])
        half = cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA)
        if i in keep:
            sheet += [half, cv2.convertScaleAbs(cv2.absdiff(half, back[0]), alpha=1.6)]
        back = (back + [half])[-4:]
    fr = out.with_name(out.stem + "-film-frames.jpg")
    Image.fromarray(np.vstack([np.hstack(sheet[::2]), np.hstack(sheet[1::2])])).save(
        fr, quality=88
    )  # above the frames, below what moved
    if not shutil.which("ffmpeg"):
        print("no ffmpeg: the frames lie in", tmp.name)
        return [fr]
    for c in range(18, 46):  # a whole picture at each stop, so that packing betrays nothing
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-r",
                str(fps),
                "-i",
                str(tmp / "%04d.png"),
                "-vf",
                "scale=out_color_matrix=bt709:out_range=tv",
                "-c:v",
                "libx264",
                "-preset",
                "slow",
                "-crf",
                str(c),
                "-force_key_frames",
                ",".join(f"{t - 0.004:.4f}" for t in cuts),
                "-g",
                "600",
                "-threads",
                "4",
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
                str(out),
            ],
            check=True,
        )
        if out.stat().st_size < limit:
            break
    shutil.rmtree(tmp)
    print(
        out.name,
        len(T),
        "frames, crf",
        c,
        round(out.stat().st_size / 1e6, 2),
        "MB, stops at",
        [round(t, 2) for t in cuts],
    )
    return [out, fr]


def seen(A, S, out, W=2160, H=2700, secs=0.36):
    """The brightest less the darkest that every pixel was within a third of a second, about what an eye holds together: what stood still is nought."""
    b = np.array([l["box"] for l in A["parts"]])
    lo, hi = b[:, :2].min(0), b[:, 2:].max(0)
    px = min(H * 0.84 / (hi - lo)[1], W * 0.84 / (hi - lo)[0])
    at = (lo + hi) / 2
    G = Glass(S[:300], W, H, px, px * GRAIN, 16, 2)
    D = Dust(A, GRAINS, (-W / px / 2, -H / px / 2, W / px / 2, H / px / 2), 300, 3)
    hi = lo = None
    way = [0, 0, 0.06, 0.05, 2.6]
    n = 60
    m = bodyat(1 + secs / 2, way)
    way[0], way[1] = -m[0] - at[0], -m[1] - at[1]
    for i in range(n):
        f = G.lay(D.seen(*pose(A["parts"], 1 + i / n * secs, way)))
        hi, lo = (
            (f.copy(), f.copy())
            if hi is None
            else (np.maximum(hi, f, out=hi), np.minimum(lo, f, out=lo))
        )
    f = np.array(hi - lo)
    Image.fromarray(f).save(out, quality=90, subsampling=0)
    print(out.name, round(out.stat().st_size / 1e6, 2), "MB")
    return [out]


def auc(a, b):
    a, b = np.asarray(a), np.asarray(b)
    return float((a[:, None] > b).mean() + 0.5 * (a[:, None] == b).mean())


def check(A, S, n=200):
    """Frozen frames against dust with no animal in it, asked by somebody who KNOWS where the outline would be."""
    P = A["parts"]
    W, H, px = 540, 675, 465
    G = Glass(S[:160], W, H, px, px * GRAIN, 12, 2)
    r = np.random.default_rng(11)
    b = A["bits"] > 0
    R = {}
    rows = {k: [] for k in ("beetle", "none", "thin_rim", "dense", "moved")}
    yy, xx = np.mgrid[:H, :W].astype(np.float32)
    hx, hy = W / px / 2 + 0.02, H / px / 2 + 0.02
    bare = Dust(A, 1, (0, 0, 1, 1), 1)

    def ask(D, B, Q, seen=None, f=None):
        seen = seen or D.seen(B, Q)
        f = G.lay(seen) if f is None else f
        g = f.max(2).astype(np.float32)
        Z = cv2.GaussianBlur(g, (0, 0), 2.5)
        gx, gy = cv2.Sobel(Z, cv2.CV_32F, 1, 0), cv2.Sobel(Z, cv2.CV_32F, 0, 1)
        inside = where[0]
        rim, nx, ny = where[1:]
        c = in_out(seen[0], inside)
        return [
            float((gx * nx + gy * ny)[rim].mean()),
            float(np.hypot(gx, gy)[rim].mean()),
            c[0],
            c[1],
            float(g[inside > 0.5].mean() - g[inside < 0.5].mean()),
            float((cv2.Canny(f, 60, 160) > 0)[rim].mean()),
        ]

    def in_out(
        p, inside
    ):  # grains to an area inside less outside, and in a rim of 6 pixels less outside
        q = np.floor(p * px + [W / 2, H / 2]).astype(int)
        ok = (q >= 0).all(1) & (q[:, 0] < W) & (q[:, 1] < H)
        h = np.zeros((H, W))
        np.add.at(h, (q[ok, 1], q[ok, 0]), 1)
        return h[inside > 0.5].mean() / h[inside < 0.5].mean(), h[band].mean() / h[inside < 0.5].mean()

    for i in range(n):
        s = r.uniform(0.5, 20)
        w = [0, 0, r.uniform(-0.4, 0.4), 0.06, r.uniform(0, TAU)]
        B = bodyat(s, w)
        w[0], w[1] = r.uniform(-0.05, 0.05) - B[0], r.uniform(-0.05, 0.05) - B[1]
        B, Q = pose(P, s, w)
        c, si = math.cos(B[2]), math.sin(B[2])
        x, y = (xx + 0.5 - W / 2) / px - B[0], (yy + 0.5 - H / 2) / px - B[1]
        q = np.stack([(c * x + si * y).ravel(), (-si * x + c * y).ravel()], 1)
        ins = np.zeros(H * W, bool)
        for j in range(len(P)):
            o = P[j]["root"]
            d = q - o - Q[j][:2]
            t = -(Q[j][2] + (Q[j][3] - Q[j][2]) * np.hypot(*d.T) / P[j]["L"])
            ins |= bare.has(
                j,
                np.stack(
                    [
                        np.cos(t) * d[:, 0] - np.sin(t) * d[:, 1],
                        np.sin(t) * d[:, 0] + np.cos(t) * d[:, 1],
                    ],
                    1,
                )
                + o,
            )
        ins = ins.reshape(H, W).astype(np.float32)
        z = cv2.GaussianBlur(ins, (0, 0), 1.5)
        nx, ny = cv2.Sobel(z, cv2.CV_32F, 1, 0), cv2.Sobel(z, cv2.CV_32F, 0, 1)
        m = np.hypot(nx, ny) + 1e-6
        rim = m > 0.4 * m.max()
        where = ins, rim, nx / m, ny / m
        band = cv2.dilate(ins, np.ones((13, 13))) - ins > 0.5
        D = Dust(A, GRAINS, (-hx, -hy, hx, hy), 160, 1000 + i)
        sn = D.seen(B, Q)
        f = G.lay(sn)
        rows["beetle"].append(ask(D, B, Q, sn, f))
        N = Dust(A, GRAINS, (-hx, -hy, hx, hy), 160, 5000 + i, animal=False)
        rows["none"].append(ask(N, B, Q))
        # controls: grains of the ground kept 3 pixels off the outline; a tenth of the ground.s grains taken away; the next moment taken away
        g = np.floor(sn[0] * px + [W / 2, H / 2]).astype(int)
        near = cv2.dilate(ins, np.ones((7, 7))) > 0.5
        ok = (g >= 0).all(1) & (g[:, 0] < W) & (g[:, 1] < H)
        bad = np.zeros(len(g), bool)
        bad[ok] = near[g[ok, 1], g[ok, 0]]
        k = ~(bad & (sn[3] < 0))
        rows["thin_rim"].append(ask(D, B, Q, tuple(v[k] for v in sn)))
        k = (sn[3] < 0) & (r.random(len(g)) < 0.1)
        rows["dense"].append(ask(D, B, Q, tuple(v[~k] for v in sn)))
        if i < 40:
            B2, Q2 = pose(P, s + 1 / 15, w)
            d = abs(G.lay(D.seen(B2, Q2)).astype(int) - f).max(2).astype(np.uint8)
            rows["moved"].append(float(d[ins > 0.5].mean() / max(1e-9, d[ins < 0.5].mean())))
    names = (
        "edge_across_the_outline",
        "edge_strength",
        "grains_inside",
        "grains_in_the_rim",
        "light_inside",
        "edge_finder",
    )
    for k in ("beetle", "thin_rim", "dense"):
        R["told_from_dust_" + k] = {
            m: round(max(v := auc(np.array(rows[k])[:, i], np.array(rows["none"])[:, i]), 1 - v), 3)
            for i, m in enumerate(names)
        }
    a = np.array(rows["beetle"])
    R["grains_inside_to_outside"] = [
        round(float(a[:, 2].mean()), 4),
        round(float(a[:, 2].std() / n**0.5), 4),
    ]
    R["grains_in_rim_to_outside"] = [
        round(float(a[:, 3].mean()), 4),
        round(float(a[:, 3].std() / n**0.5), 4),
    ]
    R["frames"] = n
    R["chance_goes_up_to"] = round(0.5 + 1.96 * (1 / 6 / n) ** 0.5, 3)
    R["change_inside_to_outside_after_a_fifteenth"] = round(float(np.median(rows["moved"])), 1)
    print(json.dumps(R))
    return R


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--master", required=True)
    p.add_argument("--outline")
    p.add_argument("--turn", type=int, default=0)
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="only-moving")
    p.add_argument("--what", default="page,check")
    o = p.parse_args()
    what = o.what.split(",")
    A, S = animal(o.master, o.outline, o.turn)
    d = Path(o.out)
    d.mkdir(parents=True, exist_ok=True)
    files, R = [], {}
    if "page" in what:
        files += page(A, S, d / f"{o.name}.html")
    if "seen" in what:
        files += seen(A, S, d / f"{o.name}-seen.jpg")
    if "film" in what:
        files += film(A, S, d / f"{o.name}.mp4")
    if "check" in what:
        R = check(A, S)
    mj = d / "made.json"
    old = (
        json.loads(mj.read_text()) if mj.exists() else dict(files=[], numbers={})
    )  # a second call adds to it
    limbs = [l["kind"] for l in A["parts"]]
    made = dict(
        files=sorted({*old["files"], *(f.name for f in files)}),
        marks=MARK,
        numbers=dict(
            old["numbers"], legs=limbs.count("leg"), feelers=limbs.count("feeler"), sparks=len(S), **R
        ),
    )
    mj.write_text(json.dumps(made, indent=1) + "\n", encoding="utf-8", newline="\n")

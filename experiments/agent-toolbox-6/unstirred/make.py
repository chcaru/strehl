"""The beetle, unstirred: a page to stir the animal in, a film of it stirring itself, a large still.

python make.py --master finished.tiff [--outline outline.png] [--turn 0] --out folder [--name unstirred]

--master: tiff, npy, png or jpg, display RGB, the animal cut out on a true black ground. --outline: white where
the animal is, any size, the same framing. --turn: quarter turns to the left that stand the file upright.
--what page,check,film,still: what to make, the first two unless told. --plain: never the graphics card (the film
then takes about an hour, the still some minutes). The film asks for the ffmpeg program; without it, frames.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import argparse, base64, io, json, math, shutil, subprocess, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
from syrup import Dish, TIP, ring, show, to_linear

cv2.setNumThreads(4)
Image.MAX_IMAGE_PIXELS = None
TAU = 2 * math.pi
MARK = "photograph captured, syrup computed"
# the stirring it does by itself, in sizes of the body from its middle: across, down, finger's distance, turns
PLAY = [(0, 0, 1.3, 1.25), (-0.5, 0, 1.05, 1.25), (0.45, 0.1, 0.85, 1.0)]
START, STIR, HOLD, BACK, REST = 1.3, (3.3, 3.1, 2.8), 1.5, (2.0, 2.0, 2.2), 1.6  # seconds of the film
SLOW = 1.5  # the page plays this much slower than the film


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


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


class Animal:
    """The picture cut to the animal, its frame, and its body: what is left when legs and feelers are worn away."""

    def __init__(s, master, outline=None, turn=0, card=None):
        a = read(master)
        if a.ndim != 3 or a.shape[2] < 3:
            lacks("a finished picture in colour")
        a = np.rot90(a[..., :3], turn)
        h, w = a.shape[:2]
        k = max(1, h // 2100)
        top = np.iinfo(a.dtype).max if a.dtype.kind == "u" else 1
        q = np.asarray(a[::k, ::k]).max(2).astype(np.float32) / top
        rim = np.concatenate([q[:9].ravel(), q[-9:].ravel(), q[:, :9].ravel(), q[:, -9:].ravel()])
        cut = None
        if outline:
            m = np.asarray(read(outline))
            m = np.rot90(m if m.ndim == 2 else m[..., 0], turn)
            m = m > 0.5 * m.max()
        else:
            m = (
                cv2.morphologyEx((q > 0.04).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
                > 0
            )
        if np.median(rim) > 0.012:
            if not outline:
                lacks("the animal cut out on a true black ground, or an outline of it")
            cut = cv2.GaussianBlur(cv2.dilate(m.astype(np.float32), np.ones((5, 5))), (0, 0), 1.5)
        if not 0.02 < m.mean() < 0.9:
            lacks("one animal with black all round it")
        f = h / m.shape[0]
        ys, xs = np.where(m)
        y0, y1, x0, x1 = *np.percentile(ys, [0.01, 99.99]), *np.percentile(xs, [0.01, 99.99])
        H, mid = y1 - y0, (x0 + x1) / 2
        r = int(0.05 * H)
        body = cv2.morphologyEx(
            np.pad(m.astype(np.uint8), r), cv2.MORPH_CLOSE, np.ones((r // 4 | 1,) * 2, np.uint8)
        )
        body = cv2.morphologyEx(
            body, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
        )[r:-r, r:-r]
        if not body.any():
            body = m
        by, bx = np.where(body)
        cy, cx = by.mean(), bx.mean()
        s.size = float(np.sqrt(((bx - cx) ** 2 + (by - cy) ** 2).mean()) / H)
        s.heart = [float((cx - mid) / H), float((cy - y0) / H - 0.5)]
        s.half = float((x1 - x0) / H / 2)
        s.law = 0.53 * s.size
        g = int(0.03 * H * f)
        ya, xa = max(0, int(y0 * f) - g), max(0, int(x0 * f) - g)
        pic = a[ya : int(y1 * f) + g, xa : int(x1 * f) + g]
        lin = np.zeros(pic.shape[:2] + (3,), np.uint16)
        lut = (
            (to_linear(np.linspace(0, 1, 65536)) * 65535 + 0.5).astype(np.uint16)
            if a.dtype == np.uint16
            else None
        )
        for y in range(
            1, pic.shape[0] - 1, 256
        ):  # strips, from the disk; a black line stays at the rim
            z = min(pic.shape[0] - 1, y + 256)
            c = np.asarray(pic[y:z, 1:-1])
            c = lut[c] if lut is not None else (to_linear(c / top) * 65535 + 0.5).astype(np.uint16)
            if cut is not None:
                yy, xx = np.mgrid[y + ya : z + ya, xa + 1 : xa + pic.shape[1] - 1].astype(np.float32)
                c = (c * np.clip(cv2.remap(cut, xx / f, yy / f, 1), 0, 1)[..., None]).astype(np.uint16)
            lin[y:z, 1:-1] = c
        t, s.play = START, []
        for (x, y, d, n), dt in zip(PLAY, STIR):
            s.play.append(
                dict(
                    x=s.heart[0] + x * s.size,
                    y=s.heart[1] + y * s.size,
                    a=d * s.size,
                    turn=n,
                    t0=t,
                    t1=t + dt,
                )
            )
            t += dt
        s.full = t
        t += HOLD
        for p, dt in zip(s.play[::-1], BACK):
            p["u0"], p["u1"] = t, t + dt
            t += dt
        s.end = t + REST
        s.dish = Dish(lin, y0 * f - ya, H * f, mid * f - xa, card)
        lit = to_linear(
            s.dish.draw(500, 500, s.stirs(s.full), zoom=1.6, ss=2).max(2) / 255
        )  # where the threads lie

        def span(v):
            c = np.cumsum(v) / v.sum()
            return [float(np.interp(q, c, np.arange(500)) / 500 * 1.6 - 0.8) for q in (0.006, 0.994)]

        (xa, xb), (ya, yb) = span(lit.sum(0)), span(lit.sum(1))
        s.home = [0, 0, s.half * 1.06, 0.53]
        s.fit = [
            (xa + xb) / 2,
            (ya + yb) / 2,
            max(s.half, (xb - xa) / 2) * 1.05,
            max(0.5, (yb - ya) / 2) * 1.04,
        ]

    def amounts(s, t):
        return [
            TAU
            * p["turn"]
            * (ease((t - p["t0"]) / (p["t1"] - p["t0"])) - ease((t - p["u0"]) / (p["u1"] - p["u0"])))
            for p in s.play
        ]

    def stirs(s, t):
        return [(p["x"], p["y"], ring(p["a"], s.law) * A) for p, A in zip(s.play, s.amounts(t)) if A]

    def view(s, t, ratio):
        l = ease((t - START) / (s.full - START)) - ease((t - s.full - HOLD) / sum(BACK))
        one = lambda f: max(2 * f[3], 2 * f[2] / ratio)
        a, b = one(s.home), max(one(s.home), one(s.fit))
        return a + (b - a) * l, s.fit[0] * l, s.fit[1] * l


def ease(u, e=0.3):
    u = min(1, max(0, u))
    return (u * u / 2 / e if u < e else 1 - e - (1 - u) ** 2 / 2 / e if u > 1 - e else u - e / 2) / (
        1 - e
    )


def page(s, out, limit=5.9e6):
    a = s.dish.pyr[0]
    h, w = a.shape[:2]
    hh = min(4096, h)
    k = hh / h
    ww = round(w * k)
    small = show(cv2.resize(a, (ww, hh), interpolation=cv2.INTER_AREA))
    im = Image.fromarray(small)  # smaller in linear light
    for q in range(96, 40, -4):
        b = io.BytesIO()
        im.save(b, "WEBP", quality=q, method=5)
        if b.tell() * 4 / 3 < limit - 40000:
            break
    K = dict(
        w=ww,
        h=hh,
        top=s.dish.top * k,
        H=s.dish.H * k,
        midx=s.dish.midx * k,
        heart=s.heart,
        s=s.size,
        law=s.law,
        tip=TIP,
        play=s.play,
        home=s.home,
        fit=s.fit,
        end=s.end,
        slow=SLOW,
    )
    html = (
        (Path(__file__).parent / "page.html")
        .read_text(encoding="utf-8")
        .replace("/*CONFIG*/null", json.dumps(K))
        .replace("/*MARK*/", MARK)
    )
    html = html.replace(
        "/*PICTURE*/", "data:image/webp;base64," + base64.b64encode(b.getvalue()).decode()
    )
    out.write_text(html, encoding="utf-8", newline="\n")
    print(out.name, ww, hh, "quality", q, round(out.stat().st_size / 1e6, 2), "MB")
    return [out]


def marked(f):
    k = f.shape[0] / 1350
    w = f.shape[1]
    y = round(f.shape[0] - 26 * k)
    im = Image.fromarray(f[y:])
    ImageDraw.Draw(im).text(
        (18 * k, 2 * k),
        " ".join(MARK.upper()).replace("   ", "  "),
        fill=(74, 74, 74),
        font=ImageFont.load_default(8.5 * k),
    )
    f[y:] = np.asarray(im)
    return f


def film(s, out, W=1080, H=1350, fps=30, crf=16, limit=6e6):
    ss = 5 if s.dish.card else 3
    n = round(s.end * fps)
    p = None
    if shutil.which("ffmpeg"):
        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(fps),
            "-i",
            "-",
            "-vf",
            "scale=out_color_matrix=bt709:out_range=tv",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-crf",
            str(crf),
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
            str(out.with_name(out.stem + "-large.mp4")),
        ]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    else:
        out = out.with_suffix("")
        out.mkdir(exist_ok=True)
    keep = set(np.linspace(START * fps + 14, (s.end - 0.8 * REST) * fps, 8).astype(int))
    sheet = []
    for i in range(n):
        z, cx, cy = s.view(i / fps, W / H)
        f = marked(s.dish.draw(W, H, s.stirs(i / fps), z, cx, cy, ss=ss))
        if p:
            p.stdin.write(f.tobytes())
        else:
            Image.fromarray(f).save(out / f"{i:04d}.png")
        if i in keep:
            sheet.append(cv2.resize(f, (W // 2, H // 2), interpolation=cv2.INTER_AREA))
    if p:
        p.stdin.close()
        assert p.wait() == 0
        big = out.with_name(out.stem + "-large.mp4")
        for c in range(20, 34):  # the one that is sent: under the limit
            subprocess.run(
                [
                    "ffmpeg",
                    "-y",
                    "-loglevel",
                    "error",
                    "-i",
                    str(big),
                    *cmd[cmd.index("-c:v") : cmd.index("-crf") + 1],
                    str(c),
                    *cmd[cmd.index("-crf") + 2 : -1],
                    str(out),
                ],
                check=True,
            )
            if out.stat().st_size < limit:
                break
    fr = out.with_name(out.stem + "-frames.jpg")
    Image.fromarray(np.vstack([np.hstack(sheet[:4]), np.hstack(sheet[4:8])])).save(fr, quality=90)
    print(out.name, n, "frames", round(s.end, 1), "s", round(out.stat().st_size / 1e6, 2), "MB")
    return [out, fr] + ([big] if p else [])


def still(s, out, W=6000, H=7500):
    z, cx, cy = s.view(s.full + 0.1, W / H)
    im = Image.fromarray(
        marked(s.dish.draw(W, H, s.stirs(s.full + 0.1), z, cx, cy, ss=7 if s.dish.card else 4))
    )
    big = out.with_name(out.stem + "-large.jpg")
    im.save(big, quality=93, subsampling=0)
    im.resize((W * 2 // 5, H * 2 // 5), Image.LANCZOS).save(out, quality=92, subsampling=0)
    print(big.name, W, H, round(big.stat().st_size / 1e6, 1), "MB")
    return [out, big]


def check(s):
    """Stirred and stirred back against never stirred; and the same with two of them undone in the wrong order."""
    A = s.stirs(s.full)
    back = [(x, y, -p) for x, y, p in A[::-1]]
    wrong = [back[1], back[0], back[2]]
    R = {}
    f = [s.dish.draw(1200, 1500, q, 1.1, ss=3).astype(int) for q in ([], A + back, A + wrong)]
    lit = f[0].max(2) > 8
    for n, g in zip(("undone", "undone_in_the_wrong_order"), f[1:]):
        d = abs(g - f[0]).max(2)[lit]
        R[n] = dict(
            mean=round(float(d.mean()), 3),
            largest=int(d.max()),
            over_4_steps=round(float((d > 4).mean()), 5),
        )
    r = np.linspace(0.02, 0.9, 2000)
    a = s.play[0]["a"]
    ok = (abs(r - a) > TIP + 0.01) & (r > 0.05) & (r < 0.8)  # the curve in use against the law
    for n, v in (("syrup", None), ("plain_twirl", np.exp(-((r / a) ** 2)))):
        u = r * (np.interp(r, np.arange(4096) * 1.6 / 4095, FINE(a, s.law)) if v is None else v)
        du = np.gradient(u, r)
        e = np.gradient(du, r) + du / r - u / r**2 - u / s.law**2
        R["residue_of_the_law_" + n] = round(float(np.median(abs(e[ok]) / (abs(u[ok]) / s.law**2))), 4)
    print(json.dumps(R))
    return R


def FINE(a, law):
    import syrup

    old = syrup.N, syrup.STEP
    syrup.N, syrup.STEP = 4096, 4095 / 1.6
    try:
        return ring(a, law)
    finally:
        syrup.N, syrup.STEP = old


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--master", required=True)
    p.add_argument("--outline")
    p.add_argument("--turn", type=int, default=0)
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="unstirred")
    p.add_argument("--plain", action="store_true")
    p.add_argument("--what", default="page,check")
    o = p.parse_args()
    what = o.what.split(",")
    card = None
    if {"film", "still"} & set(what) and not o.plain:
        try:
            import torch

            card = torch if torch.cuda.is_available() else None
        except ImportError:
            pass
        if card:
            card.cuda.set_per_process_memory_fraction(0.1)
    s = Animal(o.master, o.outline, o.turn, card)
    d = Path(o.out)
    d.mkdir(parents=True, exist_ok=True)
    files, R = [], {}
    for w, f, e in (("page", page, "html"), ("film", film, "mp4"), ("still", still, "jpg")):
        if w in what:
            files += f(s, d / f"{o.name}.{e}")
    if "check" in what:
        R = check(s)
    old = (
        json.loads((d / "made.json").read_text())
        if (d / "made.json").exists()
        else dict(files=[], numbers={})
    )  # a second call adds to it
    made = dict(
        files=sorted({*old["files"], *(f.name for f in files)}),
        marks=MARK,
        numbers=dict(
            old["numbers"],
            body_middle=s.heart,
            body_size=s.size,
            seconds=s.end,
            view_when_stirred=s.fit,
            **R,
        ),
    )
    (d / "made.json").write_text(json.dumps(made, indent=1) + "\n", encoding="utf-8", newline="\n")

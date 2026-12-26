"""Any crumb of it: a page with a dark plate of dust. Light on any crumb of it shows the whole animal.

python make.py --master finished.tiff [--outline outline.png] [--turn 0] --out folder [--name crumb]

--master: tiff, npy, png or jpg, display RGB, the animal on a true black ground. --outline: white where the animal
is, any size, the same framing; needed when the ground is not black. --turn: quarter turns to the left that stand
the file upright. --no-check: leave out the proof in numbers (it takes some seconds).
Writes <name>.html, which needs no second file, and made.json. The film is made from the page by film.py.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import argparse, base64, io, json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image

cv2.setNumThreads(4)
Image.MAX_IMAGE_PIXELS = None
MARK = "photograph captured, hologram computed"
TALL, LIMIT = 2900, 5.8e6  # rows of the picture inside the page at most; bytes of the page at most
CRUMB = 0.047  # radius of the smallest coin, in lengths of the plate; the same number as in page.html


def lacks(what):
    print("LACKS: it needs " + what)
    sys.exit(3)


def to_linear(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def to_display(v):
    return np.where(v <= 0.0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - 0.055)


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
    """The picture cut to the animal, light added up in linear light; float32 RGB, linear, with a thin black rim."""
    a = read(master)
    if a.ndim != 3 or a.shape[2] < 3:
        lacks("a finished picture in colour")
    a = np.rot90(a[..., :3], turn)
    h, w = a.shape[:2]
    k = max(1, h // 2000)
    top = np.iinfo(a.dtype).max if a.dtype.kind == "u" else 1
    q = np.asarray(a[::k, ::k]).max(2).astype(np.float32) / top
    rim = np.concatenate([q[:9].ravel(), q[-9:].ravel(), q[:, :9].ravel(), q[:, -9:].ravel()])
    cut = None
    if outline:
        m = np.asarray(read(outline))
        m = np.rot90(m if m.ndim == 2 else m[..., 0], turn)
        m = m > 0.5 * m.max()
    else:
        m = cv2.morphologyEx((q > 0.04).astype(np.uint8), cv2.MORPH_OPEN, np.ones((3, 3), np.uint8)) > 0
    if np.median(rim) > 0.012:
        if not outline:
            lacks("the animal cut out on a true black ground, or an outline of it")
        cut = cv2.GaussianBlur(cv2.dilate(m.astype(np.float32), np.ones((5, 5))), (0, 0), 1.5)
    if not 0.01 < m.mean() < 0.92:
        lacks("one animal with black all round it")
    if np.concatenate([m[0], m[-1], m[:, 0], m[:, -1]]).any():
        print("The frame cuts this animal: the picture in the air will end there in a straight edge.")
    f = h / m.shape[0]
    ys, xs = np.where(m)
    g = int(0.006 * h)
    y0, y1 = max(0, int(ys.min() * f) - g), min(h, int(ys.max() * f + f) + g)
    x0, x1 = max(0, int(xs.min() * f) - g), min(w, int(xs.max() * f + f) + g)
    n = max(1, -(-(y1 - y0) // TALL), -(-(x1 - x0) // TALL))
    H, W = (y1 - y0) // n, (x1 - x0) // n
    lut = to_linear(np.linspace(0, 1, 65536)).astype(np.float32) if a.dtype == np.uint16 else None
    out = np.zeros((H, W, 3), np.float32)
    for r in range(0, H, 64):  # strips, from the disk
        e = min(H, r + 64)
        c = np.asarray(a[y0 + r * n : y0 + e * n, x0 : x0 + W * n])
        c = lut[c] if lut is not None else to_linear(c.astype(np.float32) / top)
        if cut is not None:
            yy, xx = np.mgrid[y0 + r * n : y0 + e * n, x0 : x0 + W * n].astype(np.float32)
            c = c * np.clip(cv2.remap(cut, xx / f, yy / f, 1), 0, 1)[..., None]
        out[r:e] = c.reshape(e - r, n, W, n, 3).mean((1, 3))
    out[[0, -1]] = 0
    out[:, [0, -1]] = 0
    return out


def page(lin, out):
    im = Image.fromarray((np.clip(to_display(lin), 0, 1) * 255 + 0.5).astype(np.uint8))
    html = (Path(__file__).parent / "page.html").read_text(encoding="utf-8")
    for q in range(94, 60, -2):  # full colour at every pixel, so JPEG 4:4:4
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q, subsampling=0, optimize=True)
        if b.tell() * 4 / 3 + len(html) < LIMIT:
            break
    html = html.replace(
        "/*CONFIG*/null", json.dumps(dict(w=im.width, h=im.height, mean=float(lin.mean())))
    )
    html = html.replace("/*MARK*/", MARK).replace(
        "/*PICTURE*/", "data:image/jpeg;base64," + base64.b64encode(b.getvalue()).decode()
    )
    out.write_text(html, encoding="utf-8", newline="\n")
    print(out.name, im.size, "quality", q, round(out.stat().st_size / 1e6, 2), "MB")
    return q


def check(lin, N=1024):
    """One plate, taken by itself: does a crumb of it hold the whole, does it show anything, is the formula right?"""
    f = 0.93 * N / max(lin.shape)
    s = cv2.resize(lin, None, fx=f, fy=f, interpolation=cv2.INTER_AREA).mean(2)
    I = np.zeros((N, N), np.float32)
    y, x = (N - s.shape[0]) // 2, (N - s.shape[1]) // 2
    I[y : y + s.shape[0], x : x + s.shape[1]] = s
    rng = np.random.default_rng(1)
    A = np.sqrt(I)
    F = lambda z: np.fft.fftshift(np.fft.fft2(z, norm="ortho"))
    G = lambda z: np.fft.ifft2(np.fft.ifftshift(z), norm="ortho")
    dust = F(A * np.exp(2j * np.pi * rng.random((N, N))))
    bare = F(A)
    Y, X = (np.mgrid[:N, :N] - N // 2) / N
    coin = lambda r, a, b: (X - a) ** 2 + (Y - b) ** 2 < r * r
    seen = lambda P, w: abs(G(P * w)) ** 2 / w.mean()
    soft = lambda v: cv2.GaussianBlur(v.astype(np.float32), (0, 0), 9)
    alike = lambda a, b: float(np.corrcoef(a.ravel(), b.ravel())[0, 1])

    def mean_of_all(r):
        t = np.hypot(X, Y) / (2 * r)
        u = np.minimum(t, 1)
        return G(F(I) * 2 / np.pi * (np.arccos(u) - u * np.sqrt(1 - u * u))).real

    spots = [(a, b) for a in (-0.3, 0, 0.3) for b in (-0.4, -0.1, 0.25)]
    R = {}
    body = cv2.erode((soft(I) > 0.15 * soft(I).max()).astype(np.uint8), np.ones((9, 9))) > 0
    still = soft(soft(I))[body]
    one, non = (
        [
            (
                alike(soft(soft(seen(P, coin(CRUMB, *p))))[body], still),
                float((abs(P) ** 2)[coin(CRUMB, *p)].mean() / I.mean()),
            )
            for p in spots
            if p[0]
        ]
        for P in (dust, bare)
    )
    R["crumb_against_the_photograph"] = dict(
        places=len(one),
        lowest_likeness=round(min(v[0] for v in one), 3),
        control_no_dust_highest=round(max(v[0] for v in non), 3),
        least_light=round(min(v[1] for v in one), 3),
        control_no_dust_most_light=round(max(v[1] for v in non), 3),
    )
    want, wrong, acc = mean_of_all(CRUMB), mean_of_all(CRUMB * 1.6), 0
    R["grain_left"] = {}
    size = float(np.sqrt((want**2).mean()))
    for i in range(1, 257):
        acc = acc + seen(dust, coin(CRUMB, *(rng.random(2) * 0.84 - 0.42)))
        if i in (1, 16, 256):
            R["grain_left"][str(i)] = round(float(np.sqrt(((acc / i - want) ** 2).mean())) / size, 3)
    R["grain_left"]["256_control_wrong_size"] = round(
        float(np.sqrt(((acc / 256 - wrong) ** 2).mean())) / size, 3
    )
    R["whole_plate_against_the_photograph"] = float(abs(abs(G(dust)) ** 2 - I).max())
    block = lambda v: v.reshape(32, N // 32, 32, N // 32).mean((1, 3))
    D, E = block(abs(dust) ** 2), block(abs(bare) ** 2)
    R["trace_in_the_dust"] = dict(
        likeness=round(alike(D, block(I)), 3),
        chance=round(1 / 32, 3),
        unevenness=round(float(D.std() / D.mean()), 3),
        control_no_dust_unevenness=round(float(E.std() / E.mean()), 1),
    )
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
    p.add_argument("--name", default="crumb")
    p.add_argument("--no-check", action="store_true")
    o = p.parse_args()
    lin = animal(o.master, o.outline, o.turn)
    d = Path(o.out)
    d.mkdir(parents=True, exist_ok=True)
    f = d / f"{o.name}.html"
    q = page(lin, f)
    numbers = dict(picture=[lin.shape[1], lin.shape[0]], quality=q)
    if not o.no_check:
        numbers.update(check(lin))
    (d / "made.json").write_text(
        json.dumps(dict(files=[f.name], marks=MARK, numbers=numbers), indent=1) + "\n",
        encoding="utf-8",
        newline="\n",
    )

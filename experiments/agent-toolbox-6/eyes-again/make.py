"""It has eyes again: a page on which the dark spot of a living insect's eye looks at whoever comes near.

python make.py --master finished.tiff --places places.json [--depth depth.tiff] [--turn 0] --out folder

--master: tiff, npy, png or jpg, display RGB, the animal on a true black ground, at full size: the facets have to
be there, four or five pixels each. --places: {"left_eye": [x, y], "right_eye": [x, y]}, any point inside each eye,
in pixels of the upright master; one eye is enough. --depth: one plane number a pixel, any size, laid over the
master by its shape, larger is nearer (--depth-down when smaller is nearer). --turn: quarter turns to the left that
stand the files upright. The page needs a pale eye: on a dark one the dark spot cannot be seen.

It writes the page, made.json, and net.json with the nets it found: --net net.json builds the page again in seconds.
"""

import os

for k in ("OPENBLAS", "OMP", "MKL", "NUMEXPR"):
    os.environ.setdefault(k + "_NUM_THREADS", "4")
import argparse, base64, io, json, sys
from pathlib import Path
import cv2, numpy as np
from PIL import Image
import facets as F

cv2.setNumThreads(4)
Image.MAX_IMAGE_PIXELS = None
MARK = "photograph captured. dark spot, and lines between facets, computed"
GUESS = "photograph captured, dark spot a guess"  # when the net does no better than luck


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


def cut(a, y0, y1, x0, x1, top):
    """A piece of the picture, 0 to 1; black where the picture ends."""
    out = np.zeros((y1 - y0, x1 - x0, 3), np.float32)
    h, w = a.shape[:2]
    ya, yb, xa, xb = max(0, y0), min(h, y1), max(0, x0), min(w, x1)
    out[ya - y0 : yb - y0, xa - x0 : xb - x0] = np.asarray(a[ya:yb, xa:xb, :3]).astype(np.float32) / top
    return out


def url(im, kind, **k):
    b = io.BytesIO()
    im.save(b, kind, **k)
    return f"data:image/{kind.lower()};base64," + base64.b64encode(b.getvalue()).decode()


class Eye:
    def __init__(s, name, a, x, y, depth, top):
        s.name = name
        q = int(0.05 * max(a.shape[:2]))
        x, y = int(x), int(y)
        c = cut(a, y - q, y + q, x - q, x + q, top)
        g = F.find(c, q, q)
        s.ok = g is not None
        if not s.ok:
            return
        ys, xs = np.where(g)
        m = 24
        b = (slice(max(0, ys.min() - m), ys.max() + m), slice(max(0, xs.min() - m), xs.max() + m))
        c, g = c[b], np.ascontiguousarray(g[b])
        s.y, s.x = int(y - q + b[0].start), int(x - q + b[1].start)
        s.c, s.g = c, g
        D = None
        if depth is not None:
            f, h = a.shape[0] / depth.shape[0], a.shape[1] / depth.shape[1]
            yy, xx = np.mgrid[: g.shape[0], : g.shape[1]].astype(np.float32)
            y0, x0 = max(0, int(s.y / f) - 2), max(0, int(s.x / h) - 2)
            part = np.asarray(
                depth[y0 : int((s.y + g.shape[0]) / f) + 3, x0 : int((s.x + g.shape[1]) / h) + 3]
            ).astype(np.float32)
            D = cv2.remap(
                part,
                (xx + s.x + 0.5) / h - 0.5 - x0,
                (yy + s.y + 0.5) / f - 0.5 - y0,
                cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
        s.dome = F.Dome(c, g, D)
        s.skin = F.Skin(c, g)

    def cover(s):
        """The eye to its very edge: the outline, let out over what has the eye's own colour."""
        lab = cv2.cvtColor(cv2.GaussianBlur(s.c, (0, 0), 1.2), cv2.COLOR_RGB2LAB)
        v = lab[s.g > 0]
        mu = np.median(v, 0)
        hue = lab[..., 1:] / (lab[..., :1] + 4)
        hm = np.median(hue[s.g > 0], 0)
        like = (lab[..., 0] > 0.3 * mu[0]) & (
            np.hypot(*(hue - hm).transpose(2, 0, 1)) < 0.5 * np.hypot(*hm)
        )
        near = cv2.dilate(s.g, cv2.getStructuringElement(2, (37, 37))) > 0
        n, L = cv2.connectedComponents((like & near | (s.g > 0)).astype(np.uint8))
        k = np.bincount(L[s.g > 0], minlength=n).argmax()
        m = (
            cv2.morphologyEx(
                (L == k).astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(2, (17, 17))
            )
            | s.g
        )
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(2, (21, 21)))
        return cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.3)


def outline(m):
    cs, _ = cv2.findContours(m.astype(np.uint8), 0, cv2.CHAIN_APPROX_NONE)
    h = cv2.convexHull(cv2.approxPolyDP(max(cs, key=cv2.contourArea), 1.2, True))[:, 0].astype(float)
    n = np.roll(h, -1, 0)
    return h if (h[:, 0] * n[:, 1] - n[:, 0] * h[:, 1]).sum() > 0 else h[::-1]


def page(a, top, eyes, spots, mark, out, limit=5.8e6):
    lead = max(eyes, key=lambda e: e.g.sum())
    at = np.array([[e.x, e.y] + np.argwhere(e.g).mean(0)[::-1] for e in eyes])
    R = np.array([np.sqrt(e.g.sum() / np.pi) for e in eyes])
    r = R.max()
    lamps = (
        at
        if len(eyes) > 1
        else np.array(
            [
                at[0],
                *[p for n, p in spots.items() if n != eyes[0].name and n in ("left_eye", "right_eye")],
            ],
            float,
        )
    )
    mid = lamps.mean(0)
    span = np.ptp(lamps[:, 0]) + 2 * r if len(lamps) > 1 else 5.2 * r
    head = mid.copy()
    if len(lamps) < 2:
        head[0] += (
            np.sign(a.shape[1] / 2 - mid[0]) * 1.4 * r
        )  # one eye: the rest of the head lies towards the middle
    x0, x1 = int(head[0] - 1.18 * span), int(head[0] + 1.18 * span)
    y0, y1 = int(head[1] - 0.8 * span), int(head[1] + 1.35 * span)
    x0, x1, y0, y1 = max(0, x0), min(a.shape[1], x1), max(0, y0), min(a.shape[0], y1)
    pic = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for y in range(y0, y1, 256):
        pic[y - y0 : min(y + 256, y1) - y0] = (
            cut(a, y, min(y + 256, y1), x0, x1, top) * 255 + 0.5
        ).astype(np.uint8)
    im = Image.fromarray(pic)
    E = []
    for e in eyes:
        d, n = e.dome, e.net
        C, S = np.cos(d.t[4]), np.sin(d.t[4])
        Q = np.array([[C, S], [-S, C]]) * np.exp(-d.t[2:4])[:, None]
        M = Q.T @ Q
        o = np.array([e.x - x0, e.y - y0])
        m = e.cover()
        h, w = m.shape
        f = 5
        E.append(
            dict(
                name=e.name,
                box=[*map(float, o + 0.0), w, h],
                mask=url(Image.fromarray((m * 255 + 0.5).astype(np.uint8)), "PNG"),
                C=np.round(n.C.T.ravel(), 7).tolist(),
                org=[n.x0 + o[0] + 0.5, n.y0 + o[1] + 0.5],
                mid=(d.t[:2] + o + 0.5).tolist(),
                M=[M[0, 0], M[0, 1], M[1, 1]],
                lean=d.l.tolist(),
                high=d.bulge,
                hull=(
                    outline(cv2.erode(e.g, cv2.getStructuringElement(2, (2 * int(0.11 * r) + 1,) * 2)))
                    + o
                    + 0.5
                ).tolist(),
                at=[],
                R=float(np.sqrt(e.g.sum() / np.pi)),
            )
        )
    for e, q in zip(E, at):
        e["at"] = (q - [x0, y0] + 0.5).tolist()
    K = dict(
        w=pic.shape[1],
        h=pic.shape[0],
        n=F.count(F.DEG),
        deg=F.DEG,
        scale=F.SCALE,
        facet=lead.net.pitch,
        lead=eyes.index(lead),
        head=(head - [x0, y0]).tolist(),
        span=float(span),
        lamps=(lamps[[0, -1]] - [x0, y0] + 0.5).tolist(),
        eyes=E,
    )
    text = (
        (Path(__file__).parent / "page.html")
        .read_text(encoding="utf-8")
        .replace("/*CONFIG*/null", json.dumps(K))
        .replace("/*MARK*/", mark)
    )
    for q in range(95, 40, -3):
        u = url(im, "WEBP", quality=q, method=5)
        if len(u) + len(text) < limit:
            break
    out.write_text(text.replace("/*PICTURE*/", u), encoding="utf-8", newline="\n")
    print(
        out.name,
        pic.shape[1],
        pic.shape[0],
        "quality",
        q,
        round(out.stat().st_size / 1e6, 2),
        "MB",
        flush=True,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    p.add_argument("--master", required=True)
    p.add_argument("--places")
    p.add_argument("--depth")
    p.add_argument("--depth-down", action="store_true")
    p.add_argument("--outline", help="taken, not needed")
    p.add_argument("--turn", type=int, default=0)
    p.add_argument("--out", required=True)
    p.add_argument("--name", default="eyes-again")
    p.add_argument("--net", help="a net.json of an earlier run: skips the search and the check")
    p.add_argument("--quick", action="store_true", help="skips the check on skin without order")
    o = p.parse_args()
    a = read(o.master)
    top = np.iinfo(a.dtype).max if a.dtype.kind == "u" else 1.0
    if a.ndim != 3:
        lacks("a finished picture in colour")
    if not o.places:
        lacks('the places of the eyes: {"left_eye": [x, y], "right_eye": [x, y]}')
    a = np.rot90(a[..., :3], o.turn)
    depth = (
        None if not o.depth else np.rot90(read(o.depth).squeeze(), o.turn) * (-1 if o.depth_down else 1)
    )
    P = json.loads(Path(o.places).read_text(encoding="utf-8"))
    eyes = []
    for n in ("left_eye", "right_eye"):
        if n in P:
            e = Eye(n, a, *P[n], depth, top)
            print(
                n,
                "found" if e.ok else "not found: no pale eye with an outline of its own there",
                flush=True,
            )
            if e.ok:
                eyes.append(e)
    if not eyes:
        lacks("a pale eye with a clear outline at one of the places")
    seen = [e.skin.starts() for e in eyes]
    print("places with all three rows", [len(v) for v in seen], flush=True)
    if not any(seen):
        lacks("eyes at full size, with rows of facets that can be seen")
    px = F.settle([e.dome for e in eyes], seen)
    print(
        "pixels in a plane",
        round(px, 1),
        "lean and depth over width",
        [(e.dome.l.round(2).tolist(), round(e.dome.bulge / e.dome.R, 2)) for e in eyes],
        flush=True,
    )
    d = Path(o.out)
    d.mkdir(parents=True, exist_ok=True)
    R = {}
    if o.net:
        J = json.loads(Path(o.net).read_text())
        for e in eyes:
            v = J[e.name]
            e.net = F.Net.__new__(F.Net)
            e.net.C, e.net.x0, e.net.y0, e.net.pitch = np.array(v["C"]), v["x0"], v["y0"], v["pitch"]
            R[e.name] = v["check"]
    else:
        for e, n in zip(eyes, F.fit([e.skin for e in eyes], [e.dome for e in eyes], seen)):
            if n is None:
                lacks("eyes at full size, with rows of facets that can be seen")
            e.net = n
            flat = e.skin.judge(F.Net(e.skin, n.start, e.dome, 0.02, n.asked))
            dust = None
            if not o.quick:
                k = e.skin.dust()
                m = F.fit([k], [e.dome], [k.starts()], say=lambda *a, **k: None)[0]
                dust = m and round(m.times, 2)
            R[e.name] = dict(
                net_over_the_same_net_turned=round(n.times, 2),
                best_net_on_skin_without_order=dust,
                share_of_the_eye_above_the_control=round(n.share, 2),
                net_fitted_to_a_flat_eye=round(flat.times, 2),
                facet_px=round(n.pitch, 2),
                edge_seen=round(e.dome.edge, 2),
                edge_off_px=round(e.dome.off, 2),
            )
        (d / "net.json").write_text(
            json.dumps(
                {
                    e.name: dict(
                        C=e.net.C.tolist(), x0=e.net.x0, y0=e.net.y0, pitch=e.net.pitch, check=R[e.name]
                    )
                    for e in eyes
                }
            )
            + "\n"
        )
    sound = [
        v["net_over_the_same_net_turned"] > 1.3 * (v["best_net_on_skin_without_order"] or 1.5)
        for v in R.values()
    ]
    mark = MARK if any(sound) else GUESS
    if not all(sound):
        print("not better than luck:", [n for n, v in zip(R, sound) if not v])
    page(a, top, eyes, P, mark, d / (o.name + ".html"))
    print(json.dumps(R))
    (d / "made.json").write_text(
        json.dumps(
            dict(
                files=[o.name + ".html", "net.json"],
                marks=mark,
                numbers=dict(pixels_in_a_plane=None if np.isnan(px) else round(px, 1), **R),
            ),
            indent=1,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )

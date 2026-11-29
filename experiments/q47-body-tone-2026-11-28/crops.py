"""Matched crops and photograph statistics for survey Q47 (body tone).

Usage:
  python crops.py overview <photo.tif> <out.png>
  python crops.py stats <manifest.json> <render.log> <photo.tif> [<photo.tif> ...]
  python crops.py crop <photo.tif> <out-prefix> x,y [x,y ...]
  python crops.py region <photo.tif> x0 y0 x1 y1

Every PNG is the 16-bit sRGB photograph converted to 8 bits by one fixed rule,
round(v / 257), identical for both arms. Crops are native pixels (400 x 400, no
resampling); the overview is resized (Lanczos) to 960 px wide for orientation
only. The subject outline (manifest plan.subject, normalised to the active
area) is mapped into the output with the crop the render logs ("output domain").
"""

from __future__ import annotations

import json
import re
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

CROP = 400


def load(path: str) -> np.ndarray:
    a = tifffile.imread(path)
    assert a.dtype == np.uint16 and a.ndim == 3 and a.shape[2] == 3, (a.dtype, a.shape)
    return a


def to8(a: np.ndarray) -> np.ndarray:
    return ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)


def domain(log: str):
    """(crop x, y, w, h) and the full plane (w, h), in the output's pixels."""
    text = open(log, encoding="utf-8", errors="replace").read()
    m = re.search(r"output domain\s*:\s*compact Crop (\d+)x(\d+) from full-plane origin \((\d+), (\d+)\)[^\n]*", text)
    if not m:
        return None, text
    w, h, x, y = map(int, m.groups())
    full = re.search(r"full plane (\d+)x(\d+)", m.group(0))
    return ((x, y, w, h), tuple(map(int, full.groups())) if full else None), text


def outline(manifest: str, shape, dom) -> np.ndarray:
    rings = json.load(open(manifest))["plan"]["subject"]["rings"]
    hgt, wid = shape[:2]
    if dom is not None and dom[1] is not None:
        (cx, cy, cw, ch), (fw, fh) = dom
        sx, sy = wid / cw, hgt / ch
        mapx = lambda u: (u * fw - cx) * sx
        mapy = lambda v: (v * fh - cy) * sy
    else:
        mapx = lambda u: u * wid
        mapy = lambda v: v * hgt
    img = Image.new("L", (wid, hgt), 0)
    d = ImageDraw.Draw(img)
    for r in rings:
        d.polygon([(mapx(p[0]), mapy(p[1])) for p in r], fill=1)
    return np.asarray(img, dtype=bool)


def stats(manifest: str, log: str, photos: list[str]) -> None:
    dom, text = domain(log)
    out = {"domain": dom, "photos": {}}
    for p in photos:
        a = load(p)
        mask = outline(manifest, a.shape, dom)
        mx = a.max(axis=2).astype(np.float64) / 65535.0
        clip = (a == 65535).any(axis=2)
        r = {"size": [a.shape[1], a.shape[0]], "outline_share": float(mask.mean())}
        for name, sel in (("subject", mask), ("ground", ~mask), ("frame", np.ones_like(mask))):
            v = mx[sel]
            r[name] = {
                "median_max_channel": float(np.median(v)),
                "p90_max_channel": float(np.percentile(v, 90)),
                "p99.9_max_channel": float(np.percentile(v, 99.9)),
                "clipped_share": float(clip[sel].mean()),
                "at_or_over_0.98": float((v >= 0.98).mean()),
            }
        out["photos"][p] = r
    print(json.dumps(out, indent=2))


def region(photo: str, x0: str, y0: str, x1: str, y1: str) -> None:
    """Display statistics of one rectangle (the black ground, chosen on the overview)."""
    a = load(photo)[int(y0) : int(y1), int(x0) : int(x1)]
    mx = a.max(axis=2).astype(np.float64) / 65535.0
    print(json.dumps({
        "photo": photo,
        "rect": [int(x0), int(y0), int(x1), int(y1)],
        "median_max_channel": float(np.median(mx)),
        "p99_max_channel": float(np.percentile(mx, 99)),
        "median_8bit": float(np.median(to8(a).max(axis=2))),
    }))


def overview(photo: str, dst: str) -> None:
    a = to8(load(photo))
    img = Image.fromarray(a)
    w = 960
    img.resize((w, round(a.shape[0] * w / a.shape[1])), Image.LANCZOS).save(dst, optimize=True)


def crop(photo: str, prefix: str, origins: list[str]) -> None:
    a = to8(load(photo))
    for o in origins:
        x, y = map(int, o.split(","))
        c = a[y : y + CROP, x : x + CROP]
        assert c.shape[:2] == (CROP, CROP), (o, c.shape)
        Image.fromarray(c).save(f"{prefix}-x{x}-y{y}.png", optimize=True)


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "overview":
        overview(*args)
    elif cmd == "stats":
        stats(args[0], args[1], args[2:])
    elif cmd == "crop":
        crop(args[0], args[1], args[2:])
    elif cmd == "region":
        region(*args)
    else:
        raise SystemExit(__doc__)

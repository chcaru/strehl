"""Pictures and photograph statistics for N4 (guide tone).

  python look.py overview <photo.tif> <out.png>
  python look.py crops <out-prefix> x,y[,x,y...] <name>=<photo.tif> [<name>=<photo.tif> ...]
  python look.py diff <a-photo.tif> <b-photo.tif> <out.png>      (|b - a| in 8-bit steps, x8, resized)
  python look.py dump <debug-dir> <out-prefix>                   (correction, weight, trust, merged, matched)
  python look.py ground <photo.tif> <mask.png|auto> [...]        (8-bit statistics of the ground)

Every crop is the 16-bit sRGB photograph converted to 8 bits by round(v / 257), the same
rule for every arm; crops are native 400 x 400 pixels. Overviews and difference maps are
resized (Lanczos) to 960 px wide and are for orientation only.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import tifffile
from PIL import Image

CROP = 400


def load(path: str) -> np.ndarray:
    a = tifffile.imread(path)
    assert a.dtype == np.uint16 and a.ndim == 3 and a.shape[2] == 3, (a.dtype, a.shape)
    return a


def to8(a: np.ndarray) -> np.ndarray:
    return ((a.astype(np.uint32) + 128) // 257).astype(np.uint8)


def small(img: Image.Image, w: int = 960) -> Image.Image:
    return img.resize((w, round(img.height * w / img.width)), Image.LANCZOS)


def overview(photo: str, dst: str) -> None:
    small(Image.fromarray(to8(load(photo)))).save(dst, optimize=True)


def crops(prefix: str, origins: str, arms: list[str]) -> None:
    pts = [int(v) for v in origins.split(",")]
    for name_path in arms:
        name, path = name_path.split("=", 1)
        a = to8(load(path))
        for x, y in zip(pts[::2], pts[1::2]):
            c = a[y : y + CROP, x : x + CROP]
            assert c.shape[:2] == (CROP, CROP), (x, y, c.shape)
            Image.fromarray(c).save(f"{prefix}-x{x}-y{y}-{name}.png", optimize=True)


def diff(a: str, b: str, dst: str) -> None:
    d = np.abs(to8(load(b)).astype(np.int16) - to8(load(a)).astype(np.int16)).max(axis=2)
    print(json.dumps({"max_8bit": int(d.max()), "share_changed": float((d > 0).mean()),
                      "share_over_4": float((d > 4).mean()), "p99": float(np.percentile(d, 99))}))
    small(Image.fromarray(np.clip(d * 8, 0, 255).astype(np.uint8))).save(dst, optimize=True)


def raw(dirp: Path, name: str, w: int, h: int) -> np.ndarray:
    return np.fromfile(dirp / name, dtype="<f4").reshape(h, w)


def dump(d: str, prefix: str) -> None:
    dirp = Path(d)
    meta = json.loads((dirp / "meta.json").read_text())
    w, h = meta["width"], meta["height"]
    m = raw(dirp, "merged-1.f32", w, h)
    g = raw(dirp, "matched-1.f32", w, h)
    c = raw(dirp, "correction-1.f32", w, h)
    wt = raw(dirp, "weight.f32", w, h)
    top = np.percentile(m, 99.5)
    tone = lambda v: (np.clip(v / top, 0, 1) ** 0.4 * 255).astype(np.uint8)  # noqa: E731
    small(Image.fromarray(tone(m))).save(f"{prefix}-merged.png")
    small(Image.fromarray(tone(g))).save(f"{prefix}-matched.png")
    s = max(1.0, float(np.percentile(np.abs(c), 99.5)))
    rgb = np.zeros((h, w, 3), np.uint8)
    rgb[..., 0] = np.clip(-c / s * 255, 0, 255)  # red: the correction darkens
    rgb[..., 1] = np.clip(c / s * 255, 0, 255)   # green: it brightens
    small(Image.fromarray(rgb)).save(f"{prefix}-correction.png")
    small(Image.fromarray((np.clip(wt, 0, 1) * 255).astype(np.uint8))).save(f"{prefix}-weight.png")
    print(json.dumps({"correction_scale_dn": s, "top_dn": float(top)}))


def ground(photo: str, rect: str) -> None:
    a = to8(load(photo))
    x0, y0, x1, y1 = (int(v) for v in rect.split(","))
    r = a[y0:y1, x0:x1].max(axis=2)
    print(json.dumps({"photo": photo, "rect": [x0, y0, x1, y1], "median_8bit": float(np.median(r)),
                      "share_at_0": float((r == 0).mean()), "share_over_2": float((r > 2).mean()),
                      "p99_8bit": float(np.percentile(r, 99)), "max_8bit": int(r.max())}))


if __name__ == "__main__":
    cmd, *args = sys.argv[1:]
    if cmd == "overview":
        overview(*args)
    elif cmd == "crops":
        crops(args[0], args[1], args[2:])
    elif cmd == "diff":
        diff(*args)
    elif cmd == "dump":
        dump(*args)
    elif cmd == "ground":
        ground(*args)
    else:
        raise SystemExit(__doc__)

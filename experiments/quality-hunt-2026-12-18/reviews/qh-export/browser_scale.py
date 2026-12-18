"""Review of qh-export-04: what the browser's own reduction costs, and what a srcset fix would recover.

    python browser_scale.py <tag> <site-dir with sdr-*.avif (reproduced published files)> <out-dir>

Truth at each display width: the published large SDR file itself, decoded and reduced in linear light
(Lanczos 3). So only the browser's step and the choice of file are measured, not the site's encode.
Browser models (ARGUED: Firefox's code-space averaging is an open Mozilla bug; Chromium's Skia uses
mipmaps; the exact kernels were not measured): code-space Mitchell, and code-space mipmaps (2x2 box
levels) plus bilinear from the nearest larger level. Arms:
  today-large   the large file (3200) reduced by the browser to the display width
  medium        the medium file (1600, made by the site from the same 8-bit frame) reduced by the browser
  rung-lin      a file made at a rung just above the display width (the next rung of a denser ladder),
                from the large file reduced in linear light, 8-bit, then reduced by the browser
  exact-lin     an exact-size file reduced in linear light (the bound: no browser step)
Files are not re-encoded for rung-lin and exact-lin: this measures scaling only.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import imagecodecs
import numpy as np

sys.path.insert(0, str(Path(__file__).parent))
from rv import png16, resize, srgb_decode, srgb_encode, ssim2  # noqa: E402


def dec8(p: Path) -> np.ndarray:
    a = imagecodecs.avif_decode(p.read_bytes())
    assert a.dtype == np.uint8
    return a.astype(np.float32) / 255.0


def mip_bilinear(code: np.ndarray, size) -> np.ndarray:
    h, w = code.shape[:2]
    lvl = code
    while lvl.shape[1] // 2 >= size[0]:
        hh, ww = (lvl.shape[0] // 2) * 2, (lvl.shape[1] // 2) * 2
        l = lvl[:hh, :ww]
        lvl = 0.25 * (l[0::2, 0::2] + l[1::2, 0::2] + l[0::2, 1::2] + l[1::2, 1::2])
    return _bilinear(lvl, size)


def _bilinear(img, size):
    h, w = img.shape[:2]
    W, H = size
    xs = (np.arange(W) + 0.5) * w / W - 0.5
    ys = (np.arange(H) + 0.5) * h / H - 0.5
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1)
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1)
    x1 = np.clip(x0 + 1, 0, w - 1)
    y1 = np.clip(y0 + 1, 0, h - 1)
    fx = np.clip(xs - x0, 0, 1)[None, :, None]
    fy = np.clip(ys - y0, 0, 1)[:, None, None]
    a = img[y0][:, x0] * (1 - fx) + img[y0][:, x1] * fx
    b = img[y1][:, x0] * (1 - fx) + img[y1][:, x1] * fx
    return (a * (1 - fy) + b * fy).astype(np.float32)


def browser(code, size, model):
    if model == "lin-mitchell":
        return np.clip(srgb_encode(np.maximum(resize(srgb_decode(code).astype(np.float32), size, "mitchell"), 0)), 0, 1)
    if model == "mitchell":
        return np.clip(resize(code, size, "mitchell"), 0, 1)
    return np.clip(mip_bilinear(code, size), 0, 1)


def lin_reduce(code, size):
    return np.clip(srgb_encode(np.maximum(resize(srgb_decode(code).astype(np.float32), size, "lanczos3"), 0)), 0, 1)


def q8(x):
    return np.round(np.clip(x, 0, 1) * 255) / 255


def main():
    tag, site, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
    out.mkdir(parents=True, exist_ok=True)
    large = dec8(site / "sdr-large.avif")
    medium = dec8(site / "sdr-medium.avif")
    H, W = large.shape[:2]
    rungs = [640, 960, 1280, 1600, 2048, 2560, 3200]
    views = {"phone-lightbox": 1170, "phone-tile": 1112, "desktop-tile-1x": 1728,
             "desktop-lightbox-1x": 1500, "laptop-tile-2x": 2592}
    picks_today = {"phone-lightbox": "large", "phone-tile": "medium", "desktop-tile-1x": "large",
                   "desktop-lightbox-1x": "large", "laptop-tile-2x": "large"}
    table = {}
    for name, dw in views.items():
        size = (dw, round(H * dw / W))
        truth = lin_reduce(large, size)
        tl = srgb_decode(truth)
        subj = tl.max(axis=2) > 0.01
        tp = png16(out / f"{tag}-truth.png", truth)
        row = {"width": dw, "today_file": picks_today[name]}
        rung = min(r for r in rungs if r >= dw)
        rfile = q8(lin_reduce(large, (rung, round(H * rung / W)))) if rung < W else large
        arms = {"today": large if picks_today[name] == "large" else medium,
                "medium": medium if dw <= 1600 else None,
                f"rung{rung}-lin": rfile}
        for arm, src in arms.items():
            if src is None:
                continue
            for model in ("mitchell", "mip", "lin-mitchell"):
                d = browser(src, size, model)
                row[f"{arm}/{model}"] = {
                    "ssim2": ssim2(tp, png16(out / f"{tag}-d.png", d)),
                    "subject_light": round(float(srgb_decode(d).max(axis=2)[subj].mean() / tl.max(axis=2)[subj].mean()), 4),
                }
        ex = q8(truth)
        row["exact-lin(8bit)"] = {"ssim2": ssim2(tp, png16(out / f"{tag}-d.png", ex))}
        table[name] = row
        print(tag, name, json.dumps(row), flush=True)
    for p in out.glob(f"{tag}-*.png"):
        p.unlink()
    (out / f"{tag}-browser-scale.json").write_text(json.dumps(table, indent=1))


if __name__ == "__main__":
    main()

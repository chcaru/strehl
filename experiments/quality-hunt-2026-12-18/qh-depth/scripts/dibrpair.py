"""A stereo pair at the owner's Web size from the finished picture and a depth map (depth-image-based
rendering), with the disparity the lens's own aperture gives.

usage: python dibrpair.py <render dir> <depth source: page | stream.npz> <slope> <out prefix> [web px]

- Picture: the render's own result.tiff, reduced to the Web width (default 2546 px) by area means.
- Depth: the engine's page (cells of 8 plane px, nearest, then smoothed by one cell) or the per-pixel
  stream map (streamdepth.py; contrast >= 20 kept, the rest filled by normalised convolution with
  sigma 8 plane px, then smoothed by sigma 1.5 plane px), resized to the Web grid.
- Disparity: `slope` is the measured shift between pupil positions +-0.7 per frame of depth, in
  plane px (lftest.py); each view moves by half of it either way, scaled to Web px. Pixels are
  forward-warped with a depth test (the higher frame index is nearer and wins); holes are filled from
  the deeper neighbour along the row (here mostly the black ground).
- k0 (the zero-disparity depth) is the median depth of the subject (contrast >= 20).
Writes left, right, a parallel pair (L | R), a cross-eyed pair (R | L), the hole masks' share, and an
animated wiggle (GIF, 5 views from -0.7 to +0.7 and back).
"""
import json
import os
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def warp(img, z, s, k0):
    h, w, _ = img.shape
    out = np.zeros_like(img)
    zb = np.full((h, w), -np.inf, np.float32)
    tx = np.round(np.arange(w)[None, :] + s * (z - k0)).astype(np.int64)
    order = np.argsort(z, axis=None, kind="stable")
    yy, xx = np.unravel_index(order, z.shape)
    t = tx[yy, xx]
    ok = (t >= 0) & (t < w)
    yy, xx, t = yy[ok], xx[ok], t[ok]
    out[yy, t] = img[yy, xx]
    zb[yy, t] = z[yy, xx]
    hole = ~np.isfinite(zb)
    idx = np.arange(w)
    for y in np.where(hole.any(1))[0]:
        hr = hole[y]
        lft = np.maximum.accumulate(np.where(~hr, idx, -1))
        rgt = np.minimum.accumulate(np.where(~hr, idx, w)[::-1])[::-1]
        xs = np.where(hr)[0]
        a, b = lft[xs], rgt[xs]
        za = np.where(a >= 0, zb[y, np.clip(a, 0, w - 1)], np.inf)
        zbb = np.where(b < w, zb[y, np.clip(b, 0, w - 1)], np.inf)
        src = np.where(za <= zbb, a, b)
        good = (src >= 0) & (src < w)
        out[y, xs[good]] = out[y, src[good]]
    return out, hole


def main():
    rdir, dsrc, slope, pre = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    web = int(sys.argv[5]) if len(sys.argv) > 5 else 2546
    res = tifffile.imread(os.path.join(rdir, "result.tiff"))
    H, W = res.shape[:2]
    wh = int(round(H * web / W))
    pic = cv2.resize(res.astype(np.float32), (web, wh), interpolation=cv2.INTER_AREA)
    if dsrc == "page":
        d, c, _ = dc.depth_map(rdir)
        z = gaussian_filter(np.repeat(np.repeat(d, 8, 0), 8, 1).astype(np.float32), 8)
        con = np.repeat(np.repeat(c, 8, 0), 8, 1)
    else:
        f = np.load(dsrc)
        d, con = f["depth"], f["con"]
        wgt = (con >= 20).astype(np.float32)
        num = gaussian_filter(d * wgt, 8)
        den = gaussian_filter(wgt, 8)
        far = np.percentile(d[con >= 20], 2)
        fillv = np.where(den > 1e-3, num / np.maximum(den, 1e-6), far)
        z = gaussian_filter(np.where(con >= 20, d, fillv).astype(np.float32), 1.5)
    k0 = float(np.median(z[con >= 20]))
    zw = cv2.resize(z, (web, wh), interpolation=cv2.INTER_AREA)
    s_web = slope * (web / (W / 2.0))          # plane px -> Web px
    rep = dict(depth=dsrc, slope_plane=slope, slope_web=s_web, k0=k0, web=[web, wh])
    views = {}
    for name, u in (("left", 0.5), ("right", -0.5), ("l2", 0.25), ("r2", -0.25)):
        img, hole = warp(pic, zw, u * s_web, k0)
        views[name] = np.clip(img / 257, 0, 255).astype(np.uint8)
        rep[f"{name}_hole_share"] = float(hole.mean())
    views["centre"] = np.clip(pic / 257, 0, 255).astype(np.uint8)
    rng = (zw[cv2.resize((con >= 20).astype(np.uint8), (web, wh), interpolation=cv2.INTER_NEAREST) > 0])
    rep["disparity_web_px_p2_p98"] = [float(np.percentile((rng - k0) * s_web, 2)),
                                      float(np.percentile((rng - k0) * s_web, 98))]
    gap = np.zeros((wh, 24, 3), np.uint8)
    cv2.imwrite(f"{pre}-left.png", views["left"][..., ::-1])
    cv2.imwrite(f"{pre}-right.png", views["right"][..., ::-1])
    cv2.imwrite(f"{pre}-parallel.png", np.concatenate([views["left"], gap, views["right"]], 1)[..., ::-1])
    cv2.imwrite(f"{pre}-cross.png", np.concatenate([views["right"], gap, views["left"]], 1)[..., ::-1])
    seq = [views[k] for k in ("right", "r2", "centre", "l2", "left", "l2", "centre", "r2")]
    small = [Image.fromarray(cv2.resize(v, (web // 2, wh // 2), interpolation=cv2.INTER_AREA)) for v in seq]
    small[0].save(f"{pre}-wiggle-half.gif", save_all=True, append_images=small[1:], duration=110, loop=0)
    json.dump(rep, open(f"{pre}-report.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()

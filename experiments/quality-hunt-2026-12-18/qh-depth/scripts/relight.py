"""Directional shading from the stack's depth: normals from a depth map, a gentle relit picture.

usage: python relight.py <picture.tiff> <depth: page:<render dir> | <stream.npz>> <px per frame>
                         <alpha> <out prefix> [smooth sigma plane px] [crop x,y,size (master px)]

- Picture: a 16-bit display-encoded TIFF (the render's result.tiff or a develop of it); shading acts on
  linear light (sRGB decoded), so black stays black.
- Height: frame depth times `px per frame` (plane px of height per frame of depth: for the close-up
  15.5 um per frame over 2.64 um per plane px = 5.9; elsewhere a stated assumption), smoothed by a
  Gaussian of the given sigma (plane px). Normals by central differences.
- Shading: S = (n . l) / l_z with the light from the upper left at 45 degrees elevation (S = 1 on a
  surface facing the camera), out = in x (1 + alpha (S - 1)), clipped to 0.25 .. 2, only where the
  depth is measured (contrast >= 20, dilated 8 plane px, feathered).
Writes the full picture at Web size (2546 px) and, given a crop, a native crop: today | relit.
"""
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def lin(v):
    v = v.astype(np.float32) / 65535.0
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def enc8(l):
    l = np.clip(l, 0, 1)
    s = np.where(l <= 0.0031308, 12.92 * l, 1.055 * np.power(l, 1 / 2.4) - 0.055)
    return (s * 255 + 0.5).astype(np.uint8)


def main():
    pp, dsrc, kpf, alpha, pre = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4]), sys.argv[5]
    sm = float(sys.argv[6]) if len(sys.argv) > 6 else 2.0
    crop = [int(v) for v in sys.argv[7].split(",")] if len(sys.argv) > 7 else None
    pic = tifffile.imread(pp)
    H, W = pic.shape[:2]
    if dsrc.startswith("page:"):
        d, c, _ = dc.depth_map(dsrc[5:])
        z = np.repeat(np.repeat(d, 8, 0), 8, 1).astype(np.float32)
        con = np.repeat(np.repeat(c, 8, 0), 8, 1)
        z = gaussian_filter(z, max(sm, 4.0))
    else:
        f = np.load(dsrc)
        d, con = f["depth"], f["con"]
        wgt = (con >= 20).astype(np.float32)
        num = gaussian_filter(d * wgt, sm)
        den = gaussian_filter(wgt, sm)
        z = np.where(den > 1e-3, num / np.maximum(den, 1e-6), 0).astype(np.float32)
    hgt = z * kpf
    gy, gx = np.gradient(hgt)
    l = np.array([-1.0, -1.0, np.sqrt(2.0)])
    l /= np.linalg.norm(l)
    nz = 1.0 / np.sqrt(gx * gx + gy * gy + 1)
    S = ((-gx) * l[0] + (-gy) * l[1] + l[2]) * nz / l[2]
    m = cv2.dilate((con >= 20).astype(np.uint8), np.ones((17, 17), np.uint8)).astype(np.float32)
    m = gaussian_filter(m, 4)
    gain = np.clip(1 + alpha * (S - 1), 0.25, 2.0) * m + (1 - m)
    gain = cv2.resize(gain.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    L = lin(pic)
    out = L * gain[..., None]
    web = 2546
    wh = int(round(H * web / W))
    for name, im in (("today", L), ("relit", out)):
        small = cv2.resize(im, (web, wh), interpolation=cv2.INTER_AREA)
        cv2.imwrite(f"{pre}-{name}-web.png", enc8(small)[..., ::-1])
    if crop:
        x, y, s = crop
        pair = np.concatenate([enc8(L[y:y + s, x:x + s]), np.full((s, 6, 3), 128, np.uint8),
                               enc8(out[y:y + s, x:x + s])], 1)
        cv2.imwrite(f"{pre}-x{x}-y{y}-{s}px-today-relit.png", pair[..., ::-1])
    g = gain[gain != 1]
    print(f"gain on the subject: p5 {np.percentile(g, 5):.3f} median {np.median(g):.3f} p95 {np.percentile(g, 95):.3f}")


if __name__ == "__main__":
    main()

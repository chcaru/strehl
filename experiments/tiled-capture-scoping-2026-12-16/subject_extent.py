"""Subject extent and tile counts from one finished full-depth picture (read only).

Usage:
    python subject_extent.py <result.tiff> [--ratio 2.83] [--bin 8] [--thresh 0.02]

Reads a finished 16-bit sRGB picture (the black ground is developed black), bins it, takes
the subject as every bin whose luminance exceeds a threshold, and counts the tiles of a grid
at a higher magnification (`ratio` times the picture's) that touch the subject, for several
overlaps. Nothing is written except to stdout.

Controls printed with the result:
- the subject's share of the frame at three thresholds (a threshold that moves the share a
  lot means the mask is not a silhouette);
- the 2026-11-23 subject-mask figure for this weevil (35.6 % of the frame) to compare with.
"""

import argparse
import math
import sys

import numpy as np
import tifffile


def srgb_to_linear(v):
    return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)


def load_binned(path, b):
    img = tifffile.imread(path)
    if img.ndim != 3 or img.shape[2] < 3:
        sys.exit(f"unexpected shape {img.shape}")
    h, w = img.shape[:2]
    scale = 65535.0 if img.dtype == np.uint16 else 255.0
    hb, wb = h // b, w // b
    out = np.zeros((hb, wb), dtype=np.float64)
    # Bin row bands to keep memory small.
    for r0 in range(0, hb, 64):
        r1 = min(hb, r0 + 64)
        band = img[r0 * b:r1 * b, :wb * b, :3].astype(np.float64) / scale
        lin = srgb_to_linear(band)
        lum = 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]
        out[r0:r1] = lum.reshape(r1 - r0, b, wb, b).mean(axis=(1, 3))
    return out, (h, w)


def dilate(mask, r):
    if r <= 0:
        return mask
    m = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            if dx * dx + dy * dy > r * r:
                continue
            m |= np.roll(np.roll(mask, dy, axis=0), dx, axis=1)
    return m


def tiles_touching(mask, tile_w, tile_h, overlap):
    """Grid laid from the subject's bounding box, tiles of tile_w x tile_h bins."""
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    sx, sy = tile_w * (1 - overlap), tile_h * (1 - overlap)
    nx = max(1, math.ceil((x1 - x0 - tile_w) / sx) + 1) if x1 - x0 > tile_w else 1
    ny = max(1, math.ceil((y1 - y0 - tile_h) / sy) + 1) if y1 - y0 > tile_h else 1
    # Centre the grid on the bounding box.
    span_x = tile_w + (nx - 1) * sx
    span_y = tile_h + (ny - 1) * sy
    gx0 = (x0 + x1) / 2 - span_x / 2
    gy0 = (y0 + y1) / 2 - span_y / 2
    touched = 0
    for j in range(ny):
        for i in range(nx):
            a = int(round(gx0 + i * sx)), int(round(gy0 + j * sy))
            bx = max(0, a[0]), max(0, a[1])
            ex = min(mask.shape[1], int(round(a[0] + tile_w))), min(mask.shape[0], int(round(a[1] + tile_h)))
            if ex[0] > bx[0] and ex[1] > bx[1] and mask[bx[1]:ex[1], bx[0]:ex[0]].any():
                touched += 1
    return nx, ny, touched, span_x, span_y


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("tiff")
    ap.add_argument("--ratio", type=float, nargs="+", default=[1.7, 2.0, 2.83])
    ap.add_argument("--bin", type=int, default=8)
    ap.add_argument("--thresh", type=float, default=0.002, help="linear luminance, 0..1")
    ap.add_argument("--pitch-um", type=float, default=3.756)
    ap.add_argument("--base-m", type=float, default=1.0, help="the picture's magnification (DERIVED)")
    a = ap.parse_args()

    lum, (h, w) = load_binned(a.tiff, a.bin)
    print(f"picture {w} x {h}, binned {lum.shape[1]} x {lum.shape[0]} (bin {a.bin})")
    print(f"ground median luminance {np.median(lum):.6f}, p99.9 of all bins {np.percentile(lum, 99.9):.4f}")
    for t in (a.thresh / 2, a.thresh, a.thresh * 2):
        print(f"  subject share at threshold {t:.4f}: {100 * (lum > t).mean():.1f} % of the frame")
    mask = lum > a.thresh
    # Drop isolated specks: keep bins with at least 3 subject neighbours in a 3x3.
    n = sum(np.roll(np.roll(mask, dy, 0), dx, 1) for dy in (-1, 0, 1) for dx in (-1, 0, 1))
    mask = mask & (n >= 4)
    ys, xs = np.nonzero(mask)
    bw = (xs.max() - xs.min() + 1) * a.bin
    bh = (ys.max() - ys.min() + 1) * a.bin
    mm = a.pitch_um / 1000 / a.base_m
    print(f"subject share after speck removal: {100 * mask.mean():.1f} % (2026-11-23 mask: 35.6 %)")
    print(f"bounding box {bw} x {bh} px = {bw * mm:.1f} x {bh * mm:.1f} mm at m = {a.base_m}")
    margin = dilate(mask, 2)  # 16 px at bin 8: a tile that only grazes the outline still counts
    for r in a.ratio:
        tw, th = w / r / a.bin, h / r / a.bin
        print(f"\nmagnification x{r:.2f} of the picture's: tile {w / r * mm:.1f} x {h / r * mm:.1f} mm, "
              f"{a.pitch_um / 1000 / (a.base_m * r) * 1000:.2f} um per px on the subject")
        for ov in (0.20, 0.25, 0.30, 0.40):
            nx, ny, t, sx, sy = tiles_touching(margin, tw, th, ov)
            mpx = (sx * a.bin * r) * (sy * a.bin * r) / 1e6
            print(f"  overlap {int(ov * 100)} %: grid {nx} x {ny} = {nx * ny}, touching the subject {t}; "
                  f"mosaic {sx * a.bin * r:,.0f} x {sy * a.bin * r:,.0f} px ({mpx:,.0f} MP)")


if __name__ == "__main__":
    main()

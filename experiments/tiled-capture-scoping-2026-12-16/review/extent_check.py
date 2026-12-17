"""Reviewer's independent check of the weevil's extent and tile counts (read only).

Usage:
    python extent_check.py <result.tiff> <out_dir>

Differs from the lane's subject_extent.py on purpose:
- no np.roll (no wrap-around at the frame's edges);
- the subject is the largest connected component of the mask plus any component within
  a gap of 0.5 mm of it, so isolated dust or a stray reflection cannot set the box;
- reports what lies at each extreme of the box (row/column, size of the component);
- tiles are counted for both orientations of the grid and with the grid anchored at the
  box's corner as well as centred;
- writes one 1188 px orientation preview with the box and the 2.83x grid drawn (orientation
  only; no defect verdicts from it).
Nothing is written except into <out_dir>.
"""

import math
import sys

import numpy as np
import tifffile
from scipy import ndimage

PITCH_MM = 3.756e-3


def main():
    path, out_dir = sys.argv[1], sys.argv[2]
    img = tifffile.imread(path)
    h, w = img.shape[:2]
    b = 8
    hb, wb = h // b, w // b
    v = img[: hb * b, : wb * b, :3].astype(np.float32) / 65535.0
    lin = np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    lum = (0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2])
    lum = lum.reshape(hb, b, wb, b).mean(axis=(1, 3))
    del v, lin, img
    print(f"picture {w} x {h}; ground median {np.median(lum):.6f}; "
          f"edge-band median (outer 2 %) {np.median(np.concatenate([lum[:16].ravel(), lum[-16:].ravel(), lum[:, :24].ravel(), lum[:, -24:].ravel()])):.6f}")
    for thr in (0.001, 0.002, 0.004, 0.008, 0.016):
        m = lum > thr
        lab, n = ndimage.label(m)
        sizes = ndimage.sum(m, lab, range(1, n + 1))
        big = int(np.argmax(sizes)) + 1
        main_c = lab == big
        # Join components within 0.5 mm (about 17 bins at 1x) of the largest one.
        near = ndimage.binary_dilation(main_c, iterations=17)
        keep = np.isin(lab, np.unique(lab[near & m]))
        ys, xs = np.nonzero(keep)
        x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
        bw, bh = (x1 - x0) * b, (y1 - y0) * b
        ysa, xsa = np.nonzero(m)
        aw = (xsa.max() - xsa.min() + 1) * b
        ah = (ysa.max() - ysa.min() + 1) * b
        print(f"thr {thr:.3f}: {n} components, largest {int(sizes.max())} bins; subject share "
              f"{100 * keep.mean():.1f} %; box {bw} x {bh} px = {bw * PITCH_MM:.1f} x {bh * PITCH_MM:.1f} mm "
              f"(all bins: {aw * PITCH_MM:.1f} x {ah * PITCH_MM:.1f} mm); box touches frame edge: "
              f"L{x0 == 0} R{x1 == wb} T{y0 == 0} B{y1 == hb}")
        if thr == 0.002:
            sub = keep
            box = (x0, x1, y0, y1)
    x0, x1, y0, y1 = box
    # What sets each extreme: the column/row profile of subject bins near the box edges.
    colc = sub.sum(axis=0)
    rowc = sub.sum(axis=1)
    print("subject bins per column, first/last 6 columns of the box:",
          colc[x0:x0 + 6].tolist(), colc[x1 - 6:x1].tolist())
    print("subject bins per row, first/last 6 rows of the box:", rowc[y0:y0 + 6].tolist(), rowc[y1 - 6:y1].tolist())
    # Width of the box if only the main body (largest component after opening by 1 mm) is kept.
    body = ndimage.binary_opening(sub, iterations=14)
    lab, n = ndimage.label(body)
    if n:
        sizes = ndimage.sum(body, lab, range(1, n + 1))
        bb = lab == (int(np.argmax(sizes)) + 1)
        ys, xs = np.nonzero(bb)
        print(f"body without thin parts (opening ~0.4 mm): {(xs.max() - xs.min() + 1) * b * PITCH_MM:.1f} x "
              f"{(ys.max() - ys.min() + 1) * b * PITCH_MM:.1f} mm, share {100 * bb.mean():.1f} %")
    # Tile counts, 2.83x, 25 % overlap: centred and corner-anchored, both orientations.
    dil = ndimage.binary_dilation(sub, iterations=2)
    for m_ratio in (1.7, 2.0, 2.83):
        for orient in ("landscape", "portrait"):
            tw, th = (wb / m_ratio, hb / m_ratio) if orient == "landscape" else (hb / m_ratio, wb / m_ratio)
            for anchor in ("centred", "corner"):
                for ov in (0.25,):
                    sx, sy = tw * (1 - ov), th * (1 - ov)
                    nx = 1 if (x1 - x0) <= tw else math.ceil(((x1 - x0) - tw) / sx) + 1
                    ny = 1 if (y1 - y0) <= th else math.ceil(((y1 - y0) - th) / sy) + 1
                    span_x, span_y = tw + (nx - 1) * sx, th + (ny - 1) * sy
                    gx0 = (x0 + x1) / 2 - span_x / 2 if anchor == "centred" else x0
                    gy0 = (y0 + y1) / 2 - span_y / 2 if anchor == "centred" else y0
                    t = 0
                    for j in range(ny):
                        for i in range(nx):
                            ax, ay = gx0 + i * sx, gy0 + j * sy
                            bx0, by0 = max(0, int(round(ax))), max(0, int(round(ay)))
                            bx1, by1 = min(wb, int(round(ax + tw))), min(hb, int(round(ay + th)))
                            if bx1 > bx0 and by1 > by0 and dil[by0:by1, bx0:bx1].any():
                                t += 1
                    if orient == "landscape" and anchor == "centred":
                        tile_mm = (w / m_ratio * PITCH_MM, h / m_ratio * PITCH_MM)
                        travel = ((nx - 1) * tile_mm[0] * (1 - ov), (ny - 1) * tile_mm[1] * (1 - ov))
                        extra = (f"; tile {tile_mm[0]:.2f} x {tile_mm[1]:.2f} mm; grid span "
                                 f"{tile_mm[0] + travel[0]:.1f} x {tile_mm[1] + travel[1]:.1f} mm; "
                                 f"stage travel (span less one tile) {travel[0]:.1f} x {travel[1]:.1f} mm")
                    else:
                        extra = ""
                    print(f"m x{m_ratio}: {orient:9s} {anchor:7s} grid {nx} x {ny}, touching {t}{extra}")
    # Orientation preview.
    try:
        from PIL import Image, ImageDraw
        disp = np.clip((lum / np.percentile(lum, 99.5)) ** (1 / 2.2), 0, 1)
        im = Image.fromarray((disp * 255).astype(np.uint8)).convert("RGB")
        d = ImageDraw.Draw(im)
        d.rectangle([x0, y0, x1, y1], outline=(255, 0, 0))
        tw, th = wb / 2.83, hb / 2.83
        sx, sy = tw * 0.75, th * 0.75
        nx = math.ceil(((x1 - x0) - tw) / sx) + 1
        ny = math.ceil(((y1 - y0) - th) / sy) + 1
        gx0 = (x0 + x1) / 2 - (tw + (nx - 1) * sx) / 2
        gy0 = (y0 + y1) / 2 - (th + (ny - 1) * sy) / 2
        for j in range(ny):
            for i in range(nx):
                ax, ay = gx0 + i * sx, gy0 + j * sy
                d.rectangle([ax, ay, ax + tw, ay + th], outline=(0, 255, 255))
        im.save(f"{out_dir}/extent-preview.png")
        print("preview written")
    except ImportError:
        print("PIL missing: no preview")


if __name__ == "__main__":
    main()

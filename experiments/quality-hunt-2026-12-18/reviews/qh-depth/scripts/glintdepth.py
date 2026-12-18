"""Where does a specular glint focus? Per-pixel depth at glints against the surface around them, and
what the engine's depth page does there.

usage: python glintdepth.py <tag> <per-pixel npz (lane's streamdepth, reference grid)> <cover k> <out.txt>

Glints: master pixels (result.tiff, the render's own picture) whose brightest channel is at or above
the 99.8th percentile of the subject (picture > 1 % of full scale), reduced to plane px (2 x 2 max),
taken in connected blobs of 4 to 400 plane px. For each blob: the median per-pixel depth on the blob
(contrast >= 20) and on a ring 6 to 14 plane px outside it (contrast >= 20, not glint); the page's
value at the blob and the page's median on the ring.
Geometry: a master plane px p sits at c + k (p - c) on the reference grid (fit_to_cover, k from the
render log), c the plane centre.
Control: the same statistic for random non-glint blobs of the subject (the blob shapes moved by a
random offset inside the subject): it should read about 0.
"""
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy.ndimage import label, binary_dilation, map_coordinates

ATLAS = r"C:\strehl-scratch\impl\qh-atlas\r"


def main():
    tag, npz, k, out = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    res = tifffile.imread(os.path.join(ATLAS, tag, "result.tiff"))
    H, W = res.shape[0] // 2, res.shape[1] // 2
    mx = res.max(2)[:2 * H, :2 * W].reshape(H, 2, W, 2).max((1, 3)).astype(np.float32)
    del res
    subj = mx > 0.01 * 65535
    thr = np.percentile(mx[subj], 99.8)
    gl = mx >= thr
    f = np.load(npz)
    dep, con = f["depth"], f["con"]
    cy, cx = H / 2.0, W / 2.0
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    ry, rx = cy + k * (yy - cy), cx + k * (xx - cx)
    d_m = map_coordinates(dep, [ry, rx], order=0)
    c_m = map_coordinates(con, [ry, rx], order=0)
    with tifffile.TiffFile(os.path.join(ATLAS, tag, "result.depth.tif")) as t:
        page = t.pages[0].asarray()
    pg = np.repeat(np.repeat(page, 8, 0), 8, 1)[:H, :W]
    lab, n = label(gl)
    rng = np.random.default_rng(5)
    rows, ctrl = [], []
    sl = __import__("scipy.ndimage", fromlist=["find_objects"]).find_objects(lab)
    for i, s in enumerate(sl, 1):
        if s is None:
            continue
        y0, y1 = max(s[0].start - 16, 0), min(s[0].stop + 16, H)
        x0, x1 = max(s[1].start - 16, 0), min(s[1].stop + 16, W)
        b = lab[y0:y1, x0:x1] == i
        if not 4 <= b.sum() <= 400:
            continue
        ring = binary_dilation(b, iterations=14) & ~binary_dilation(b, iterations=6) & ~gl[y0:y1, x0:x1]
        dd, cc, pp = d_m[y0:y1, x0:x1], c_m[y0:y1, x0:x1], pg[y0:y1, x0:x1]
        gb, rb = b & (cc >= 20), ring & (cc >= 20)
        if gb.sum() < 2 or rb.sum() < 20:
            continue
        rows.append((np.median(dd[gb]) - np.median(dd[rb]), np.median(pp[b]) - np.median(pp[ring]),
                     np.median(pp[b]) - np.median(dd[rb]), b.sum()))
        # control: same shape at a random subject location
        for _ in range(20):
            oy, ox = rng.integers(16, H - 64), rng.integers(16, W - 64)
            bb = np.zeros((y1 - y0, x1 - x0), bool)
            ys, xs = np.where(b)
            Y, X = ys + oy, xs + ox
            if Y.max() >= H - 16 or X.max() >= W - 16:
                continue
            if not subj[Y, X].all() or gl[Y, X].any():
                continue
            dd2 = d_m[oy:oy + y1 - y0, ox:ox + x1 - x0]
            cc2 = c_m[oy:oy + y1 - y0, ox:ox + x1 - x0]
            if dd2.shape != b.shape:
                continue
            g2, r2 = b & (cc2 >= 20), ring & (cc2 >= 20)
            if g2.sum() >= 2 and r2.sum() >= 20:
                ctrl.append(np.median(dd2[g2]) - np.median(dd2[r2]))
                break
    r = np.array(rows)
    c = np.array(ctrl)
    lines = [f"{tag}: glint threshold {thr:.0f} (99.8th percentile of the subject's brightest channel), "
             f"blobs measured {len(r)}; cover k {k}",
             f"per-pixel depth, glint minus surrounding surface (frames; negative = deeper, further from the camera): "
             f"median {np.median(r[:, 0]):+.2f}, p10 {np.percentile(r[:, 0], 10):+.2f}, p90 {np.percentile(r[:, 0], 90):+.2f}, "
             f"share deeper by > 3 frames {100 * np.mean(r[:, 0] < -3):.0f} %",
             f"control (same shapes at random non-glint subject places): median {np.median(c):+.2f}, p10 {np.percentile(c, 10):+.2f}, "
             f"p90 {np.percentile(c, 90):+.2f}, deeper by > 3 frames {100 * np.mean(c < -3):.0f} % ({len(c)} blobs)",
             f"engine page at the glint minus the page on its ring: median {np.median(r[:, 1]):+.2f}, p10 {np.percentile(r[:, 1], 10):+.2f}",
             f"engine page at the glint minus the per-pixel surface depth around it (what the depth-page pair draws the "
             f"glint's neighbourhood at, relative to the surface): median {np.median(r[:, 2]):+.2f}, p10 {np.percentile(r[:, 2], 10):+.2f}, "
             f"p90 {np.percentile(r[:, 2], 90):+.2f}"]
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

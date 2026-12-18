"""Is the ground still pure black in both eyes? And where did the depth warp fill holes with
something other than black?

usage: python groundcheck.py <out.txt>

Ground = pixels where the centre picture (same grid) is exactly 0 in all channels (8-bit), split into
the far ground (more than 40 px from any non-zero picture pixel) and the near ground (within 40 px).
For each eye, the share of those pixels above 0 and above 4 (of 255), and the 99.9th percentile.
For the scarab's depth-page pair the hole masks are rebuilt with the lane's own warp (dibrpair.warp)
and the holes filled with a non-black value counted (streaks: the fill copies the deeper neighbour
along the row, which is not always ground).
"""
import os
import sys

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter
import tifffile

sys.path.insert(0, r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\scripts")
from dibrpair import warp  # noqa: E402

W = r"C:\strehl-scratch\impl\qh-review-depth\work"
L = r"C:\strehl-scratch\impl\qh-depth\work"
PROD = r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\products"


def stats(name, img, ground_far, ground_near):
    m = img.max(2)
    out = []
    for tag, g in (("far", ground_far), ("near", ground_near)):
        v = m[g]
        out.append(f"{tag} ground {g.sum()} px: > 0 on {100 * np.mean(v > 0):.2f} %, > 4 on {100 * np.mean(v > 4):.3f} %, "
                   f"p99.9 {np.percentile(v, 99.9):.0f}, max {v.max()}")
    return f"  {name}: " + "; ".join(out)


def grounds(centre):
    zero = centre.max(2) == 0
    dist = distance_transform_edt(zero)
    return zero & (dist > 40), zero & (dist <= 40)


def main():
    lines = []
    c = cv2.imread(os.path.join(W, "ggs-web-centre.png"))
    gf, gn = grounds(c)
    lines.append("green-gold scarab, depth-page pair, Web size (2546 x 1697)")
    lines.append(stats("centre picture", c, gf, gn))
    for side in ("left", "right"):
        lines.append(stats(f"{side} eye (PNG)", cv2.imread(os.path.join(L, "dibr", f"ggs-page-{side}.png")), gf, gn))
    par = cv2.imread(os.path.join(PROD, "ggs-stereo-page-parallel-web.jpg"))
    lines.append(stats("left eye (the JPEG sent)", par[:, :2546], gf, gn))
    lines.append(stats("right eye (the JPEG sent)", par[:, 2546 + 24:], gf, gn))
    # holes and their fill, rebuilt with the lane's warp
    with tifffile.TiffFile(r"C:\strehl-scratch\impl\qh-atlas\r\ggs\result.depth.tif") as t:
        d = t.pages[0].asarray()
        cc = t.pages[1].asarray()
    z = gaussian_filter(np.repeat(np.repeat(d, 8, 0), 8, 1).astype(np.float32), 8)
    con = np.repeat(np.repeat(cc, 8, 0), 8, 1)
    k0 = float(np.median(z[con >= 20]))
    zw = cv2.resize(z, (2546, 1697), interpolation=cv2.INTER_AREA)
    s_web = 0.552 * (2546 / (9504 / 2.0))
    img = c[..., ::-1].astype(np.float32)
    for side, u in (("left", 0.5), ("right", -0.5)):
        o, hole = warp(img, zw, u * s_web, k0)
        filled = hole & (o.max(2) > 4)
        lines.append(f"  {side} eye: holes {100 * hole.mean():.2f} % of the frame; holes filled with a value > 4: "
                     f"{filled.sum()} px ({100 * filled.sum() / max(hole.sum(), 1):.1f} % of the holes); "
                     f"widest filled run along a row {max_run(filled)} px")
        np.save(os.path.join(W, f"ggs-filled-{side}.npy"), filled)
    # close-up pairs (no true ground in most of the frame; the black gap between scape and body)
    c = cv2.imread(os.path.join(L, "pair", "n11v-picture-web.png"))
    gf, gn = grounds(c)
    lines.append("close-up, region (0, 608) 2560 plane px at the Web scale (1372 px)")
    lines.append(stats("centre picture", c, gf, gn))
    for kind in ("lf", "dibr"):
        for side in ("left", "right"):
            lines.append(stats(f"{kind} {side}", cv2.imread(os.path.join(W, f"n11v-{kind}-{side}.png")), gf, gn))
    open(sys.argv[1], "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def max_run(mask):
    best = 0
    for row in mask:
        if not row.any():
            continue
        d = np.diff(np.concatenate([[0], row.astype(np.int8), [0]]))
        s, e = np.where(d == 1)[0], np.where(d == -1)[0]
        best = max(best, int((e - s).max()))
    return best


if __name__ == "__main__":
    main()

"""Depth on the grids of qh-depth's stereo views, built exactly as the lane's scripts built them, and
the views split out of the side-by-side files.

usage: python prepdepth.py <out dir>
"""
import os
import sys

import cv2
import numpy as np
import tifffile
from scipy.ndimage import gaussian_filter

LANE = r"C:\strehl-scratch\impl\qh-depth\work"
ATLAS = r"C:\strehl-scratch\impl\qh-atlas\r"
sys.path.insert(0, r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\scripts")
from lfpair import fill_depth  # noqa: E402


def main():
    out = sys.argv[1]
    os.makedirs(out, exist_ok=True)
    # green-gold scarab, Web size, page depth as dibrpair.py builds it
    with tifffile.TiffFile(os.path.join(ATLAS, "ggs", "result.depth.tif")) as t:
        d = t.pages[0].asarray()
    z = gaussian_filter(np.repeat(np.repeat(d, 8, 0), 8, 1).astype(np.float32), 8)
    zw = cv2.resize(z, (2546, 1697), interpolation=cv2.INTER_AREA)
    np.save(os.path.join(out, "ggs-web-depth.npy"), zw)
    res = tifffile.imread(os.path.join(ATLAS, "ggs", "result.tiff"))
    pic = cv2.resize(res.astype(np.float32), (2546, 1697), interpolation=cv2.INTER_AREA)
    cv2.imwrite(os.path.join(out, "ggs-web-centre.png"), np.clip(pic / 257, 0, 255).astype(np.uint8)[..., ::-1])
    del res
    # close-up, volume geometry, region (0, 608) 2560 plane px, as lfpair.py / n11pair.py
    fd = np.load(os.path.join(LANE, "n11-fd15.npz"))
    dep = fd["depth"][608:608 + 2560, 0:2560]
    con = fd["con"][608:608 + 2560, 0:2560]
    zf = gaussian_filter(fill_depth(dep, con), 6).astype(np.float32)
    np.save(os.path.join(out, "n11-plane-depth.npy"), zf)
    np.save(os.path.join(out, "n11-plane-con.npy"), con.astype(np.float32))
    np.save(os.path.join(out, "n11-web-depth.npy"), cv2.resize(zf, (1372, 1372), interpolation=cv2.INTER_AREA))
    for kind in ("lf", "dibr"):
        p = cv2.imread(os.path.join(LANE, "pair", f"n11v-{kind}-parallel-web.png"))
        cv2.imwrite(os.path.join(out, f"n11v-{kind}-left.png"), p[:, :1372])
        cv2.imwrite(os.path.join(out, f"n11v-{kind}-right.png"), p[:, 1388:])
    print("done")


if __name__ == "__main__":
    main()

"""The engine's depth page at depth steps and thin structures, against the per-pixel stream map.

usage: python pagesteps.py tag=<stream.npz> [...]

The page (cells of 8 plane px, master geometry) is brought onto the stream map's grid (the aligned
reference frame) by an affine ECC fit of the page's log contrast to the stream map's (both smoothed),
or by a given affine (env AFFINE=a,b,c,d,e,f: n11pair.py's master -> volume fit for the close-up);
then, over confident stream pixels (contrast >= 20):
  - by the stream map's depth range inside the pixel's 8 x 8 plane px cell (under 2 frames: smooth;
    2-6; over 6: a depth step inside the cell), the share of pixels whose page depth differs from
    their own by more than 2 and 5 frames, and the median absolute difference after removing the
    global offset between the two estimators (their median difference);
  - thin structures: confident stream pixels whose page cell has contrast under 5 (no peak, or the
    ground's), as a share of the confident pixels, and what they are (the share of them over 1 nit
    is not computed here; see the crops).
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402


def main():
    for spec in sys.argv[1:]:
        tag, sp = spec.split("=")
        f = np.load(sp)
        dep, con = f["depth"], f["con"]
        H, W = dep.shape
        d, c, _ = dc.depth_map(os.path.join(dc.ATLAS, tag))
        pc = cv2.resize(np.log1p(c).astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
        fc = cv2.GaussianBlur(np.log1p(np.minimum(con, 50)).astype(np.float32), (0, 0), 6)
        fs = 8
        A = cv2.resize(cv2.GaussianBlur(pc, (0, 0), 4), (W // fs, H // fs), interpolation=cv2.INTER_AREA)
        B = cv2.resize(fc, (W // fs, H // fs), interpolation=cv2.INTER_AREA)
        w = np.eye(2, 3, dtype=np.float32)
        if os.environ.get("AFFINE"):
            # a fixed map (e.g. n11pair.py's master -> volume fit), when the contrast pages fit badly
            w = np.array([float(v) for v in os.environ["AFFINE"].split(",")], np.float32).reshape(2, 3)
            cc = float("nan")
        else:
            cc, w = cv2.findTransformECC(A, B, w, cv2.MOTION_AFFINE,
                                         (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 300, 1e-7), None, 5)
            w[:, 2] *= fs
        pdep = cv2.warpAffine(cv2.resize(d.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST), w, (W, H),
                              flags=cv2.INTER_NEAREST, borderValue=np.nan)
        pcon = cv2.warpAffine(cv2.resize(c.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST), w, (W, H),
                              flags=cv2.INTER_NEAREST, borderValue=0)
        ok = (con >= 20) & np.isfinite(pdep)
        ok[:48] = ok[-48:] = False
        ok[:, :48] = ok[:, -48:] = False
        dm = np.where(con >= 20, dep, np.nan)
        cell = np.full_like(dep, np.nan)
        ch, cw = H // 8, W // 8
        blk = dm[: ch * 8, : cw * 8].reshape(ch, 8, cw, 8)
        with np.errstate(all="ignore"):
            rng = np.nanmax(blk, (1, 3)) - np.nanmin(blk, (1, 3))
        cell[: ch * 8, : cw * 8] = np.repeat(np.repeat(rng, 8, 0), 8, 1)
        diff = pdep - dep
        off = np.median(diff[ok])
        print(f"{tag}: ECC {cc:.3f}, page scale {w[0, 0]:.4f} / {w[1, 1]:.4f}; median page - stream {off:+.2f} frames over "
              f"{ok.sum()} confident px")
        for lo, hi, name in ((0, 2, "smooth (< 2 frames in the cell)"), (2, 6, "2-6 frames"), (6, 1e9, "step (> 6 frames)")):
            s = ok & (cell >= lo) & (cell < hi)
            if s.sum() == 0:
                continue
            e = np.abs(diff[s] - off)
            print(f"   {name}: {s.sum() / ok.sum() * 100:.1f} % of px; |page - stream - offset| median {np.median(e):.2f}, "
                  f"> 2 frames {np.mean(e > 2) * 100:.1f} %, > 5 frames {np.mean(e > 5) * 100:.1f} %")
        thin = ok & (pcon < 5)
        print(f"   confident stream px in page cells with contrast < 5: {thin.sum() / ok.sum() * 100:.2f} %")


if __name__ == "__main__":
    main()

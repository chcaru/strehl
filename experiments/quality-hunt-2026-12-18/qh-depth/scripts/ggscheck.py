"""The full-body pair (02, depth page) against the aperture views (01) on the green-gold scarab's crop:
the leg with setae and the elytron's edge, plane px (1300, 1700), 768 px, reference-frame grid.

usage: python ggscheck.py <crop vol.npy> <stream.npz> <render dir> <slope> <out prefix>

- Aperture views at u = -0.7, 0, +0.7 from the crop volume (lfview.synth, kernel at the crop's median
  depth), camera RGB.
- The render's picture and depth page moved onto the reference frame's grid (dcommon's page -> stream
  affine), cropped, warped by +-slope/2 (z - k0) (dibrpair.warp), k0 = the crop's median page depth.
- Consistency: in 48 px blocks with stream contrast >= 20, the x shift of each warped view against the
  aperture view of the same side (NCC), its median and slope against depth.
- Crops (256 px from the crop's (0, 120), the leg and its setae): aperture left | aperture right on top,
  page-warp left | page-warp right below, each pair at its own display (camera RGB gamma above, the
  render's sRGB below).
"""
import os
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402
from dibrpair import warp  # noqa: E402
from lfview import synth  # noqa: E402
from n11pair import shifts  # noqa: E402

X0, Y0, N = 1300, 1700, 768


def main():
    vpath, spath, rdir, slope, pre = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), sys.argv[5]
    st = np.load(spath)
    con_full = st["con"]
    aff, cc = dc.page_to_stream_affine(rdir, con_full)
    H, W = con_full.shape
    dep = st["depth"][Y0:Y0 + N, X0:X0 + N]
    con = con_full[Y0:Y0 + N, X0:X0 + N]
    res = tifffile.imread(os.path.join(rdir, "result.tiff"))[: 2 * H, : 2 * W].astype(np.float32)
    res = res.reshape(H, 2, W, 2, 3).mean((1, 3))
    resv = cv2.warpAffine(res, aff, (W, H), flags=cv2.INTER_LINEAR)[Y0:Y0 + N, X0:X0 + N]
    d, c, _ = dc.depth_map(rdir)
    pg = cv2.resize(d.astype(np.float32), (W, H), interpolation=cv2.INTER_NEAREST)
    pg = cv2.GaussianBlur(pg, (0, 0), 8)
    pgv = cv2.warpAffine(pg, aff, (W, H), flags=cv2.INTER_LINEAR)[Y0:Y0 + N, X0:X0 + N]
    k0 = float(np.median(pgv))
    vol = np.load(vpath, mmap_mode="r")
    cube = np.asarray(vol, np.float32)
    zc = float(np.median(dep[con >= 20]))
    V = {}
    for name, u in (("left", 0.7), ("right", -0.7)):
        V[f"lf-{name}"], _ = synth(cube, 0.41, k0, (u, 0.0), 1e-3, zc)
    s = np.percentile(V["lf-left"][..., 1], 99.5)
    for name, sg in (("left", 1), ("right", -1)):
        img, hole = warp(resv, pgv, sg * slope / 2, k0)
        V[f"pg-{name}"] = img
    lines = [f"page -> stream affine scale {aff[0, 0]:.4f} / {aff[1, 1]:.4f}, ECC {cc:.3f}; k0 {k0:.1f}, zc {zc:.1f}"]
    for side in ("left", "right"):
        r = shifts(V[f"lf-{side}"][..., 1].astype(np.float32), V[f"pg-{side}"][..., 1].astype(np.float32),
                   dep, con, B=48, R=40)
        lines.append(f"{side}: blocks {len(r)}, median shift {np.median(r[:, 1]):+.2f} plane px, robust sd "
                     f"{1.4826 * np.median(np.abs(r[:, 1] - np.median(r[:, 1]))):.2f}, slope against depth "
                     f"{np.polyfit(r[:, 0], r[:, 1], 1)[0]:+.4f} px a frame (each view moves {slope / 2:.3f})")
    open(f"{pre}-check.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))
    g = lambda v: (np.clip(v / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
    y, x, S = 120, 0, 256
    top = np.concatenate([g(V["lf-left"][y:y + S, x:x + S]), np.full((S, 4, 3), 128, np.uint8),
                          g(V["lf-right"][y:y + S, x:x + S])], 1)
    bot = np.concatenate([np.clip(V["pg-left"][y:y + S, x:x + S] / 257, 0, 255).astype(np.uint8),
                          np.full((S, 4, 3), 128, np.uint8),
                          np.clip(V["pg-right"][y:y + S, x:x + S] / 257, 0, 255).astype(np.uint8)], 1)
    out = np.concatenate([top, np.full((4, top.shape[1], 3), 128, np.uint8), bot], 0)
    cv2.imwrite(f"{pre}-leg-setae-plane-x{X0 + x}-y{Y0 + y}-{S}px.png", out[..., ::-1])


if __name__ == "__main__":
    main()

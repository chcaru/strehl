"""Review pairs: the lane's depth-warp pairs with two changes, for the owner to compare with what was
sent.

usage: python makepair.py <out dir> <scale>

1. Disparity `scale` x the lens's own (u = 0.7 x scale of a virtual pupil; 2 = about the parallax of a
   person looking at the specimen from the near point, see the review).
2. Scarab only: the page's wells removed before the warp: an interior subject cell more than 3 frames
   below the median of its 7 x 7 cells takes that median (a well puts a glossy stripe's or a glint's
   neighbourhood up to 30 frames too deep; MEASURED in the review). Close-up: the lane's per-pixel
   depth as it used it (filled, smoothed sigma 6 plane px).
Everything else as the lane's dibrpair.py / n11pair.py: forward warp with a depth test, holes from
the deeper neighbour along the row, Web size, left image = left eye (near content further right).
Writes parallel (L | R) and cross (R | L) JPEG (quality 92, 4:4:4) and a report: disparity range in
px and % of the eye image's width, holes, far-ground check (must stay 0).
"""
import json
import os
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import gaussian_filter, median_filter, distance_transform_edt

sys.path.insert(0, r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\scripts")
from dibrpair import warp  # noqa: E402
from lfpair import fill_depth  # noqa: E402

ATLAS = r"C:\strehl-scratch\impl\qh-atlas\r"
LANE = r"C:\strehl-scratch\impl\qh-depth\work"
J = r"C:\strehl-scratch\impl\wt\qh-review-depth\experiments\quality-hunt-2026-12-18\qh-depth\results\n11-pair-geometry-consistency.json"


def save(out, name, L, R, gap):
    g = np.zeros((L.shape[0], gap, 3), np.uint8)
    for kind, a, b in (("parallel", L, R), ("cross", R, L)):
        Image.fromarray(np.concatenate([a, g, b], 1)).save(os.path.join(out, f"{name}-{kind}-web.jpg"),
                                                           quality=92, subsampling=0)


def report(name, pic, L, R, z, k0, s, hole_l, hole_r, rep, subj):
    zr = z[subj]
    d = (np.percentile(zr, [2, 98]) - k0) * s
    zero = pic.max(2) == 0
    far = zero & (distance_transform_edt(zero) > 40)
    rep[name] = dict(disparity_px_p2_p98=[float(d[0]), float(d[1])],
                     range_pct_of_width=float(100 * (d[1] - d[0]) / pic.shape[1]),
                     holes_pct=[float(100 * hole_l.mean()), float(100 * hole_r.mean())],
                     holes_inside_subject_pct=float(100 * (hole_l & subj).sum() / subj.sum()),
                     far_ground_nonzero=[int((L.max(2)[far] > 0).sum()), int((R.max(2)[far] > 0).sum())],
                     far_ground_px=int(far.sum()))


def main():
    out, scale = sys.argv[1], float(sys.argv[2])
    os.makedirs(out, exist_ok=True)
    rep = dict(scale=scale)
    # green-gold scarab
    with tifffile.TiffFile(os.path.join(ATLAS, "ggs", "result.depth.tif")) as t:
        d = t.pages[0].asarray().astype(np.float32)
        c = t.pages[1].asarray()
    res = tifffile.imread(os.path.join(ATLAS, "ggs", "result.tiff"))
    H, W = d.shape
    mn = res.mean(2)[:16 * H, :16 * W].reshape(H, 16, W, 16).min((1, 3))
    interior = mn > 0.005 * 65535
    med = median_filter(d, size=7)
    well = interior & (d < med - 3)
    d2 = np.where(well, med, d)
    rep["ggs_wells_filled_cells"] = int(well.sum())
    web = 2546
    wh = int(round(res.shape[0] * web / res.shape[1]))
    pic = cv2.resize(res.astype(np.float32), (web, wh), interpolation=cv2.INTER_AREA)
    del res
    z = gaussian_filter(np.repeat(np.repeat(d2, 8, 0), 8, 1), 8)
    con = np.repeat(np.repeat(c, 8, 0), 8, 1)
    k0 = float(np.median(z[con >= 20]))
    zw = cv2.resize(z, (web, wh), interpolation=cv2.INTER_AREA)
    s = scale * 0.552 * (web / (9504 / 2.0))
    Lf, hl = warp(pic, zw, 0.5 * s, k0)
    Rf, hr = warp(pic, zw, -0.5 * s, k0)
    L8, R8 = (np.clip(v / 257, 0, 255).astype(np.uint8) for v in (Lf, Rf))
    p8 = np.clip(pic / 257, 0, 255).astype(np.uint8)
    subj = cv2.resize((con >= 20).astype(np.uint8), (web, wh), interpolation=cv2.INTER_NEAREST) > 0
    report("ggs", p8, L8, R8, zw, k0, s, hl, hr, rep, subj)
    save(out, f"ggs-stereo-x{scale:g}-nowells", L8, R8, 24)
    cv2.imwrite(os.path.join(out, "ggs-left.png"), L8[..., ::-1])
    cv2.imwrite(os.path.join(out, "ggs-right.png"), R8[..., ::-1])
    # close-up, region (0, 608) 2560 plane px on the volume grid, as n11pair.py
    fd = np.load(os.path.join(LANE, "n11-fd15.npz"))
    dep, con = fd["depth"], fd["con"]
    Hp, Wp = dep.shape
    res = tifffile.imread(os.path.join(ATLAS, "n11-decode8", "result.tiff"))
    res = res[:2 * Hp, :2 * Wp].astype(np.float32).reshape(Hp, 2, Wp, 2, 3).mean((1, 3))
    w = np.array(json.load(open(J))["affine_master_to_volume"], np.float32)
    resv = cv2.warpAffine(res, w, (Wp, Hp), flags=cv2.INTER_LINEAR)
    del res
    x0, y0, n = 0, 608, 2560
    pic = resv[y0:y0 + n, x0:x0 + n]
    dd, cc = dep[y0:y0 + n, x0:x0 + n], con[y0:y0 + n, x0:x0 + n]
    zf = gaussian_filter(fill_depth(dd, cc), 6).astype(np.float32)
    wn = int(round(n * 2546 / 4752))
    picw = cv2.resize(pic, (wn, wn), interpolation=cv2.INTER_AREA)
    zw = cv2.resize(zf, (wn, wn), interpolation=cv2.INTER_AREA)
    k0 = 32.0
    s = scale * 0.584 * (2546 / 4752)
    Lf, hl = warp(picw, zw, 0.5 * s, k0)
    Rf, hr = warp(picw, zw, -0.5 * s, k0)
    t = 24
    L8, R8 = (np.clip(v / 257, 0, 255).astype(np.uint8)[t:-t, t:-t] for v in (Lf, Rf))
    p8 = np.clip(picw / 257, 0, 255).astype(np.uint8)[t:-t, t:-t]
    subj = (cv2.resize(cc, (wn, wn), interpolation=cv2.INTER_NEAREST) >= 20)[t:-t, t:-t]
    report("n11", p8, L8, R8, zw[t:-t, t:-t], k0, s, hl[t:-t, t:-t], hr[t:-t, t:-t], rep, subj)
    save(out, f"n11-closeup-stereo-x{scale:g}", L8, R8, 16)
    cv2.imwrite(os.path.join(out, "n11-left.png"), L8[..., ::-1])
    cv2.imwrite(os.path.join(out, "n11-right.png"), R8[..., ::-1])
    cv2.imwrite(os.path.join(out, "n11-centre.png"), p8[..., ::-1])
    json.dump(rep, open(os.path.join(out, f"report-x{scale:g}.json"), "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()

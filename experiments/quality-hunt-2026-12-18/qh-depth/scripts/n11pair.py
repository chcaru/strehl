"""The close-up pair, finished: the picture brought into the volume's geometry, the depth-map warp
(DIBR) redone there, its consistency with the aperture views measured, and Web-size pairs written.

usage: python n11pair.py <vol.npy> <finedepth.npz> <render dir> <pair prefix (lfpair.py)> <x0> <y0> <n>
                         <slope> <k0> <out prefix>

Geometry: the engine's master is not on the alignment reference frame's scale (MEASURED here by an
affine ECC fit of the master's green against a focus composite of the aligned volume, 4x reduced):
the fitted map is applied to the render's result.tiff so that picture, depth and aperture views share
one grid. Consistency: in 64 px blocks with depth contrast >= 20, the x shift of each DIBR view
against the aperture view of the same side (NCC search); it should be about 0 with no slope against
depth if the depth-map warp has the parallax the lens recorded.
Web size: the master's 9504 px to 2546 px, so plane px x 0.5358.
"""
import json
import sys

import cv2
import numpy as np
import tifffile

sys.path.insert(0, __import__("os").path.dirname(__file__))
from dibrpair import warp  # noqa: E402


def ecc_master_to_volume(vol, dep, con, master_g):
    H, W = dep.shape
    comp = np.zeros((H, W), np.float32)
    kk = np.clip(np.round(dep), 0, vol.shape[0] - 1).astype(int)
    for k in range(vol.shape[0]):
        s = kk == k
        if s.any():
            comp[s] = np.asarray(vol[k, :, :, 1], np.float32)[s]
    f = 4

    def prep(a):
        a = np.log1p(np.maximum(a, 0) / np.percentile(a, 99) * 100)
        return cv2.resize(cv2.GaussianBlur(a, (0, 0), 2), (W // f, H // f), interpolation=cv2.INTER_AREA).astype(np.float32)

    mask = cv2.resize((con >= 20).astype(np.uint8), (W // f, H // f), interpolation=cv2.INTER_NEAREST)
    w = np.eye(2, 3, dtype=np.float32)
    cc, w = cv2.findTransformECC(prep(master_g), prep(comp), w, cv2.MOTION_AFFINE,
                                 (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-6), mask, 5)
    w[:, 2] *= f
    return w, cc


def shifts(a, b, dep, con, B=64, R=40):
    rows = []
    for y in range(R, a.shape[0] - B - R, B):
        for x in range(R, a.shape[1] - B - R, B):
            c = con[y:y + B, x:x + B]
            if (c >= 20).mean() < 0.7:
                continue
            m = cv2.matchTemplate(b[y - 4:y + B + 4, x - R:x + B + R], a[y:y + B, x:x + B], cv2.TM_CCOEFF_NORMED)
            iy, ix = np.unravel_index(np.argmax(m), m.shape)
            if m[iy, ix] > 0.5 and 0 < ix < m.shape[1] - 1:
                l, c0, r = m[iy, ix - 1], m[iy, ix], m[iy, ix + 1]
                den = l - 2 * c0 + r
                rows.append((np.median(dep[y:y + B, x:x + B][c >= 20]), ix + (0.5 * (l - r) / den if den < 0 else 0) - R))
    return np.array(rows)


def main():
    vpath, fpath, rdir, lpre = sys.argv[1:5]
    x0, y0, n = (int(v) for v in sys.argv[5:8])
    slope, k0 = float(sys.argv[8]), float(sys.argv[9])
    pre = sys.argv[10]
    vol = np.load(vpath, mmap_mode="r")
    fd = np.load(fpath)
    dep, con = fd["depth"], fd["con"]
    H, W = dep.shape
    mg = tifffile.imread(f"{rdir}/master.tiff")[..., 1][: 2 * H, : 2 * W].reshape(H, 2, W, 2).mean((1, 3)).astype(np.float32)
    w, cc = ecc_master_to_volume(vol, dep, con, mg)
    del mg
    res = tifffile.imread(f"{rdir}/result.tiff")[: 2 * H, : 2 * W].astype(np.float32).reshape(H, 2, W, 2, 3).mean((1, 3))
    resv = cv2.warpAffine(res, w, (W, H), flags=cv2.INTER_LINEAR)
    rep = dict(affine_master_to_volume=w.tolist(), ecc=float(cc),
               scale=[float(w[0, 0]), float(w[1, 1])])
    pic = resv[y0:y0 + n, x0:x0 + n]
    d, c = dep[y0:y0 + n, x0:x0 + n], con[y0:y0 + n, x0:x0 + n]
    from lfpair import fill_depth
    from scipy.ndimage import gaussian_filter
    z = gaussian_filter(fill_depth(d, c), 6).astype(np.float32)
    V = {}
    for name, sg in (("left", 1), ("right", -1)):
        img, hole = warp(pic, z, sg * slope / 2, k0)
        V[f"dibr-{name}"] = np.clip(img / 257, 0, 255).astype(np.uint8)
        rep[f"dibr_{name}_hole_share"] = float(hole.mean())
        V[f"lf-{name}"] = cv2.imread(f"{lpre}-lf-{name}.png")[..., ::-1]
    V["picture"] = np.clip(pic / 257, 0, 255).astype(np.uint8)
    for side in ("left", "right"):
        r = shifts(V[f"lf-{side}"][..., 1].astype(np.float32), V[f"dibr-{side}"][..., 1].astype(np.float32), d, c)
        rep[f"dibr_vs_lf_{side}"] = dict(blocks=len(r), median=float(np.median(r[:, 1])),
                                         robust_sd=float(1.4826 * np.median(np.abs(r[:, 1] - np.median(r[:, 1])))),
                                         slope_per_frame=float(np.polyfit(r[:, 0], r[:, 1], 1)[0]))
    r = shifts(V["picture"][..., 1].astype(np.float32), V["lf-left"][..., 1].astype(np.float32), d, c)
    rep["picture_vs_lf_left_slope"] = float(np.polyfit(r[:, 0], r[:, 1], 1)[0])
    s = 2546 / 4752
    wn = int(round(n * s))
    small = {k: cv2.resize(v, (wn, wn), interpolation=cv2.INTER_AREA) for k, v in V.items()}
    gap = np.zeros((wn, 16, 3), np.uint8)
    for kind in ("lf", "dibr"):
        Lw, Rw = small[f"{kind}-left"], small[f"{kind}-right"]
        cv2.imwrite(f"{pre}-{kind}-parallel-web.png", np.concatenate([Lw, gap, Rw], 1)[..., ::-1])
        cv2.imwrite(f"{pre}-{kind}-cross-web.png", np.concatenate([Rw, gap, Lw], 1)[..., ::-1])
    cv2.imwrite(f"{pre}-picture-web.png", small["picture"][..., ::-1])
    json.dump(rep, open(f"{pre}-report.json", "w"), indent=1)
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()

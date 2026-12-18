"""Test of the aperture views (lfview.py) on a crop of the close-up's focal volume.

usage: python lftest.py <vol.npy> <finedepth.npz> <x0> <y0> <size> <rho> <k0> <u> <lambda> <out prefix>

Writes views from pupil positions -u, 0, +u (horizontal) as PNG with one fixed display transform
(linear / the centre view's 99.5th percentile, gamma 1/2.2), and the disparity check: in 32 px
blocks with fine-depth contrast >= 20 on most pixels, the horizontal shift between the -u and +u
views (normalised cross-correlation search on the green, 48 px blocks) against the block's median fine depth.
Prediction (DERIVED from the measured disc growth): shift = 2 u rho (z - k0); its slope 2 u rho.
Placebo: the same between two copies of the centre view (u = 0) computed from the odd and even
frames: the slope must be near 0.
"""
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from lfview import synth  # noqa: E402


def disp(v, s):
    return (np.clip(v / s, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)


def blockshift(a, b, dep, con, B=48, R=40):
    """Per block of a: the x shift of its best match in b (normalised cross-correlation, search
    +-R px in x and +-4 px in y, parabolic sub-pixel), with the block's median fine depth."""
    rows = []
    h, w = a.shape
    a = a.astype(np.float32); b = b.astype(np.float32)
    for y in range(R, h - B - R, B // 2):
        for x in range(R, w - B - R, B // 2):
            c = con[y:y + B, x:x + B]
            if (c >= 20).mean() < 0.7:
                continue
            d = dep[y:y + B, x:x + B][c >= 20]
            if 1.4826 * np.median(np.abs(d - np.median(d))) > 1.5:
                continue
            tpl = a[y:y + B, x:x + B]
            srch = b[y - 4:y + B + 4, x - R:x + B + R]
            m = cv2.matchTemplate(srch, tpl, cv2.TM_CCOEFF_NORMED)
            iy, ix = np.unravel_index(np.argmax(m), m.shape)
            if 0 < ix < m.shape[1] - 1 and m[iy, ix] > 0.5:
                l, c0, r = m[iy, ix - 1], m[iy, ix], m[iy, ix + 1]
                den = l - 2 * c0 + r
                sub = 0.5 * (l - r) / den if den < 0 else 0.0
                rows.append((np.median(d), ix + sub - R, iy - 4, m[iy, ix]))
    return np.array(rows)


def main():
    vpath, fpath = sys.argv[1:3]
    x0, y0, size = (int(v) for v in sys.argv[3:6])
    rho, k0, u, lam = (float(v) for v in sys.argv[6:10])
    pre = sys.argv[10]
    vol = np.load(vpath, mmap_mode="r")
    cube = np.asarray(vol[:, y0:y0 + size, x0:x0 + size, :], np.float32)
    fd = np.load(fpath)
    dep = fd["depth"][y0:y0 + size, x0:x0 + size]
    con = fd["con"][y0:y0 + size, x0:x0 + size]
    views = {}
    zc = float(os.environ.get("ZC", np.median(dep[con >= 20])))
    for name, uu in (("left", -u), ("centre", 0.0), ("right", u)):
        v, raw = synth(cube, rho, k0, (uu, 0.0), lam, zc)
        views[name] = v
        if name == "centre":
            views["raw"] = raw
    s = np.percentile(views["centre"][..., 1], 99.5)
    m = 24
    for name, v in views.items():
        cv2.imwrite(f"{pre}-{name}.png", disp(v[m:-m, m:-m], s)[..., ::-1])
    r = blockshift(views["left"][..., 1], views["right"][..., 1], dep, con)
    lines = [f"crop ({x0}, {y0}) {size} px, rho {rho}, k0 {k0}, u +-{u}, lambda {lam}, kernel depth zc {zc:.1f}; blocks {len(r)}"]
    if len(r) >= 3:
        A = np.stack([r[:, 0] - k0, np.ones(len(r))], 1)
        sl, ic = np.linalg.lstsq(A, r[:, 1], rcond=None)[0]
        corr = np.corrcoef(r[:, 0], r[:, 1])[0, 1]
        lines.append(f"left->right shift x against depth: slope {sl:.3f} px per frame (predicted "
                     f"{2 * u * rho:.3f} in magnitude), intercept {ic:.2f}, corr {corr:.3f}; "
                     f"y shift median {np.median(r[:, 2]):+.2f}; depth range {r[:, 0].min():.1f}..{r[:, 0].max():.1f}")
    # placebo: centre views from odd and even frames
    vo, _ = synth(cube[1::2], 2 * rho, (k0 - 1) / 2, (0.0, 0.0), lam)
    ve, _ = synth(cube[0::2], 2 * rho, k0 / 2, (0.0, 0.0), lam)
    rp = blockshift(vo[..., 1], ve[..., 1], dep, con)
    if len(rp) >= 3:
        A = np.stack([rp[:, 0] - k0, np.ones(len(rp))], 1)
        slp = np.linalg.lstsq(A, rp[:, 1], rcond=None)[0][0]
        lines.append(f"placebo (centre views, odd vs even frames): slope {slp:.3f} px per frame, blocks {len(rp)}")
    # agreement of the centre view with the plain sum and noise
    lines.append(f"centre view green p99.5 {s:.1f}")
    open(f"{pre}-check.txt", "w").write("\n".join(lines) + "\n")
    np.save(f"{pre}-blocks.npy", r)
    print("\n".join(lines))


if __name__ == "__main__":
    main()

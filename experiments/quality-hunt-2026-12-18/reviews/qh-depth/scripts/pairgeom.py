"""Review of qh-depth's stereo products: the disparity field between the two eyes.

usage: python pairgeom.py <name> <left.png> <right.png> <depth.npy (same grid as the views)> <out.txt>
       [block] [ground.png]

Per block (default 32 px, step 16) with texture (green sd >= 4 of 255): the shift of the left view's
block inside the right view, searched +-40 px in x and +-8 px in y by normalised cross-correlation,
with parabolic sub-pixel refinement in both axes; kept at NCC >= 0.7.
Reports: vertical disparity (median, robust sd, p95 |dy|, its trend across x and y), horizontal
disparity against depth (Spearman rank correlation, least-squares slope, share of blocks more than
2 px off the fit), and the sign: dx = x_left - x_right, positive for near content (higher frame index)
when the left image is the left eye's (crossed disparity for near).
Control: the left view against itself shifted by a planted (dx, dy) = (+3.25, +1.5) px must read back.
"""
import sys

import cv2
import numpy as np
from scipy.stats import spearmanr


def field(a, b, B=32, R=40, RY=8, step=16, tex=4.0):
    rows = []
    h, w = a.shape
    for y in range(RY, h - B - RY, step):
        for x in range(R, w - B - R, step):
            t = a[y:y + B, x:x + B]
            if t.std() < tex:
                continue
            s = b[y - RY:y + B + RY, x - R:x + B + R]
            m = cv2.matchTemplate(s, t, cv2.TM_CCOEFF_NORMED)
            iy, ix = np.unravel_index(np.argmax(m), m.shape)
            if m[iy, ix] < 0.7 or not (0 < ix < m.shape[1] - 1 and 0 < iy < m.shape[0] - 1):
                continue

            def sub(l, c, r):
                d = l - 2 * c + r
                return 0.5 * (l - r) / d if d < 0 else 0.0
            sx = ix + sub(m[iy, ix - 1], m[iy, ix], m[iy, ix + 1]) - R
            sy = iy + sub(m[iy - 1, ix], m[iy, ix], m[iy + 1, ix]) - RY
            rows.append((x + B / 2, y + B / 2, -sx, -sy, m[iy, ix]))
    return np.array(rows)


def main():
    name, lp, rp, dp, out = sys.argv[1:6]
    B = int(sys.argv[6]) if len(sys.argv) > 6 else 32
    L = cv2.imread(lp)[..., 1].astype(np.float32)
    Rr = cv2.imread(rp)[..., 1].astype(np.float32)
    dep = np.load(dp)
    lines = [f"{name}: left {lp}, right {rp}, size {L.shape[1]} x {L.shape[0]}, block {B}"]
    # control: planted shift
    M = np.float32([[1, 0, 3.25], [0, 1, 1.5]])
    Ls = cv2.warpAffine(L, M, (L.shape[1], L.shape[0]), flags=cv2.INTER_CUBIC)
    c = field(L, Ls, B)
    lines.append(f"control (planted x_left - x_right = -3.25, dy = -1.5): read dx median {np.median(c[:, 2]):+.3f}, "
                 f"dy median {np.median(c[:, 3]):+.3f} over {len(c)} blocks")
    r = field(L, Rr, B)
    xs, ys, dx, dy, ncc = r.T
    d = dep[ys.astype(int), xs.astype(int)]
    ok = np.isfinite(d)
    rs = 1.4826 * np.median(np.abs(dy - np.median(dy)))
    lines.append(f"blocks {len(r)} (NCC >= 0.7, textured); median NCC {np.median(ncc):.3f}")
    lines.append(f"vertical disparity dy = y_left - y_right: median {np.median(dy):+.3f} px, robust sd {rs:.3f}, "
                 f"p95 |dy| {np.percentile(np.abs(dy), 95):.3f}, max |dy| {np.abs(dy).max():.2f}")
    A = np.stack([xs - xs.mean(), ys - ys.mean(), np.ones_like(xs)], 1)
    cy = np.linalg.lstsq(A, dy, rcond=None)[0]
    lines.append(f"   dy trend: {cy[0] * 1000:+.3f} px per 1000 px in x, {cy[1] * 1000:+.3f} per 1000 px in y "
                 f"(a rotation or scale between the eyes would show here)")
    sp = spearmanr(d[ok], dx[ok])
    p = np.polyfit(d[ok], dx[ok], 1)
    res = dx[ok] - np.polyval(p, d[ok])
    lines.append(f"horizontal disparity dx = x_left - x_right: range p2..p98 {np.percentile(dx, 2):+.2f} .. "
                 f"{np.percentile(dx, 98):+.2f} px; against depth: slope {p[0]:+.4f} px a frame, Spearman "
                 f"{sp.correlation:+.3f}; |residual| > 2 px on {100 * np.mean(np.abs(res) > 2):.1f} % of blocks, "
                 f"robust sd of residual {1.4826 * np.median(np.abs(res - np.median(res))):.3f}")
    lines.append("   sign: " + ("near content (higher index) has larger x in the LEFT image: crossed for near, "
                                "the left image is the left eye's" if p[0] > 0 else
                                "near content has SMALLER x in the left image: the left image is the RIGHT eye's"))
    np.save(out.replace(".txt", ".npy"), np.column_stack([r, d]))
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

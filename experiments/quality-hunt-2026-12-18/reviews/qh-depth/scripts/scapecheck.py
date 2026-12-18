"""The lane's own block estimator (lftest.blockshift) on its own crops, read from the product views
(five-kernel blend) instead of the single-kernel crop views."""
import sys
import numpy as np, cv2
sys.path.insert(0, r"C:/strehl-scratch/impl/wt/qh-review-depth/experiments/quality-hunt-2026-12-18/qh-depth/scripts")
from lftest import blockshift
L = r"C:/strehl-scratch/impl/qh-depth/work"
fd = np.load(L + "/n11-fd15.npz"); dep, con = fd["depth"], fd["con"]
Lv = cv2.imread(L + "/pair/n11-lf-left.png")[..., 1].astype(np.float32)
Rv = cv2.imread(L + "/pair/n11-lf-right.png")[..., 1].astype(np.float32)
out = []
for name, (x0, y0, n) in (("scape", (380, 700, 640)), ("pronotum", (700, 1900, 640))):
    yy = y0 - 608
    if yy + n > 2560:
        n = 2560 - yy
    d = dep[y0:y0 + n, x0:x0 + n]; c = con[y0:y0 + n, x0:x0 + n]
    # product left = pupil +u (near moves right); lftest measured left(-u) -> right(+u)
    for tag, a, b in (("product views", Rv, Lv),):
        r = blockshift(a[yy:yy + n, x0:x0 + n], b[yy:yy + n, x0:x0 + n], d, c)
        A = np.stack([r[:, 0] - 32, np.ones(len(r))], 1)
        sl = np.linalg.lstsq(A, r[:, 1], rcond=None)[0][0]
        out.append(f"{name} crop ({x0}, {y0}) {n} px, {tag} (blend of five kernels, 8-bit toned): slope {sl:+.3f} px a frame, blocks {len(r)}, corr {np.corrcoef(r[:,0], r[:,1])[0,1]:.3f}")
print("\n".join(out)); open(sys.argv[1], "w").write("\n".join(out) + "\n")

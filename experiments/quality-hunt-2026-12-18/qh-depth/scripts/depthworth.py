"""What the written depth map holds: coverage, contrast classes and roughness of the depth page.

usage: python depthworth.py tag [tag ...]   (render dirs under the qh-atlas renders)

Roughness: for every cell whose 7 x 7 neighbourhood is all confident (contrast >= 20, a subject
class: the ground's spurious peaks read 1 to 3), the depth page minus a least-squares quadratic
surface over that neighbourhood, at the centre cell. The page is already smoothed by the engine
(normalised Gaussian, sigma 1.5 cells, depth-guide.rs `analyse`), so this is the page's roughness,
not a single cell's peak noise. Reported as the median absolute residual x 1.4826 (robust sigma).
Control: the same statistic on a planted smooth quadratic plus white noise of known sigma, passed
through the engine's sigma 1.5 smoothing, must read the smoothed noise.
"""
import os
import sys

import numpy as np
from numpy.lib.stride_tricks import sliding_window_view
from scipy.ndimage import gaussian_filter

sys.path.insert(0, os.path.dirname(__file__))
import dcommon as dc  # noqa: E402

R = 3


def design():
    y, x = np.mgrid[-R:R + 1, -R:R + 1].astype(np.float64)
    A = np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1).reshape(-1, 6)
    P = np.linalg.pinv(A)          # coefficients = P @ values
    return P[0]                    # the fitted value at the centre = constant term


def roughness(d, ok):
    w0 = design()
    win = sliding_window_view(d.astype(np.float64), (2 * R + 1, 2 * R + 1))
    okw = sliding_window_view(ok, (2 * R + 1, 2 * R + 1)).all(axis=(-1, -2))
    fit = np.tensordot(win, w0.reshape(2 * R + 1, 2 * R + 1), axes=([-2, -1], [0, 1]))
    res = d[R:-R, R:-R] - fit
    r = res[okw]
    return r, okw.sum()


def robust(r):
    return 1.4826 * np.median(np.abs(r - np.median(r))) if r.size else float("nan")


def control():
    rng = np.random.default_rng(1)
    y, x = np.mgrid[0:200, 0:200] / 200.0
    surf = 20 + 15 * x + 8 * y + 30 * x * x - 12 * x * y
    for s in (0.5, 1.0, 2.0):
        n = rng.normal(0, s, surf.shape)
        sm = gaussian_filter(surf + n, 1.5)
        r, _ = roughness(sm, np.ones_like(sm, bool))
        print(f"control: white noise of sd {s} frames per cell, smoothed as the engine smooths, reads "
              f"{robust(r):.3f} (so the statistic is about 0.05 x a per-cell white noise sd)")


def main():
    control()
    for tag in sys.argv[1:]:
        d, c, m = dc.depth_map(os.path.join(dc.ATLAS, tag))
        n = len(m["frames"])
        conf = c >= 20
        r, cnt = roughness(d, conf)
        sub = c >= 5
        print(f"{tag}: frames {n}; cells with a peak {np.mean(c > 0):.3f}, contrast>=5 {np.mean(sub):.3f}, "
              f">=20 {np.mean(conf):.3f}, filled {np.mean(c == 0):.3f}; roughness on {cnt} confident "
              f"cells: robust sigma {robust(r):.3f} frames, p90 |res| {np.percentile(np.abs(r), 90):.3f}, "
              f"p99 {np.percentile(np.abs(r), 99):.3f}")


if __name__ == "__main__":
    main()

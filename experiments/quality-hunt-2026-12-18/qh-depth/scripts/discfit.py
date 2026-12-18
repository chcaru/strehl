"""The defocus blur's growth per frame, from flat textured patches of the aligned focal volume.

usage: python discfit.py <vol.npy> <finedepth.npz> <out.txt>

Patches: 48 x 48 plane px whose fine depth (finedepth.py, contrast >= 10 on 90 % of pixels) varies by under
1.0 frame (robust sd), spread over the frame. Per patch: the frame nearest its depth is the sharp
reference; for frames k = best +- d, the uniform disc kernel of radius r (anti-aliased, 8 x
supersampled) that best maps the reference onto frame k (least squares with a free gain and offset,
on the inner 32 x 32) is found by a search over r; the same with a Gaussian of sigma s. The slope of
r with |d| is the disc radius per frame. Control: a reference blurred by a known disc of radius 4.0
is read back.
"""
import sys

import numpy as np
from scipy.ndimage import median_filter
from scipy.signal import fftconvolve

P, I = 48, 8          # patch, inner margin


def disc(r):
    if r < 0.05:
        k = np.zeros((1, 1)); k[0, 0] = 1; return k
    n = int(np.ceil(r)) + 1
    s = 8
    y, x = np.mgrid[-n:n + 1:1 / s, -n:n + 1:1 / s]
    m = (x * x + y * y <= r * r).astype(float)
    m = m[: (2 * n + 1) * s, : (2 * n + 1) * s].reshape(2 * n + 1, s, 2 * n + 1, s).mean((1, 3))
    return m / m.sum()


def gauss(sg):
    n = int(np.ceil(3 * sg)) + 1
    y, x = np.mgrid[-n:n + 1, -n:n + 1]
    k = np.exp(-(x * x + y * y) / (2 * max(sg, 1e-3) ** 2))
    return k / k.sum()


def fit(ref, tgt, kern, grid):
    best = (np.inf, np.nan)
    t = tgt[I:-I, I:-I].ravel()
    for r in grid:
        b = fftconvolve(ref, kern(r), mode="same")[I:-I, I:-I].ravel()
        A = np.stack([b, np.ones_like(b)], 1)
        coef, res, *_ = np.linalg.lstsq(A, t, rcond=None)
        e = np.sum((A @ coef - t) ** 2)
        if e < best[0]:
            best = (e, r)
    return best[1], best[0] / np.sum((t - t.mean()) ** 2)


def main():
    vpath, fpath, out = sys.argv[1:4]
    vol = np.load(vpath, mmap_mode="r")
    fd = np.load(fpath)
    dep, con = fd["depth"], fd["con"]
    K, H, W, _ = vol.shape
    rng = np.random.default_rng(3)
    lines = []
    # control
    ref = rng.normal(0, 1, (P, P))
    ref = fftconvolve(ref, gauss(0.7), mode="same")
    tgt = fftconvolve(ref, disc(4.0), mode="same")
    r, _ = fit(ref, tgt, disc, np.arange(0, 12, 0.25))
    lines.append(f"control: disc radius 4.0 planted -> {r:.2f}")
    pts = []
    for y in range(P, H - P, P):
        for x in range(P, W - P, P):
            d = dep[y:y + P, x:x + P]; c = con[y:y + P, x:x + P]
            if (c >= 10).mean() >= 0.9:
                sd = 1.4826 * np.median(np.abs(d - np.median(d)))
                if sd < 1.0:
                    pts.append((y, x, float(np.median(d))))
    rng.shuffle(pts)
    pts = pts[:40]
    lines.append(f"patches: {len(pts)}")
    rows = []
    for y, x, dm in pts:
        kb = int(round(dm))
        ref = np.asarray(vol[kb, y:y + P, x:x + P, 1], np.float64)
        for dd in (2, 4, 6, 8, 10, 12, 16, 20):
            for sgn in (-1, 1):
                k = kb + sgn * dd
                if not 0 <= k < K:
                    continue
                tgt = np.asarray(vol[k, y:y + P, x:x + P, 1], np.float64)
                r, er = fit(ref, tgt, disc, np.arange(0, 16, 0.25))
                s, es = fit(ref, tgt, gauss, np.arange(0.05, 8, 0.1))
                rows.append((y, x, dm, sgn * dd, r, er, s, es))
    rows = np.array(rows)
    np.save(out.replace(".txt", ".npy"), rows)
    for sgn, name in ((-1, "lower index"), (1, "higher index")):
        sel = np.sign(rows[:, 3]) == sgn
        dd = np.abs(rows[sel, 3])
        med = [(d, np.median(rows[sel][dd == d, 4]), np.median(rows[sel][dd == d, 6]),
                np.median(rows[sel][dd == d, 5]), np.median(rows[sel][dd == d, 7])) for d in np.unique(dd)]
        lines.append(f"{name}: |d| : median disc r, gaussian s, residual share disc / gauss")
        for m in med:
            lines.append(f"   {int(m[0]):2d} : r {m[1]:.2f}  s {m[2]:.2f}  res {m[3]:.3f} / {m[4]:.3f}")
        A = np.stack([dd, np.ones_like(dd)], 1)
        sl = np.linalg.lstsq(A[dd >= 6], rows[sel][dd >= 6, 4], rcond=None)[0]
        lines.append(f"   disc radius slope over |d| >= 6: {sl[0]:.3f} plane px per frame, intercept {sl[1]:.2f}")
    open(out, "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()

"""Fit each tile's through-focus curve (throughfocus.py's npz): peak position and FWHM in lens units, per band,
and the power a step of 34 or 51 keeps at its worst (the peak midway between kept planes) and on average
(the peak uniformly placed), from each tile's own fitted curve (DERIVED from MEASURED curves).

Tile test: the peak plane at least 6 planes from either end, no clipped site in the peak plane, and the peak
over 10 times the median absolute cross power of the planes more than 20 planes from the peak (the null; a
ground tile fails it). Fit: a parabola in log power over the planes at or over 0.25 of the peak (at least 5).

Usage: python -I tf_fit.py <tf-powers.npz> <out.txt>
"""
import sys

import numpy as np

z = np.load(sys.argv[1])
pos = z["z"]
L = []
for band in ("mid", "fine"):
    P = z[band]  # planes x ty x tx
    clip = z["clip"]
    n, th, tw = P.shape
    rows = []
    nulls = 0
    for ty in range(th):
        for tx in range(tw):
            c = P[:, ty, tx]
            k = int(np.argmax(c))
            if k < 6 or k > n - 7 or clip[k, ty, tx]:
                continue
            far = np.abs(np.arange(n) - k) > 20
            null = np.median(np.abs(c[far])) if far.sum() >= 5 else np.inf
            if not (c[k] > 10 * null):
                nulls += 1
                continue
            sel = c >= 0.25 * c[k]
            # keep the contiguous run around the peak
            lo = k
            while lo > 0 and sel[lo - 1]:
                lo -= 1
            hi = k
            while hi < n - 1 and sel[hi + 1]:
                hi += 1
            if hi - lo + 1 < 5:
                continue
            x = pos[lo:hi + 1]
            y = np.log(c[lo:hi + 1])
            a, b, cc = np.polyfit(x, y, 2)
            if a >= 0:
                continue
            x0 = -b / (2 * a)
            fwhm = 2 * np.sqrt(np.log(2) / -a)
            rows.append((ty, tx, x0, fwhm, c[k]))
    R = np.array(rows)
    f = R[:, 3]
    L.append(f"{band} band: tiles fitted {len(R)} (failed the peak test {nulls}); FWHM of power, lens units: "
             f"median {np.median(f):.0f}, p10 {np.percentile(f, 10):.0f}, p90 {np.percentile(f, 90):.0f}")
    # power kept by a coarser step from each tile's own Gaussian
    for step in (34, 51):
        worst = np.exp(-4 * np.log(2) * (step / 2 / f) ** 2)
        d = np.linspace(0, step / 2, 50)[None, :]
        avg = np.exp(-4 * np.log(2) * (d / f[:, None]) ** 2).mean(axis=1)
        L.append(f"  step {step} (worst offset {step / 2:.1f}): worst-case kept median {np.median(worst):.3f} "
                 f"(p10 {np.percentile(worst, 10):.3f}); average over offsets median {np.median(avg):.3f}")
    L.append(f"  step 17 is {17 / np.median(f):.2f} of the median FWHM")
open(sys.argv[2], "w", encoding="utf-8", newline="\n").write("\n".join(L) + "\n")
print("\n".join(L))

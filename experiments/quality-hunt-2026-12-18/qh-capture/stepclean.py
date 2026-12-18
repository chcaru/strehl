"""The step's own cost, with the placement held fixed (qh-capture, third pass).

Arms are renders of the same 64-plane capture with the full stack's alignment pinned (the full render's
cache, warp map included, copied in) and `STREHL_FRAME_PARITY=even` or `odd`: the fold takes every second
plane, the alignment solves every plane. So the arms differ from the full render only in which planes are
folded.

Green of each linear master; difference-of-Gaussian bands (sigma 0.5/1, 1/2, 2/4 px). The full render's
depth map (`result.depth.tif`: fractional plane index per 16 px cell, and the peak's contrast) classes
each cell by where its sharpest plane falls against the arm's planes: "on" (within 0.25 plane of an arm
plane) or "midway" (0.75 to 1.0 plane off). Per class, over the detailed cells (subject cells in the top
30 % of the full render's finest-band energy, contrast over 0):
- kept = sum(B_full * B_arm) / sum(B_full^2), and power = sum(B_arm^2) / sum(B_full^2);
- between the two step-34 arms, which share no plane: correlation sum(B_e * B_o) / sqrt(sum B_e^2 sum B_o^2).
Noise in smooth tones: subject cells in the lowest 30 % of finest-band energy and mid level: the finest
band's power over the full render's (photon noise averaged over fewer planes raises it).
The step's optical loss predicts kept lower midway than on a plane; the arms' own noise lowers both alike.

Usage: [STEP_DEPTH=<depth.tif>] python -I stepclean.py <full dir> <out.txt> <label>=<arm dir>:<even|odd> ...
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

full, out = sys.argv[1], sys.argv[2]
arms = []
for a in sys.argv[3:]:
    lab, rest = a.split("=", 1)
    d, par = rest.rsplit(":", 1)
    arms.append((lab, d, par))
BANDS = [(0.5, 1.0), (1.0, 2.0), (2.0, 4.0)]
CELL = 16


def green(d):
    return np.ascontiguousarray(tifffile.imread(d + "/master.tiff")[..., 1], dtype=np.float32)


def bands(x):
    return [ndi.gaussian_filter(x, s1) - ndi.gaussian_filter(x, s2) for s1, s2 in BANDS]


def cells(x):
    h, w = x.shape[0] // CELL, x.shape[1] // CELL
    return x[: h * CELL, : w * CELL].reshape(h, CELL, w, CELL).sum(axis=(1, 3))


def gshift(a, b, n=2048):
    h, w = a.shape
    y0, x0 = h // 2 - n // 2, w // 2 - n // 2
    win = np.outer(np.hanning(n), np.hanning(n))
    R = np.fft.fft2(a[y0:y0 + n, x0:x0 + n] * win) * np.conj(np.fft.fft2(b[y0:y0 + n, x0:x0 + n] * win))
    R /= np.maximum(np.abs(R), 1e-12)
    r = np.real(np.fft.ifft2(R))
    iy, ix = np.unravel_index(np.argmax(r), r.shape)
    return (iy - n if iy > n / 2 else iy), (ix - n if ix > n / 2 else ix)


F = green(full)
Fb = bands(F)
import os
dm = tifffile.imread(os.environ.get("STEP_DEPTH", full + "/result.depth.tif"))  # a render without restoration writes no depth map: take the pinned full render's
depth, contrast = dm[0], dm[1]
lvl = cells(F) / CELL ** 2
hh, ww = min(lvl.shape[0], depth.shape[0]), min(lvl.shape[1], depth.shape[1])
lvl, depth, contrast = lvl[:hh, :ww], depth[:hh, :ww], contrast[:hh, :ww]
EF = [cells(b * b)[:hh, :ww] for b in Fb]
subj = lvl > 4 * np.percentile(lvl, 10)
detailed = subj & (contrast > 0) & (EF[0] > np.percentile(EF[0][subj], 70))
smooth = subj & (EF[0] < np.percentile(EF[0][subj], 30)) & (lvl > np.percentile(lvl[subj], 25)) & (lvl < np.percentile(lvl[subj], 75))
lines = [f"cells {lvl.size}; subject {int(subj.sum())}; detailed {int(detailed.sum())}; smooth {int(smooth.sum())}"]
armbands = {}
for lab, d, par in arms:
    X = green(d)
    sy, sx = gshift(F, X)
    lines.append(f"{lab} ({par} planes): whole-pixel shift against the full render ({sy}, {sx}) px (0 expected: placement pinned)")
    Xb = bands(X)
    armbands[lab] = Xb
    off = (depth - (0 if par == "even" else 1)) / 2.0
    phase = np.abs(off - np.round(off)) * 2.0  # 0 on an arm plane, 1 midway
    on = detailed & (phase <= 0.25)
    mid = detailed & (phase >= 0.75)
    for i in range(3):
        num = cells(Fb[i] * Xb[i])[:hh, :ww]
        pw = cells(Xb[i] * Xb[i])[:hh, :ww]
        def k(m):
            return num[m].sum() / EF[i][m].sum(), pw[m].sum() / EF[i][m].sum(), int(m.sum())
        a, b, c = k(on), k(mid), k(detailed)
        lines.append(f"  band {i}: kept on-plane {a[0]:.3f} (power {a[1]:.3f}, n {a[2]}), midway {b[0]:.3f} (power {b[1]:.3f}, n {b[2]}), "
                     f"all detailed {c[0]:.3f} (power {c[1]:.3f}); midway minus on {b[0] - a[0]:+.3f}")
    sm = cells(Xb[0] * Xb[0])[:hh, :ww][smooth].sum() / EF[0][smooth].sum()
    lines.append(f"  smooth tones, finest band power over the full render's: {sm:.3f}")
labs = [a[0] for a in arms]
if len(labs) >= 2:
    A, B = armbands[labs[0]], armbands[labs[1]]
    for i in range(3):
        ab = cells(A[i] * B[i])[:hh, :ww]
        aa = cells(A[i] * A[i])[:hh, :ww]
        bb = cells(B[i] * B[i])[:hh, :ww]
        for name, m in (("detailed", detailed), ("smooth", smooth)):
            lines.append(f"{labs[0]} against {labs[1]}, band {i}, {name}: correlation {ab[m].sum() / np.sqrt(aa[m].sum() * bb[m].sum()):.3f}")
    # per-cell control map for the club etc.: kept of each arm in 64 px blocks
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("\n".join(lines))

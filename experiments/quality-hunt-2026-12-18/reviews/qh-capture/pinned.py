"""Third look at qh-capture's step test with the placement pinned (STREHL_FRAME_PARITY, the full render's warp
map): the arms are pixel-aligned with the full render, so no registration. Linear masters, green; per 16 px
cell (one depth-map cell) the finest band (DoG sigma 0.5 / 1.0 px) and the next (1.0 / 2.0): sums of full^2,
arm^2 and arm x full. Cells: "detailed" (subject, top 30 % of the full render's finest-band power), "smooth
dark" (subject cells in the darkest quarter of level whose finest-band power is in the lowest quarter).
Reported per arm: kept (projection) and POWER ratio on detailed cells, by depth phase (on an arm plane /
midway, from the full render's depth map), and the power ratio on smooth dark cells (noise).

Usage: python -I pinned.py <full dir> <out.txt> <label>=<arm dir>:<parity even|odd> ...
"""
import sys
from pathlib import Path

import numpy as np
import tifffile
from scipy import ndimage as ndi

full, out = Path(sys.argv[1]), Path(sys.argv[2])
F = tifffile.memmap(str(full / "master.tiff"))
import os
dep = tifffile.imread(str(Path(os.environ.get("DEPTH_DIR", str(full))) / "result.depth.tif"))  # DEPTH_DIR: a render of the same capture with a depth map
idx, con = dep[0], dep[1]
H, W = F.shape[:2]
C = 16
ch, cw = idx.shape
S = 512  # strip height, with a margin of 8


def bands(x):
    g05, g1, g2 = (ndi.gaussian_filter(x, s) for s in (0.5, 1.0, 2.0))
    return g05 - g1, g1 - g2


def cellsum(z):
    h, w = z.shape[0] // C, z.shape[1] // C
    return z[: h * C, : w * C].reshape(h, C, w, C).sum(axis=(1, 3))


def sums(X):
    acc = {k: np.zeros((ch, cw)) for k in ("ff0", "aa0", "af0", "ff1", "aa1", "af1", "lvl")}
    for y0 in range(0, H, S):
        ya, yb = max(0, y0 - 8), min(H, y0 + S + 8)
        a = np.asarray(F[ya:yb, :, 1], dtype=np.float64)
        b = np.asarray(X[ya:yb, :, 1], dtype=np.float64)
        fa, fb = bands(a), bands(b)
        sl = slice(y0 - ya, y0 - ya + min(S, H - y0))
        cy0, n = y0 // C, min(S, H - y0) // C
        for k in (0, 1):
            acc[f"ff{k}"][cy0:cy0 + n] = cellsum(fa[k][sl] ** 2)[:, :cw]
            acc[f"aa{k}"][cy0:cy0 + n] = cellsum(fb[k][sl] ** 2)[:, :cw]
            acc[f"af{k}"][cy0:cy0 + n] = cellsum(fa[k][sl] * fb[k][sl])[:, :cw]
        acc["lvl"][cy0:cy0 + n] = cellsum(a[sl])[:, :cw] / C ** 2
    return acc


L = []
for spec in sys.argv[3:]:
    lab, rest = spec.split("=", 1)
    d, par = rest.rsplit(":", 1)
    X = tifffile.memmap(str(Path(d) / "master.tiff"))
    s = sums(X)
    lvl = s["lvl"]
    subj = (con > 0) & (lvl > 4 * np.percentile(lvl, 10))
    det = subj & (s["ff0"] > np.percentile(s["ff0"][subj], 70))
    dark = subj & (lvl < np.percentile(lvl[subj], 25))
    smooth = dark & (s["ff0"] < np.percentile(s["ff0"][dark], 25))
    off = np.abs(idx - 2 * np.round(idx / 2)) if par == "even" else np.abs((idx - 1) - 2 * np.round((idx - 1) / 2))
    L.append(f"== {lab} ({d}, keeps the {par} planes): detailed cells {det.sum()}, smooth dark cells {smooth.sum()}")
    for name, m in (("all detailed", det), ("on an arm plane (< 0.25)", det & (off < 0.25)), ("midway (> 0.75)", det & (off > 0.75))):
        r = [s["af0"][m].sum() / s["ff0"][m].sum(), s["aa0"][m].sum() / s["ff0"][m].sum(),
             s["af1"][m].sum() / s["ff1"][m].sum(), s["aa1"][m].sum() / s["ff1"][m].sum()]
        L.append(f"  {name}: finest kept {r[0]:.3f} power {r[1]:.3f}; next band kept {r[2]:.3f} power {r[3]:.3f}; cells {m.sum()}")
    L.append(f"  smooth dark: finest power {s['aa0'][smooth].sum() / s['ff0'][smooth].sum():.3f}, next band "
             f"{s['aa1'][smooth].sum() / s['ff1'][smooth].sum():.3f}")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))

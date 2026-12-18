"""Third look: the focus drift at 60,680 under hold 2, estimated independently of the lane's drift.py.

Through-focus per tile: this review's throughfocus.py powers (member 1 of the product stack's 64 base groups,
green lattices' cross power, fine band 0.15-0.25 cycles a photosite, 128-sample tiles); a Gaussian in lens
position fitted per tile (log power over the planes at or over 0.25 of the peak) gives z0 and s (power
~ exp(-(z - z0)^2 / (2 s^2))). Held detail over time: the lane's per-group tile powers of the 26 held 8 s
groups at 60,680 (C, C2, E-R4's 8 s; `stillness powers`, B2, contrast units, same 128-sample tile grid).
For each tile clear in every group, the slope of ln B2 against minutes. If the effective focus moves at v
units a minute, d ln P / dt = -(60680 - z0) / s^2 * v, plus a term common to all tiles (blur, lamp colour).
(Tiles: unclipped, level over 40 DN and B2 positive in every group; peak within 3 s of 60,680; band from TF_BAND,
fine or mid.) Fit: slope_tile = a + v * x_tile with x_tile = -(60680 - z0) / s^2, weighted by nothing; error by bootstrap
over tiles; placebo: x shuffled across tiles.
Sign: v < 0 means the plane in focus at 60,680 moves toward lower lens positions (tiles whose peak lies below
60,680 gain).

Usage: python -I drift.py <tf-powers.npz> <powers dir> <out.txt>
"""
import json
import sys
from pathlib import Path

import numpy as np

z = np.load(sys.argv[1])
pdir, out = Path(sys.argv[2]), Path(sys.argv[3])
import os
pos, P = z["z"], z[os.environ.get("TF_BAND", "fine")]
n, th, tw = P.shape
fit = {}
for ty in range(th):
    for tx in range(tw):
        c = P[:, ty, tx]
        k = int(np.argmax(c))
        if k < 3 or k > n - 4 or c[k] <= 0:
            continue
        sel = c >= 0.25 * c[k]
        lo, hi = k, k
        while lo > 0 and sel[lo - 1]:
            lo -= 1
        while hi < n - 1 and sel[hi + 1]:
            hi += 1
        if hi - lo + 1 < 5:
            continue
        a2, a1, a0 = np.polyfit(pos[lo:hi + 1], np.log(c[lo:hi + 1]), 2)
        if a2 >= 0:
            continue
        z0, s2 = -a1 / (2 * a2), -1 / (2 * a2)
        if not (pos[0] <= z0 <= pos[-1]) or abs(z0 - 60680) > 3 * np.sqrt(s2):
            continue
        fit[ty * tw + tx] = (z0, s2)
runs = ["stack-1797596038605-115392", "stack-1797596728526-115392", "stack-1797596779884-115392",
        "stack-1797596831223-115392", "stack-1797596882586-115392", "stack-1797596933851-115392",
        "stack-1797596984987-115392", "stack-1797598138023-115392", "stack-1797598250688-115392",
        "stack-1797598362912-115392", "stack-1797598483732-115392"]
G = []
for r in runs:
    for g in json.load(open(pdir / f"{r}.json", encoding="utf-8")):
        if abs((g["shutter_s"] or 0) - 8.0) < 1e-3:
            G.append(g)
t = np.array([g["captured_unix_ms"] / 60000.0 for g in G])
t -= t.min()
ntile = len(G[0]["level"])
ok = np.ones(ntile, bool)
for g in G:
    ok &= ~np.array(g["clipped"]) & (np.array(g["level"]) > 40) & (np.array(g["cross"])[:, 1] > 0)
tiles = [i for i in range(ntile) if ok[i] and i in fit]
B2 = np.array([[g["cross"][i][1] for g in G] for i in tiles])
slope = np.array([np.polyfit(t, np.log(b), 1)[0] for b in B2])
x = np.array([-(60680 - fit[i][0]) / fit[i][1] for i in tiles])
A = np.column_stack([np.ones_like(x), x])
coef = np.linalg.lstsq(A, slope, rcond=None)[0]
rng = np.random.default_rng(3)
bs = []
for _ in range(4000):
    j = rng.integers(0, len(x), len(x))
    bs.append(np.linalg.lstsq(A[j], slope[j], rcond=None)[0][1])
pl = []
for _ in range(4000):
    xs = rng.permutation(x)
    pl.append(np.linalg.lstsq(np.column_stack([np.ones_like(xs), xs]), slope, rcond=None)[0][1])
front = slope[np.array([fit[i][0] < 60680 for i in tiles])]
back = slope[np.array([fit[i][0] >= 60680 for i in tiles])]
L = [f"held 8 s groups {len(G)} over {t.max():.1f} min; tiles clear in all and fitted {len(tiles)} "
     f"(of {len(fit)} fitted through focus); fitted s median {np.median([np.sqrt(fit[i][1]) for i in tiles]):.0f} units",
     f"tiles peaking below 60,680: {len(front)}, ln B2 slope median {100 * np.median(front):+.3f} % a minute; "
     f"above: {len(back)}, {100 * np.median(back):+.3f} % a minute",
     f"drift v = {coef[1]:+.4f} units a minute (bootstrap over tiles sd {np.std(bs):.4f}, 95 % "
     f"[{np.percentile(bs, 2.5):+.4f}, {np.percentile(bs, 97.5):+.4f}]); common term {100 * coef[0]:+.3f} % a minute",
     f"placebo (x shuffled): sd {np.std(pl):.4f}, |v| / sd {abs(coef[1]) / np.std(pl):.1f}"]
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))

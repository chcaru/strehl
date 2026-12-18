"""Review of qh-raw: do the warm 8 s hot sites reach the close-up's master once the render's geometry is
allowed for?

The lane matched hot sites (sensor active-area coordinates) to specks (master coordinates) as if the two
were the same grid. The render log says the field of view was scaled to 0.9872 about the centre so that
every frame covers every pixel, and every plane is placed against reference plane 32 with a scale that
varies with focus (Chebyshev degree 3). So a fixed sensor site lands at u = c + (x - c) / s_p + t_p in
the master, s_p near 0.987 and different per plane. This scans s over 0.95 .. 1.05 (u = c + (x - c) * a,
a = 1 / s) and counts, for the hot sites on the ground, the share with a speck within R of the mapped
point, against a placebo of the same list shifted 40 to 90 px. A real link shows as a peak in a.

Usage: python hotmap.py MASTER HOT.npz SPECKS.npy MINEX R OUT.tsv
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage
from scipy.spatial import cKDTree

master, hotf, speckf, minex, R, out = sys.argv[1:7]
minex, R = float(minex), float(R)
m = tifffile.memmap(master)
H, W = m.shape[:2]
G = np.array(m[..., 1])
ground = ndimage.uniform_filter(G, 9) < 3e-3
del G
pts = np.load(speckf)
tree = cKDTree(pts[:, :2].astype(float))
z = np.load(hotf)
sel = z["ex"] >= minex
hx, hy, hc = z["x"][sel].astype(float), z["y"][sel].astype(float), z["c"][sel]
cx, cy = W / 2.0, H / 2.0
print(f"master {W} x {H}; hot sites >= {minex} DN: {sel.sum()}; specks {len(pts)}")
rng = np.random.default_rng(5)
shifts = [rng.choice([-1, 1], 2) * rng.uniform(40, 90, 2) for _ in range(12)]


def rate(a, dx=0.0, dy=0.0):
    u = cx + (hx - cx) * a + dx
    v = cy + (hy - cy) * a + dy
    ok = (u >= 0) & (u < W) & (v >= 0) & (v < H)
    ok[ok] &= ground[v[ok].astype(int), u[ok].astype(int)]
    if ok.sum() == 0:
        return np.nan, 0
    d, _ = tree.query(np.stack([u[ok], v[ok]], 1), distance_upper_bound=R)
    return np.isfinite(d).mean(), int(ok.sum())


rows = []
for a in np.arange(0.95, 1.0501, 0.001):
    r, n = rate(a)
    p = np.array([rate(a, *s)[0] for s in shifts])
    rows.append((a, r, n, np.nanmean(p), np.nanstd(p)))
with open(out, "w") as f:
    f.write("a\tmatch\tn_ground\tplacebo_mean\tplacebo_sd\n")
    for a, r, n, pm, ps in rows:
        f.write(f"{a:.4f}\t{r:.4f}\t{n}\t{pm:.4f}\t{ps:.4f}\n")
best = max(rows, key=lambda t: (t[1] - t[3]) / max(t[4], 1e-4))
print(f"a = 1 (the lane's mapping): match {rows[50][1]:.4f} placebo {rows[50][3]:.4f} +- {rows[50][4]:.4f}")
print(f"a = 1/0.9872 = {1 / 0.9872:.4f}: " + str([r for r in rows if abs(r[0] - 1 / 0.9872) < 0.0006]))
print(f"best a {best[0]:.4f}: match {best[1]:.4f} (n {best[2]}) placebo {best[3]:.4f} +- {best[4]:.4f}")

"""Review of qh-raw: how many of the close-up's ground specks lie on the trails of the sensor's hot sites?

`hotmap.py` found the hot sites reach the master along radial trails u = c + (x - c) * a, a from about
1.002 to 1.025 (the coverage scale 1 / 0.9872 and the planes' focus-dependent scale). Here every hot site
over MINEX is drawn as that segment (a in A0 .. A1, step 0.0005) and a speck counts as on a trail when it
lies within R px of a segment point. Placebo: the same list shifted by 40 to 90 px (12 draws). Also: the
share of matched specks whose channel is the hot site's CFA colour (chance about a third), and per hot
site the number of specks on its trail.

Usage: python hottrail.py MASTER HOT.npz SPECKS.npy R A0 A1 MINEX [MINEX ...]
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage
from scipy.spatial import cKDTree

master, hotf, speckf = sys.argv[1:4]
R, a0, a1 = float(sys.argv[4]), float(sys.argv[5]), float(sys.argv[6])
mins = [float(v) for v in sys.argv[7:]]
m = tifffile.memmap(master)
H, W = m.shape[:2]
G = np.array(m[..., 1])
ground = ndimage.uniform_filter(G, 9) < 3e-3
del G
pts = np.load(speckf)
sxy = pts[:, :2].astype(float)
cx, cy = W / 2.0, H / 2.0
z = np.load(hotf)
print(f"hot list {len(z['x'])} sites, ex from {z['ex'].min():.1f} DN; specks {len(pts)} "
      f"(R {np.sum(pts[:, 2] == 0)}, G {np.sum(pts[:, 2] == 1)}, B {np.sum(pts[:, 2] == 2)})")
A = np.arange(a0, a1 + 1e-9, 0.0005)
rng = np.random.default_rng(9)
shifts = [(0.0, 0.0)] + [tuple(rng.choice([-1, 1], 2) * rng.uniform(40, 90, 2)) for _ in range(12)]


def trail_match(hx, hy, dx, dy):
    u = (cx + (hx[:, None] - cx) * A[None, :] + dx).ravel()
    v = (cy + (hy[:, None] - cy) * A[None, :] + dy).ravel()
    owner = np.repeat(np.arange(len(hx)), len(A))
    t = cKDTree(np.stack([u, v], 1))
    d, i = t.query(sxy, distance_upper_bound=R)
    hit = np.isfinite(d)
    return hit, np.where(hit, owner[np.minimum(i, len(owner) - 1)], -1)


for mn in mins:
    sel = z["ex"] >= mn
    hx, hy, hc = z["x"][sel].astype(float), z["y"][sel].astype(float), z["c"][sel]
    # Only hot sites whose trail midpoint lies on the ground.
    am = 0.5 * (a0 + a1)
    um = np.clip((cx + (hx - cx) * am).astype(int), 0, W - 1)
    vm = np.clip((cy + (hy - cy) * am).astype(int), 0, H - 1)
    g = ground[vm, um]
    hx, hy, hc = hx[g], hy[g], hc[g]
    res = [trail_match(hx, hy, *s) for s in shifts]
    hit, own = res[0]
    plac = np.array([r[0].mean() for r in res[1:]])
    site_rgb = np.array([0, 1, 1, 2])[hc[own[hit]]]
    colour_ok = (site_rgb == pts[hit, 2]).mean() if hit.any() else np.nan
    per_site = np.bincount(own[hit], minlength=len(hx))
    print(f"hot >= {mn:g} DN on the ground: {len(hx)} sites; specks on their trails {hit.sum()} = "
          f"{100 * hit.mean():.2f} % (placebo {100 * plac.mean():.2f} +- {100 * plac.std():.2f} %); "
          f"matched specks in the site's own colour {100 * colour_ok:.1f} %; hot sites with >= 1 speck "
          f"{100 * (per_site > 0).mean():.1f} %, median specks per such site "
          f"{np.median(per_site[per_site > 0]) if (per_site > 0).any() else 0:.0f}")

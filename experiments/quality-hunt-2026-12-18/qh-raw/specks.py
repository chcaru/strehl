"""Are the single-pixel colour specks on a master's dark ground the sensor's hot sites?

Master (float RGB, the engine's scene-linear output, the active area's geometry). On the ground (green
smoothed over 9 x 9 under GROUND) a speck is a pixel whose channel exceeds its 5 x 5 median by more than
K times that channel's robust noise over the ground. Hot sites come from tonight's darks (`darks2.py` lists,
active-area coordinates; their colour is the CFA colour of the site). A speck matches when a hot site lies
within R px. The placebo: the same hot list shifted by 16 offsets of 40 to 90 px, the share of specks that
match by chance. Also reported: the share of hot sites on the ground that have a speck within R (how many
hot sites reach the picture), against the same placebo.
Usage: python specks.py MASTER HOT.npz MINEX R [K]
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage
from scipy.spatial import cKDTree

master, hotf, minex, R = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
K = float(sys.argv[5]) if len(sys.argv) > 5 else 8.0
m = tifffile.memmap(master)
G = np.array(m[..., 1])
ground = ndimage.uniform_filter(G, 9) < 3e-3
print(f"ground share {ground.mean():.3f}")
pts = []
for c in range(3):
    ch = np.array(m[..., c])
    res = ch - ndimage.median_filter(ch, 5)
    sig = 1.4826 * np.median(np.abs(res[ground]))
    sp = ground & (res > K * sig)
    ys, xs = np.nonzero(sp)
    print(f"channel {'RGB'[c]}: noise {sig:.2e}, specks {len(xs)}, median excess {np.median(res[sp]) / sig if len(xs) else 0:.1f} sigma")
    pts += [(x, y, c) for x, y in zip(xs, ys)]
    del ch, res
pts = np.array(pts)
z = np.load(hotf)
sel = z["ex"] >= minex
hx, hy, hc = z["x"][sel], z["y"][sel], z["c"][sel]
onground = ground[np.clip(hy, 0, G.shape[0] - 1), np.clip(hx, 0, G.shape[1] - 1)]
hx, hy, hc = hx[onground], hy[onground], hc[onground]
print(f"hot sites >= {minex} DN: {sel.sum()}, on the ground {len(hx)}")
sp_tree = cKDTree(pts[:, :2])


def rates(dx, dy):
    t = cKDTree(np.stack([hx + dx, hy + dy], 1))
    d, _ = t.query(pts[:, :2], distance_upper_bound=R)
    speck_hit = np.isfinite(d).mean()
    d2, _ = sp_tree.query(np.stack([hx + dx, hy + dy], 1), distance_upper_bound=R)
    hot_hit = np.isfinite(d2).mean()
    return speck_hit, hot_hit


real = rates(0, 0)
rng = np.random.default_rng(3)
plac = np.array([rates(*(rng.choice([-1, 1], 2) * rng.uniform(40, 90, 2))) for _ in range(16)])
print(f"R = {R}: specks within R of a hot site {100 * real[0]:.2f} % (placebo {100 * plac[:, 0].mean():.2f} +- "
      f"{100 * plac[:, 0].std():.2f}); hot sites with a speck within R {100 * real[1]:.1f} % (placebo "
      f"{100 * plac[:, 1].mean():.1f} +- {100 * plac[:, 1].std():.1f})")
# colour agreement for matched pairs: CFA colour of the site against the speck's channel
t = cKDTree(np.stack([hx, hy], 1))
d, i = t.query(pts[:, :2], distance_upper_bound=R)
ok = np.isfinite(d)
site_rgb = np.array([0, 1, 1, 2])[hc[i[ok]]]
print(f"matched specks whose channel equals the site's colour: {100 * (site_rgb == pts[ok, 2]).mean():.1f} % "
      f"(chance about 33 %)")
np.save(sys.argv[2].replace(".npz", "-specks.npy"), pts)

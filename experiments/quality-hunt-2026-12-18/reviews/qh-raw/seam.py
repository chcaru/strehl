"""Review of qh-raw entry 01: an instrument with power for the plane-to-plane level step.

On the night-11 close-up's master (lane qh-atlas's n11-decode8, read-only), a level change is planted on
one plane's share of the picture and looked at, at native scale, through qh-atlas's fixed transform T1
(crop.py), beside the same crop unplanted. The plane's share comes from the render's depth map (fractional
index of the sharpest plane per 16 x 16 px cell, interpolated bilinearly to pixels):
  hard  1 where the interpolated index rounds to K, else 0, then a Gaussian of 2 px (an election that takes
        the plane whole and blends it over the finest pyramid band): the worst case for a seam;
  soft  exp(-(d - K)^2 / (2 * 0.6^2)) (a plane's weight falling over about a plane each way).
A planted step s on plane K multiplies the master by 1 + s * w. The real stack's own level series (the
lane's product-plane-level.npy, planes 1 to 64) is also planted whole: 1 + T * sum_k L_k w_k, T = 1 (full
transfer, the worst case) and T = 1/3 (the photometric lane's largest measured transfer).

Windows: 400 px squares chosen where index K meets index K + 1 on lit subject; the most and least
textured of the best-covered candidates, and the lane's own q09 window.
Usage: python seam.py RUNDIR LEVELS.npy K OUTDIR
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage

sys.path.insert(0, "C:/strehl-scratch/impl/qh-atlas/scripts")
import crop as atl  # noqa: E402

run, levf, K, outd = pathlib.Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), pathlib.Path(sys.argv[4])
outd.mkdir(parents=True, exist_ok=True)
L = np.load(levf)
t = tifffile.TiffFile(run / "result.depth.tif")
dep, con = t.pages[0].asarray(), t.pages[1].asarray()
mm = tifffile.memmap(run / "master.tiff")
H, W = mm.shape[:2]
CELL = 16
S = 400
valid = con > 0
r = np.rint(dep)
meet = valid & (r == K) & (ndimage.maximum_filter(np.where(valid, r, -1), 3) == K + 1)
lum = None


def window_scores():
    n = S // CELL
    cand = []
    cnt = ndimage.uniform_filter(meet.astype(float), n) * n * n
    for cy in range(n // 2, dep.shape[0] - n // 2, n // 2):
        for cx in range(n // 2, dep.shape[1] - n // 2, n // 2):
            cov = (r[cy - n // 2:cy + n // 2, cx - n // 2:cx + n // 2] == K).mean()
            if cnt[cy, cx] >= 6 and 0.2 <= cov <= 0.9 and valid[cy - n // 2:cy + n // 2, cx - n // 2:cx + n // 2].mean() > 0.9:
                ox, oy = (cx - n // 2) * CELL, (cy - n // 2) * CELL
                g = np.asarray(mm[oy:oy + S:4, ox:ox + S:4, 1], np.float32)
                tex = float(np.std(np.log(np.maximum(g, 1e-5)) - ndimage.gaussian_filter(np.log(np.maximum(g, 1e-5)), 6)))
                cand.append((cnt[cy, cx], tex, ox, oy, float(np.median(g))))
    return cand


cand = window_scores()
cand.sort(key=lambda c: -c[0])
best = cand[:12]
chosen = [("smooth", min(best, key=lambda c: c[1])), ("textured", max(best, key=lambda c: c[1]))]
chosen.append(("lane-q09", (0, 0.0, 4112, 5216, 0.0)))
print(f"candidates {len(cand)}; chosen {[(n, c[2], c[3], round(c[1], 3)) for n, c in chosen]}")


def depth_px(ox, oy):
    # Cell centres at (i + 0.5) * CELL; bilinear to pixels.
    ys = (np.arange(oy, oy + S) + 0.5) / CELL - 0.5
    xs = (np.arange(ox, ox + S) + 0.5) / CELL - 0.5
    yy, xx = np.meshgrid(ys, xs, indexing="ij")
    d = ndimage.map_coordinates(dep, [yy, xx], order=1, mode="nearest")
    v = ndimage.map_coordinates(valid.astype(float), [yy, xx], order=1, mode="nearest") > 0.5
    return d, v


def weights(d, v, k, kind):
    if kind == "hard":
        w = ((np.rint(d) == k) & v).astype(np.float32)
        return ndimage.gaussian_filter(w, 2.0)
    return np.where(v, np.exp(-((d - k) ** 2) / (2 * 0.6 ** 2)), 0.0).astype(np.float32)


def level_field(d, v, kind):
    if kind == "hard":
        f = np.where(v, L[np.clip(np.rint(d).astype(int), 0, len(L) - 1)], 0.0).astype(np.float32)
        return ndimage.gaussian_filter(f, 2.0)
    ks = np.arange(len(L))[:, None, None]
    w = np.exp(-((d[None] - ks) ** 2) / (2 * 0.6 ** 2))
    w = w / np.maximum(w.sum(0), 1e-9)
    return np.where(v, (w * L[:, None, None]).sum(0), 0.0).astype(np.float32)


def tile(a):
    return (np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8)


caps = []
for name, c in chosen:
    ox, oy = c[2], c[3]
    kind0, a = atl.read_region(run / "master.tiff", ox, oy, S, S)
    d, v = depth_px(ox, oy)
    base = atl.show(kind0, a, "T1")
    rule = np.ones((S, 4, 3), np.float32)
    for model in ("hard", "soft"):
        w = weights(d, v, K, model)
        for s in (-0.01, -0.02, -0.05, -0.11):
            p = atl.show(kind0, a * (1 + s * w)[..., None], "T1")
            fn = f"seam-{name}-{model}-plane{K + 1}-{int(round(-100 * s))}pc-{ox}-{oy}-{S}-T1.png"
            Image.fromarray(tile(np.concatenate([base, rule, p], 1))).save(outd / fn)
            caps.append(f"{fn}: master n11-decode8, origin ({ox}, {oy}), {S} px, native, transform T1 (qh-atlas "
                        f"crop.py). Left unplanted; right plane {K + 1} (depth index {K}) planted at {100 * s:+.0f} % "
                        f"({model} share; index {K} covers {int((np.rint(d) == K).mean() * 100)} % of the window).")
        for T in (1.0, 1 / 3):
            f = level_field(d, v, model)
            p = atl.show(kind0, a * (1 + T * f)[..., None], "T1")
            fn2 = f"seam-{name}-{model}-realseries-T{T:.2f}-{ox}-{oy}-{S}-T1.png"
            Image.fromarray(tile(np.concatenate([base, rule, p], 1))).save(outd / fn2)
            caps.append(f"{fn2}: as above; right: the stack's own plane-level series planted whole at transfer "
                        f"{T:.2f} (the series field before the transfer spans {100 * f.min():+.2f} .. {100 * f.max():+.2f} % in this window).")
    # A map of where plane K sits, for orientation.
    w = weights(d, v, K, "hard")
    m = base.copy()
    m[w > 0.5] = 0.5 * m[w > 0.5] + 0.5 * np.array([1.0, 0.0, 0.0])
    Image.fromarray(tile(m)).save(outd / f"seam-{name}-where-plane{K + 1}-{ox}-{oy}-{S}.png")
(outd / "captions-seam.txt").write_text("\n".join(caps) + "\n")
print("\n".join(caps))

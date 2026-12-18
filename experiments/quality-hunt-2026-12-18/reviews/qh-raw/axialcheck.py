"""Review of qh-raw entry 02: red's and blue's sharpest plane against green's on the night-11 close-up, by an
estimator of this review's own.

Member 1 of every base plane. Per colour lattice (R, G1, G2, B), the fine-detail energy per 64 x 64 lattice
tile: the mean square of a difference-of-Gaussians band (sigma 0.7 minus sigma 1.6 lattice px), less the
same band's mean square on the noise model alone (g S + RN^2 per sample, carried through the band's
gain), so that a defocused tile reads near zero. Per tile and colour, the peak plane: the centroid of the
energy over the planes within 50 % of its maximum (no parabola, no smoothing: a different estimator from
the lane's and the engine's). Tiles kept where green's peak is interior (3 or more planes from each end),
green's maximum is at least 20 times its noise term, and the colour's maximum at least 5 times. Reported:
the median offset of R, B and G2 from G1 (G2 is the null), in planes, and red's energy kept at green's
peak plane over its own maximum (median and 10th percentile).

Usage: python axialcheck.py RUN GAIN RN OUT.npz
"""
import os
import sys

import numpy as np
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio_review as rio  # noqa: E402

run, gain, rn, outf = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]), sys.argv[4]
idx = rio.frame_index(run)
names = sorted(((v["plane"], k) for k, v in idx.items() if v["member"] == 1 and v["tier"] == "base"))
T = 64
E, N = [], []
for p, name in names:
    a, info = rio.read_straw(os.path.join(run, name + ".straw"))
    act, _ = rio.active(a, info)
    blk = float(np.mean(info["black"]))
    lats = [act[0::2, 0::2], act[0::2, 1::2], act[1::2, 0::2], act[1::2, 1::2]]
    e_p, n_p = [], []
    for l in lats:
        x = l.astype(np.float32) - blk
        band = ndimage.gaussian_filter(x, 0.7) - ndimage.gaussian_filter(x, 1.6)
        # The band's gain on white noise: sum of the squared kernel, measured once on unit noise.
        if not hasattr(sys.modules[__name__], "_kg"):
            z = np.random.default_rng(0).standard_normal((512, 512)).astype(np.float32)
            globals()["_kg"] = float(np.var(ndimage.gaussian_filter(z, 0.7) - ndimage.gaussian_filter(z, 1.6)))
        h, w = (x.shape[0] // T) * T, (x.shape[1] // T) * T
        b2 = (band[:h, :w] ** 2).reshape(h // T, T, w // T, T).mean(axis=(1, 3))
        S = np.maximum(x[:h, :w], 0).reshape(h // T, T, w // T, T).mean(axis=(1, 3))
        noise = _kg * (gain * S + rn * rn)  # noqa: F821
        e_p.append(b2 - noise)
        n_p.append(noise)
    E.append(e_p)
    N.append(n_p)
    print(f"plane {p} read", flush=True)
E, N = np.array(E), np.array(N)  # planes, colour, ty, tx
np.savez_compressed(outf, E=E, N=N)
P = E.shape[0]


def peak(e):
    m = e.max(0)
    w = np.where(e >= 0.5 * m[None], e, 0.0)
    return (w * np.arange(P)[:, None, None]).sum(0) / np.maximum(w.sum(0), 1e-12), m


pk, mx = zip(*[peak(E[:, c]) for c in range(4)])
nmax = N.max(0)
g = pk[1]
ok = (g >= 3) & (g <= P - 4) & (mx[1] >= 20 * nmax[1])
for c, lab in ((0, "R"), (3, "B"), (2, "G2 (null)")):
    sel = ok & (mx[c] >= 5 * nmax[c])
    d = (pk[c] - g)[sel]
    print(f"{lab}: tiles {sel.sum()}, offset from G1 median {np.median(d):+.2f} planes (IQR {np.percentile(d, 25):+.2f} .. "
          f"{np.percentile(d, 75):+.2f})")
sel = ok & (mx[0] >= 5 * nmax[0])
gi = np.clip(np.rint(g).astype(int), 0, P - 1)
kept = np.take_along_axis(E[:, 0], gi[None], 0)[0] / np.maximum(mx[0], 1e-12)
print(f"R fine energy kept at green's peak plane: median {np.median(kept[sel]):.3f}, p10 {np.percentile(kept[sel], 10):.3f} "
      f"(energy, not amplitude: amplitude is its square root, median {np.sqrt(np.median(kept[sel])):.3f})")

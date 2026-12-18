"""Lead 6 by band: red's and blue's amplitude at green's sharpest plane, per tile, in three bands.

Base member 1 of every plane. On each colour's own lattice (2 sensor px pitch): band energies per 64x64
lattice tile for a fine band (4-neighbour Laplacian), a mid band (difference of Gaussians, sigma 0.7 and
1.4 lattice px) and a coarse band (sigma 1.4 and 2.8). Each energy has its noise bias removed under the
profile's model (sum of squared kernel taps times the variance). Per tile with a significant green peak
inside the stack (planes 3..n-4): peak plane per colour and band (parabola on a 3-plane smoothed curve),
and kept = sqrt(E_c(at green's peak plane) / E_c(own peak)). The chroma path of the default four-shot
render (colour carry) keeps red and blue's own content only below about 0.19 cycles per sensor px
(Gaussian sigma 1 px on R-G), so the mid and coarse bands are the ones a picture shows.

Usage: python axialband.py RUN OUTNPZ [--every K]
"""
import argparse
import os

import numpy as np
from scipy import ndimage

import rawio

G, RN = 0.4040, 1.334
T = 64
ap = argparse.ArgumentParser()
ap.add_argument("run")
ap.add_argument("out")
ap.add_argument("--every", type=int, default=1)
a = ap.parse_args()
fi = rawio.frame_index(a.run)
last = {}
for n, d in fi.items():
    if d["tier"] == "base" and d["member"] == 1:
        if d["plane"] not in last or n > last[d["plane"]]:
            last[d["plane"]] = n
planes = sorted(last)[:: a.every]


def impulse_ss(fn):
    z = np.zeros((41, 41), np.float32)
    z[20, 20] = 1
    return float((fn(z) ** 2).sum())


lap = lambda x: ndimage.convolve(x, np.array([[0, 1, 0], [1, -4, 1], [0, 1, 0]], np.float32), mode="reflect")
dog1 = lambda x: ndimage.gaussian_filter(x, 0.7) - ndimage.gaussian_filter(x, 1.4)
dog2 = lambda x: ndimage.gaussian_filter(x, 1.4) - ndimage.gaussian_filter(x, 2.8)
bands = (("fine", lap), ("mid", dog1), ("coarse", dog2))
ss = {b: impulse_ss(f) for b, f in bands}


def tsum(x):
    h, w = x.shape[0] // T * T, x.shape[1] // T * T
    return x[:h, :w].reshape(h // T, T, w // T, T).sum(axis=(1, 3))


E = []
tmp = os.path.join(rawio.TMP, "axial-" + os.path.basename(a.run.rstrip("/\\")))
for i, pl in enumerate(planes):
    p = rawio.restore(os.path.join(a.run, last[pl] + ".straw"), tmp)
    arr, info = rawio.read_tiff(p)
    os.remove(p)
    act, _ = rawio.active(arr, info)
    per = []
    for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1)):
        x = act[dy::2, dx::2].astype(np.float32) - 512
        var = tsum(G * np.clip(x, 0, None) + RN ** 2)
        per.append([tsum(f(x) ** 2) - ss[b] * var for b, f in bands])
    E.append(per)
    if i % 25 == 0:
        print(f"  {i + 1}/{len(planes)}", flush=True)
E = np.array(E, np.float32)  # planes x 4 colours x 3 bands x ty x tx
np.savez_compressed(a.out, E=E, planes=np.array(planes),
                    focus=np.array([fi[last[p]]["focus"] for p in planes]))
n = E.shape[0]


def pk(c):
    s = np.convolve(np.pad(c, 1, mode="edge"), np.ones(3) / 3, mode="valid")
    i = int(np.argmax(s))
    if 0 < i < n - 1:
        y0, y1, y2 = s[i - 1], s[i], s[i + 1]
        den = y0 - 2 * y1 + y2
        off = 0.5 * (y0 - y2) / den if den < 0 else 0
        return i + float(np.clip(off, -0.5, 0.5)), i, s
    return float(i), i, s


ty, tx = E.shape[3], E.shape[4]
step = float(np.median(np.abs(np.diff([fi[last[p]]["focus"] for p in planes]))))
print(f"{os.path.basename(a.run.rstrip('/'))}: {n} planes, step {step:g} units")
for bi, (b, _) in enumerate(bands):
    res = {c: [] for c in ("R", "G2", "B")}
    for y in range(ty):
        for x in range(tx):
            g = (E[:, 1, bi, y, x] + E[:, 2, bi, y, x]) / 2
            pg, ig, sg = pk(g)
            if ig < 3 or ig > n - 4 or sg[ig] < 4 * max(np.median(sg), 0) or sg[ig] <= 0:
                continue
            # significance: green band energy at its peak at least 2x the per-tile bias scale
            for ci, c in ((0, "R"), (2, "G2"), (3, "B")):
                pc, ic, sc = pk(E[:, ci, bi, y, x])
                if ic in (0, n - 1) or sc[ic] <= 0 or sc[ic] < 4 * max(np.median(sc), 0):
                    continue
                res[c].append((pc - pg, max(sc[int(round(pg))], 0) / sc[ic]))
    line = []
    for c, v in res.items():
        if v:
            v = np.array(v)
            line.append(f"{c}: n {len(v)} offset {np.median(v[:, 0]):+.2f} planes ({np.median(v[:, 0]) * step:+.0f} u)"
                        f" kept {np.median(np.sqrt(v[:, 1])):.3f} (p10 {np.percentile(np.sqrt(v[:, 1]), 10):.3f})")
    print(f"  {b:6s} " + " | ".join(line))

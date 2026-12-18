"""Photon transfer per ISO from lit repeats at one position (rig night 11 `E`): the same member of two groups
(same sensor position), green lattices, 64 x 64 blocks. Per block: mean of the pair and the variance of the
difference (second frame scaled to the first by the block's ratio) over (1 + k^2). The blocks are binned by
level (log bins); in each bin the median variance; a weighted fit var = r^2 + g S over bins from 30 DN to
0.7 of full scale gives the gain g (DN per electron) and an intercept r (DN). Read noise is taken from the
darks (`darks2.py`) where they exist; the intercept is reported but a flat-field intercept is a poor read-noise
estimate (exposure.md 1). Full well = (16383 - 512) / g electrons.
Usage: python ptc.py LABEL DIR...   (all DIRs one ISO and shutter)
"""
import os
import sys

import numpy as np

import rawio

label, dirs = sys.argv[1], sys.argv[2:]
frames = {}
for d in dirs:
    fi = rawio.frame_index(d)
    for n, v in fi.items():
        frames.setdefault(v["member"], []).append((v["t_ms"], d, n, v))
B = 64
S_all, V_all = [], []
tmp = os.path.join(rawio.TMP, "ptc")


def green(d, n):
    p = rawio.restore(os.path.join(d, n + ".straw"), tmp)
    a, info = rawio.read_tiff(p)
    os.remove(p)
    act, _ = rawio.active(a, info)
    return [act[dy::2, dx::2].astype(np.float64) - 512 for dy, dx in ((0, 1), (1, 0))], [
        act[dy::2, dx::2] for dy, dx in ((0, 1), (1, 0))]


npairs = 0
iso = sh = None
for m, lst in frames.items():
    lst.sort()
    for (t1, d1, n1, v1), (t2, d2, n2, v2) in zip(lst[0::2], lst[1::2]):
        iso, sh = v1["iso"], v1["shutter_s"]
        (a, raw_a), (b, raw_b) = green(d1, n1), green(d2, n2)
        for x, y, rx, ry in zip(a, b, raw_a, raw_b):
            h, w = x.shape[0] // B * B, x.shape[1] // B * B
            X = x[:h, :w].reshape(h // B, B, w // B, B)
            Y = y[:h, :w].reshape(h // B, B, w // B, B)
            clip = (rx[:h, :w].reshape(h // B, B, w // B, B).max(axis=(1, 3)) >= 16383) | (
                ry[:h, :w].reshape(h // B, B, w // B, B).max(axis=(1, 3)) >= 16383)
            mx, my = X.mean(axis=(1, 3)), Y.mean(axis=(1, 3))
            k = np.where(my > 1, mx / np.maximum(my, 1), 1)
            D = (X - k[:, None, :, None] * Y) / np.sqrt(1 + k[:, None, :, None] ** 2)
            v = D.var(axis=(1, 3), ddof=1)
            ok = ~clip
            S_all.append(((mx + my) / 2)[ok])
            V_all.append(v[ok])
        npairs += 1
S = np.concatenate(S_all)
V = np.concatenate(V_all)
edges = np.geomspace(5, 15000, 40)
rows = []
for lo, hi in zip(edges[:-1], edges[1:]):
    sel = (S >= lo) & (S < hi)
    if sel.sum() >= 30:
        rows.append((np.median(S[sel]), np.median(V[sel]), sel.sum()))
rows = np.array(rows)
fit = rows[(rows[:, 0] >= 30) & (rows[:, 0] <= 0.7 * 15871)]
w = 1 / fit[:, 1]  # relative weights
A = np.stack([np.ones(len(fit)), fit[:, 0]], 1)
coef = np.linalg.lstsq(A * w[:, None], fit[:, 1] * w, rcond=None)[0]
r2, g = coef
print(f"{label}: ISO {iso}, {sh} s, {npairs} pairs, gain {g:.4f} DN/e-, intercept {np.sqrt(max(r2, 0)):.3f} DN, "
      f"full well {(16383 - 512) / g:.0f} e-; brightest unclipped block {S.max():.0f} DN")
for s, v, n in rows:
    print(f"   S {s:8.1f} DN  var {v:9.3f}  model {r2 + g * s:9.3f}  ratio {v / (r2 + g * s):.3f}  n {int(n)}")

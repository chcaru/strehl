"""Lead 8: temporal noise of repeated frames at one position against the injected model, like quantities.

Consecutive same-shutter pairs (a, b) of a repeat series: b is scaled to a's level per 64x64 block (lamp
drift is a gain), d = a - k b, and var(d) / (1 + k^2) is one frame's temporal variance. Blocks are binned by
level; in each bin the ratio measured / model, model = g S + RN^2 with the profile's g = 0.404 DN/e- and
RN = 1.334 DN at ISO 100 (strehl-core profile.rs). Active area only. Planted control: a synthetic pair with
Poisson(S/g)*g + N(0, RN) built on the measured mean must read 1.00.

Usage: python noisemodel.py RUN
"""
import os
import sys

import numpy as np

import rawio

G, RN = 0.4040, 1.334
run = sys.argv[1]
fi = rawio.frame_index(run)
names = sorted(fi)
tmp = os.path.join(rawio.TMP, "noise")
by = {}
for n in names:
    by.setdefault(fi[n]["shutter_s"], []).append(n)
# four-shot runs: pair the same member of consecutive groups (same sensor position)
if any(fi[n]["member"] and fi[n]["member"] > 1 for n in names):
    for sh in list(by):
        ns = by[sh]
        mem = {}
        for n in ns:
            mem.setdefault(fi[n]["member"], []).append(n)
        by[sh] = [x for m in sorted(mem) for pair in zip(mem[m][:-1:2], mem[m][1::2]) for x in pair]
iso = fi[names[0]]["iso"]
g = G * iso / 100
rng = np.random.default_rng(1)
edges = np.array([5, 20, 50, 100, 200, 500, 1000, 2000, 4000, 8000, 12000])


def lattices(name):
    p = rawio.restore(os.path.join(run, name + ".straw"), tmp)
    a, info = rawio.read_tiff(p)
    os.remove(p)
    act, _ = rawio.active(a, info)
    return [act[dy::2, dx::2].astype(np.float64) - 512 for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1))]


def blocks(x, b=64):
    h, w = x.shape[0] // b * b, x.shape[1] // b * b
    return x[:h, :w].reshape(h // b, b, w // b, b)


def pair_stats(A, Bf, planted=False):
    out = []
    for c in range(4):
        a, b = A[c], Bf[c]
        if planted:
            mu = (a + b) / 2
            mu = np.clip(mu, 0, None)
            a = rng.poisson(mu / g) * g + rng.normal(0, RN, mu.shape)
            b = rng.poisson(mu / g) * g + rng.normal(0, RN, mu.shape)
        ab, bb = blocks(a), blocks(b)
        ma, mb = ab.mean(axis=(1, 3)), bb.mean(axis=(1, 3))
        k = np.where(mb > 1, ma / np.where(mb > 1, mb, 1), 1.0)
        d = ab - k[:, None, :, None] * bb
        # high-pass inside the block: remove the block mean of d (gain error leaves a mean)
        dv = d.var(axis=(1, 3), ddof=1) / (1 + k ** 2)
        # exclude blocks with any clipped sample
        clip = (ab.max(axis=(1, 3)) > 15800) | (bb.max(axis=(1, 3)) > 15800)
        # exclude blocks with structure: gradient of the mean image (edges move little at one position)
        model = g * np.clip(ma, 0, None) + RN ** 2
        row = []
        for lo, hi in zip(edges[:-1], edges[1:]):
            sel = (~clip) & (ma >= lo) & (ma < hi)
            row.append((np.median(dv[sel] / model[sel]) if sel.sum() >= 20 else np.nan, int(sel.sum())))
        out.append(row)
    return out


for sh, ns in sorted(by.items()):
    res, pl = [], []
    for n1, n2 in zip(ns[:-1:2], ns[1::2]):
        A, Bf = lattices(n1), lattices(n2)
        res.append(pair_stats(A, Bf))
        if not pl:
            pl.append(pair_stats(A, Bf, planted=True))
        del A, Bf
    r = np.array([[[x[0] for x in row] for row in c] for c in res])  # pairs x 4 x bins
    n = np.array([[[x[1] for x in row] for row in c] for c in res])
    p = np.array([[[x[0] for x in row] for row in c] for c in pl])
    print(f"\nISO {iso}, {sh} s, {len(res)} pairs; median over pairs of (measured / model) by block level (DN):")
    print("  level    " + " ".join(f"{lo:>6d}+" for lo in edges[:-1]))
    for ci, cn in enumerate(("R", "G1", "G2", "B")):
        print(f"  {cn:3s}      " + " ".join(f"{np.nanmedian(r[:, ci, j]):7.3f}" for j in range(len(edges) - 1)))
        print(f"  {cn:3s} plant" + " ".join(f"{p[0, ci, j]:7.3f}" for j in range(len(edges) - 1)))
    print("  blocks/bin (G1, first pair): " + " ".join(f"{x:7d}" for x in n[0, 1]))

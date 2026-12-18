"""Review of qh-raw: conversion gain and read noise by ISO, derived independently of the lane's ptc.py.

Lit pairs (rig night 11 `E`): within each two-group run, member m of group 1 against member m of group 2
(the same sensor position, seconds apart). One global scale k (median ratio over lit G1 sites) takes out the
lamp's change of light (whole-frame to 0.18 %, the lane's series); the lane scaled per block instead.
d = a - k b on the G1 lattice only; per 8 x 8 lattice block the variance of d over (1 + k^2), the mean
signal S of (a + k b) / 2. Blocks are kept unless a 0.05 photosite drift would add more than 10 % to their
variance (gradient energy test; drift between consecutive groups reads about 0.03). Per log-spaced signal
bin the median block variance, divided by the chi-square median factor for 63 degrees of freedom. The
gain is the slope of a straight line through the bins from 100 DN to 60 % of the brightest bin (weighted
by bin counts); the read noise is taken from the ground blocks (S under 3 DN), with the shot noise of S
removed, not from the line's intercept.
Darks (`D`, warm; ISO 100 at 8 s and 2.5 s, ISO 320 at 2.5 s): consecutive same-member pairs, half the
variance of the difference over the central 2048 x 2048 of the G1 lattice: rms, and bulk with the 0.05 %
tails each side set aside (a MAD is useless here: the differences are integers and their MAD is exactly 1).

Each RAW is restored by the codec crate's own tool into scratch and deleted after reading.
Usage: python ptc_review.py OUT.txt
"""
import glob
import json
import os
import sys

import numpy as np
from scipy import stats

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import rawio_review as rio  # noqa: E402

E = "C:/strehl-scratch/impl/rig/caps/night11/E"
D = "C:/strehl-scratch/impl/rig/caps/night11/D"
out = open(sys.argv[1], "w")


def log(s):
    print(s)
    out.write(s + "\n")
    out.flush()


def g1(path):
    a, info = rio.read_straw(path)
    act, (x0, y0) = rio.active(a, info)
    black = float(np.mean(info["black"]))
    # Active coordinates: R at (0, 0), G1 at (1, 0) (RGGB, the engine's cfa_colour).
    return act[0::2, 1::2].astype(np.float32) - black


def runs_of(root):
    res = []
    for st in sorted(glob.glob(root + "/stack-*")):
        idx = rio.frame_index(st)
        rows = sorted(((v["ordinal"], v["member"], k, v["iso"], v["shutter_s"]) for k, v in idx.items()))
        res.append((st, rows))
    return res


C63 = stats.chi2.median(63) / 63.0
pairs = {}
for st, rows in runs_of(E):
    by = {}
    for o, m, name, iso, sh in rows:
        by.setdefault(m, []).append((o, name, iso, sh))
    for m, lst in by.items():
        lst.sort()
        for (o1, n1, iso, sh), (o2, n2, _, _) in zip(lst[:-1], lst[1:]):
            pairs.setdefault((iso, sh), []).append((os.path.join(st, n1 + ".straw" if not n1.endswith(".straw") else n1),
                                                    os.path.join(st, n2 + ".straw" if not n2.endswith(".straw") else n2)))
log(f"lit pairs per setting: {{{', '.join(f'{k}: {len(v)}' for k, v in sorted(pairs.items()))}}}")

for (iso, sh), plist in sorted(pairs.items()):
    if sh == 2.0 and iso == 100:
        continue  # the R4 arm, four groups in single-group runs; not paired here
    Ss, Vs, Gr = [], [], []
    for pa, pb in plist:
        a, b = g1(pa), g1(pb)
        lit = (a > 200) & (b > 200) & (a < 12000) & (b < 12000)
        k = float(np.median(a[lit] / b[lit])) if lit.sum() > 1000 else 1.0
        d = a - k * b
        mean = 0.5 * (a + k * b)
        h, w = (d.shape[0] // 8) * 8, (d.shape[1] // 8) * 8
        blk = lambda x: x[:h, :w].reshape(h // 8, 8, w // 8, 8)
        S = blk(mean).mean(axis=(1, 3))
        V = blk(d).var(axis=(1, 3), ddof=1) / (1 + k * k)
        gx = np.diff(mean[:h, :w], axis=1, append=mean[:h, w - 1:w])
        gy = np.diff(mean[:h, :w], axis=0, append=mean[h - 1:h, :w])
        # Lattice px are two photosites: a 0.05 photosite drift is 0.025 lattice px.
        drift = (0.025 ** 2) * blk(gx * gx + gy * gy).mean(axis=(1, 3))
        Ss.append(S.ravel()); Vs.append(V.ravel()); Gr.append(drift.ravel())
        del a, b, d, mean, gx, gy
    S, V, Dr = np.concatenate(Ss), np.concatenate(Vs), np.concatenate(Gr)
    gain0 = 0.41 * iso / 100.0
    keep = Dr < 0.1 * np.maximum(gain0 * S, 1.0)
    edges = np.concatenate([[0.0, 3.0], np.geomspace(5, 16000, 40)])
    rows = []
    for lo, hi in zip(edges[:-1], edges[1:]):
        sel = keep & (S >= lo) & (S < hi)
        if sel.sum() >= 200:
            rows.append((float(np.median(S[sel])), float(np.median(V[sel]) / C63), int(sel.sum())))
    rows = np.array(rows)
    top = rows[:, 0].max()
    fit = (rows[:, 0] >= 100) & (rows[:, 0] <= 0.6 * top)
    A = np.stack([rows[fit, 0], np.ones(fit.sum())], 1)
    wts = np.sqrt(rows[fit, 2])
    (g, c), *_ = np.linalg.lstsq(A * wts[:, None], rows[fit, 1] * wts, rcond=None)
    ground = rows[rows[:, 0] < 3.0]
    rn_dn = float(np.sqrt(max(ground[0, 1] - g * ground[0, 0], 0))) if len(ground) else float("nan")
    log(f"ISO {iso} {sh} s: {len(plist)} pairs, kept {keep.mean():.3f} of blocks; gain {g:.4f} DN/e- "
        f"(line 100 DN .. {0.6 * top:.0f} DN, intercept {c:+.2f} DN^2); ground blocks S {ground[0, 0] if len(ground) else float('nan'):.2f} DN: "
        f"read noise {rn_dn:.3f} DN = {rn_dn / g:.2f} e-; full scale {14848 / g:.0f} e-")
    for s, v, n in rows:
        log(f"    S {s:9.2f} DN  var {v:10.3f}  line {g * s + c:10.3f}  ratio {v / max(g * s + c, 1e-9):6.3f}  n {n}")

# Darks.
for st, rows in runs_of(D):
    iso, sh = rows[0][3], rows[0][4]
    if not ((iso == 100 and sh in (8.0, 2.5)) or iso == 320):
        continue
    by = {}
    for o, m, name, _, _ in rows:
        by.setdefault(m, []).append((o, name))
    var_rms, var_bulk = [], []
    for m, lst in by.items():
        lst.sort()
        for (o1, n1), (o2, n2) in list(zip(lst[:-1], lst[1:]))[:2]:
            a = g1(os.path.join(st, n1 if n1.endswith(".straw") else n1 + ".straw"))
            b = g1(os.path.join(st, n2 if n2.endswith(".straw") else n2 + ".straw"))
            h, w = a.shape
            y0, x0 = h // 2 - 1024, w // 2 - 1024
            d = (a - b)[y0:y0 + 2048, x0:x0 + 2048]
            var_rms.append(d.var() / 2)
            lo, hi = np.percentile(d, [0.05, 99.95])
            var_bulk.append(d[(d >= lo) & (d <= hi)].var() / 2)
            del a, b, d
    log(f"darks ISO {iso} {sh} s: {len(var_rms)} pairs; read noise rms {np.sqrt(np.mean(var_rms)):.3f} DN, bulk "
        f"{np.sqrt(np.mean(var_bulk)):.3f} DN")
out.close()

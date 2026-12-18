"""Analysis of a series.py CSV at one focus position: the light's level frame by frame (whole frame and lit
mask, per colour), split into a whole-frame gain, a spatial residual over the 6 x 6 regions and a colour
change; the within-group spread by member order; the shift of each frame against the first of its member.
Usage: python series_an.py SERIES.csv [shutter]
"""
import csv
import sys

import numpy as np

rows = [r for r in csv.DictReader(open(sys.argv[1]))]
sh = sys.argv[2] if len(sys.argv) > 2 else None
for r in rows:
    for k, v in list(r.items()):
        try:
            r[k] = float(v)
        except (TypeError, ValueError):
            pass
shutters = sorted({r["shutter"] for r in rows}, reverse=True)
for s in shutters:
    if sh and abs(s - float(sh)) > 1e-9:
        continue
    R = sorted([r for r in rows if r["shutter"] == s], key=lambda r: r["t"])
    n = len(R)
    t = np.array([r["t"] for r in R]); t -= t[0]
    mem = np.array([int(r["member"]) for r in R])
    G = np.array([(r["G1_lit"] + r["G2_lit"]) / 2 for r in R])
    Rr = np.array([r["R_lit"] for r in R]); Bb = np.array([r["B_lit"] for r in R])
    Gall = np.array([(r["G1_all"] + r["G2_all"]) / 2 for r in R])
    # member reference: each member's own median (members see the scene shifted by a photosite)
    lvl = np.empty(n)
    for m in set(mem):
        sel = mem == m
        lvl[sel] = G[sel] / np.median(G[sel])
    regs = [k for k in range(36) if f"G1_r{k}" in R[0] and not np.isnan(R[0][f"G1_r{k}"])]
    reg = np.array([[ (r[f"G1_r{k}"] + r[f"G2_r{k}"]) / 2 for k in regs] for r in R])
    regn = np.empty_like(reg)
    for m in set(mem):
        sel = mem == m
        regn[sel] = reg[sel] / np.median(reg[sel], axis=0)
    spatial = regn / np.median(regn, axis=1, keepdims=True) - 1
    rg = Rr / G; bg = Bb / G
    for m in set(mem):
        sel = mem == m
        rg[sel] /= np.median(rg[sel]); bg[sel] /= np.median(bg[sel])
    dx = np.array([r["dx"] for r in R]); dy = np.array([r["dy"] for r in R])
    print(f"\n=== {s:g} s, {n} frames over {t[-1]:.0f} s; control shift (planted +1 lattice px in y) reads "
          f"{[ (r.get('ctrl_dx'), r.get('ctrl_dy')) for r in R if r.get('ctrl_dy') not in ('', None)][:4]}")
    print(f"level over member median: rms {100 * lvl.std():.2f} %, range {100 * (lvl.min() - 1):+.2f} .. {100 * (lvl.max() - 1):+.2f} %")
    print(f"whole-frame mean tracks the lit mean: corr {np.corrcoef(Gall, G)[0, 1]:.3f}")
    print(f"spatial residual (6x6 regions, after the frame's own gain): rms over regions and frames {100 * spatial.std():.3f} %, "
          f"largest {100 * np.abs(spatial).max():.2f} %; regions' gain correlation with the frame gain: "
          f"{np.median([np.corrcoef(regn[:, j], lvl)[0, 1] for j in range(regn.shape[1])]):.3f}")
    print(f"colour: R/G rms {100 * (rg.std()):.3f} %, B/G rms {100 * bg.std():.3f} %; slope of R/G on level "
          f"{np.polyfit(lvl - 1, rg - 1, 1)[0]:+.3f}, of B/G {np.polyfit(lvl - 1, bg - 1, 1)[0]:+.3f}")
    # groups
    grp = [R[i:i + 4] for i in range(0, n, 4)]
    print("group  t_s    level by member 1..4 (% over member median)        spread%")
    spreads = []
    for gi in range(0, n, 4):
        l = lvl[gi:gi + 4]
        spreads.append(100 * (l.max() - l.min()))
        print(f"  {gi // 4 + 1:2d} {t[gi]:6.0f}   " + " ".join(f"{100 * (x - 1):+6.2f}" for x in l) + f"     {spreads[-1]:.2f}")
    within = np.array([lvl[gi:gi + 4] - lvl[gi] for gi in range(0, n - 3, 4)])
    print(f"members 2..4 against member 1 within a group: rms {np.round(100 * np.sqrt((within[:, 1:] ** 2).mean(0)), 2)} %")
    lag = np.diff(lvl)
    print(f"frame-to-frame step rms {100 * lag.std():.2f} %, lag-1 autocorrelation {np.corrcoef(lvl[:-1], lvl[1:])[0, 1]:.2f}")
    print(f"shift against the member's first frame, lattice px: dx rms {dx.std():.3f}, dy rms {dy.std():.3f}; "
          f"drift end-start dx {dx[-4:].mean() - dx[:4].mean():+.3f} dy {dy[-4:].mean() - dy[:4].mean():+.3f}; "
          f"frame-to-frame (same member, consecutive groups) rms "
          f"{np.sqrt(np.mean([(dx[i+4]-dx[i])**2 + (dy[i+4]-dy[i])**2 for i in range(n-4)])):.3f}")

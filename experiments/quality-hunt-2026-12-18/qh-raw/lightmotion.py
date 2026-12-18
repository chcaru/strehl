"""Does the light change go with movement? Per four-shot group of a repeat series: the members' light level
against member 1 (series.py CSV, whole-frame flux) and their placement against the nominal grid
(m2 (0, -1), m3 (1, -1), m4 (1, 0) photosites, from the engine's own windows estimator, `strehl-cli
pixel-shift --all-groups`, log lines). Prints both per group and their rank correlation; placebo: the level
column shuffled over groups.
Usage: python lightmotion.py SERIES.csv SHUTTER PIXEL-SHIFT.log"""
import csv, re, sys
import numpy as np
rows = [r for r in csv.DictReader(open(sys.argv[1])) if abs(float(r["shutter"]) - float(sys.argv[2])) < 1e-9]
rows.sort(key=lambda r: float(r["t"]))
lv = np.array([(float(r["G1_lit"]) + float(r["G2_lit"])) / 2 for r in rows])
mem = np.array([int(r["member"]) for r in rows])
for m in set(mem):
    lv[mem == m] /= np.median(lv[mem == m])
groups = [lv[i:i + 4] for i in range(0, len(lv), 4)]
nominal = {2: (0, -1), 3: (1, -1), 4: (1, 0)}
pos = []
for line in open(sys.argv[3], encoding="utf-8", errors="replace"):
    if not line.startswith("plane"):
        continue
    mm = dict((int(k), (float(x), float(y))) for k, x, y in re.findall(r"m(\d) \(([-+0-9.]+), ([-+0-9.]+)\)", line.split("(witness")[0]))
    placed = "NOT placed" not in line
    pos.append((mm, placed, line.split("gate:")[-1].strip()[:40]))
L, M = [], []
print("group  level m2..m4 vs m1 (%)          off-grid m2..m4 (photosite)       placed  gate")
for g, (l, (mm, placed, gate)) in enumerate(zip(groups, pos), 1):
    dl = 100 * (l[1:] / l[0] - 1)
    off = [np.hypot(mm[k][0] - nominal[k][0], mm[k][1] - nominal[k][1]) for k in (2, 3, 4)]
    L.append(np.abs(dl).max()); M.append(max(off))
    print(f"{g:4d}   {dl[0]:+6.2f} {dl[1]:+6.2f} {dl[2]:+6.2f}          {off[0]:.2f} {off[1]:.2f} {off[2]:.2f}             {placed!s:5s}  {gate}")
L, M = np.array(L), np.array(M)
from scipy.stats import spearmanr
rho = spearmanr(L, M).correlation
rng = np.random.default_rng(1)
pl = [spearmanr(rng.permutation(L), M).correlation for _ in range(2000)]
print(f"Spearman (largest level change in a group, largest member off-grid): {rho:+.2f}; placebo {np.mean(pl):+.2f} +- {np.std(pl):.2f}; "
      f"share of placebo draws at or above: {np.mean(np.array(pl) >= rho):.3f}")

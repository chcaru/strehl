"""Review of qh-capture entry 01: the furnace's cost at 2.83x, per group, with the night's confounds.

Reads the per-group tile powers that lane qh-capture wrote with the reference build
(`strehl-cli stillness powers`, candidate 19; C:/strehl-scratch/impl/qh-capture/n11/powers/*.json):
per group, per tile, the members' two green lattices' cross power in B1 and B2 (contrast units, members
averaged), the level, a clip flag and the B1 signal over noise. Tiles: clear in every group used (not
clipped, level over 40 DN, B1 SNR over 8), the `stillness compare` rule. A group's figure is its B2 summed
over those tiles. Then, per group: time, the set, and the member level spread from `levels_roi.py`'s
table if given (else none).

Prints: every group's B2 relative to the E-R4 8 s mean; the furnace over E-R4 with a bootstrap interval
over groups; the held trend in time (C -> C2 -> E-R4) and the furnace set against that trend extrapolated;
a regression of B2 on time and on the member spread over the held groups, and G's residual.

Usage: python -I furnace.py <powers_dir> <out.txt> [spread.tsv]
"""
import json
import sys
from pathlib import Path

import numpy as np

pdir, out = Path(sys.argv[1]), Path(sys.argv[2])
spread = {}
if len(sys.argv) > 3:
    for line in open(sys.argv[3], encoding="utf-8"):
        p = line.rstrip("\n").split("\t")
        if p[0] == "set":
            continue
        spread[(p[1], int(p[2]))] = float(p[5])  # (run, group index) -> spread %

SETS = {
    "C": ["stack-1797596038605-115392"],
    "C2": ["stack-1797596728526-115392", "stack-1797596779884-115392", "stack-1797596831223-115392",
           "stack-1797596882586-115392", "stack-1797596933851-115392", "stack-1797596984987-115392"],
    "R4A": ["stack-1797598138023-115392", "stack-1797598250688-115392", "stack-1797598362912-115392",
            "stack-1797598483732-115392"],
    "G": ["stack-1797598659047-115392", "stack-1797598713886-115392", "stack-1797598769218-115392",
          "stack-1797598823234-115392", "stack-1797598876501-115392", "stack-1797598930355-115392"],
}
groups = []
for s, runs in SETS.items():
    for r in runs:
        d = json.load(open(pdir / f"{r}.json", encoding="utf-8"))
        for i, g in enumerate(d):
            if abs((g["shutter_s"] or 0) - 8.0) > 1e-3:
                continue
            groups.append(dict(set=s, run=r, idx=i, t=g["captured_unix_ms"] / 1000.0,
                               level=np.array(g["level"]), clip=np.array(g["clipped"]),
                               snr=np.array(g["snr_b1"]), cross=np.array(g["cross"])))
ok = np.ones(len(groups[0]["level"]), bool)
for g in groups:
    ok &= (~g["clip"]) & (g["level"] > 40.0) & (g["snr"] > 8.0)
lines = [f"tiles clear in all {len(groups)} groups: {ok.sum()} of {len(ok)}"]
for g in groups:
    g["b1"] = g["cross"][ok, 0].sum()
    g["b2"] = g["cross"][ok, 1].sum()
    g["sp"] = spread.get((g["run"], g["idx"]), np.nan)
ref = np.mean([g["b2"] for g in groups if g["set"] == "R4A"])
t0 = min(g["t"] for g in groups)
lines.append("set\trun\tgroup\tminutes\tB2/R4A\tB1/R4A\tspread%")
refb1 = np.mean([g["b1"] for g in groups if g["set"] == "R4A"])
for g in sorted(groups, key=lambda g: g["t"]):
    lines.append(f"{g['set']}\t{g['run'][6:19]}\t{g['idx']}\t{(g['t'] - t0) / 60:.1f}\t{g['b2'] / ref:.3f}\t"
                 f"{g['b1'] / refb1:.3f}\t{g['sp']:.2f}")


def arr(s, k="b2"):
    return np.array([g[k] for g in groups if g["set"] == s])


rng = np.random.default_rng(1)
for a, b in (("G", "R4A"), ("G", "C"), ("R4A", "C"), ("C2", "C"), ("G", "C2")):
    x, y = arr(a), arr(b)
    bs = [rng.choice(x, len(x)).mean() / rng.choice(y, len(y)).mean() for _ in range(20000)]
    lines.append(f"{a} over {b}: {x.mean() / y.mean():.3f}  bootstrap 95 % [{np.percentile(bs, 2.5):.3f}, "
                 f"{np.percentile(bs, 97.5):.3f}]  (groups {len(x)}, {len(y)}; group cv {x.std(ddof=1) / x.mean():.3f}, "
                 f"{y.std(ddof=1) / y.mean():.3f})")
# Held trend in time, extrapolated to G.
held = [g for g in groups if g["set"] != "G"]
th = np.array([(g["t"] - t0) / 60 for g in held])
bh = np.array([g["b2"] / ref for g in held])
p = np.polyfit(th, bh, 1)
tg = np.array([(g["t"] - t0) / 60 for g in groups if g["set"] == "G"])
bg = arr("G") / ref
pred = np.polyval(p, tg)
lines.append(f"held trend: B2/R4A = {p[1]:.3f} + {p[0]:.5f} x minutes (held groups {len(held)}); "
             f"at G's times predicted {pred.mean():.3f}, G measured {bg.mean():.3f}, G over trend {bg.mean() / pred.mean():.3f}")
# Leave-one-set-out robustness of the trend: fit only C and R4A.
sel = [g for g in held if g["set"] in ("C", "R4A")]
p2 = np.polyfit([(g["t"] - t0) / 60 for g in sel], [g["b2"] / ref for g in sel], 1)
lines.append(f"trend from C and R4A only: slope {p2[0]:.5f}/min; G over it {bg.mean() / np.polyval(p2, tg).mean():.3f}")
# With the member spread as a second regressor (held groups), if known.
sp = np.array([g["sp"] for g in held])
if np.isfinite(sp).all():
    X = np.column_stack([np.ones_like(th), th, sp])
    coef, *_ = np.linalg.lstsq(X, bh, rcond=None)
    r_sp = np.corrcoef(sp, bh - np.polyval(p, th))[0, 1]
    spg = np.array([g["sp"] for g in groups if g["set"] == "G"])
    predg = coef[0] + coef[1] * tg + coef[2] * spg
    lines.append(f"held fit B2 = {coef[0]:.3f} + {coef[1]:.5f} t + {coef[2]:.4f} spread; residual-vs-spread r {r_sp:.2f}; "
                 f"G predicted {predg.mean():.3f}, measured {bg.mean():.3f}, over {bg.mean() / predg.mean():.3f}")
    lines.append(f"spread medians: " + ", ".join(f"{s} {np.nanmedian([g['sp'] for g in groups if g['set'] == s]):.2f}"
                                                  for s in SETS))
    # Within C alone (16 groups, one run, 10 min): detail against spread.
    cg = [g for g in groups if g["set"] == "C"]
    lines.append(f"within C: r(B2, spread) {np.corrcoef([g['b2'] for g in cg], [g['sp'] for g in cg])[0, 1]:.2f}")
out.write_text("\n".join(lines) + "\n", encoding="utf-8")
print("\n".join(lines))

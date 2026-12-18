"""Is the held detail's slow fall at one lens position a focus drift? (qh-capture, third pass, task 3.)

Inputs: `strehl-cli stillness powers` of the product stack (all its groups; the 8 s base groups are used,
in capture order, with their focus from the journal) and of the held repeat set `C` (16 groups at 60,680,
8 s). Per tile (the powers' grid, the same frame size in both runs), B2 cross power (green lattices, contrast
units):

1. The product stack gives each tile's through-focus curve: a Gaussian fitted to ln B2 against lens
   position over the planes within 4 sigma of its peak; kept when the peak lies at least 3 planes inside
   the slab and the fit is good. That gives the tile's peak z0 and width sigma (lens units).
2. In `C`, each tile's ln B2 against time gives a slope (per minute).
3. A focus drift of v lens units a minute moves every tile along its own curve: d ln B2 / dt =
   -(60680 + delta - z0) v / sigma^2, so tiles in front of 60,680 and behind it move in opposite directions;
   a blur (motion) lowers every tile alike. The fit: slope_i = a + b x_i, with x_i = -(60680 - z0_i) /
   sigma_i^2; b is v (lens units a minute), a the part common to every tile (blur, or drift's second-order
   term for tiles near their peak).
Control: the same regression with the tiles' x shuffled (a placebo) must give b near 0.

Usage: python -I drift.py <product powers.json> <product groups.tsv> <held powers.json[,more.json]> <out.txt>
"""
import csv
import json
import sys

import numpy as np

pp, pg, cp, out = sys.argv[1:5]
P = json.load(open(pp))
G = list(csv.DictReader(open(pg), delimiter="\t"))
assert len(P) == len(G), (len(P), len(G))
base = [(float(g["focus"]), p) for g, p in zip(G, P) if float(g["shutter"]) == 8.0]
z = np.array([b[0] for b in base])
B2 = np.array([[c[1] if c is not None else np.nan for c in b[1]["cross"]] for b in base], dtype=float)
C = [g for f in cp.split(",") for g in json.load(open(f)) if g["shutter_s"] == 8.0]  # several held runs at 60,680 may be pooled
t = np.array([g["captured_unix_ms"] for g in C], dtype=float) / 60000.0
t -= t.mean()
C2 = np.array([[c[1] if c is not None else np.nan for c in g["cross"]] for g in C], dtype=float)
lines = []
ntile = B2.shape[1]
z0 = np.full(ntile, np.nan)
sg = np.full(ntile, np.nan)
for i in range(ntile):
    y = B2[:, i]
    if not np.all(np.isfinite(y)) or y.max() <= 0:
        continue
    k = int(np.argmax(y))
    if k < 3 or k > len(z) - 4:
        continue
    sel = (y > 0.3 * y.max()) & (np.abs(np.arange(len(y)) - k) <= 8)
    if sel.sum() < 5:
        continue
    zc = z[sel] - 60680.0  # centred: a quadratic in raw lens units is ill-conditioned
    A = np.vstack([zc ** 2, zc, np.ones(sel.sum())]).T
    co, *_ = np.linalg.lstsq(A, np.log(y[sel]), rcond=None)
    if co[0] >= 0:
        continue
    s2 = -1 / (2 * co[0])
    zz = co[1] * s2 + 60680.0
    if not (z[0] < zz < z[-1]) or s2 <= 0:
        continue
    z0[i], sg[i] = zz, np.sqrt(s2)
slope = np.full(ntile, np.nan)
for i in range(ntile):
    y = C2[:, i]
    if np.all(np.isfinite(y)) and y.min() > 0:
        slope[i] = np.polyfit(t, np.log(y), 1)[0]
ok = np.isfinite(z0) & np.isfinite(slope) & (np.abs(60680 - z0) < 3 * sg)
print("fitted", int(np.isfinite(z0).sum()), "slopes", int(np.isfinite(slope).sum()), "both near", int(ok.sum()))
x = -(60680 - z0[ok]) / sg[ok] ** 2
s = slope[ok]
A = np.vstack([np.ones_like(x), x]).T
co, *_ = np.linalg.lstsq(A, s, rcond=None)
res = s - A @ co
se = np.sqrt(np.sum(res ** 2) / (len(s) - 2) * np.linalg.inv(A.T @ A).diagonal())
rng = np.random.default_rng(0)
plac = []
for _ in range(500):
    xs = rng.permutation(x)
    Ap = np.vstack([np.ones_like(xs), xs]).T
    plac.append(np.linalg.lstsq(Ap, s, rcond=None)[0][1])
plac = np.array(plac)
lines.append(f"tiles with a through-focus fit in the product stack: {int(np.isfinite(z0).sum())}; used (peak within 3 sigma of 60,680, slope in C): {int(ok.sum())}")
lines.append(f"through-focus sigma of B2 power, median {np.nanmedian(sg[ok]):.1f} lens units (FWHM of power {2.355 * np.nanmedian(sg[ok]) / np.sqrt(2):.0f})")
lines.append(f"C: groups {len(C)} over {t.max() - t.min():.1f} min; median tile slope {100 * np.median(s):+.3f} % a minute")
lines.append(f"fit slope = a + v x: a (common to all tiles) {100 * co[0]:+.3f} +- {100 * se[0]:.3f} % a minute; "
             f"v (focus drift) {co[1]:+.3f} +- {se[1]:.3f} lens units a minute")
lines.append(f"placebo (x shuffled, 500 draws): v mean {plac.mean():+.3f}, sd {plac.std():.3f}; the measured v is {abs(co[1] - plac.mean()) / plac.std():.1f} sd from it")
lines.append(f"tiles in front of 60,680 (z0 < 60,680): median slope {100 * np.median(s[z0[ok] < 60680]):+.3f} % a minute, n {int((z0[ok] < 60680).sum())}; "
             f"behind: {100 * np.median(s[z0[ok] >= 60680]):+.3f} %, n {int((z0[ok] >= 60680).sum())}")
open(out, "w", encoding="utf-8", newline="\n").write("\n".join(lines) + "\n")
print("\n".join(lines))

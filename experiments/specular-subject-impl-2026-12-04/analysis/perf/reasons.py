"""Why in-focus tiles are rejected, and what a pre-screen could save."""
import numpy as np
import pandas as pd

d = pd.read_csv("C:/strehl-scratch/perf/rep/report/infocus-tiles.csv")
kappa = 152.0
det = d.a11 * d.a22 - d.a12 ** 2
tr = d.a11 + d.a22
lmax = 0.5 * (tr + np.sqrt(np.maximum(tr * tr - 4 * det, 0)))
sig = kappa * np.sqrt(d.resid / np.maximum(lmax, 1e-30))
moved = np.hypot(d.dx - d.start_dx, d.dy - d.start_dy)
c = {
    "cover": d.cover > 0.05,
    "resid": d.resid > 0,
    "det": det > 0,
    "sig": sig < 0.5,
    "moved": moved < 4,
    "conv": d.last_step < 0.05,
}
n = len(d)
print("tiles", n, "kept (csv)", int(d.kept.sum()))
allok = np.ones(n, bool)
for k, v in c.items():
    allok &= v
    print(f"{k:6s} fails {100 * (~v).mean():5.1f} %   only this fails {100 * ((~v) & np.all([c[o] for o in c if o != k], axis=0)).mean():5.2f} %")
print("all pass", allok.sum())
print("cover quantiles", np.quantile(d.cover, [0.1, 0.25, 0.5, 0.75, 0.9]).round(3))
print("kept cover quantiles", np.quantile(d.cover[d.kept == 1], [0.01, 0.1, 0.5]).round(3))
print("sig quantiles all", np.quantile(sig, [0.05, 0.25, 0.5, 0.75]).round(3), "kept", np.quantile(sig[d.kept == 1], [0.5, 0.95]).round(3))
print("wsum quantiles all", np.quantile(d.wsum, [0.1, 0.5, 0.9]), "kept p1/p10", np.quantile(d.wsum[d.kept == 1], [0.01, 0.1]))
span = d.j - d.i
for s in [1, 2, 4, 8]:
    m = span == s
    print("span", s, "tiles", int(m.sum()), "kept", int(d.kept[m].sum()))
# the structure at start: lmax per unit weight vs kept
lam_w = lmax / d.wsum
print("lmax/wsum quantiles all", np.quantile(lam_w, [0.1, 0.5, 0.9]), "kept p1", np.quantile(lam_w[d.kept == 1], [0.01, 0.05]))

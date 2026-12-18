"""Lead 1: bit depth and code use of delivered frames.

For each ARW: share of codes by residue mod 2/4/8 per CFA colour over the active area, the number of
distinct codes used against the span, gaps (unused codes) inside the populated range, and the
same in the masked (optical black) columns. Usage: python bitdepth.py ARW...
"""
import sys

import numpy as np

import rawio


def summary(x, label):
    x = x.ravel().astype(np.int64)
    h = np.bincount(x, minlength=16384)
    lo, hi = np.percentile(x, [0.5, 99.5]).astype(int)
    span = h[lo:hi + 1]
    used = int((span > 0).sum())
    mods = {m: np.bincount(x % m, minlength=m) / x.size for m in (2, 4, 8)}
    # comb test: in the populated core, ratio of counts at even to odd codes over a smooth window
    core = h[lo:hi + 1].astype(float)
    sm = np.convolve(core, np.ones(9) / 9, mode="same")
    ok = sm > 50
    comb = float(np.std(core[ok] / sm[ok])) if ok.any() else float("nan")
    expect = float(np.mean(1 / np.sqrt(sm[ok]))) if ok.any() else float("nan")
    print(f"  {label:10s} n={x.size:9d} min={x.min():5d} p0.5={lo:5d} p99.5={hi:5d} max={x.max():5d} "
          f"codes used {used}/{hi - lo + 1} in core; mod2 {np.round(mods[2], 4)} mod4 "
          f"{np.round(mods[4], 3)}; core rel. scatter {comb:.4f} (Poisson {expect:.4f})")


for p in sys.argv[1:]:
    a, info = rawio.read_tiff(p)
    act, (x0, y0) = rawio.active(a, info)
    print(p, info["model"], "bits", info["bits"], "black", info["black"], "active", act.shape)
    for name, (dy, dx) in (("R", (0, 0)), ("G1", (0, 1)), ("G2", (1, 0)), ("B", (1, 1))):
        # CFA phase relative to active origin: pattern is defined on the full strip
        py, px = (y0 + dy) % 2, (x0 + dx) % 2
        summary(act[dy::2, dx::2], f"{name}@{py}{px}")
    summary(a[:, 9564:], "masked-R")  # right-hand columns outside rawpy's visible width
    summary(a[:, :x0], "left-pad")
    summary(a[:y0, :], "top-pad")
    print("  white seen (container max 16383): count >=15360:", int((act >= 15360).sum()),
          ">=16383:", int((act >= 16383).sum()))

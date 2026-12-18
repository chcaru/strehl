"""Review of qh-capture entry 05: the lamp's ripple as row bands in short frames, from night 11's set F,
with a planted band as the control.

Input: blocks.py's npz for F's runs (32 x 32-site block means per CFA plane). For each frame, the green
planes' block means over the reference (the mean of the 1/8 s frames, which span 15 periods of 120 Hz)
on blocks lit in the reference (over 30 % of its 99th percentile), averaged across each block row: a row
profile of 99 values over the frame's height, its mean divided out. Its Fourier amplitude (half peak to
peak, in % of the level) is searched from 6 to 20 cycles per frame height (a rolling readout of about
0.1 s puts 120 Hz near 12); the null is the median amplitude at 22 to 45 cycles. Control: a 0.5 %
sinusoid at 12.3 cycles planted on every 1/8 s frame's profile must read about 0.5 %.

Usage: python -I ripple.py <blocks_dir> <night11_dir> <out.txt>
"""
import json
import sys
from pathlib import Path

import numpy as np

bdir, n11, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
runs = []
for p in sorted(bdir.glob("F--*.npz")):
    r = p.stem.split("--")[1]
    ev = [json.loads(l) for l in open(n11 / "F" / r / "events.jsonl", encoding="utf-8") if l.strip()]
    code = [e for e in ev if e["event"] == "capture_buffered"][0]["data"]["exposure"]["shutter"]
    t = (code >> 16) / (code & 0xFFFF)
    z = np.load(p)
    g = 0.5 * (z["means"][:, 1] + z["means"][:, 3]).astype(np.float64)
    runs.append((t, g))
runs.sort(key=lambda x: -x[0])
ref = runs[0][1].mean(axis=0)
assert abs(runs[0][0] - 0.125) < 1e-6
lit = ref > 0.3 * np.percentile(ref, 99)


def profile(fr):
    ratio = np.where(lit, fr / np.maximum(ref, 1e-6), np.nan)
    prof = np.nanmean(ratio, axis=1)
    rows = np.isfinite(prof)
    prof = prof[rows] / np.nanmean(prof[rows])
    return prof - 1.0


def amp(prof):
    n = len(prof)
    k = np.arange(0, 46)
    x = np.arange(n) / n
    A = np.array([2 * np.abs(np.sum(prof * np.exp(-2j * np.pi * kk * x))) / n for kk in k])
    # finer search 6..20 in steps of 0.1
    ks = np.arange(6, 20.01, 0.1)
    As = np.array([2 * np.abs(np.sum(prof * np.exp(-2j * np.pi * kk * x))) / n for kk in ks])
    near = (ks >= 9.9) & (ks <= 10.5)
    return As.max() * 100, ks[np.argmax(As)], np.median(A[22:46]) * 100, As[near].max() * 100


L = ["shutter s\tframes\tband amplitude % (median over frames)\tat cycles/height\tnull % (22-45 cycles)\tat the 120 Hz line (9.9-10.5 cycles) %"]
for t, g in runs:
    a = [amp(profile(f)) for f in g]
    L.append(f"1/{1 / t:.0f}\t{len(g)}\t{np.median([x[0] for x in a]):.3f}\t{np.median([x[1] for x in a]):.1f}\t"
             f"{np.median([x[2] for x in a]):.3f}\t{np.median([x[3] for x in a]):.3f}")
# planted control
n = None
pl = []
for f in runs[0][1]:
    p = profile(f)
    n = len(p)
    p = p + 0.005 * np.sin(2 * np.pi * 12.3 * np.arange(n) / n)
    pl.append(amp(p)[0])
L.append(f"control: 0.5 % planted at 12.3 cycles on the 1/8 s frames reads {np.median(pl):.3f} %")
L.append("note: amplitude is half peak to peak of the row profile averaged over 32-site blocks; a band of 12 cycles "
         "over 99 block rows is sampled at 8 block rows a period (block averaging keeps about 97 %).")
out.write_text("\n".join(L) + "\n", encoding="utf-8")
print("\n".join(L))

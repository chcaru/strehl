"""Control for the rung banding metric: the same row statistic for (a) base m1 of plane p against base m1 of
plane p+1 (same exposure; scene change only), (b) base m1 against base m3 of the same group, (c) rung against base.
Prints the median rms of the detrended row ratio and the dominant period. Usage: python bandctl.py OUTDIR"""
import csv, os, sys
import numpy as np
out = sys.argv[1]
rows = list(csv.DictReader(open(os.path.join(out, "frames.csv"))))
t = np.load(os.path.join(out, "tiles.npz"))
rowg = t["rowg"]
idx = {(int(r["plane"]), r["tier"], float(r["shutter"]), int(r["member"])): i for i, r in enumerate(rows)}
def wig(h, b):
    ok = (b > 200) & (h > 0)
    rr = h[ok] / b[ok]; rr = rr / np.median(rr)
    k = 151; pad = np.pad(rr, k // 2, mode="edge"); tr = np.convolve(pad, np.ones(k) / k, mode="valid")
    w = rr / tr - 1
    sp = np.abs(np.fft.rfft(w - w.mean())) ** 2; f = int(np.argmax(sp[5:]) + 5)
    return 100 * w.std(), len(w) / f, w
base_sh = max(float(r["shutter"]) for r in rows if r["tier"] == "base")
planes = sorted({k[0] for k in idx if k[1] == "base"})
A, Bm, C = [], [], {}
for p in planes:
    b = idx.get((p, "base", base_sh, 1))
    if b is None: continue
    nb = idx.get((planes[planes.index(p) + 1] if planes.index(p) + 1 < len(planes) else -1, "base", base_sh, 1))
    if nb is not None: A.append(wig(rowg[nb], rowg[b])[:2])
    m3 = idx.get((p, "base", base_sh, 3))
    if m3 is not None: Bm.append(wig(rowg[m3], rowg[b])[:2])
    for (pp, tier, sh, m), i in idx.items():
        if pp == p and tier == "highlight" and m == 1:
            C.setdefault(sh, []).append(wig(rowg[i], rowg[b])[:2])
f = lambda v: f"n {len(v)} rms {np.median([x[0] for x in v]):.3f} % period {np.median([x[1] for x in v]):.0f} rows" if v else "-"
print("base p vs p+1  :", f(A)); print("base m3 vs m1  :", f(Bm))
for sh, v in sorted(C.items()): print(f"rung {sh:g} vs base:", f(v))

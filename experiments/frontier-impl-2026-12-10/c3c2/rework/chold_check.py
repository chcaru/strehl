"""Held-out check of the floors on today's C-hold probes (3.2 s ISO 100 against
0.4 s ISO 800, four blocks of six by heater state): each probe's departure
from its block's mean in its stated error (zero-floor parts plus the floor)."""
import math, re, sys
sys.path.insert(0, '.')
from floors import rows
rs = rows(sys.argv[1])
F = dict(k1=float(sys.argv[2]), k2=float(sys.argv[3]), s2=float(sys.argv[4]), flat=float(sys.argv[5]))
comp = dict(k1=("se1", "ms1"), k2=("se2", "ms2"), s2=("s2e0", None), flat=("fe0", None))
blocks = [rs[0:6], rs[6:12], rs[12:18], rs[18:24]]
for key in ("k1", "k2", "s2", "flat"):
    inside, n, worst = 0, 0, 0.0
    for b in blocks:
        m = sum(d[key] for d in b) / len(b)
        for d in b:
            se, ms = comp[key]
            e = math.sqrt(d[se] ** 2 + (d[ms] ** 2 if ms else 0.0) + F[key] ** 2)
            zz = (d[key] - m) / e * math.sqrt(len(b) / (len(b) - 1))
            inside += abs(zz) <= 2
            n += 1
            worst = max(worst, abs(zz))
    means = " ".join(f"{sum(d[key] for d in b)/len(b):.4f}" for b in blocks)
    sds = " ".join(f"{math.sqrt(sum((d[key]-sum(x[key] for x in b)/len(b))**2 for d in b)/(len(b)-1)):.4f}" for b in blocks)
    print(f"{key}: block means (off, on, off, on) {means}; block sd {sds}; {inside}/{n} within 2 sigma of the block mean, largest |z| {worst:.1f}")

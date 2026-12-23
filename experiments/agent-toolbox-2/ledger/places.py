"""How many places of a picture an engine change would send back to the human.
Reads the tables of `develop-probe places` (8-bit codes, means of 4 x 4 px).
  python places.py <places-*.csv ...>"""
import csv
import sys

for path in sys.argv[1:]:
    rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(path))]
    lit = [r for r in rows if r["mean_light"] > 8]
    print(f"{path}: {len(rows)} places, {len(lit)} with light")
    for key in ("p50", "p95", "p99", "max4"):
        v = sorted(r[key] for r in lit)
        q = [v[int((len(v) - 1) * p)] for p in (0.1, 0.5, 0.9, 1.0)]
        over = "  ".join(f">{t}: {100 * sum(x > t for x in v) / len(v):5.1f} %" for t in (1, 2, 4, 8, 16))
        print(f"  {key:5} 10/50/90/100 % of places: " + " ".join(f"{x:6.2f}" for x in q) + "   " + over)

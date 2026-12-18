"""Member placement and member gains per four-shot group, from `strehl-cli pixel-shift --json` reports
(qh-capture, second pass, tasks 1 and 4).

For every group: each member's measured position (the engine's window registration against member 1)
minus its nominal sensor-shift place, m2 (0, -1), m3 (1, -1), m4 (1, 0) photosites; the largest of the
three (the group's drift between its first and later shots, in photosites of the sensor); and the gains
of members 2 to 4 against member 1 (the light each shot received, as the engine fits it).

Usage: python -I members.py <out.tsv> <label>=<report.json> [<label>=<report.json> ...]
A label may repeat (its groups pool). Groups whose windows were not placed are counted, not used.
"""
import json
import math
import sys
from statistics import median

NOMINAL = [(0.0, -1.0), (1.0, -1.0), (1.0, 0.0)]
out = sys.argv[1]
pools = {}
for arg in sys.argv[2:]:
    label, path = arg.split("=", 1)
    rep = json.load(open(path, encoding="utf-8"))
    for g in rep["groups"]:
        w = g.get("windows") or {}
        mem = w.get("members") or []
        rec = {"label": label, "group": g.get("group_id"), "plane": g.get("plane"), "placed": bool(w.get("used")),
               "gains": g.get("gains")}
        if len(mem) == 3 and all(m.get("position") and None not in m["position"] for m in mem):
            d = []
            for m, (nx, ny) in zip(mem, NOMINAL):
                px, py = m["position"]
                d.append((px - nx, py - ny))
            rec["disp"] = d
            rec["dmax"] = max(math.hypot(*v) for v in d)
            rec["dy"] = [v[1] for v in d]
            rec["dx"] = [v[0] for v in d]
        pools.setdefault(label, []).append(rec)

rows = []
print("set | groups | placed | drift m2 / m3 / m4, median |disp| photosites | largest per group: median, max | "
      "gain spread (max-min of 4), median, max | groups over 2 %")
for label, recs in pools.items():
    placed = [r for r in recs if r.get("disp") and r["placed"]]
    allm = [r for r in recs if r.get("disp")]
    def med_member(k):
        v = [math.hypot(*r["disp"][k]) for r in allm]
        return median(v) if v else float("nan")
    dm = [r["dmax"] for r in allm]
    spreads = []
    for r in recs:
        g = r.get("gains")
        if g and len(g) == 4:
            spreads.append(max(g) - min(g))
    over = sum(1 for s in spreads if s > 0.02)
    print(f"{label} | {len(recs)} | {len(placed)} | {med_member(0):.2f} / {med_member(1):.2f} / {med_member(2):.2f} | "
          f"{median(dm) if dm else float('nan'):.2f}, {max(dm) if dm else float('nan'):.2f} | "
          f"{100 * median(spreads) if spreads else float('nan'):.2f} %, {100 * max(spreads) if spreads else float('nan'):.2f} % | "
          f"{over}")
    for r in recs:
        rows.append(r)
with open(out, "w", encoding="utf-8", newline="\n") as fh:
    fh.write("label\tgroup\tplane\tplaced\tdmax\tdx\tdy\tgains\n")
    for r in rows:
        fh.write(f"{r['label']}\t{r['group']}\t{r['plane']}\t{r['placed']}\t{r.get('dmax')}\t{r.get('dx')}\t{r.get('dy')}\t{r.get('gains')}\n")

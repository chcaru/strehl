"""Score the end measures on the cut rows (k > 0) of endcut.tsv and endcut2.tsv.

Real loss: more than 0.5 % of the truth's subject tiles peak more than 3 planes past the cut.
No loss: no truth tile peaks past the cut at all. Rows in between are counted apart.
"""
import csv
import sys

a = {(r["run"], r["side"], r["cut"]): r for r in csv.DictReader(open(sys.argv[1]), delimiter="\t")}
b = {(r["run"], r["side"], r["cut"]): r for r in csv.DictReader(open(sys.argv[2]), delimiter="\t")}
rows = []
for key, r in a.items():
    run, side, cut = key
    full_far = side == "far" and r["cut"] == max((k[2] for k in a if k[0] == run and k[1] == "far"), key=int)
    if (side == "near" and cut == "1") or full_far:
        continue
    d = b.get(key)
    if d is None:
        continue
    past, past3 = float(r["loss_past"]), float(r["loss_past3"])
    cls = "loss" if past3 > 0.005 else ("none" if past == 0 else "slight")
    rows.append((run, side, cut, cls, past, past3, float(r["ratio"]), float(d["ratio_dense"]), float(d["peak_at_end"])))

measures = [("ratio, 13 spread (lane)", 6, [0.05, 0.10, 0.15]), ("ratio, dense end", 7, [0.10]),
            ("share peaking at the end plane, dense", 8, [0.002, 0.005, 0.01])]
n = {c: sum(1 for r in rows if r[3] == c) for c in ("loss", "none", "slight")}
print(f"cut rows: {len(rows)}; real loss {n['loss']}, no loss {n['none']}, slight {n['slight']}")
print("measure\tthreshold\tcaught (of real loss)\tfalse alarms (of no loss)\tfired on slight")
for name, i, ts in measures:
    for t in ts:
        caught = sum(1 for r in rows if r[3] == "loss" and r[i] >= t)
        fa = sum(1 for r in rows if r[3] == "none" and r[i] >= t)
        sl = sum(1 for r in rows if r[3] == "slight" and r[i] >= t)
        print(f"{name}\t{t}\t{caught} of {n['loss']}\t{fa} of {n['none']}\t{sl} of {n['slight']}")
print()
print("misses of the lane's ratio at 0.10 (real loss, ratio under 0.10):")
for r in rows:
    if r[3] == "loss" and r[6] < 0.10:
        print("  ", *r[:3], f"loss>3 {r[5]:.3f}", f"ratio {r[6]:.3f}", f"peak-at-end {r[8]:.4f}")
print("false alarms of the lane's ratio at 0.10 (no loss, ratio 0.10 or more):")
for r in rows:
    if r[3] == "none" and r[6] >= 0.10:
        print("  ", *r[:3], f"ratio {r[6]:.3f}", f"peak-at-end {r[8]:.4f}")
print("misses of peak-at-end at 0.005:")
for r in rows:
    if r[3] == "loss" and r[8] < 0.005:
        print("  ", *r[:3], f"loss>3 {r[5]:.3f}", f"ratio {r[6]:.3f}", f"peak-at-end {r[8]:.4f}")
print("full runs (no truth past the run's own ends):")
for key, r in a.items():
    run, side, cut = key
    full_far = side == "far" and cut == max((k[2] for k in a if k[0] == run and k[1] == "far"), key=int)
    if (side == "near" and cut == "1") or full_far:
        d = b[key]
        print("  ", run, side, cut, f"ratio {float(r['ratio']):.3f}", f"peak-at-end {float(d['peak_at_end']):.4f}")

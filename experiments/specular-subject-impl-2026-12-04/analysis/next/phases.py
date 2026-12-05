"""Side by side: lines with a seconds/ms figure that differ most between two runs' logs.

usage: phases.py <run a> <run b> [n]   (runs under $NEXT_ROOT/runs)
Matches lines by their text with numbers removed; prints the n largest absolute differences in seconds.
"""
import os
import re
import sys

ROOT = os.environ.get("NEXT_ROOT", "C:/strehl-scratch/next") + "/runs"
NUM = re.compile(r"(\d+(?:\.\d+)?)\s*(ms|s)\b")


def read(run):
    out = {}
    for line in open(f"{ROOT}/{run}/log.txt", encoding="utf-8", errors="replace"):
        hits = NUM.findall(line)
        if not hits:
            continue
        key = re.sub(r"\d+(?:\.\d+)?", "#", line.strip())[:140]
        secs = sum(float(v) / (1000 if u == "ms" else 1) for v, u in hits)
        out.setdefault(key, []).append(secs)
    return {k: sum(v) for k, v in out.items()}


a, b = read(sys.argv[1]), read(sys.argv[2])
n = int(sys.argv[3]) if len(sys.argv) > 3 else 15
rows = sorted(((b.get(k, 0) - a.get(k, 0), a.get(k, 0), b.get(k, 0), k) for k in set(a) | set(b)),
              key=lambda r: -abs(r[0]))
for d, x, y, k in rows[:n]:
    print(f"{d:+8.2f}  {x:8.2f} -> {y:8.2f}  {k}")

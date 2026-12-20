"""Distribution of companion clipped counts per main-pass plane in a highlight-report.jsonl."""
import json
import sys

path = sys.argv[1]
by_plane = {}
with open(path, encoding="utf-8") as f:
    for line in f:
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        a = r.get("pinned_hue_auto")
        if a is None:
            continue
        p = r.get("plane")
        by_plane.setdefault(p, set()).add((a["lift"], a["companion_clipped_photosites"], r.get("partial")))
planes = sorted(by_plane)
print("planes", len(planes), "first", planes[:3], "last", planes[-3:])
counts = sorted({c for v in by_plane.values() for (_, c, _) in v})
print("count min", counts[0], "max", counts[-1])
for t in (8000, 9000, 10000, 11000, 12000, 13000, 14000):
    n = sum(1 for p in planes if max(c for (_, c, _) in by_plane[p]) >= t)
    print("threshold", t, "planes lifted", n)
line = []
for p in planes:
    c = max(c for (_, c, _) in by_plane[p])
    line.append(f"{p}:{c}")
print(" ".join(line))

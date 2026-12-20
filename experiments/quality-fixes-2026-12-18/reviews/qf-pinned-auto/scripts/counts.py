"""Per-frame auto decisions from a highlight-report.jsonl: plane, lift, clipped count."""
import json
import sys

path = sys.argv[1]
rows = []
with open(path, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            continue
        a = r.get("pinned_hue_auto")
        if a is None:
            continue
        keys = {k: r.get(k) for k in ("plane", "frame", "base", "companion", "partial") if k in r}
        rows.append((keys, a["lift"], a["companion_clipped_photosites"]))
print("records", len(rows))
if rows:
    print("first record keys:", sorted(json.loads(open(path, encoding="utf-8").readline()).keys()))
for keys, lift, c in rows:
    print(keys, lift, c)

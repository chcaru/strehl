"""Shift sizes: accepted by the structure test vs taken by the GH1 fallback (matched by value)."""
import json
import re

import numpy as np

G = "C:/strehl-scratch/ga-impl/out/gh1r"
rows = [json.loads(line) for line in open(f"{G}/highlights.jsonl")]
fallback = []
for line in open(f"{G}/log.txt", encoding="utf-8", errors="replace"):
    m = re.search(r"structure ([0-9.]+), shift \[([-0-9.]+), ([-0-9.]+)\] \+- ([0-9.]+) photosites; (used|fused)", line)
    if m:
        fallback.append((float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(4)), m.group(5)))
used = [(x, y) for s, x, y, se, t in fallback if t == "used"]
by_plane = {}
for r in rows:
    if r.get("shift_px") is not None:
        by_plane.setdefault(r["plane"], tuple(r["shift_px"]))
acc, fb_used, zero = [], [], []
for p, (x, y) in by_plane.items():
    if x == 0 and y == 0:
        zero.append(p)
    elif any(abs(x - u) < 6e-4 and abs(y - v) < 6e-4 for u, v in used):
        fb_used.append(np.hypot(x, y))
    else:
        acc.append(np.hypot(x, y))
acc = np.array(acc)
print(f"planes with a shift: {len(by_plane)}; accepted by structure {len(acc)}: median {np.median(acc):.3f}, "
      f"p90 {np.percentile(acc, 90):.3f}, p99 {np.percentile(acc, 99):.3f}, max {acc.max():.3f} photosites")
print(f"taken by standard error {len(fb_used)}: {np.round(sorted(fb_used), 3)}")
print(f"at zero shift {len(zero)}")
# neighbours: for each fallback-used plane, the median accepted shift of the 4 nearest planes

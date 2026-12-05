"""Compare the id-head and id-cur renders pixel for pixel, and their logs line for line (timings stripped)."""
import re

import numpy as np
import tifffile

G = "C:/strehl-scratch/ga-impl/out"
for name in ("result.tiff", "master.tiff"):
    a = tifffile.imread(f"{G}/id-head/{name}")
    b = tifffile.imread(f"{G}/id-cur/{name}")
    same = a.shape == b.shape and a.dtype == b.dtype and np.array_equal(a.view(np.uint8), b.view(np.uint8))
    print(f"{name}: {a.shape} {a.dtype}; pixels byte-identical: {same}")
    if not same and a.shape == b.shape:
        d = np.abs(a.astype(np.float64) - b.astype(np.float64))
        print(f"  differing samples {np.count_nonzero(d)} of {d.size}, max {d.max()}")


def lines(p):
    out = []
    for line in open(p, encoding="utf-8", errors="replace"):
        line = re.sub(r"[0-9]+(\.[0-9]+)? ?(s|ms|slot-seconds|GB|MB|MiB|GiB)\b", "<t>", line)
        out.append(line.rstrip())
    return out


h, c = lines(f"{G}/id-head/log.txt"), lines(f"{G}/id-cur/log.txt")
diff = [(x, y) for x, y in zip(h, c) if x != y]
print(f"log lines {len(h)} / {len(c)}; differing after stripping timings: {len(diff)}")
for x, y in diff[:12]:
    print("  head:", x[:160])
    print("  cur :", y[:160])

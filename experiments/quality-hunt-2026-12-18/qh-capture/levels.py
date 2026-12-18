"""Each RAW's mean level per colour over the central 80 % of the active area, for member gains measured
independently of the engine's windows (qh-capture, second pass, task 4).

A whole-area mean of one colour's sites does not depend on a sub-photosite or one-photosite shift of the
sensor (each colour's lattice samples the whole scene), so the ratio of a member's mean to member 1's is
the light it received, up to scene content entering or leaving the frame's edge. Read-only on the
capture: each `.ARW.straw` is restored into a scratch folder by the archive tool and deleted after.

Usage: python -I levels.py <archive_tool> <scratch_dir> <out.tsv> <run folder> [first-last frame numbers]
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy

tool, scratch, out, run = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
rng = None
if len(sys.argv) > 5:
    a, b = sys.argv[5].split("-")
    rng = (int(a), int(b))
scratch.mkdir(parents=True, exist_ok=True)
files = sorted(run.glob("frame-*.ARW.straw"))
rows = []
for f in files:
    n = int(f.name.split("-")[1].split(".")[0])
    if rng and not (rng[0] <= n <= rng[1]):
        continue
    r = subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, text=True)
    if r.returncode != 0:
        print("restore failed", f, r.stderr[:200])
        continue
    raw = scratch / f.name[: -len(".straw")]
    with rawpy.imread(str(raw)) as im:
        a = im.raw_image_visible.astype(np.float32).copy()
        pat = im.raw_pattern.copy()
        black = np.array(im.black_level_per_channel, dtype=np.float32)
    raw.unlink()
    h, w = a.shape
    y0, y1, x0, x1 = h // 10 // 2 * 2, (h - h // 10) // 2 * 2, w // 10 // 2 * 2, (w - w // 10) // 2 * 2
    c = a[y0:y1, x0:x1]
    means = {}
    for dy in (0, 1):
        for dx in (0, 1):
            col = int(pat[dy, dx])
            means.setdefault(col, []).append(float(c[dy::2, dx::2].mean() - black[col]))
    m = [float(np.mean(means[k])) for k in sorted(means)]
    rows.append((n, *m))
    print(n, " ".join(f"{v:.2f}" for v in m), flush=True)
with out.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("frame\t" + "\t".join(f"c{k}" for k in range(len(rows[0]) - 1)) + "\n")
    for r in rows:
        fh.write("\t".join(str(v) for v in r) + "\n")

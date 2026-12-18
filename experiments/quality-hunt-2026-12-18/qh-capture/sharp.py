"""Fine detail of each member of a four-shot group, normalised by its own level (qh-capture, second
pass: the ring-down after a move or an approach, task 1).

Per RAW: the first green lattice (one site of each 2 x 2 quad, half resolution), central 80 %; a
difference-of-Gaussians band (sigma 0.7 and 1.4 lattice px, about 0.12 to 0.25 cycles per lattice px);
the band's mean square over the region divided by the region's mean level squared. A uniform change of
light cancels; blur or motion inside the exposure lowers it; photon noise raises it slightly (the
same for every member at equal level). The statistic per group is member 1 over the mean of members 2
to 4. A ring-down after a move would put member 1 under the others in groups that follow a move.

Control: in groups taken with no move before them (later groups of a run at one position) the ratio
must sit near 1, with the spread that says what a difference means.

Usage: python -I sharp.py <archive_tool> <scratch_dir> <out.tsv> <label>=<run folder> ...
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
import rawpy
from scipy import ndimage as ndi

tool, scratch, out = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3])
scratch.mkdir(parents=True, exist_ok=True)


def stat(path):
    with rawpy.imread(str(path)) as im:
        a = im.raw_image_visible.astype(np.float32).copy()
        pat = im.raw_pattern.copy()
        black = np.array(im.black_level_per_channel, dtype=np.float32)
    ys, xs = np.where((pat == 1))
    dy, dx = int(ys[0]), int(xs[0])
    g = a[dy::2, dx::2] - black[1]
    h, w = g.shape
    g = g[h // 10: h - h // 10, w // 10: w - w // 10]
    b = ndi.gaussian_filter(g, 0.7) - ndi.gaussian_filter(g, 1.4)
    return float(np.mean(b * b) / np.mean(g) ** 2), float(np.mean(g))


rows = []
for arg in sys.argv[4:]:
    label, run = arg.split("=", 1)
    files = sorted(Path(run).glob("frame-*.ARW.straw"))
    for gi in range(len(files) // 4):
        vals = []
        for f in files[4 * gi: 4 * gi + 4]:
            r = subprocess.run([tool, "restore", str(f), "--output-dir", str(scratch)], capture_output=True, text=True)
            raw = scratch / f.name[: -len(".straw")]
            vals.append(stat(raw))
            raw.unlink()
        e = [v[0] for v in vals]
        ratio = e[0] / np.mean(e[1:])
        rows.append((label, Path(run).name, gi, *e, ratio, *[v[1] for v in vals]))
        print(label, Path(run).name, gi, " ".join(f"{x:.5f}" for x in e), f"m1/others {ratio:.3f}", flush=True)
with out.open("w", encoding="utf-8", newline="\n") as fh:
    fh.write("label\trun\tgroup\te1\te2\te3\te4\tratio\tl1\tl2\tl3\tl4\n")
    for r in rows:
        fh.write("\t".join(str(x) for x in r) + "\n")

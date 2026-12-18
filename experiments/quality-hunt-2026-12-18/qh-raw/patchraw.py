"""Per-colour RAW values at one spot of a capture, every plane and every tier (member 1 of each group; all
four members with --members). Window: a square of side W active-area px centred on (X, Y). Per frame and
colour lattice: the maximum, the share and count of samples at the container maximum (16383) and at or
over 15360, the 99th percentile; and the green fine-band energy of the window (to find the spot's focus).
Usage: python patchraw.py RUN X Y W OUT.tsv [--members]
"""
import os
import sys

import numpy as np

import rawio

run, X, Y, W, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
members = "--members" in sys.argv
fi = rawio.frame_index(run)
tmp = os.path.join(rawio.TMP, "patch-" + os.path.basename(run.rstrip("/\\")))
names = sorted(n for n, v in fi.items() if members or v["member"] == 1)
x0, y0 = (X - W // 2) // 2 * 2, (Y - W // 2) // 2 * 2
with open(out, "w") as f:
    f.write("frame\tplane\ttier\tshutter\tmember\tfocus\tcolour\tmax\tpinned16383\tover15360\tp99\tmean\tgreen_energy\n")
    for n in names:
        v = fi[n]
        p = rawio.restore(os.path.join(run, n + ".straw"), tmp)
        a, info = rawio.read_tiff(p)
        os.remove(p)
        act, _ = rawio.active(a, info)
        c = act[y0:y0 + W, x0:x0 + W].astype(np.int64)
        g = (c[0::2, 1::2] + c[1::2, 0::2]).astype(np.float64) / 2 - 512
        lap = g[1:-1, 1:-1] * 4 - g[:-2, 1:-1] - g[2:, 1:-1] - g[1:-1, :-2] - g[1:-1, 2:]
        ge = float((lap ** 2).mean())
        for cn, (dy, dx) in (("R", (0, 0)), ("G1", (0, 1)), ("G2", (1, 0)), ("B", (1, 1))):
            s = c[dy::2, dx::2]
            f.write(f"{n}\t{v['plane']}\t{v['tier']}\t{v['shutter_s']:g}\t{v['member']}\t{v['focus']}\t{cn}\t{s.max()}\t"
                    f"{int((s >= 16383).sum())}\t{int((s >= 15360).sum())}\t{np.percentile(s, 99):.0f}\t{s.mean():.1f}\t{ge:.1f}\n")
        f.flush()
print("wrote", out)

"""Darks, early against warm (rig night 11 `D-early` and `D`). Per folder (one exposure): the mean frame over
all its frames (active area, sensor coordinates; the four-shot shift does not move a dark's sites), the
level by colour, the per-site temporal sd (median over sites, green), and the hot sites: mean over its
frames at least T DN above the frame's median, for T = 10, 20, 50, 200. Hot-site lists are saved
(`<out>/<label>-hot.npz`, active-area x, y, colour index, excess) for comparison across sets and for
mapping onto a master.
Usage: python darks2.py OUTDIR label=DIR ...
"""
import os
import sys

import numpy as np

import rawio

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
print("label\tshutter\tiso\tframes\tR\tG1\tG2\tB\tsd_G_median\tsd_G_rms\thot10\thot20\thot50\thot200")
for arg in sys.argv[2:]:
    label, d = arg.split("=", 1)
    fi = rawio.frame_index(d)
    names = sorted(fi)
    acc = acc2 = None
    for n in names:
        p = rawio.restore(os.path.join(d, n + ".straw"), os.path.join(rawio.TMP, "darks2"))
        a, info = rawio.read_tiff(p)
        os.remove(p)
        act, _ = rawio.active(a, info)
        x = act.astype(np.float32) - 512
        if acc is None:
            acc = np.zeros_like(x)
            acc2 = np.zeros_like(x)
        acc += x
        acc2 += x * x
    k = len(names)
    m = acc / k
    var = np.maximum(acc2 / k - m * m, 0) * k / (k - 1)
    g = var[1::2, 0::2]
    lv = [float(m[dy::2, dx::2].mean()) for dy, dx in ((0, 0), (0, 1), (1, 0), (1, 1))]
    ex = m - np.median(m)
    counts = [int((ex >= t).sum()) for t in (10, 20, 50, 200)]
    ys, xs = np.nonzero(ex >= 10)
    col = (ys % 2) * 2 + (xs % 2)  # 0 R, 1 G1, 2 G2, 3 B (RGGB at the active origin)
    np.savez_compressed(os.path.join(out, f"{label}-hot.npz"), x=xs, y=ys, c=col, ex=ex[ys, xs],
                        sd=np.sqrt(var[ys, xs]), frames=k)
    v = fi[names[0]]
    print(f"{label}\t{v['shutter_s']:g}\t{v['iso']}\t{k}\t" + "\t".join(f"{q:.3f}" for q in lv) +
          f"\t{np.sqrt(np.median(g)):.3f}\t{np.sqrt(g.mean()):.3f}\t" + "\t".join(map(str, counts)), flush=True)

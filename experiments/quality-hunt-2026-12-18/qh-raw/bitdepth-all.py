"""Lead 1 across runs: for the first frame of each tier of each run, the share of odd codes, of codes
divisible by 4, and the codes used inside the populated core of the green sites (active area).
A 12-bit readout would show odd share 0 and mod-4 share 1; a lossy curve would show gaps.
Usage: python bitdepth-all.py RUN...
"""
import os
import sys

import numpy as np

import rawio

print("run\ttier\tshutter_s\tiso\tframe\tbits\tcomp\todd_share\tmod4_share\tcore\tused\tgreen_p50")
for run in sys.argv[1:]:
    fi = rawio.frame_index(run)
    seen = set()
    tmp = os.path.join(rawio.TMP, "bd")
    for name in sorted(fi):
        d = fi[name]
        key = (d["tier"], d["shutter_s"])
        if key in seen or d["member"] != 1:
            continue
        seen.add(key)
        p = rawio.restore(os.path.join(run, name + ".straw"), tmp)
        a, info = rawio.read_tiff(p)
        os.remove(p)
        act, _ = rawio.active(a, info)
        g = np.concatenate([act[0::2, 1::2].ravel(), act[1::2, 0::2].ravel()]).astype(np.int64)
        lo, hi = np.percentile(g, [1, 99]).astype(int)
        h = np.bincount(g, minlength=16384)[lo:hi + 1]
        print(f"{os.path.basename(run)}\t{d['tier']}\t{d['shutter_s'] or 0:.4g}\t{d['iso']}\t{name}\t{info['bits']}\t"
              f"{info['compression']}\t{(g % 2).mean():.4f}\t{(g % 4 == 0).mean():.4f}\t{lo}..{hi}\t"
              f"{(h > 0).sum()}/{hi - lo + 1}\t{np.median(g) - 512:.0f}", flush=True)

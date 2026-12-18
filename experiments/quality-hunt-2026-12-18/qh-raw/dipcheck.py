"""Whole-frame green mean (active area, black removed) of every frame of the given planes: members and rungs,
with the frame's time. Usage: python dipcheck.py RUN PLANE..."""
import os, sys
import numpy as np
import rawio
run = sys.argv[1]; planes = [int(x) for x in sys.argv[2:]]
fi = rawio.frame_index(run)
for n in sorted(fi):
    d = fi[n]
    if d["plane"] not in planes: continue
    p = rawio.restore(os.path.join(run, n + ".straw"), os.path.join(rawio.TMP, "dip"))
    a, info = rawio.read_tiff(p); os.remove(p)
    act, _ = rawio.active(a, info)
    g = (act[0::2, 1::2].astype(np.float64).mean() + act[1::2, 0::2].astype(np.float64).mean()) / 2 - 512
    print(f"{n} plane {d['plane']:3d} {d['tier']:9s} {d['shutter_s']:<8g} m{d['member']} cam_s {d['cam_s']:.2f} t {d['t_ms']} G {g:9.3f}", flush=True)

"""Lane qh-compute: native-scale pairs from two finished (developed) 16-bit sRGB TIFFs of the same master.

    python -I pair_crops.py <a.tiff> <b.tiff> <out dir> <tag> <y,x[,size]> ... [--lift K] [--diff K]

Each crop is written as one PNG: A | B | (B - A) x diff gain around mid grey, one display transform (the
develop step's own 8-bit rendering, no rescale). With --lift K a second PNG multiplies both by K first
(the grain made visible; still one transform). Origin and size are in the file name.
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

args = sys.argv[1:]
lift = None
diffk = 8.0
if '--lift' in args:
    i = args.index('--lift'); lift = float(args[i + 1]); del args[i:i + 2]
if '--diff' in args:
    i = args.index('--diff'); diffk = float(args[i + 1]); del args[i:i + 2]
a_p, b_p, out, tag = args[:4]
os.makedirs(out, exist_ok=True)
A = tifffile.memmap(a_p) if a_p.endswith('.tiff') else tifffile.imread(a_p)
B = tifffile.memmap(b_p) if b_p.endswith('.tiff') else tifffile.imread(b_p)
for spec in args[4:]:
    v = [int(t) for t in spec.split(',')]
    y, x = v[0], v[1]
    s = v[2] if len(v) > 2 else 384
    a = np.asarray(A[y:y + s, x:x + s, :3], dtype=np.float64) / 65535
    b = np.asarray(B[y:y + s, x:x + s, :3], dtype=np.float64) / 65535
    d = np.clip(0.5 + diffk * (b - a), 0, 1)
    sep = np.ones((s, 6, 3))
    for k, name in ((1.0, ''), (lift, '-lift%g' % (lift or 0))):
        if k is None:
            continue
        row = np.concatenate([np.clip(a * k, 0, 1), sep, np.clip(b * k, 0, 1), sep, d], 1)
        fn = os.path.join(out, '%s-x%d-y%d-%dpx%s.png' % (tag, x, y, s, name))
        Image.fromarray((row * 255 + 0.5).astype(np.uint8)).save(fn)
        print(fn, 'mean |B-A| in 8-bit codes %.3f, max %.1f' % (np.abs(b - a).mean() * 255, np.abs(b - a).max() * 255))

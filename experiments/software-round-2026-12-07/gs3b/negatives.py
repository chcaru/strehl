"""New and cleared negative channels, on against off (linear camera-RGB masters).

  python negatives.py <off master.tiff> <on master.tiff>

new:      samples with a negative channel on and none off; cleared: the reverse.
deep:     new samples whose most negative channel is below -10 % of their largest channel.
in_edge:  new samples inside a 64 px block where off already has >= 10 % negative samples
          (the matrix's gamut edge the subject already reaches without the layer).
"""
import json
import sys

import numpy as np
import tifffile

A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
H, W = A.shape[:2]
H64, W64 = H - H % 64, W - W % 64
r = dict(new=0, cleared=0, deep=0, in_edge=0, off_negative=0, on_negative=0)
for y0 in range(0, H64, 512):
    y1 = min(y0 + 512, H64)
    a = np.asarray(A[y0:y1, :W64, :3])
    b = np.asarray(B[y0:y1, :W64, :3])
    na = (a < 0).any(2)
    nb = (b < 0).any(2)
    new = nb & ~na
    r['new'] += int(new.sum())
    r['cleared'] += int((na & ~nb).sum())
    r['off_negative'] += int(na.sum())
    r['on_negative'] += int(nb.sum())
    bn = b[new]
    r['deep'] += int((bn.min(1) < -0.1 * np.maximum(bn.max(1), 1e-9)).sum())
    h, w = na.shape
    f = na.reshape(h // 64, 64, w // 64, 64).mean((1, 3)) >= 0.10
    f = np.repeat(np.repeat(f, 64, 0), 64, 1)
    r['in_edge'] += int((new & f).sum())
print(json.dumps(r))

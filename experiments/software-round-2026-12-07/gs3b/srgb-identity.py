"""The delivered photograph (the CLI's sRGB result.tiff), on against off, inside and outside the mask.

  python srgb-identity.py <off result.tiff> <on result.tiff> <glint dump prefix>

Counts pixels that differ in any channel outside the layer's mask (plane grid, each value covering
2 x 2 master px) and under it. With the tone, gamut knee and ground key measured on the picture
without the layer, nothing outside the mask may differ; a layer that moves a global statistic of
the development (the tone's white, for one) changes pixels everywhere (failing input: the first
gs3b build, whose result moves the scarab's white 1.315 -> 1.207).
"""
import json
import sys

import numpy as np
import tifffile

A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
H, W = A.shape[:2]
assert B.shape == A.shape, (A.shape, B.shape)
out = under = n_out = 0
maxd = 0
for y0 in range(0, H, 512):
    y1 = min(H, y0 + 512)
    a = np.asarray(A[y0:y1]).astype(np.int32)
    b = np.asarray(B[y0:y1]).astype(np.int32)
    d = (a != b).any(2)
    m = np.repeat(np.repeat(mask[y0 // 2:(y1 + 1) // 2], 2, 0), 2, 1)[:y1 - y0, :W] > 0
    out += int((d & ~m).sum())
    under += int((d & m).sum())
    n_out += int((~m).sum())
    if (d & ~m).any():
        maxd = max(maxd, int(np.abs(a - b).max(2)[d & ~m].max()))
print(json.dumps({'differing_outside_mask': out, 'outside_px': n_out, 'max_code_diff_outside': maxd,
                  'differing_under_mask': under, 'dtype': str(A.dtype)}))

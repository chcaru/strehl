"""Lane qf-veil-surface: show a surface npz: today's rebuild (grey, level 1) | depth D (colour by frame, black where
no surface) | the matte in red over today's.

    python -I showsurf.py <surface npz> <out.png> [zoom=2]
"""
import sys

import numpy as np
from PIL import Image

s = np.load(sys.argv[1])
z = int(sys.argv[3]) if len(sys.argv) > 3 else 2
t = s['today'].astype(np.float64)
c0, c1 = s['cut0'], s['cut1']
D, A = s['D'], s['alpha']
H, W = D.shape
P = 16
tp = np.pad(t, P, mode='edge')
oy, ox = 2 * c1[1] - c0[1] + P, 2 * c1[0] - c0[0] + P
g = tp[oy:oy + 2 * H, ox:ox + 2 * W].reshape(H, 2, W, 2).mean((1, 3))
lo, hi = np.percentile(g, 1), np.percentile(g, 99.5)
g = np.sqrt(np.clip((g - lo) / (hi - lo), 0, 1))
grey = np.stack([g] * 3, -1)
fin = np.isfinite(D)
dmin, dmax = np.nanmin(D), np.nanmax(D)
u = np.where(fin, (D - dmin) / max(dmax - dmin, 1e-9), 0)
col = np.stack([u, 1 - np.abs(2 * u - 1), 1 - u], -1) * fin[..., None]
mat = grey.copy()
mat[..., 0] = np.clip(grey[..., 0] * (1 - A) + A, 0, 1)
gap = np.ones((H, 3, 3))
img = np.concatenate([grey, gap, col, gap, mat], 1)
img = (np.kron(img, np.ones((z, z, 1))) * 255).astype(np.uint8)
Image.fromarray(img).save(sys.argv[2])
print(sys.argv[2], 'depth colour: blue = frame', round(float(dmin), 1), 'red = frame', round(float(dmax), 1))

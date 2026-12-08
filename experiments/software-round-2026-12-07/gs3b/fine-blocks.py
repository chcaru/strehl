"""Where the fine band (DoG 0.7 - 1.6 px of green, region-stats.py's band) changes inside the mask.

  python fine-blocks.py <off master> <on master> <glint dump prefix> [n]

Per 128 px block with mask share >= 0.25: fine-band energy under the mask, off and on. Prints the
n blocks that lose the most energy (absolute), their on/off ratio and mean green level, and the
share of the frame's lost energy they carry, plus the energy lost and gained over all blocks.
"""
import json
import sys

import numpy as np
import tifffile
from scipy import ndimage

A = tifffile.memmap(sys.argv[1])
B = tifffile.memmap(sys.argv[2])
meta = json.loads(open(sys.argv[3] + '.json').read())
mask = np.fromfile(sys.argv[3] + '-mask.f32', np.float32).reshape(meta['h'], meta['w'])
n = int(sys.argv[4]) if len(sys.argv) > 4 else 12
H, W = A.shape[:2]
S = 128
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)
rows = []
for y0 in range(0, H - H % S, 1024):
    y1 = min(y0 + 1024, H - H % S)
    ya, yb = max(0, y0 - 8), min(H, y1 + 8)
    a = np.asarray(A[ya:yb, :, 1]).astype(np.float64)
    b = np.asarray(B[ya:yb, :, 1]).astype(np.float64)
    ea = band(a)[y0 - ya:y0 - ya + y1 - y0, :W - W % S] ** 2
    eb = band(b)[y0 - ya:y0 - ya + y1 - y0, :W - W % S] ** 2
    la = a[y0 - ya:y0 - ya + y1 - y0, :W - W % S]
    m = np.repeat(np.repeat(mask[y0 // 2:y1 // 2], 2, 0), 2, 1)[:, :W - W % S] > 0
    h, w = m.shape
    r = lambda f: f.reshape(h // S, S, w // S, S).sum((1, 3))
    ms = r(m.astype(np.float64)) / (S * S)
    sa, sb, lv = r(ea * m), r(eb * m), r(la * m) / np.maximum(r(m.astype(np.float64)), 1)
    for by, bx in zip(*np.nonzero(ms >= 0.25)):
        rows.append((sa[by, bx] - sb[by, bx], sb[by, bx] / max(sa[by, bx], 1e-30), lv[by, bx], ms[by, bx],
                     bx * S, y0 + by * S))
d = np.array([r[0] for r in rows])
print(f'blocks {len(rows)}; lost {d[d > 0].sum():.4g}, gained {-d[d < 0].sum():.4g}; '
      f'blocks losing: {(d > 0).sum()}, gaining: {(d < 0).sum()}')
rows.sort(key=lambda r: -r[0])
tot = d[d > 0].sum()
for r in rows[:n]:
    print(f'  x {r[4]} y {r[5]}: lost {r[0] / tot:.3%} of all loss, on/off {r[1]:.3f}, level {r[2]:.4f}, mask {r[3]:.2f}')

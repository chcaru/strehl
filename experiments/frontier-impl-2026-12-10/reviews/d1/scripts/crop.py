"""Native crops, one display transform (the export's own 16-bit sRGB codes, shown as (v + 128) // 257), origin
recorded in the file name. Panels side by side: each given TIFF at native size; then the first TIFF with marks:
keyed (membership 1) pixels tinted blue-grey at 40 %, marked pixels (a JSON list of x, y) in pure magenta.

  python crop.py <out.png> <x0> <y0> <size> <marks.json|-> <keyed.u8|-> <tiff> [<tiff> ...]
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image

out, x0, y0, s, marks, keyedp = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5], sys.argv[6]
tiffs = sys.argv[7:]
panels = []
for p in tiffs:
    a = tifffile.memmap(p, mode='r')
    H, W = a.shape[:2]
    c = np.asarray(a[y0:y0 + s, x0:x0 + s, :3]).astype(np.uint32)
    import os
    g = float(os.environ.get('GAIN', '1'))
    panels.append(np.clip(((c + 128) // 257) * g, 0, 255).astype(np.uint8))
base = panels[0].copy()
if keyedp != '-':
    k = np.fromfile(keyedp, np.uint8).reshape(H, W)[y0:y0 + s, x0:x0 + s] == 1
    tint = np.array([70, 90, 110], np.float32)
    base[k] = (0.6 * base[k] + 0.4 * tint).astype(np.uint8)
if marks != '-':
    pts = json.load(open(marks))
    rows = pts['rows'] if isinstance(pts, dict) else pts
    for r in rows:
        x, y = (r['x'], r['y']) if isinstance(r, dict) else r
        if x0 <= x < x0 + s and y0 <= y < y0 + s:
            base[y - y0, x - x0] = (255, 0, 255)
if marks != '-' or keyedp != '-':
    panels.append(base)
gap = np.full((s, 4, 3), 128, np.uint8)
row = [panels[0]]
for pnl in panels[1:]:
    row += [gap, pnl]
Image.fromarray(np.concatenate(row, axis=1)).save(out)
print(out)

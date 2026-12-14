"""Choose the measurement ROI for a slab: the h x w window (master px, multiples of 16) holding the most depth-map
cells whose focus index lies inside the slab's interior. Also writes a preview of the window on a picture.

  python -I pick_roi.py <depth.tif> <cell master px> <lo idx> <hi idx> <margin planes> <h> <w> <preview jpg> <out png>
"""
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

dep, cell, lo, hi, mg, h, w, prev, outp = sys.argv[1:10]
cell, lo, hi, mg, h, w = int(cell), int(lo), int(hi), int(mg), int(h), int(w)
a = tifffile.TiffFile(dep).pages[0].asarray().astype(np.float64)
ins = np.isfinite(a) & (a >= lo + mg) & (a <= hi - mg)
ch, cw = h // cell, w // cell
S = np.pad(ins.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0)))
best = (-1, 0, 0)
for y in range(0, a.shape[0] - ch + 1, 4):
    for x in range(0, a.shape[1] - cw + 1, 4):
        n = S[y + ch, x + cw] - S[y, x + cw] - S[y + ch, x] + S[y, x]
        if n > best[0]:
            best = (n, y, x)
n, y, x = best
print('roi y0,x0,h,w = %d,%d,%d,%d  interior cells %d of %d (%.0f %%), whole frame interior cells %d' % (
    y * cell, x * cell, h, w, n, ch * cw, 100.0 * n / (ch * cw), ins.sum()))
im = Image.open(prev).convert('RGB')
f = im.width / (a.shape[1] * cell)
d = ImageDraw.Draw(im)
d.rectangle([x * cell * f, y * cell * f, (x * cell + w) * f, (y * cell + h) * f], outline=(255, 255, 255), width=3)
m = Image.fromarray((ins * 255).astype(np.uint8)).resize(im.size)
im = Image.blend(im, Image.merge('RGB', (m, m, m)), 0.25)
im.save(outp)

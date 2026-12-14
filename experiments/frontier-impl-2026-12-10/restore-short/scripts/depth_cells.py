"""Lane restore-short: read a render's depth map (result.depth.tif: page 0 focus in fractional frames, page 1 the
peak's contrast, 0 where filled) and say what the restoration's tile planner can use.

  python -I depth_cells.py <result.depth.tif> [frames]

Prints: cells, cells with a peak (contrast > 0), cells confident for the planner (contrast >= 5, as
`depth-guide.rs` plan_restoration), the histogram of confident cells' focus by frame, and per 128 px tile (16 x 16
cells of 8 plane px) the best tiles' confident fractions (a tile is planned at >= 0.5, `optical-restore.rs`
plan_tiles; border tiles are skipped there and here).
"""
import sys

import numpy as np
import tifffile

path = sys.argv[1]
with tifffile.TiffFile(path) as t:
    pages = [p.asarray() for p in t.pages]
focus, contrast = pages[0].astype(np.float64), pages[1].astype(np.float64)
ch, cw = focus.shape
cells = ch * cw
peak = contrast > 0
conf = contrast >= 5.0
print('cells %d x %d = %d; with a peak %d (%.2f %%); confident (>= 5) %d (%.2f %%)' % (
    cw, ch, cells, peak.sum(), 100.0 * peak.mean(), conf.sum(), 100.0 * conf.mean()))
frames = int(sys.argv[2]) if len(sys.argv) > 2 else int(np.ceil(focus.max())) + 1
h = np.bincount(np.clip(np.round(focus[conf]).astype(int), 0, frames - 1), minlength=frames)
print('confident cells by nearest frame:', ' '.join('%d:%d' % (i, v) for i, v in enumerate(h)))
hp = np.bincount(np.clip(np.round(focus[peak]).astype(int), 0, frames - 1), minlength=frames)
print('cells with a peak by nearest frame:', ' '.join('%d:%d' % (i, v) for i, v in enumerate(hp)))
q = np.percentile(contrast[peak], [10, 50, 90]) if peak.any() else []
print('contrast of cells with a peak, 10/50/90 %%:', ' '.join('%.2f' % v for v in q))
per = 16
th, tw = ch // per, cw // per
frac = []
for ty in range(1, th - 1):
    for tx in range(1, tw - 1):
        f = conf[ty * per:(ty + 1) * per, tx * per:(tx + 1) * per].mean()
        frac.append((f, tx * 128, ty * 128))
frac.sort(reverse=True)
print('interior tiles %d; at >= 0.5 confident %d; >= 0.25 %d; best five: %s' % (
    len(frac), sum(1 for f in frac if f[0] >= 0.5), sum(1 for f in frac if f[0] >= 0.25),
    ' '.join('(%d,%d) %.2f' % (x, y, f) for f, x, y in frac[:5])))

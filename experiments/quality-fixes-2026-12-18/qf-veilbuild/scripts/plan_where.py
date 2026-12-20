"""qf-veilbuild: where a picture's veil seam plan acts.

    python -I plan_where.py <plan dump prefix> <master width>

Prints the dated share, the acted share of the frame, the near depth of acted cells, and the acted area's largest
8-connected components on the grid as master-pixel boxes with their size (share of the frame), mean act and the
median luma of today's level 2 there, so the surfaces can be named from crops.
"""
import sys

import numpy as np
from scipy import ndimage as ndi

pre, W = sys.argv[1], int(sys.argv[2])
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
w, h = int(info['width']), int(info['height'])
g = lambda n: np.fromfile('%s-%s.f32' % (pre, n), dtype='<f4').reshape(h, w)
depth, act, zn, lu = g('depth'), g('act'), g('znear'), g('luma')
s = W // w
a = act > 0
print('grid %d x %d (%d master px a cell): dated %.3f; acted %d cells, %.4f of the frame; near depth of acted cells '
      'p10/p50/p90 %s' % (w, h, s, float(np.isfinite(depth).mean()), int(a.sum()), float(a.mean()),
                          np.round(np.nanpercentile(np.where(a, zn, np.nan), [10, 50, 90]), 1) if a.any() else '-'))
lab, n = ndi.label(a, structure=np.ones((3, 3)))
if n:
    sizes = ndi.sum(a, lab, np.arange(1, n + 1))
    objs = ndi.find_objects(lab)
    for i in np.argsort(-sizes)[:12]:
        sy, sx = objs[i]
        m = lab[sy, sx] == i + 1
        print('  %6d cells (%.4f): master x %d..%d, y %d..%d; mean act %.2f; level-2 luma median %.0f' % (
            sizes[i], sizes[i] / a.size, sx.start * s, sx.stop * s, sy.start * s, sy.stop * s,
            float(act[sy, sx][m].mean()), float(np.median(lu[sy, sx][m]))))

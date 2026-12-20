"""qf-veilbuild: the rule 57 exports' code differences split by distance from the plan's support (stage C). pairs.py
counts "far" from the stand-in's step box, which v6 does not respect (v6 acts over 7.6 % of the frame), so this
reads the same decoded HDR exports against the plan's acted cells.

    python -I exp_far.py <today HDR avif> <arm HDR avif> <plan dump prefix> [halo cells=3]

Codes: R'G'B' PQ 0..1023 (libavif applies the nclx). Per pixel the largest channel difference. Support: acted
cells grown by `halo` cells (8 master px a cell); bands by distance from the support (Euclidean, master px).
Prints count and largest difference per band, and the five largest differences with their places.
"""
import sys

import imagecodecs
import numpy as np
from scipy import ndimage as ndi

pt, pa, pre = sys.argv[1:4]
halo = int(sys.argv[4]) if len(sys.argv) > 4 else 3
info = dict(line.split(' ', 1) for line in open(pre + '-grid.txt').read().splitlines() if ' ' in line)
gw, gh = int(info['width']), int(info['height'])
act = np.nan_to_num(np.fromfile(pre + '-act.f32', dtype='<f4').reshape(gh, gw)) > 0
sup = ndi.binary_dilation(act, structure=np.ones((3, 3), bool), iterations=halo) if halo else act
a = imagecodecs.avif_decode(open(pt, 'rb').read()).astype(np.int32)
b = imagecodecs.avif_decode(open(pa, 'rb').read()).astype(np.int32)
assert a.shape == b.shape and a.shape[1] == gw * 8, (a.shape, b.shape)
d = np.abs(a - b).max(axis=2)
# distance from the support at cell scale, then in master px (cell centre to cell centre, a lower bound to 8 px)
dist_cells = ndi.distance_transform_edt(~sup)
dist = np.kron(dist_cells, np.ones((8, 8)))[:d.shape[0], :d.shape[1]] * 8
print('exports %s | %s; support = acted cells grown by %d cells (%.4f of the frame)' % (pt, pa, halo, sup.mean()))
print('pixels differing: %d; largest %d codes' % (int((d > 0).sum()), int(d.max())))
for lo, hi in ((0, 1), (1, 64), (64, 256), (256, 1024), (1024, 1e9)):
    m = (dist >= lo) & (dist < hi)
    dd = d[m]
    lab = 'inside the support' if lo == 0 else '%d..%s px out' % (lo, 'inf' if hi > 1e8 else int(hi))
    print('  %-22s: %9d px differ, largest %3d codes, over 4 codes %d' % (
        lab, int((dd > 0).sum()), int(dd.max()) if dd.size else 0, int((dd > 4).sum())))
idx = np.argsort(d.ravel())[-5:][::-1]
for i in idx:
    y, x = divmod(int(i), d.shape[1])
    print('  largest: %d codes at (%d, %d), %.0f px from the support' % (d[y, x], x, y, dist[y, x]))

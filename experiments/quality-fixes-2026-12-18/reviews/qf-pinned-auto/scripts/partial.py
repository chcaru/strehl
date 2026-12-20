"""How much of lift's change a partial-lift master keeps, by the focus plane of each pixel.

  python -I partial.py <off.tiff> <lift.tiff> <partial.tiff> <depth.tif> <lifted planes a-b[,c-d]> <out.txt> [tol]

Pixels where lift moves the master by more than `tol` (default 0.01 of white, any channel) are the lift's
change C. For each such pixel t = <P - O, L - O> / |L - O|^2: 1 is lift's value, 0 is off's. The depth map
(cells of 16 master pixels, value = the in-focus plane, 0-based index into the plane list) gives each pixel's
plane; report planes are 1-based. Rows: t's distribution per plane band, and by distance in planes from the
nearest boundary between lifted and unlifted planes.
Rows are processed in bands so memory stays small.
"""
import sys

import numpy as np
import tifffile

off_p, lift_p, part_p, depth_p, spec, out_p = sys.argv[1:7]
tol = float(sys.argv[7]) if len(sys.argv) > 7 else 0.01
lifted = set()
for r in spec.split(','):
    a, b = (int(v) for v in r.split('-'))
    lifted.update(range(a, b + 1))
O = tifffile.memmap(off_p)
L = tifffile.memmap(lift_p)
P = tifffile.memmap(part_p)
D = tifffile.TiffFile(depth_p).pages[0].asarray()
assert D.ndim == 2, D.shape
H, W = O.shape[:2]
cell = 16
nplanes = 135
bounds = [p for p in range(1, nplanes) if (p in lifted) != (p + 1 in lifted)]  # boundary between p and p+1

rows = []  # (plane, t) for changed pixels
band = 256
for y0 in range(0, H, band):
    y1 = min(H, y0 + band)
    o = np.asarray(O[y0:y1], np.float32)
    lft = np.asarray(L[y0:y1], np.float32)
    p = np.asarray(P[y0:y1], np.float32)
    d = lft - o
    m = np.abs(d).max(axis=2) > tol
    if not m.any():
        continue
    ys, xs = np.nonzero(m)
    dd = d[ys, xs]
    pp = (p - o)[ys, xs]
    t = (pp * dd).sum(1) / np.maximum((dd * dd).sum(1), 1e-12)
    cy = np.minimum((ys + y0) // cell, D.shape[0] - 1)
    cx = np.minimum(xs // cell, D.shape[1] - 1)
    plane = np.rint(D[cy, cx]).astype(int) + 1
    rows.append(np.stack([plane, t, ys + y0, xs], 1))
R = np.concatenate(rows) if rows else np.zeros((0, 4))
plane, t = R[:, 0].astype(int), R[:, 1]
out = []
out.append('off %s\nlift %s\npartial %s\ndepth %s\nlifted planes %s, boundaries after planes %s, tol %g' % (
    off_p, lift_p, part_p, depth_p, spec, bounds, tol))
out.append('changed pixels (lift vs off): %d' % len(t))


def dist(sel, name):
    if sel.sum() == 0:
        out.append('%-34s n 0' % name)
        return
    tt = t[sel]
    out.append('%-34s n %8d  t<0.1 %5.1f %%  0.1..0.9 %5.1f %%  t>0.9 %5.1f %%  median t %.3f' % (
        name, len(tt), 100 * (tt < 0.1).mean(), 100 * ((tt >= 0.1) & (tt <= 0.9)).mean(),
        100 * (tt > 0.9).mean(), float(np.median(tt))))


is_l = np.array([p in lifted for p in plane])
dist(np.ones_like(is_l), 'all changed pixels')
dist(is_l, 'in-focus plane lifted')
dist(~is_l, 'in-focus plane not lifted')
if bounds:
    bd = np.min(np.abs(plane[:, None] - (np.array(bounds)[None, :] + 0.5)), axis=1)
    for lo, hi in ((0, 1), (1, 2), (2, 3), (3, 5), (5, 10), (10, 200)):
        for side, s in (('lifted', is_l), ('not lifted', ~is_l)):
            dist(s & (bd >= lo) & (bd < hi), 'boundary %g..%g planes, %s' % (lo + 0.5, hi + 0.5, side))
for a in range(0, 140, 10):
    dist((plane > a) & (plane <= a + 10), 'planes %d..%d' % (a + 1, a + 10))
open(out_p, 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print('\n'.join(out))
np.save(out_p.replace('.txt', '-pixels.npy'), R.astype(np.float32))

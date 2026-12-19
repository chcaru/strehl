"""Review qf-review-veil-surface, attack 6: the colour of the veil band in a linear master, against the eye's interior
and the bright side. Edges per row by veil_profile (largest rise, dark side left) on the master's luminance; zones in
master px from the edge. Reports mean linear RGB and the chromaticity r/g, b/g per zone. A veil coloured like the
bright side means a per-channel composite (the build) and the pair's luminance ratio (step 0) differ in the band.
python -I band_colour.py <master.tiff> <x0> <x1> <y0> <y1>"""
import sys, pathlib
import numpy as np, tifffile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3] / 'qf-veil' / 'scripts'))
from veil_profile import profile_rows, Y
mp = sys.argv[1]; x0, x1, y0, y1 = map(int, sys.argv[2:6])
m = tifffile.memmap(mp)
rows = [np.asarray(m[y, x0 - 160:x1 + 30, :3], np.float64) for y in range(y0, y1)]
_, edges = profile_rows([r @ Y for r in rows], x0, x1)
Z = {'veil 8-48': (-48, -8), 'eye 100-150': (-150, -100), 'bright side 8-40': (8, 40)}
for nm, (a, b) in Z.items():
    acc = []
    for r, e in zip(rows, edges.astype(int)):
        c = e - (x0 - 160)
        acc.append(r[c + a:c + b].mean(0))
    v = np.mean(acc, 0)
    print('%-18s RGB %s  r/g %.3f  b/g %.3f' % (nm, np.round(v, 4), v[0] / v[1], v[2] / v[1]))

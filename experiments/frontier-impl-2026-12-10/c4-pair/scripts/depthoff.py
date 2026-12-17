"""Lane c4-pair: focus offset between the arms' depth maps (the product renders' result.depth.tif, page 0 fractional
plane index, page 1 contrast; cells with contrast > 0 in both). Offset in focus units = 8 x (index X - index G1) at
the same cell, by G1's focus in 24-unit bins. Cells are not re-registered (the arms' placements differ by under 10
px, the cells are 16 px or more). Writes results/depth-offset.json.

    python -I depthoff.py
"""
import json
import pathlib

import numpy as np
import tifffile

R = pathlib.Path('C:/strehl-scratch/impl/c4-pair/render')
OUT = pathlib.Path(__file__).resolve().parent.parent / 'results' / 'depth-offset.json'


def load(t):
    d = tifffile.imread(str(R / t / 'result.depth.tif')).astype(np.float64)
    return d[0], d[1] > 0


i1, k1 = load('rigG1')
rows = {}
for t in ('rigG2', 'rigG3'):
    i, k = load(t)
    m = k1 & k
    f1 = 24175 + 8 * i1[m]
    d = 8 * (i[m] - i1[m])
    bins = []
    for lo in range(24175, 24415, 24):
        s = (f1 >= lo) & (f1 < lo + 24)
        if s.sum() > 50:
            bins.append(dict(focus=[lo, lo + 24], n=int(s.sum()), median=float(np.median(d[s])),
                             p25=float(np.percentile(d[s], 25)), p75=float(np.percentile(d[s], 75))))
    rows[t] = dict(cells=int(m.sum()), median=float(np.median(d)), bins=bins)
    print(t, 'cells', int(m.sum()), 'median offset %.1f units' % np.median(d),
          ' '.join('%d:%.1f' % (b['focus'][0], b['median']) for b in bins))
OUT.write_text(json.dumps(rows, indent=1) + '\n')

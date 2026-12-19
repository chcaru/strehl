"""Review qf-review-veil, attack 1: a master read on the eye composite's reference edges (from levels.py's json).

    python -I master_on_edges.py <master.tiff> <levels json> [label]

Per row y (plane rows of the json, master rows 2y and 2y+1), the reference edge 2e (master px); luminance (BT.709 on
the linear master) at fixed master distances, excess over the master's own level 100-150 master px into the eye at the
same place. So the master can be set beside the dump's rebuild of the fold and the eye composite (levels.py), which are
read on the same edges: a gap between master and rebuild is what the fold's finishing adds (ensemble blend, hull,
colour, the steps after the fold).
"""
import json
import sys

import numpy as np
import tifffile

m = tifffile.memmap(sys.argv[1])
j = json.load(open(sys.argv[2]))
lab = sys.argv[3] if len(sys.argv) > 3 else sys.argv[1]
Y = np.array([0.2126, 0.7152, 0.0722])
DS = (-80, -64, -48, -32, -24, -16, -12, -8, -4, 0, 4, 8, 16)
vals = []
for y, e in zip(range(*j['rows']), j['ref_edges']):
    for yy in (2 * y, 2 * y + 1):
        E = 2 * e
        row = np.asarray(m[yy, E - 160:E + 40, :3], np.float64) @ Y
        base = row[160 - 150:160 - 100].mean()
        vals.append([row[160 + d] / base - 1 for d in DS])
med = np.median(np.array(vals), 0)
print(lab, {d: round(float(v), 3) for d, v in zip(DS, med)})

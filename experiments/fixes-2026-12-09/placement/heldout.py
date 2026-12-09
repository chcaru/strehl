"""Held-out score of a placement field (placement lane): does the field predict residuals it was not fitted on?

  python heldout.py <report dir> <map.warpmap.txt> <field.npz>

The field must come from `fieldfile.py --fit=even --npz=...` (rows of the census's held-in tiles only).
On the held-out rows (scored = 1, the other tile parity) the residual against the map, r_ij, is compared
with the field's prediction u_j(p) - u_i(p) at the tile (bilinear on the node grid, the engine's
LocalField::at). Reports, per span: rms of r and of r - prediction, x and y. A field that only fits noise
predicts nothing on other tiles (rms unchanged or worse); a smooth real field lowers it.
A planted control: plant.py writes a report copy with a known field added to every row.
"""
import csv
import struct
import sys
from collections import defaultdict

import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
rep, mapin, npz = args
hexf = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]
plac = {}
for ln in open(mapin).read().splitlines():
    t = ln.split()
    if t and t[0].isdigit() and t[1] == 'placed':
        plac[int(t[0])] = [hexf(h) for h in t[2:6]]
    if ln.startswith('frames '):
        n = int(ln.split()[1])
A = np.array([complex(plac[k][0], plac[k][1]) if k in plac else 1 for k in range(n)])
B = np.array([complex(plac[k][2], plac[k][3]) if k in plac else 0 for k in range(n)])
f = np.load(npz)
U, X0, Y0 = f['U'], float(f['X0']), float(f['Y0'])
NY, NX = U.shape[1:]


def at(k, p):
    fx = min(max((p.real - X0) / 192, 0), NX - 1.0001)
    fy = min(max((p.imag - Y0) / 192, 0), NY - 1.0001)
    ix, iy = int(fx), int(fy)
    ax, ay = fx - ix, fy - iy
    return ((U[k, iy, ix] * (1 - ax) + U[k, iy, ix + 1] * ax) * (1 - ay)
            + (U[k, iy + 1, ix] * (1 - ax) + U[k, iy + 1, ix + 1] * ax) * ay)


by = defaultdict(lambda: ([], []))
for r in csv.DictReader(open(f'{rep}/infocus-tiles.csv')):
    if r['kept'] != '1' or r['scored'] != '1':
        continue
    i, j = int(r['i']), int(r['j'])
    p = complex(float(r['px']), float(r['py']))
    d = complex(float(r['dx']), float(r['dy']))
    x = (p - B[i]) / A[i]
    res = d - (A[j] * x + B[j] - p)
    s = j - i
    by[s][0].append(res)
    by[s][1].append(res - (at(j, p) - at(i, p)))
rms = lambda v: (float(np.sqrt(np.mean(np.real(v) ** 2))), float(np.sqrt(np.mean(np.imag(v) ** 2))))
print('held-out rows: span, n, rms residual x/y -> after the field x/y (plane px)')
tot = ([], [])
for s in sorted(by):
    a, b = by[s]
    tot[0].extend(a)
    tot[1].extend(b)
    print('  span %2d  %5d  %.3f / %.3f  ->  %.3f / %.3f' % (s, len(a), *rms(a), *rms(b)))
print('  all      %5d  %.3f / %.3f  ->  %.3f / %.3f' % (len(tot[0]), *rms(tot[0]), *rms(tot[1])))

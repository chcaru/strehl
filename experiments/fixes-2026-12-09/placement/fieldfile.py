"""A placement field file from the in-focus solve's tile rows (placement lane, research estimator).

  python fieldfile.py <report dir> <map.warpmap.txt> <out.field.txt> [--smooth=0] [--min-rows=6]
                      [--scale=1] [--fit=all|even] [--npz=<path>]

Per tile (tx, ty) of the in-focus solve's grid: the kept rows' residuals against the map,
r_ij = d - pred_ij ~ u_j - u_i (frame plane px), are integrated into per-frame offsets u_k by least
squares over every direct pair of every span (no chaining), plain weights, a 1e-6 ridge. Gauge: u = 0 at
the tile's focus (median pair midpoint), so the frames in focus there stay where the map put them and
their neighbours move onto them. Frames outside a tile's measured range hold the nearest measured
frame's value. Nodes = tile centres (the reference plane's centre-relative coordinates, step 192 px);
nodes without rows are filled per frame by repeated 4-neighbour averaging from measured ones; then
--smooth passes of a [1 2 1]/4 separable average over measured nodes. --scale multiplies every value.
--fit=even integrates only rows of even tile parity (the census's held-in half) so that odd tiles can
be scored as held out (the field at an odd tile then comes from its neighbours' fill).

Writes strehl-placement-field 1 (crates/strehl-cli/src/merge_cmd/placement-field.rs): f32 bit patterns.
"""
import csv
import struct
import sys
from collections import defaultdict

import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict(a[2:].split('=', 1) for a in sys.argv[1:] if a.startswith('--'))
rep, mapin, out = args
SMOOTH = int(opt.get('smooth', 0))
MIN_ROWS = int(opt.get('min-rows', 6))
SCALE = float(opt.get('scale', 1))
FIT = opt.get('fit', 'all')
TILE = 192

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

tiles = defaultdict(list)
centre = {}
for r in csv.DictReader(open(f'{rep}/infocus-tiles.csv')):
    if r['kept'] != '1':
        continue
    key = (int(r['tx']), int(r['ty']))
    centre[key] = complex(float(r['px']), float(r['py']))
    if FIT == 'even' and r['scored'] == '1':
        continue
    i, j = int(r['i']), int(r['j'])
    p = centre[key]
    d = complex(float(r['dx']), float(r['dy']))
    x = (p - B[i]) / A[i]
    tiles[key].append((i, j, d - (A[j] * x + B[j] - p)))

k0 = next(iter(centre))
X0 = centre[k0].real - k0[0] * TILE
Y0 = centre[k0].imag - k0[1] * TILE
NX = max(k[0] for k in centre) + 1
NY = max(k[1] for k in centre) + 1
U = np.zeros((n, NY, NX), complex)
have = np.zeros((NY, NX), bool)
for (tx, ty), rows in tiles.items():
    if len(rows) < MIN_ROWS:
        continue
    ks = sorted({k for i, j, _ in rows for k in (i, j)})
    ix = {k: m for m, k in enumerate(ks)}
    M = np.zeros((len(rows), len(ks)))
    rhs = np.array([r for _, _, r in rows])
    for m, (i, j, _) in enumerate(rows):
        M[m, ix[j]] += 1
        M[m, ix[i]] -= 1
    N = M.T @ M + 1e-6 * np.eye(len(ks))
    u = np.linalg.solve(N, M.T @ rhs.real) + 1j * np.linalg.solve(N, M.T @ rhs.imag)
    f = float(np.median([0.5 * (i + j) for i, j, _ in rows]))
    u = u - (np.interp(f, ks, u.real) + 1j * np.interp(f, ks, u.imag))
    U[:, ty, tx] = np.interp(np.arange(n), ks, u.real) + 1j * np.interp(np.arange(n), ks, u.imag)
    have[ty, tx] = True
# fill nodes without rows: repeated 4-neighbour averaging of the known ones
known = have.copy()
for _ in range(NX + NY):
    if known.all():
        break
    new = known.copy()
    for ty in range(NY):
        for tx in range(NX):
            if known[ty, tx]:
                continue
            nb = [(ty + a, tx + b) for a, b in ((0, 1), (0, -1), (1, 0), (-1, 0))
                  if 0 <= ty + a < NY and 0 <= tx + b < NX and known[ty + a, tx + b]]
            if nb:
                U[:, ty, tx] = np.mean([U[:, a, b] for a, b in nb], axis=0)
                new[ty, tx] = True
    known = new
for _ in range(SMOOTH):
    P = np.pad(U, ((0, 0), (1, 1), (1, 1)), mode='edge')
    U = (P[:, 1:-1, :-2] + 2 * P[:, 1:-1, 1:-1] + P[:, 1:-1, 2:]) / 4
    P = np.pad(U, ((0, 0), (1, 1), (0, 0)), mode='edge')
    U = (P[:, :-2] + 2 * P[:, 1:-1] + P[:, 2:]) / 4
U *= SCALE
h32 = lambda v: '%08x' % struct.unpack('>I', struct.pack('>f', float(v)))[0]
lines = ['strehl-placement-field 1', f'frames {n}']
for k in range(n):
    if k not in plac:
        continue
    vals = ' '.join(f'{h32(v.real)} {h32(v.imag)}' for v in U[k].ravel())
    lines.append(f'{k} {NX} {NY} {h32(X0)} {h32(Y0)} {h32(1.0 / TILE)} {vals}')
open(out, 'w').write('\n'.join(lines) + '\n')
sup = U[:, have]
print(f'grid {NX} x {NY} at ({X0:.1f}, {Y0:.1f}) step {TILE}; {have.sum()} measured nodes; '
      f'values rms x {np.sqrt(np.mean(sup.real ** 2)):.3f} y {np.sqrt(np.mean(sup.imag ** 2)):.3f}, '
      f'largest {np.abs(U).max():.3f}; adjacent-frame step rms x {np.sqrt(np.mean(np.diff(sup, axis=0).real ** 2)):.3f} '
      f'y {np.sqrt(np.mean(np.diff(sup, axis=0).imag ** 2)):.3f}')
if 'npz' in opt:
    np.savez(opt['npz'], U=U, have=have, X0=X0, Y0=Y0, NX=NX, NY=NY)

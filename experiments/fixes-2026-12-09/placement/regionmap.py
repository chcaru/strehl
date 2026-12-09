"""Region-tuned warp map: the mechanism test without engine code (placement lane, fix round 2026-12-09).

  python regionmap.py <report dir> <map.warpmap.txt> <out.warpmap.txt> <px> <py> <sign> [--tile=192]

At the reference point (px, py) (centre-relative plane px), each frame's local residual offset u_k is
the bilinear blend of the four surrounding tiles' per-tile offsets (defocus-law.py's integration: least
squares on the kept rows' r_ij = d - pred ~ u_j - u_i, gauge u = 0 at the tile's focus; frames outside a
tile's rows take its nearest frame's value). Every frame's translation b_k gets sign * u_k (b is in frame
coordinates, so the frame is pulled at A x + B + u). The map is then right near (px, py) and wrong
elsewhere by the difference of the local offsets: only crops and tiles near the point are read.
sign 1: the correction; 0: the placebo (same file rewritten, must render byte-identical); -1: reversed.
"""
import csv
import struct
import sys
from collections import defaultdict

import numpy as np

args = [a for a in sys.argv[1:] if not a.startswith('--')]
rep, mapin, mapout = args[:3]
P = complex(float(args[3]), float(args[4]))
sign = float(args[5])

lines = open(mapin).read().splitlines()
hexf = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]
fhex = lambda v: struct.pack('>d', v).hex()
plac = {}
for ln in lines:
    t = ln.split()
    if t and t[0].isdigit() and t[1] == 'placed':
        plac[int(t[0])] = [hexf(h) for h in t[2:6]]
n = max(plac) + 1
A = np.array([complex(plac[k][0], plac[k][1]) for k in range(n)])
B = np.array([complex(plac[k][2], plac[k][3]) for k in range(n)])

tiles = defaultdict(list)
pos = {}
for r in csv.DictReader(open(f'{rep}/infocus-tiles.csv')):
    if r['kept'] != '1':
        continue
    i, j = int(r['i']), int(r['j'])
    p = complex(float(r['px']), float(r['py']))
    d = complex(float(r['dx']), float(r['dy']))
    x = (p - B[i]) / A[i]
    key = (int(r['tx']), int(r['ty']))
    tiles[key].append((i, j, d - (A[j] * x + B[j] - p)))
    pos[key] = p


def tile_u(key):
    rows = tiles.get(key, [])
    if len(rows) < 6:
        return None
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
    full = np.interp(np.arange(n), ks, u.real) + 1j * np.interp(np.arange(n), ks, u.imag)
    return full, f, (ks[0], ks[-1])


T = 192.0
any_p = next(iter(pos.values()))
key0 = next(iter(pos))
ox = any_p.real - key0[0] * T
oy = any_p.imag - key0[1] * T
fx, fy = (P.real - ox) / T, (P.imag - oy) / T
tx0, ty0 = int(np.floor(fx)), int(np.floor(fy))
ax, ay = fx - tx0, fy - ty0
U = np.zeros(n, complex)
wsum = 0.0
for (dx, dy, w) in ((0, 0, (1 - ax) * (1 - ay)), (1, 0, ax * (1 - ay)), (0, 1, (1 - ax) * ay), (1, 1, ax * ay)):
    got = tile_u((tx0 + dx, ty0 + dy))
    if got is None or w <= 0:
        print('tile', (tx0 + dx, ty0 + dy), 'weight %.2f' % w, 'no rows')
        continue
    u, f, rng = got
    print('tile', (tx0 + dx, ty0 + dy), 'weight %.2f' % w, 'focus %.1f frames %d..%d' % (f, *rng),
          'u rms x %.3f y %.3f' % (np.sqrt(np.mean(u.real[rng[0]:rng[1] + 1] ** 2)), np.sqrt(np.mean(u.imag[rng[0]:rng[1] + 1] ** 2))))
    U += w * u
    wsum += w
U /= wsum
out = []
for ln in lines:
    t = ln.split()
    if t and t[0].isdigit() and t[1] == 'placed':
        k = int(t[0])
        b = B[k] + sign * U[k]
        ln = f'{k} placed {t[2]} {t[3]} {fhex(b.real)} {fhex(b.imag)} # region-tuned sign {sign:g}'
    out.append(ln)
open(mapout, 'w').write('\n'.join(out) + '\n')
print('u applied: rms x %.3f y %.3f, max %.3f px; adjacent-frame step rms x %.3f y %.3f' % (
    np.sqrt(np.mean(U.real ** 2)), np.sqrt(np.mean(U.imag ** 2)), np.abs(U).max(),
    np.sqrt(np.mean(np.diff(U).real ** 2)), np.sqrt(np.mean(np.diff(U).imag ** 2))))

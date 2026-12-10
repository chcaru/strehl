"""What is the half-difference made of? Noise scales with the level; a difference of the pictures themselves
(focus sampling, selection, placement between the halves) scales with the local detail.

  python diffstat.py A B

Per 32 px cell of the TEST blocks (green channel): v = var of the high-passed half-difference / 2 (one half's
"noise"), m = mean level, e = variance of the high-passed picture itself (local detail, noise included).
Cells are binned by level (6 bins) and, within a level bin, by detail e / m^2 (quartiles). Printed: v / m per
cell group (constant for shot noise) and v / e. If v / m rises steeply with detail at a fixed level, the
difference is mostly picture, not noise.
"""
import sys

import numpy as np
import torch

import lib

A, B = lib.to_t(lib.load(sys.argv[1])), lib.to_t(lib.load(sys.argv[2]))
g, h = A[1], B[1]
tr, te = lib.blocks(A.shape[1:])
rows = []
for y0, x0 in te:
    a, b = g[y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK], h[y0:y0 + lib.BLOCK, x0:x0 + lib.BLOCK]
    d = a - b
    d = d - lib.box(d[None], 9)[0]
    ahp = a - lib.box(a[None], 9)[0]
    c = 32
    n = lib.BLOCK // c
    f = lambda t: t.reshape(n, c, n, c).mean((1, 3)).reshape(-1)
    rows.append(torch.stack([f(a), f(d * d) / 2 * 81 / 80, f(ahp * ahp) * 81 / 80]).cpu().numpy())
m, v, e = np.concatenate(rows, 1)
ok = m > 0
m, v, e = m[ok], v[ok], e[ok]
edges = np.percentile(m, [0, 5, 20, 40, 60, 80, 95, 100])
print('level bin (median) | cells | detail quartile: v/m x1e4 (and v/e) for least .. most detailed cells')
for lo, hi in zip(edges[:-1], edges[1:]):
    s = (m >= lo) & (m < hi)
    det = e[s] / m[s] ** 2
    q = np.percentile(det, [0, 25, 50, 75, 100])
    line = []
    for a_, b_ in zip(q[:-1], q[1:]):
        t = s.copy()
        t[s] = (det >= a_) & (det <= b_)
        line.append('%.2f (%.2f)' % (1e4 * np.median(v[t] / m[t]), np.median(v[t] / e[t])))
    print('%.4f | %6d | %s' % (np.median(m[s]), s.sum(), '  '.join(line)))

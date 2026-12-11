"""Per-ring error against the planted scene (one best gain per ring), arm over A0, for one variant.

    python -I rings-plant.py <dump dir> <variant> [arms...]
"""
import pathlib
import sys

import numpy as np

D = pathlib.Path(sys.argv[1])
v = sys.argv[2]
arms = sys.argv[3:] or ['p1g', 'p1n', 'p2g', 'mean']
N, T = 512, 448
load = lambda n: np.fromfile(D / n, dtype='<f4').astype(np.float64).reshape(N, N)
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
edges = np.arange(0.0, 0.5001, 0.04)
lab = np.digitize(fr, edges) - 1
nr = len(edges) - 1
ok = (lab >= 0) & (lab < nr)
win = np.outer(np.hanning(T), np.hanning(T))


def F(a):
    a = a[32:32 + T, 32:32 + T]
    return np.fft.fft2((a - a.mean()) * win)


def ring(x):
    return np.bincount(lab[ok], x[ok], nr)


Ft = F(load('%s-truth.f32' % v))
tt = ring(np.abs(Ft) ** 2)


def err(name):
    Fa = F(load('%s-s0-%s.f32' % (v, name)))
    ee = ring(np.abs(Fa) ** 2)
    te = ring((Fa * np.conj(Ft)).real)
    return tt - te * te / ee, te / tt


e0, g0 = err('a0')
print('ring cy/px | A0 err/signal | A0 transfer | ' + ' | '.join('%s err/A0, transfer' % a for a in arms))
for r in range(1, nr):
    row = ['%.2f-%.2f' % (edges[r], edges[r + 1]), '%.2e' % (e0[r] / tt[r]), '%.3f' % g0[r]]
    for a in arms:
        e, g = err(a)
        row.append('%.2f, %.3f' % (e[r] / e0[r], g[r]))
    print(' | '.join(row))

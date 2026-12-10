"""Fusion lane: is the mismatch between the two green samples of a four-shot pixel flux or placement?

  python mesh.py <raw name> <run.json>

Single planes (the three nearest each tile's depth) of the run's tiles. The difference of the G1-site and
G2-site greens, over the sensor's shot + read variance (0.41 DN per electron, 2.6 e-), by |f| and at the
half-sampling points; then again after each of the four pixel-parity classes of each green has been scaled to
the tile's mean level (which removes a flux difference between the shots and nothing else).
"""
import json
import os
import sys

import numpy as np

import fz

name, runp = sys.argv[1], sys.argv[2]
T, M = fz.T, fz.M
fy = np.abs(np.fft.fftfreq(T))[:, None] * np.ones((1, T))
fx = np.abs(np.fft.fftfreq(T))[None, :] * np.ones((T, 1))
fr = np.hypot(fy, fx)
R = json.load(open(runp))
root = 'C:/strehl-scratch/frontier/fusion/raw/' + name


def equalise(img):
    out = img.copy()
    m = img[M:M + T, M:M + T].mean()
    for py in (0, 1):
        for px in (0, 1):
            c = img[M + py:M + T:2, M + px:M + T:2].mean()
            out[py::2, px::2] *= m / c
    return out


P = {'as captured': 0, 'parity classes equalised': 0}
n = 0
spread = []
for t in R['tiles']:
    for dk in (-1, 0, 1):
        p = root + '/crops/%04d.npy' % (int(round(t['D'])) + dk)
        if not os.path.exists(p):
            continue
        c = np.load(p, mmap_mode='r')
        a, b = np.asarray(c[t['t'], :, :, 0], float), np.asarray(c[t['t'], :, :, 1], float)
        level = 0.5 * (a + b)[M:M + T, M:M + T].mean()
        cls = [(a - b)[M + py:M + T:2, M + px:M + T:2].mean() / level for py in (0, 1) for px in (0, 1)]
        spread.append(np.std(cls))
        for label, (u, v) in (('as captured', (a, b)), ('parity classes equalised', (equalise(a), equalise(b)))):
            d = (u - v)[M:M + T, M:M + T] / np.sqrt(2)
            F = np.fft.fft2((d - d.mean()) * fz.S['hann'])
            P[label] = P[label] + np.abs(F) ** 2 / (0.41 * level + 1.1) / (fz.S['hann'] ** 2).sum()
        n += 1
print('%s: %d planes of %d tiles; green site difference per parity class, rms over the classes: median %.2f %% of the level' % (name, n, len(R['tiles']), 100 * np.median(spread)))
for label in P:
    Q = P[label] / n
    m = lambda mask: float(Q[mask].mean())
    print('  %-26s' % label, ' '.join('%.2f-%.2f: %.2f' % (lo, lo + 0.05, m((fr >= lo) & (fr < lo + 0.05))) for lo in np.arange(0.05, 0.5, 0.05)),
          '| (0.5, 0) %.2f, (0, 0.5) %.2f, (0.5, 0.5) %.2f' % (m((fx > 0.47) & (fy < 0.03)), m((fy > 0.47) & (fx < 0.03)), m((fx > 0.47) & (fy > 0.47))))

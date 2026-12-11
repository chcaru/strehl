"""Review of p4b bar 6, question 2 on real data: is the default's extra red power at 0.15-0.25 cycles/px red's own,
or green's carried into red? Per textured tile and ring, the red-green coherence |sum R conj(G)|^2 / (sum |R|^2
sum |G|^2) and the share of red's power that a fit to green explains, per arm (restoration off). A demosaic that
fills red from green raises both; red's own samples do not. Tiles ranked on the mean of the two masters.

  python coherence.py <default master> <exact master>
"""
import sys

import numpy as np
import tifffile

RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.50)]
T, STEP, NT = 256, 192, 60
f1 = np.fft.fftfreq(T)
FR = np.hypot(f1[:, None], f1[None, :])
HANN = np.hanning(T)[:, None] * np.hanning(T)[None, :]
MASKS = [(FR >= lo) & (FR < hi) for lo, hi in RINGS]
A = tifffile.imread(sys.argv[1]).astype(np.float32)[..., :3]
B = tifffile.imread(sys.argv[2]).astype(np.float32)[..., :3]
lum = 0.5 * (A.mean(2) + B.mean(2))
h, w = lum.shape
top = np.percentile(lum, 99.9)
cand = []
for y in range(64, h - T - 64, STEP):
    for x in range(64, w - T - 64, STEP):
        t = lum[y:y + T, x:x + T]
        lvl = float(t.mean())
        if not (0.05 * top <= lvl <= 0.6 * top):
            continue
        hp = t[1:-1, 1:-1] - 0.25 * (t[:-2, 1:-1] + t[2:, 1:-1] + t[1:-1, :-2] + t[1:-1, 2:])
        cand.append(((hp ** 2).mean() / lvl, y, x))
cand.sort()
for name, M in (('default', A), ('exact', B)):
    coh = {c: [] for c in (0, 2)}
    for _, y, x in cand[-NT:]:
        F = [np.fft.fft2((M[y:y + T, x:x + T, c] - M[y:y + T, x:x + T, c].mean()) * HANN) for c in range(3)]
        for c in (0, 2):
            row = []
            for m in MASKS:
                cr = (F[c][m] * np.conj(F[1][m])).sum()
                row.append(abs(cr) ** 2 / ((np.abs(F[c][m]) ** 2).sum() * (np.abs(F[1][m]) ** 2).sum()))
            coh[c].append(row)
    print('%-8s red-green coherence (median over tiles) %s | blue-green %s' % (
        name, ' / '.join('%.3f' % v for v in np.median(coh[0], 0)), ' / '.join('%.3f' % v for v in np.median(coh[2], 0))))

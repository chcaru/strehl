"""Per test tile: where does an estimator gain or lose? (luminance, B2 + B3 together)

  python tiles.py X Y Z [--block N]

Prints, sorted by the estimator's risk: tile origin, level, SNR of the pair, risk, kept, and the tile's
fine detail (rms of the high-passed half-mean over the level).
"""
import sys

import numpy as np

import lib

args = sys.argv[1:]
X, Y, Z = (lib.load(p) @ lib.LUMA for p in args[:3])
tiles = lib.test_tiles(X.shape)
sp = lib.spectra({'X': X, 'Y': Y, 'Z': Z}, tiles)
S = lib.get(sp, 'cross', 'X', 'Y')[:, 1:].sum(1)
N = 0.5 * lib.get(sp, 'diff', 'X', 'Y')[:, 1:].sum(1)
E = lib.get(sp, 'diff', 'Z', 'Y')[:, 1:].sum(1)
C = lib.get(sp, 'cross', 'Z', 'Y')[:, 1:].sum(1)
lev = sp['level']
risk = (E - N) / N
order = np.argsort(risk)
print('rank  y     x     level    SNR     risk   kept   N/level^2')
for r, i in enumerate(order):
    if r < 12 or r >= len(order) - 12 or r % 20 == 0:
        print('%3d %5d %5d %8.4f %7.1f %6.3f %6.3f %9.3g' % (r, *tiles[i], lev[i], S[i] / N[i], risk[i], C[i] / S[i], N[i] / lev[i] ** 2))

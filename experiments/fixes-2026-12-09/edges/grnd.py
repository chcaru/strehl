"""Flat-ROI (ground) noise power per arm: absolute green band power on ground tiles, against a norm arm.

  python grnd.py <tag> <norm arm> arm...

Ground tiles: 128 px tiles of the norm arm's master whose green mean is under 0.005 of the 90th
percentile of tile means (bt.py's ground rule), at least 256 px from the picture edge. Power: Hann,
tile mean removed, |F|^2 summed over B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px (axes excluded).
Printed: median over ground tiles of arm power / norm-arm power per band, and the tile count.
"""
import sys

import numpy as np
import tifffile

S = 'C:/strehl-scratch/sw/edges/out/'
tag, norm = sys.argv[1], sys.argv[2]
arms = sys.argv[3:]
T = 128
BANDS = ((0.06, 0.15), (0.15, 0.30), (0.30, 0.50))
hann = np.outer(np.hanning(T), np.hanning(T))
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
fr = np.hypot(fy, fx)
axis = (np.abs(fy) < 1.5 / T) | (np.abs(fx) < 1.5 / T)
sels = [(fr >= lo) & (fr < hi) & ~axis for lo, hi in BANDS]


def green(a):
    m = tifffile.memmap(f'{S}{tag}-{a}/master.tiff')
    return m[..., 1] if m.ndim == 3 else m


def power(t):
    F = np.fft.fft2((t - t.mean()) * hann)
    p = np.abs(F) ** 2
    return np.array([p[s].sum() for s in sels])


g0 = green(norm)
H, W = g0.shape
ys = range(256, H - 256 - T, T)
xs = range(256, W - 256 - T, T)
means = np.array([[float(g0[y:y + T, x:x + T].mean()) for x in xs] for y in ys])
thr = 0.005 * np.percentile(means, 90)
tiles = [(y, x) for iy, y in enumerate(ys) for ix, x in enumerate(xs) if means[iy, ix] < thr]
P0 = np.array([power(np.asarray(g0[y:y + T, x:x + T], np.float64)) for y, x in tiles])
print(f'{tag}: {len(tiles)} ground tiles of {means.size}; norm {norm}')
for a in arms:
    g = green(a)
    P = np.array([power(np.asarray(g[y:y + T, x:x + T], np.float64)) for y, x in tiles])
    r = np.median(P / P0, 0)
    print(a.ljust(9) + '  '.join(f'B{i + 1} {v:.3f}' for i, v in enumerate(r)))

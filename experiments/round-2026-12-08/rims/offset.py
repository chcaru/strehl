"""Integer offset of a single-frame master against the off master around a point (display green
band, phase correlation over a 512 px window, then 256 px): prints dy,dx for crops.py's @dy,dx.

  python offset.py <off master> <frame master> <x> <y> <white>
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage

A, F = tifffile.memmap(sys.argv[1]), tifffile.memmap(sys.argv[2])
x, y, white = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
band = lambda f: ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)


def g(mm, x0, y0, n):
    v = np.clip(np.asarray(mm[y0:y0 + n, x0:x0 + n, 1], np.float64) / white, 0, 1)
    return band(np.where(v <= 0.0031308, v * 12.92, 1.055 * v ** (1 / 2.4) - 0.055))


def phase(a, b):
    Fa, Fb = np.fft.fft2(a - a.mean()), np.fft.fft2(b - b.mean())
    r = np.fft.ifft2(np.conj(Fa) * Fb / (np.abs(Fa * np.conj(Fb)) + 1e-12)).real
    yy, xx = np.unravel_index(np.argmax(r), r.shape)
    n = r.shape[0]
    return (yy if yy < n // 2 else yy - n), (xx if xx < n // 2 else xx - n)


dy = dx = 0
for n in (512, 256):
    x0, y0 = x - n // 2, y - n // 2
    sy, sx = phase(g(A, x0, y0, n), g(F, x0 + dx, y0 + dy, n))
    dy, dx = dy + sy, dx + sx
print(f'{dy},{dx}')

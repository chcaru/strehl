"""Lane qf-cutoff: how far two masters differ in 8-bit display codes in one window, under one display transform.

    python -I codes.py <render dir A> <render dir B> <x> <y> <size> <black> <white>

Display: (v - black) / (white - black), clipped, sRGB curve, x 255 (the transform of pairs.py). Prints the mean
absolute difference, its 99th percentile and maximum over the window's RGB samples.
"""
import sys

import numpy as np
import tifffile


def enc(v, black, white):
    v = np.clip((v - black) / (white - black), 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055) * 255


a, b = sys.argv[1], sys.argv[2]
x, y, s = map(int, sys.argv[3:6])
black, white = float(sys.argv[6]), float(sys.argv[7])
A = enc(np.asarray(tifffile.memmap(a + '/master.tiff')[y:y + s, x:x + s, :3], np.float64), black, white)
B = enc(np.asarray(tifffile.memmap(b + '/master.tiff')[y:y + s, x:x + s, :3], np.float64), black, white)
d = np.abs(A - B)
print(a, b, x, y, s, 'mean |d| %.2f codes, p99 %.1f, max %.1f' % (d.mean(), np.percentile(d, 99), d.max()))

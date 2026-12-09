"""Where in a tile an arm gains or loses coherent fine-band detail against another (edges lane).

  python where.py <out.png> <x> <y> <T> <a> <armA=master> <armB=master> <planeA=green.tif> <planeB=green.tif>

Band-pass both arms and the two planes to B3 (0.30-0.50 cycles/px, FFT annulus over a window 32 px
larger each side, Hann-tapered margins), registered as bt.py does (phase correlation 1/50 px to armA).
Per pixel: c = bp(M) * bp((A+B)/2) / mean^2 (the coherent product whose sum over the tile is bt.py's
C); the map shown is c_B - c_A smoothed 3 px (red: B holds more coherent detail, blue: less), beside
armA - armB in linear (|difference| over armA's level) and the planes' S product. Prints sums: the
share of the tile's T difference inside the pixels where the two arms differ by more than 1 %.
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage
from skimage.registration import phase_cross_correlation

out = sys.argv[1]
x, y, T, a = map(int, sys.argv[2:6])
paths = [s.split('=', 1) for s in sys.argv[6:10]]
P = 32
R = T + 2 * P


def green(p):
    mm = tifffile.memmap(p)
    c = mm[y - P:y + T + P, x - P:x + T + P]
    return np.asarray(c if c.ndim == 2 else c[:, :, 1], np.float64)


bpf = lambda g: ndimage.gaussian_filter(g, 1.0) - ndimage.gaussian_filter(g, 4.0)


def fshift(img, dy, dx):
    ky = np.fft.fftfreq(img.shape[0])[:, None]
    kx = np.fft.fftfreq(img.shape[1])[None, :]
    return np.fft.ifft2(np.fft.fft2(img) * np.exp(-2j * np.pi * (ky * dy + kx * dx))).real


def reg(t, f):
    s, _, _ = phase_cross_correlation(bpf(t)[16:-16, 16:-16], bpf(f)[16:-16, 16:-16], upsample_factor=50,
                                      normalization=None)
    return f if np.max(np.abs(s)) > 6 else fshift(f, s[0], s[1])


MA, MB, A, B = [green(p) for _, p in paths]
MB, A, B = reg(MA, MB), reg(MA, A), reg(MA, B)
fy = np.fft.fftfreq(R)[:, None]
fx = np.fft.fftfreq(R)[None, :]
band = (np.hypot(fx, fy) >= 0.30) & (np.hypot(fx, fy) < 0.50)
taper = np.outer(*(2 * [np.minimum(1, np.minimum(np.arange(R), R - 1 - np.arange(R)) / 16.0)]))


def b3(g):
    m = g[P:P + T, P:P + T].mean()
    return np.fft.ifft2(np.fft.fft2((g - g.mean()) * taper) * band).real[P:P + T, P:P + T] / m


ma, mb, fa, fb = b3(MA), b3(MB), b3(A), b3(B)
fbar = 0.5 * (fa + fb)
S = (fa * fb).sum()
ca, cb = ma * fbar, mb * fbar
print('T(B3, pixel domain) %s %.3f  %s %.3f  (S %.4g)' % (paths[0][0], ca.sum() / S, paths[1][0], cb.sum() / S, S))
diff = np.abs(MA - MB)[P:P + T, P:P + T] / max(MA[P:P + T, P:P + T].mean(), 1e-9)
moved = ndimage.binary_dilation(diff > 0.01, iterations=2)
print('pixels where the arms differ by > 1 %% of the tile mean (grown 2 px): %.1f %%' % (100 * moved.mean()))
print('T difference (B - A) inside them %.3f, outside %.3f' % (((cb - ca)[moved]).sum() / S, ((cb - ca)[~moved]).sum() / S))
d = ndimage.gaussian_filter(cb - ca, 3.0)
lim = np.abs(d).max() + 1e-12
rgb = np.zeros((T, T, 3))
rgb[:, :, 0] = np.clip(d / lim, 0, 1)
rgb[:, :, 2] = np.clip(-d / lim, 0, 1)
dd = np.clip(diff / max(diff.max(), 1e-9), 0, 1)
s = ndimage.gaussian_filter(fa * fb, 3.0)
s = np.clip(s / max(np.abs(s).max(), 1e-12), 0, 1)
panels = [rgb, np.repeat(dd[:, :, None], 3, 2), np.repeat(s[:, :, None], 3, 2)]
img = np.concatenate([np.kron((p * 255).astype(np.uint8), np.ones((3, 3, 1), np.uint8)) for p in panels], axis=1)
Image.fromarray(img).save(out)
print(out)

"""Review of qf-step34: coherent gain of one square (the crop places) for several panels against step 17.

    python -I cropgain.py <x> <y> <size> <ref master> <panel> ...

Panels as rcrops.py (a master, or blur<s>:<master>). Each panel's square is registered to the reference's by
phase correlation (1/50 px) on cube-root luma with a 32 px margin and shifted in the Fourier domain; then per
band (B0, B1, B2 as the audit): g = <panel, ref> / <ref, ref>, p = power ratio, and the shift found.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi
from skimage.registration import phase_cross_correlation

x, y, s = map(int, sys.argv[1:4])
M = 32


def cl(p):
    a = np.asarray(tifffile.memmap(p)[y - M:y + s + M, x - M:x + s + M]).astype(np.float32)
    return np.cbrt(np.maximum(0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2], 0))


def blur(v, sg):
    a = sg * sg / 2
    k = np.array([a, 1 - 2 * a, a], np.float32)
    return ndi.convolve1d(ndi.convolve1d(v, k, axis=0, mode='reflect'), k, axis=1, mode='reflect')


def bands(v):
    g = [ndi.gaussian_filter(v, q) for q in (0.5, 1.0, 2.0, 4.0)]
    return [g[0] - g[1], g[1] - g[2], g[2] - g[3]]


def fshift(v, dy, dx):
    ky = np.fft.fftfreq(v.shape[0])[:, None]
    kx = np.fft.fftfreq(v.shape[1])[None, :]
    return np.real(np.fft.ifft2(np.fft.fft2(v) * np.exp(-2j * np.pi * (ky * dy + kx * dx)))).astype(np.float32)


r = cl(sys.argv[4])
br = bands(r)
win = np.outer(np.hanning(s + 2 * M), np.hanning(s + 2 * M)).astype(np.float32)
for p in sys.argv[5:]:
    lab = p
    if p.startswith('blur'):
        sg, q = p[4:].split(':', 1)
        a = blur(cl(q), float(sg))
        lab = 'step 17 blurred %s px' % sg
    else:
        a = cl(p)
        lab = p.replace('\\', '/').split('/')[-2]
    ba = bands(a)
    sft, _, _ = phase_cross_correlation((br[0] + br[1]) * win, (ba[0] + ba[1]) * win, upsample_factor=50,
                                        normalization=None)
    ba = bands(fshift(a, *sft))
    row = []
    for i in range(3):
        u, v = br[i][M:-M, M:-M], ba[i][M:-M, M:-M]
        row.append('B%d g %.3f p %.3f' % (i, (u * v).sum() / (u * u).sum(), (v * v).sum() / (u * u).sum()))
    print('(%d, %d, %d) %-28s shift %+.2f %+.2f  %s' % (x, y, s, lab, sft[0], sft[1], '  '.join(row)))

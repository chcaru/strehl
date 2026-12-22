"""A planted round glint through the write chain's arithmetic: split at 4 x body, restoration, chroma smoothing, blend.

The filter is optical-restore.rs `gain_at` with night 11's cutoffs, a target of 0.70 px and no noise term (so the gain
is the noise-free one, a little stronger than the engine's); the noise gate is taken as 1 (what it reads at a glint).
    python plant.py [glint sigma in px]
"""
import sys

import numpy as np
from scipy import ndimage as ndi

N, SIG = 256, float(sys.argv[1]) if len(sys.argv) > 1 else 2.0
f1 = np.fft.fftfreq(N)
fx, fy = np.meshgrid(f1, f1)
f = np.hypot(fx, fy)


def gain(fc):
    s = np.minimum(f / fc, 1)
    h = 2 / np.pi * (np.arccos(s) - s * np.sqrt(1 - s * s)) * np.sinc(fx) * np.sinc(fy)
    t = np.exp(-2 * np.pi ** 2 * .7 ** 2 * f * f)
    g = np.where(h > 1e-4, np.maximum(t, h) / np.maximum(h, 1e-4), 0)
    u = np.clip((f - .85 * fc) / (.15 * fc), 0, 1)
    return np.where(f < fc, np.minimum(g, 8) * .5 * (1 + np.cos(np.pi * u)), 0)


def conv(v, g):
    return np.fft.ifft2(np.fft.fft2(v) * g).real


yy, xx = np.mgrid[:N, :N] - N // 2
r2 = xx * xx + yy * yy
body = np.array([.10, .25, .22])
amp = np.array([.6, 8., 2.5])
off = .0025
im = np.stack([b + a * np.exp(-r2 / (2 * SIG ** 2)) for a, b in zip(amp, body)], -1)


def chain(split, restore, chroma, clamp=0):
    ex = np.zeros_like(im)
    v = im.copy()
    if split:
        cap = 4 * body
        ex = np.maximum(v - cap, 0)
        v = np.minimum(v, cap)
    if restore:
        for c, fc in enumerate((.414, .464, .534)):
            r = np.sqrt(v[..., c] + off)
            y = conv(r, gain(fc))
            if clamp:
                y = np.clip(y, ndi.minimum_filter(r, clamp), ndi.maximum_filter(r, clamp))
            v[..., c] = np.maximum(y, 0) ** 2 - off
    if chroma:
        for c in (0, 2):
            v[..., c] = v[..., 1] + ndi.gaussian_filter(v[..., c] - v[..., 1], 1)
    return v + ex


row = np.s_[N // 2, N // 2:N // 2 + 16]
print('glint sigma %.1f px; rows run outward from the centre; values x1000' % SIG)
for name, k in (('as merged', (0, 0, 0)), ('split, restored, smoothed (the engine)', (1, 1, 1)),
                ('split, smoothed, not restored', (1, 0, 1)), ('not split, restored, smoothed', (0, 1, 1)),
                ('split, restored, not smoothed', (1, 1, 0)), ('the engine, 3 x 3 range clamp', (1, 1, 1, 3))):
    o = chain(*k)
    print(name)
    for c in range(3):
        print('   ', 'RGB'[c], ' '.join('%5d' % v for v in np.round(o[row][:, c] * 1000)))

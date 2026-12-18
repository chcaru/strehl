"""Second look, qh-code-07: straight against turned (0.5 degree) crops, at full size and at the Web size.

    python -I turned_review.py <buffer dir> <out dir> <prefix>

Radial power spectrum of the display-linear luminance (Hann window) over a central square window (the
rotation is about the crop's centre, so the window holds the same subject), turned over straight per band
of cycles per output pixel. Control: the lowest band reads about 1. A 300 px crop pair of each size.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src, out, prefix = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3]
out.mkdir(parents=True, exist_ok=True)


def load(name):
    f = next(src.glob(name + '-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64)


def dec(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def spectrum(y, s):
    h, w = y.shape
    c = y[h // 2 - s // 2:h // 2 + s // 2, w // 2 - s // 2:w // 2 + s // 2]
    win = np.outer(np.hanning(s), np.hanning(s))
    p = np.abs(np.fft.fft2((c - c.mean()) * win)) ** 2
    f = np.hypot(*np.meshgrid(np.fft.fftfreq(s), np.fft.fftfreq(s), indexing='ij'))
    return p, f


bands = [(0.02, 0.05), (0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.45), (0.45, 0.5)]
for scale, s in (('full', 2048), ('web', 1024)):
    a, b = load(f'crop-straight-{scale}'), load(f'crop-turned-{scale}')
    ya, yb = dec(a) @ [0.2126, 0.7152, 0.0722], dec(b) @ [0.2126, 0.7152, 0.0722]
    pa, f = spectrum(ya, s)
    pb, _ = spectrum(yb, s)
    line = ' '.join(f'{lo:.2f}-{hi:.2f}: {pb[(f >= lo) & (f < hi)].sum() / pa[(f >= lo) & (f < hi)].sum():.3f}'
                    for lo, hi in bands)
    print(f'{prefix} {scale} ({a.shape[1]}x{a.shape[0]}, window {s}): turned / straight power by band, '
          f'cycles per output px: {line}')
    h, w = a.shape[:2]
    y0, x0 = h // 2 - 150, w // 2 - 150
    pa_ = (np.clip(a[y0:y0 + 300, x0:x0 + 300], 0, 1) * 255 + 0.5).astype(np.uint8)
    pb_ = (np.clip(b[y0:y0 + 300, x0:x0 + 300], 0, 1) * 255 + 0.5).astype(np.uint8)
    imagecodecs.imwrite(out / f'{prefix}-{scale}-x{x0}-y{y0}-s300-straight-vs-turned.png',
                        np.concatenate([pa_, np.full((300, 4, 3), 128, np.uint8), pb_], 1))

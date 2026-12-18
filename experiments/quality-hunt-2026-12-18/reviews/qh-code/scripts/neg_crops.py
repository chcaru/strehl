"""qh-code-05 crops: the window buffers `qhr_hdr_negative_channels` writes (linear sRGB, 1.0 = reference white).

    python -I neg_crops.py <buffer dir> <out dir> <prefix> <x> <y>

Panels share one display transform: Display P3 is not available to the reader, so the panels are linear
sRGB clipped to 0..1 and sRGB-coded (colour outside sRGB is clipped per channel: the panels understate
the difference); the dE OKLab x100 map between today and each candidate is the measurement.
"""
import pathlib
import sys

import imagecodecs
import numpy as np

src, out, prefix, x, y = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
out.mkdir(parents=True, exist_ok=True)
M1 = np.array([[0.4122214708, 0.5363325363, 0.0514459929], [0.2119034982, 0.6806995451, 0.1073969566],
               [0.0883024619, 0.2817188376, 0.6299787005]])
M2 = np.array([[0.2104542553, 0.7936177850, -0.0040720468], [1.9779984951, -2.4285922050, 0.4505937099],
               [0.0259040371, 0.7827717662, -0.8086757660]])


def load(name):
    f = next(src.glob(f'neg-{name}-x{x}-y{y}-*.f32'))
    w, h = map(int, f.stem.split('-')[-1].split('x'))
    return np.fromfile(f, '<f4').reshape(h, w, 3).astype(np.float64)


def enc(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


def oklab(v):
    return np.cbrt(v @ M1.T) @ M2.T


arms = {k: load(k) for k in ('today', 'odd', 'in2020', 'sdr2020', 'sdr709')}
h, w, _ = arms['today'].shape
gut = np.zeros((h, 4, 3), np.uint8)
panel = lambda v: (enc(v) * 255 + 0.5).astype(np.uint8)
imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-today-odd-in2020-sdr2020.png',
                    np.concatenate([panel(arms['today']), gut, panel(arms['odd']), gut, panel(arms['in2020']), gut,
                                    panel(arms['sdr2020'])], 1))
ref = oklab(arms['sdr2020'])
neg = (arms['today'] < 0).any(-1)
lum = arms['today'] @ np.array([0.2126, 0.7152, 0.0722])
sel = neg & (lum > 1 / 256) & (lum < 0.6)
print(f'window ({x}, {y}) {w}x{h}: {sel.sum()} pixels with a negative channel, visible, under 0.6 of white')
for k in ('today', 'odd', 'in2020'):
    l = oklab(arms[k])
    d = 100 * np.sqrt(((l - ref) ** 2).sum(-1))
    c = np.hypot(l[..., 1], l[..., 2]) / np.maximum(np.hypot(ref[..., 1], ref[..., 2]), 1e-6)
    dt = 100 * np.sqrt(((l - oklab(arms['today'])) ** 2).sum(-1))
    print(f'  {k:7} vs SDR Rec.2020: dE p50 {np.median(d[sel]):.2f} p95 {np.percentile(d[sel], 95):.2f}; '
          f'chroma ratio p50 {np.median(c[sel]):.3f}; change from today p50 {np.median(dt[sel]):.2f} p95 {np.percentile(dt[sel], 95):.2f}')
    if k != 'today':
        imagecodecs.imwrite(out / f'{prefix}-x{x}-y{y}-de-today-vs-{k}-x10.png',
                            (np.clip(dt / 10, 0, 1) * 255 + 0.5).astype(np.uint8))

"""The most detailed tile of a probe crop, every arm side by side (unresampled).

  python group-detail-crop.py PROBE_OUT CROP_INDEX OUT_PNG [--size 256] [--arms ...] [--rank 0]

Picks the 256 px tile with the rank-th most default-arm green power at 0.24-0.45
cycles/px (as group-spectra.py does), and writes that tile of each arm with one display
transform (linear times one over the default's 99.5th percentile there, sRGB gamma).
"""
import argparse
import json
import pathlib

import numpy as np
from PIL import Image

T = 256
fy = np.fft.fftfreq(T)[:, None]
fx = np.fft.fftfreq(T)[None, :]
r = np.hypot(fy, fx)
hi = (r >= 0.24) & (r < 0.45)
win = np.outer(np.hanning(T), np.hanning(T))


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


ap = argparse.ArgumentParser()
ap.add_argument('probe', type=pathlib.Path)
ap.add_argument('crop', type=int)
ap.add_argument('out')
ap.add_argument('--arms', default='default,n11,negate,member1')
ap.add_argument('--rank', type=int, default=0)
a = ap.parse_args()
meta = json.loads((a.probe / 'crops.json').read_text())
x, y, w, h = meta['crops'][a.crop]['crop']
arms = [s for s in a.arms.split(',') if s in meta['arms']]
im = {s: np.fromfile(a.probe / f'{s}-{a.crop}.f32', dtype='<f4').reshape(h, w, 3) for s in arms}
g = im['default'][..., 1]
best = []
for ty in range(0, h - T + 1, T):
    for tx in range(0, w - T + 1, T):
        t = g[ty:ty + T, tx:tx + T]
        f = np.fft.fft2((t - t.mean()) * win)
        best.append((float((np.abs(f) ** 2)[hi].mean()), ty, tx))
best.sort(reverse=True)
_, ty, tx = best[a.rank]
scale = 1 / max(float(np.percentile(im['default'][ty:ty + T, tx:tx + T], 99.5)), 1e-9)
panel = np.full((T, len(arms) * (T + 4) - 4, 3), 255, np.uint8)
for j, s in enumerate(arms):
    panel[:, j * (T + 4):j * (T + 4) + T] = (srgb(im[s][ty:ty + T, tx:tx + T] * scale) * 255 + 0.5).astype(np.uint8)
Image.fromarray(panel).save(a.out)
print(f'tile at frame ({x + tx}, {y + ty}) {T} px; arms {arms}; linear x {scale:.4g}, sRGB gamma -> {a.out}')

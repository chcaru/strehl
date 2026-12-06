"""E16 look first: native crops where a bright subject edge meets dark ground.

  python edge-crops.py <result.tiff> <out dir> [--n 4] [--size 320] [--gain 6]

Finds dark-ground pixels (9x9 mean luminance under 2 % of the 99.5th percentile) within 6 px of
bright pixels (above 25 %), picks up to n crop centres far apart with the brightest such edges,
and writes each crop at 1:1 as the file's own sRGB values (a.png) and with the linear values times
`gain` (b.png, to show glow on the ground). Prints the crop origins. Orientation only: the
picture decides, not a number.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy.ndimage import binary_dilation, uniform_filter


def arg(name, default):
    return type(default)(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


src, out = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2])
n, size, gain = arg('--n', 4), arg('--size', 320), arg('--gain', 6.0)
out.mkdir(parents=True, exist_ok=True)
a = tifffile.imread(src).astype(np.float32) / 65535
lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
lum = lin.mean(-1)
p = np.percentile(lum, 99.5)
m = uniform_filter(lum, 9)
dark = m < 0.02 * p
bright = lum > 0.25 * p
edge = dark & binary_dilation(bright, iterations=6)
score = np.where(edge, uniform_filter(lum * bright, 15), 0)
h, w = lum.shape
taken = []
order = np.argsort(score, axis=None)[::-1]
for idx in order[:2_000_000]:
    if score.flat[idx] <= 0 or len(taken) == n:
        break
    y, x = divmod(int(idx), w)
    if all(abs(y - ty) > 2 * size or abs(x - tx) > 2 * size for ty, tx in taken):
        taken.append((y, x))
for k, (y, x) in enumerate(taken):
    y0 = min(max(y - size // 2, 0), h - size)
    x0 = min(max(x - size // 2, 0), w - size)
    crop = a[y0:y0 + size, x0:x0 + size]
    Image.fromarray((crop * 255 + 0.5).astype(np.uint8)).save(out / f'{k}-a.png')
    boosted = np.clip(lin[y0:y0 + size, x0:x0 + size] * gain, 0, 1)
    enc = np.where(boosted <= 0.0031308, boosted * 12.92, 1.055 * boosted ** (1 / 2.4) - 0.055)
    Image.fromarray((enc * 255 + 0.5).astype(np.uint8)).save(out / f'{k}-b.png')
    print(f'crop {k}: origin x {x0}, y {y0}, size {size}')

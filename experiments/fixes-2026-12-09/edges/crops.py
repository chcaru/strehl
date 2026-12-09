"""Native crops, arms side by side, one display transform per strip.

  python crops.py <out.png> <x> <y> <size> <zoom> <white> <arm=master.tiff | green.tif> ...

Linear master / white, clipped 0..1, sRGB curve, nearest-neighbour zoom; a green-only file is shown
grey. <white> 0 takes the 99.5th percentile of the first arm's green in the crop. 4 px black gaps.
"""
import sys

import numpy as np
import tifffile
from PIL import Image

out, x, y, s, z, white = sys.argv[1], *map(int, sys.argv[2:6]), float(sys.argv[6])
arms = [a.split('=', 1) for a in sys.argv[7:]]


def crop(p):
    mm = tifffile.memmap(p)
    c = np.asarray(mm[y:y + s, x:x + s], np.float64)
    return np.repeat(c[:, :, None], 3, 2) if c.ndim == 2 else c


cs = [crop(p) for _, p in arms]
if white <= 0:
    white = float(np.percentile(cs[0][:, :, 1], 99.5))
tiles = []
for c in cs:
    v = np.clip(c / white, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    v = (v * 255 + 0.5).astype(np.uint8)
    tiles.append(np.kron(v, np.ones((z, z, 1), np.uint8)))
gap = np.zeros((s * z, 4, 3), np.uint8)
strip = np.concatenate(sum([[t, gap] for t in tiles], [])[:-1], axis=1)
Image.fromarray(strip).save(out)
print(out, 'arms', [a for a, _ in arms], 'white %.5f' % white)

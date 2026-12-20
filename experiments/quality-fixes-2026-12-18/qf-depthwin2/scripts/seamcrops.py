"""qf-depthwin2: S1's crops: today | arm at native scale (no resampling) for 256 px tiles named by seam.py.

    python -I seamcrops.py <today master> <arm master> <mask.npz> <out dir> <tag> x,y [x,y ...]

One display transform for both panels of a tile: linear RGB divided by today's 99.5th percentile luma over the tile
(clipped at 1), then the sRGB curve. The mask's hard edge is drawn as single pixels in the arm panel only, so the
seam can be found. PNG, 256 x 512 + a 4 px gap. Masters opened read only.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

L = np.array([0.2126, 0.7152, 0.0722], np.float32)
T = 256


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


mt, ma = (tifffile.memmap(p, mode='r') for p in sys.argv[1:3])
z = np.load(sys.argv[3])
sh = tuple(z['shape'])
hard = np.unpackbits(z['mask'])[:sh[0] * sh[1]].reshape(sh).astype(bool)
out = pathlib.Path(sys.argv[4])
out.mkdir(parents=True, exist_ok=True)
tag = sys.argv[5]
for s in sys.argv[6:]:
    x, y = (int(v) for v in s.split(","))
    x, y = min(x, mt.shape[1] - T), min(y, mt.shape[0] - T)
    a = np.asarray(mt[y:y + T, x:x + T, :3], np.float32)
    b = np.asarray(ma[y:y + T, x:x + T, :3], np.float32)
    scale = max(float(np.percentile(a @ L, 99.5)), 1e-6)
    pa, pb = srgb(a / scale), srgb(b / scale)
    m = hard[y:y + T, x:x + T]
    edge = m & ~ndi.binary_erosion(m)
    pb[edge] = [1.0, 0.0, 1.0]
    img = np.ones((T, 2 * T + 4, 3), np.float32)
    img[:, :T], img[:, T + 4:] = pa, pb
    name = out / ('%s-seam-%d-%d.png' % (tag, x, y))
    Image.fromarray((img * 255 + 0.5).astype(np.uint8)).save(name)
    print('%s: scale %.5f (today p99.5 luma), mask share %.3f' % (name, scale, m.mean()))

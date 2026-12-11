"""Native crops of two linear masters at given origins, one display transform (crops.py's: each channel times the
first master's gain that puts its 99.5th percentile of luma at 0.9, clipped, sRGB curve, 8 bits; no resampling).
An optional 'stretch' multiplies the gain (for dark corners), the same for both arms.

  python crops_at.py <master A> <master B> <prefix> <size> <stretch> x,y [x,y ...]
"""
import json
import sys

import numpy as np
import tifffile
from PIL import Image


def srgb(v):
    v = np.clip(v, 0, 1)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)


a_p, b_p, prefix, n, stretch = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), float(sys.argv[5])
origins = [tuple(int(v) for v in s.split(',')) for s in sys.argv[6:]]
a = tifffile.imread(a_p).astype(np.float32)[..., :3]
b = tifffile.imread(b_p).astype(np.float32)[..., :3]
gain = 0.9 / np.percentile(a.mean(2), 99.5) * stretch
h, w = a.shape[:2]
out = []
for i, (x, y) in enumerate(origins):
    x, y = min(max(x, 0), w - n), min(max(y, 0), h - n)
    for name, img in (('A', a), ('B', b)):
        c = (srgb(img[y:y + n, x:x + n] * gain) * 255 + 0.5).astype(np.uint8)
        Image.fromarray(c).save('%s-%d-%s.png' % (prefix, i, name))
    out.append([x, y])
json.dump({'A': a_p, 'B': b_p, 'size': n, 'origins_xy': out, 'gain': float(gain), 'stretch': stretch,
           'transform': 'linear x gain, clip 0-1, sRGB curve, 8 bit; no resampling'}, open(prefix + '-crops.json', 'w'), indent=1)
print(prefix, w, h, out)

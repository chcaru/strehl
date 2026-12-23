"""Native crops of masters side by side, one display transform for every arm of a place: python lift.py OUT.png SIZE ZOOM STOPS A.tiff[,B.tiff...] x,y[ x,y ...]
A row a place, a column a master. Linear master x 2^STOPS, clipped at 1, sRGB curve; no develop. x, y: the crop's corner in the frame as shot."""
import sys

import numpy as np
import tifffile
from PIL import Image

out, size, zoom, stops, fs, *at = sys.argv[1:]
size, zoom, k = int(size), int(zoom), 2 ** float(stops)
m = [tifffile.memmap(f) for f in fs.split(',')]
rows = []
for a in at:
    x, y = map(int, a.split(','))
    r = []
    for v in m:
        c = np.clip(np.array(v[y:y + size, x:x + size]).astype(np.float32) * (k if v.dtype != np.uint16 else 1 / 65535), 0, 1)
        if v.dtype != np.uint16:
            c = np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)
        r.append(np.pad(np.kron((c * 255 + .5).astype('u1'), np.ones((zoom, zoom, 1), 'u1')), ((0, 6), (0, 6), (0, 0)), constant_values=128))
    rows.append(np.hstack(r))
Image.fromarray(np.vstack(rows)).save(out)

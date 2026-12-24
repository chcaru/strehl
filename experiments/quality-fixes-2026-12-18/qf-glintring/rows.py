"""Several place.py strips under each other.   python rows.py OUT.png <crop px> <enlargement> <gain> IN.tiff [...]     (the first plane is repeated where a strip has fewer)"""
import sys

import numpy as np
import tifffile
from PIL import Image

n, z, g = int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
s = [[a[:, k:k + n] for k in range(0, a.shape[1], n)] for a in map(tifffile.imread, sys.argv[5:])]
w = max(map(len, s))
v = np.concatenate([np.pad(np.concatenate([np.pad(q.repeat(z, 0).repeat(z, 1), ((0, 0), (0, 4), (0, 0)), constant_values=.2) for q in [c[0]] * (w - len(c)) + c], 1), ((0, 4), (0, 0), (0, 0)), constant_values=.2) for c in s])
v = np.clip(v * g, 0, 1)
Image.fromarray(np.round(255 * np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055)).astype(np.uint8)).save(sys.argv[1])

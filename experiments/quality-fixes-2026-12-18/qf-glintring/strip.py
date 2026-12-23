"""A strip from place.py as a picture.   python strip.py IN.tiff OUT.png <crop px> <enlargement> <gain> [which, e.g. 3,9,10]"""
import sys

import numpy as np
import tifffile
from PIL import Image

a = tifffile.imread(sys.argv[1])
n, z, g = int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
c = [a[:, i:i + n] for i in range(0, a.shape[1], n)]
if len(sys.argv) > 6:
    c = [c[int(i)] for i in sys.argv[6].split(',')]
v = np.clip(np.concatenate([np.pad(q.repeat(z, 0).repeat(z, 1), ((0, 0), (0, 4), (0, 0)), constant_values=.2) for q in c], 1) * g, 0, 1)
Image.fromarray(np.round(255 * np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055)).astype(np.uint8)).save(sys.argv[2])

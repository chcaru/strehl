"""qf-review-fusion: native crops of linear masters with a per-master shift (registration), side by side, the
qf-restack display transforms (T1 identity, T3 x 1/4, T5 x 1/16; soft knee from 0.8, sRGB, 8 bit).

    python -I scrop.py <out.png> <T> <x> <y> <size> <zoom> <master>:<dx>:<dy> [...]
"""
import sys

import numpy as np
import tifffile
from PIL import Image

GAIN = {'T1': 1.0, 'T2': 16.0, 'T3': 0.25, 'T4': 4.0, 'T5': 1 / 16}


def show(lin, t):
    x = lin * GAIN[t]
    x = np.where(x <= 0.8, x, 0.8 + 0.2 * (1 - np.exp(-np.minimum(x - 0.8, 50) / 0.8)))
    x = np.clip(x, 0, 1)
    return (np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055) * 255 + 0.5).astype(np.uint8)


out, t = sys.argv[1], sys.argv[2]
x, y, s, z = (int(v) for v in sys.argv[3:7])
parts = []
for spec in sys.argv[7:]:
    p, dx, dy = spec.rsplit(':', 2)
    a = np.asarray(tifffile.memmap(p, mode='r')[y + int(dy):y + int(dy) + s, x + int(dx):x + int(dx) + s])
    d = show(a.astype(np.float32), t).repeat(z, 0).repeat(z, 1)
    parts += [d, np.full((d.shape[0], 6, 3), 255, np.uint8)]
Image.fromarray(np.concatenate(parts[:-1], axis=1)).save(out)
print(out, t, 'origin', x, y, 'size', s, 'zoom', z)

"""qf-clidevelop: look at a region of a linear master (float TIFF, BT.709, master unit = white) before planning.

    python -I look.py <master.tiff> <out.png> <x> <y> <s> <zoom> <gain>

A s x s crop at (x, y), shown as the qf-restack review's T1 transform after `gain` (identity to 0.8, soft
shoulder, sRGB), enlarged by `zoom` with nearest neighbour, and printed: the violet counter's mask (largest
channel >= 1, green under 0.85 of red and of blue) as its pixel count and box, and the mean RGB of the crop.
"""
import sys

import numpy as np
import tifffile
from PIL import Image
from scipy import ndimage as ndi

path, out = sys.argv[1], sys.argv[2]
x, y, s, zoom, gain = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])
a = np.asarray(tifffile.memmap(path)[y:y + s, x:x + s, :3]).astype(np.float32)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
m = (a.max(-1) >= 1.0) & (g < 0.85 * r) & (g < 0.85 * b)
lab, n = ndi.label(m, structure=np.ones((3, 3), bool))
print('violet px', int(m.sum()), 'components', n)
for i, sl in enumerate(ndi.find_objects(lab), 1):
    size = int((lab[sl] == i).sum())
    if size >= 9:
        print('  size %d x %d..%d y %d..%d' % (size, x + sl[1].start, x + sl[1].stop - 1, y + sl[0].start,
                                              y + sl[0].stop - 1))
v = a * gain
v = np.where(v <= 0.8, v, 0.8 + 0.2 * (1 - np.exp(-(v - 0.8) / 0.8)))
v = np.clip(v, 0, 1)
v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
img = (v * 255 + 0.5).astype(np.uint8)
Image.fromarray(img).resize((s * zoom, s * zoom), Image.NEAREST).save(out)
print(out, 'mean RGB', a.reshape(-1, 3).mean(0))

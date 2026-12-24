"""Native crops of one place in several masters, side by side.   python crops.py OUT.png X Y SIZE STOPS ZOOM MASTER.tiff [...]

One display transform in every arm: linear times 2^STOPS, cut at 1, then sRGB. Each photosite is ZOOM px square, no smoothing. Prints a caption."""
import sys

import numpy as np
import tifffile
from PIL import Image

out, x, y, n, stops, zoom = sys.argv[1], *map(int, sys.argv[2:4]), int(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
t = []
for f in sys.argv[7:]:
    c = np.clip(np.asarray(tifffile.memmap(f)[y:y + n, x:x + n, :3], np.float32) * 2 ** stops, 0, 1)
    c = np.where(c <= .0031308, 12.92 * c, 1.055 * c ** (1 / 2.4) - .055)
    t += [np.kron((c * 255 + .5).astype(np.uint8), np.ones((zoom, zoom, 1), np.uint8)), np.full((n * zoom, 6, 3), 128, np.uint8)]
Image.fromarray(np.concatenate(t[:-1], 1)).save(out)
print('%s: corner (%d, %d), %d x %d px of the master, linear %+.1f stops then sRGB, each pixel %d px; left to right %s' % (out.replace('\\', '/').split('/')[-1], x, y, n, n, stops, zoom, ', '.join(f.replace('\\', '/').split('/')[-2] for f in sys.argv[7:])))

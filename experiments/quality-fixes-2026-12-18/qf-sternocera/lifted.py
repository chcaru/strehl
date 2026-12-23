"""Native crops of masters, lifted: python lifted.py OUT.png SIZE WHITE x,y[ x,y ...] -- MASTER.tiff [MASTER ...]
Upright coordinates (quarter turn left). Display: (value / WHITE) clipped, power 1/2.2; the same for every arm. No key, no develop."""
import sys

import numpy as np
import tifffile
from PIL import Image


def main():
    out, size, white = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
    i = sys.argv.index('--')
    rows = []
    for f in sys.argv[i + 1:]:
        t = tifffile.memmap(f)
        t = np.rot90(t) if t.shape[1] > t.shape[0] else t
        cells = []
        for a in sys.argv[4:i]:
            x, y = map(int, a.split(','))
            c = np.clip(np.array(t[y:y + size, x:x + size]) / white, 0, 1) ** (1 / 2.2)
            cells.append(np.pad((c * 255 + .5).astype('u1'), ((0, 6), (0, 6), (0, 0)), constant_values=128))
        rows.append(np.hstack(cells))
    Image.fromarray(np.vstack(rows)).save(out)


main()

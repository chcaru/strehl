"""Write a crop of a scene-linear master as a master `strehl_edit::load_tiff` accepts.

    python -I crop.py <master.tiff> <x> <y> <size> <out.tiff>

The master is read through a memory map (read only); the crop keeps the master's ImageDescription (its
DisplayBaseline) and the Software tag, so it develops as the master does.
"""
import sys

import numpy as np
import tifffile

src, x, y, s, out = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
m = tifffile.memmap(src, mode='r')
with tifffile.TiffFile(src) as t:
    desc = t.pages[0].tags['ImageDescription'].value
a = np.ascontiguousarray(m[y:y + s, x:x + s])
tifffile.imwrite(out, a, photometric='rgb', description=desc, software='Strehl scene-linear master v1', metadata=None)
print(out, a.shape, float(a.mean()))

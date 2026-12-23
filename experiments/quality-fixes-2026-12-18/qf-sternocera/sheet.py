"""Native crops side by side, one row an arm, one display transform: python sheet.py OUT.png SIZE x,y[ x,y ...] -- TIF[@turn] [TIF ...]
Origins are in the upright plate's pixels; @turn turns a file as shot by one quarter turn to the left first."""
import sys

import numpy as np
import tifffile
from PIL import Image

out, size = sys.argv[1], int(sys.argv[2])
i = sys.argv.index('--')
at = [tuple(map(int, a.split(','))) for a in sys.argv[3:i]]
rows = []
for f in sys.argv[i + 1:]:
    t = tifffile.imread(f.split('@')[0])
    t = np.rot90(t) if f.endswith('@turn') else t
    rows.append(np.hstack([np.pad((t[y:y + size, x:x + size] / 257 + .5).astype('u1'), ((0, 6), (0, 6), (0, 0)), constant_values=128) for x, y in at]))
Image.fromarray(np.vstack(rows)).save(out)

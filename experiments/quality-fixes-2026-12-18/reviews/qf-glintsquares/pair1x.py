"""Pairs at 100 % (or enlarged): python pair1x.py OUT.png <size> <scale> <white nits> x,y [x,y ...] -- A.avif B.avif [C.avif ...]
Rows are places (full-size px; a Web file is read at its own scale), columns the files, hue kept over the range, the same for all."""
import sys
import numpy as np
from PIL import Image
from rl import finished, nits, show_hue, up
i = sys.argv.index('--')
out, n, k, white = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4])
at = [tuple(int(v) for v in a.split(',')) for a in sys.argv[5:i]]
cols = []
for f in sys.argv[i + 1:]:
    a = finished(f); r = a.shape[1] / 9504; c = []
    for x, y in at:
        x0, y0 = [int(min(max(v * r - n / 2, 0), s - n)) for v, s in ((x, a.shape[1]), (y, a.shape[0]))]
        c.append(up(show_hue(nits(np.asarray(a[y0:y0 + n, x0:x0 + n])), white), k))
    cols.append(np.concatenate(c, 0))
Image.fromarray(np.concatenate(cols, 1)).save(out)

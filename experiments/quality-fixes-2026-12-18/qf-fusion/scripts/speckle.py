"""Review qf-restack: count the ladder arm's green speckle in linear masters.

    python -I speckle.py [--shift dx dy] <master.tiff> [...]

Two boxes of the ladder capture's master (its framing): the band's right edge, where the speckle lies,
(5500..5580, 4760..4990), and a control box inside the band (5440..5490, 4760..4990), where no speckle is seen.
A speckle pixel: green over 1.5 times the median green of its 7 x 7 neighbourhood and over 0.02 (a bright
point, not dark-ground noise), with green over 1.3 times the larger of red and blue (a green point).
Printed per master: the count in each box, per 10 000 pixels. `--shift dx dy` reads the boxes at
(x - dx, y - dy): the 12-05 capture's framing is the ladder's moved by (+7, +11) near this place.
"""
import sys

import numpy as np
import tifffile
from scipy import ndimage as ndi

BOXES = {'edge': (5500, 4760, 80, 230), 'inside': (5440, 4760, 50, 230)}

args = sys.argv[1:]
sx = sy = 0
if args and args[0] == '--shift':
    sx, sy, args = int(args[1]), int(args[2]), args[3:]
for p in args:
    m = tifffile.memmap(p, mode='r')
    out = []
    for name, (x, y, w, h) in BOXES.items():
        x, y = x - sx, y - sy
        a = np.asarray(m[y - 4:y + h + 4, x - 4:x + w + 4]).astype(np.float32)
        g = a[..., 1]
        med = ndi.median_filter(g, 7)
        sp = (g > 1.5 * med) & (g > 0.02) & (g > 1.3 * np.maximum(a[..., 0], a[..., 2]))
        sp = sp[4:-4, 4:-4]
        out.append('%s %.1f' % (name, 1e4 * sp.mean()))
    print(p, ' '.join(out))

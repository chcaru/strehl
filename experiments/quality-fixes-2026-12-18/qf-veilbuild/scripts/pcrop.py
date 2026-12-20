"""qf-veilbuild: native crops of linear masters side by side, one display transform per output.

    python -I pcrop.py <out.png> <x> <y> <size> <white> <master>[@dx,dy] [<master>[@dx,dy] ...]

Each panel is master x..x+size, y..y+size (no resampling), RGB, read at (x+dx, y+dy) for a shifted render.
Display transform for every panel of the file: v / white, clipped to 0..1, then the sRGB curve. Panels left to
right in argument order, 4 px gaps. Appends one line to captions.txt beside the png.
"""
import os
import sys

import numpy as np
import tifffile
from PIL import Image

out, x, y, size, white = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5])
specs = sys.argv[6:]


def srgb(v):
    v = np.clip(v, 0.0, 1.0)
    return np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)


panels = []
for s in specs:
    path, dx, dy = s, 0, 0
    if '@' in s:
        path, sh = s.rsplit('@', 1)
        dx, dy = (int(v) for v in sh.split(','))
    m = tifffile.memmap(path, mode='r')
    a = np.asarray(m[y + dy:y + dy + size, x + dx:x + dx + size, :3], dtype=np.float64)
    panels.append((srgb(a / white) * 255 + 0.5).astype(np.uint8))
gap = np.zeros((size, 4, 3), np.uint8)
row = panels[0]
for p in panels[1:]:
    row = np.concatenate([row, gap, p], axis=1)
Image.fromarray(row).save(out)
with open(os.path.join(os.path.dirname(os.path.abspath(out)), 'captions.txt'), 'a', encoding='utf-8') as f:
    f.write('%s: master x %d..%d, y %d..%d (%d px, native, no resampling); display v / %g, clipped, sRGB curve, '
            'same for every panel; panels left to right: %s\n' % (os.path.basename(out), x, x + size, y, y + size,
                                                                size, white, ' | '.join(specs)))
print('wrote', out)

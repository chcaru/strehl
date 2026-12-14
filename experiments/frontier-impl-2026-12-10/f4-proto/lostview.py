"""Lane f4-proto: today's photograph beside the counter's map (step1 maps).

  python lostview.py <tag> <name> <x> <y> <size> [zoom=1]

Left: today's photograph (result.tiff). Right: the same at 60 % with hair skeleton pixels marked: grey not
crossing, green crossing and whole, red LOST (hairs.py). zoom repeats pixels and is written into the name.
"""
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402

tag, name = sys.argv[1], sys.argv[2]
x, y, s = (int(v) for v in sys.argv[3:6])
zoom = int(sys.argv[6]) if len(sys.argv) > 6 else 1
z = np.load(L.ROOT / 'stacks' / ('%s-%s.npz' % (tag, name)))
mp = np.load(L.ROOT / 'step1' / ('%s-%s-maps.npz' % (tag, name)))
res = z['result'].astype(np.float64)
ov = res * 0.6
sk, X, lost = mp['sk'], mp['crosses'], mp['lost']
ov[sk] = [30000, 30000, 30000]
ov[sk & X] = [0, 60000, 0]
ov[lost] = [65535, 0, 0]
row = np.concatenate([res[y:y + s, x:x + s], np.full((s, 4, 3), 20000.0), ov[y:y + s, x:x + s]], axis=1)
im = (row / 257).clip(0, 255).astype(np.uint8)
if zoom > 1:
    im = im.repeat(zoom, 0).repeat(zoom, 1)
bx = z['box']
out = L.ROOT / 'look' / ('%s-%s-photo-lostmap-x%d-y%d-s%d%s.png' % (tag, name.split('-')[0], bx[0] + x, bx[1] + y, s,
                                                                  '' if zoom == 1 else '-x%dview' % zoom))
Image.fromarray(im).save(out)
print('saved', out)

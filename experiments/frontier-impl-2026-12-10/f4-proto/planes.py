"""Lane f4-proto: today's photograph beside single planes, one display transform.

  python planes.py <tag> <name> <x> <y> <size> <zoom> <gain> <plane> [<plane> ...]

Panels: today's photograph (result.tiff), then each plane (colour-fitted to the master, unrestored) through
the crop's fitted photograph curve (f4lib.lut_fit), so all panels share the photograph's transform. gain > 1
multiplies every panel's linear value before the curve (the photograph by its own linear master through the
same curve) and is written into the file name; zoom repeats pixels and is written too.
"""
import pathlib
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402

tag, name = sys.argv[1], sys.argv[2]
x, y, s, zoom = (int(v) for v in sys.argv[3:7])
gain = float(sys.argv[7])
pl = [int(v) for v in sys.argv[8:]]
d = L.load(tag, name)
f, resid = L.lut_fit(d['master'], d['result'].astype(np.float64))
first = f(d['master'] * gain) if gain != 1 else d['result'].astype(np.float64)
panels = [first] + [f(d['P'][p - d['planes'][0]] * gain) for p in pl]
win = [p[y:y + s, x:x + s] for p in panels]
row = np.concatenate([np.concatenate([w, np.full((s, 2, 3), 20000.0)], axis=1) for w in win], axis=1)
im = (row / 257.0).clip(0, 255).astype(np.uint8)
if zoom > 1:
    im = im.repeat(zoom, 0).repeat(zoom, 1)
bx = d['box']
out = L.ROOT / 'look' / ('%s-%s-photo-planes-%s-x%d-y%d-s%d%s%s.png' % (
    tag, name.split('-')[0], '-'.join(map(str, pl)), bx[0] + x, bx[1] + y, s, '' if zoom == 1 else '-x%dview' % zoom,
    '' if gain == 1 else '-gain%g' % gain))
Image.fromarray(im).save(out)
print('saved', out, 'lut resid %.2f' % resid)

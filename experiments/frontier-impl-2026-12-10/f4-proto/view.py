"""Lane f4-proto: native panels of a crop for looking.

  python view.py <tag> <name> <x> <y> <size> [zoom=1] [out=auto]

x, y, size: a window inside the 400 px crop (crop pixels). Panels, left to right:
  1. today's photograph (result.tiff, the engine's sRGB, untouched);
  2. the per-pixel nearer layer: on two-layered pixels the front plane, elsewhere the strongest plane (planes
     colour-fitted to the master, unrestored), through the crop's display transform;
  3. the per-pixel farther layer the same way;
  4. the counter's map over today's photograph: skeleton pixels green where the master follows the front,
     red where it follows the back, yellow neither; two-layered pixels dimmed blue.
Panels 2 and 3 pass through f4lib.lut_fit: the photograph's own per-channel curve, fitted master -> result on
this crop (its residual printed). zoom > 1 repeats pixels (nearest) and is written into the file name.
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
d = L.load(tag, name)
mp = np.load(L.ROOT / 'survey' / ('%s-%s-maps.npz' % (tag, name)))
f, resid = L.lut_fit(d['master'], d['result'].astype(np.float64))
front = L.gather(d['P'], mp['front'])
back = L.gather(d['P'], mp['back'])
res = d['result'].astype(np.float64)
ov = res.copy() * 0.6
sk = np.isin(mp['lab'], mp['keep'])
F = mp['cf'] >= 0.6
B = (~F) & (mp['cb'] > mp['cf'] + 0.1)
ov[mp['two']] = ov[mp['two']] * 0.6 + np.array([0, 0, 0.4 * 65535])
ov[sk & F] = [0, 65535, 0]
ov[sk & B] = [65535, 0, 0]
ov[sk & ~F & ~B] = [65535, 65535, 0]
panels = [res, f(front), f(back), ov]
win = [p[y:y + s, x:x + s] for p in panels]
row = np.concatenate([np.concatenate([w, np.full((s, 4, 3), 20000.0)], axis=1) for w in win], axis=1)
im = (row / 257.0).clip(0, 255).astype(np.uint8)
if zoom > 1:
    im = im.repeat(zoom, 0).repeat(zoom, 1)
bx = d['box']
out = sys.argv[7] if len(sys.argv) > 7 else str(L.ROOT / 'look' / ('%s-%s-today-front-back-map-x%d-y%d-s%d%s.png' % (
    tag, name.split('-')[0], bx[0] + x, bx[1] + y, s, '' if zoom == 1 else '-x%dview' % zoom)))
Image.fromarray(im).save(out)
print('saved', out, 'master origin', bx[0] + x, bx[1] + y, 'size', s, 'lut resid (8-bit steps) %.2f' % resid)

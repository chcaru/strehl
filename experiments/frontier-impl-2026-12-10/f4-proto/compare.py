"""Lane f4-proto: today against the prototype, native crops, one display transform.

  python compare.py <tag> <name> <x> <y> <size> [zoom=1] [arm=rule] [extra=plane|matte|none] [out]

Panels: today (the master through the crop's fitted photograph curve, f4lib.lut_fit), the arm's composite
through the same curve, and optionally the hair's own front plane through the same curve or the matte x
feather as grey. The curve's residual against the real photograph is printed and belongs in the record.
x, y, size are crop pixels; the file name carries master-pixel origins. zoom repeats pixels (named in the
file); the owner's crops are zoom 1.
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
arm = sys.argv[7] if len(sys.argv) > 7 else 'rule'
extra = sys.argv[8] if len(sys.argv) > 8 else 'none'
d = L.load(tag, name)
c = np.load(L.ROOT / 'step3' / ('%s-%s-C.npz' % (tag, name)))
f, resid = L.lut_fit(d['master'], d['result'].astype(np.float64))
panels = [f(d['master']), f(c[arm])]
if extra == 'plane':
    mp = np.load(L.ROOT / 'step1' / ('%s-%s-maps.npz' % (tag, name)))
    panels.append(f(L.gather(d['P'], mp['kr'])))
elif extra == 'matte':
    m = (c[arm + '-M'] * c[arm + '-W'])[..., None].repeat(3, -1) * 65535.0
    panels.append(m)
win = [p[y:y + s, x:x + s] for p in panels]
row = np.concatenate([np.concatenate([w, np.full((s, 3, 3), 20000.0)], axis=1) for w in win], axis=1)[:, :-3]
im = (row / 257.0).clip(0, 255).astype(np.uint8)
if zoom > 1:
    im = im.repeat(zoom, 0).repeat(zoom, 1)
bx = d['box']
out = sys.argv[9] if len(sys.argv) > 9 else str(L.ROOT / 'look' / ('%s-%s-today-%s%s-x%d-y%d-s%d%s.png' % (
    tag, name.split('-')[0], arm, '' if extra == 'none' else '-' + extra, bx[0] + x, bx[1] + y, s,
    '' if zoom == 1 else '-x%dview' % zoom)))
Image.fromarray(im).save(out)
print('saved', out, 'curve residual against the photograph %.2f 8-bit steps (rms over the crop)' % resid)

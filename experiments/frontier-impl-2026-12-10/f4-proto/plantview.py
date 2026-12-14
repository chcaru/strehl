"""Lane f4-proto: how a break looks at native scale when one is planted (a visibility control).

  python plantview.py <tag> <name> <cx> <cy> <len> <x> <y> <size> [zoom=1]

In a copy of today's master, the hair skeleton pixels within len/2 px of (cx, cy) that cross detail (step1
maps), dilated 2 px, are replaced by the back plane's colour-fitted content: the fold following the back over
that stretch, the worst the defect can be. Panels through the crop's fitted photograph curve: today, today
with the planted break, the prototype (step3's rule composite). x, y, size: the window (crop pixels).
"""
import pathlib
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402

tag, name = sys.argv[1], sys.argv[2]
cx, cy, ln, x, y, s = (int(v) for v in sys.argv[3:9])
zoom = int(sys.argv[9]) if len(sys.argv) > 9 else 1
d = L.load(tag, name)
mp = np.load(L.ROOT / 'step1' / ('%s-%s-maps.npz' % (tag, name)))
c = np.load(L.ROOT / 'step3' / ('%s-%s-C.npz' % (tag, name)))
yy, xx = np.mgrid[:d['master'].shape[0], :d['master'].shape[1]]
hair = ndi.binary_dilation(mp['sk'], np.ones((3, 3), bool)) & mp['hair']
sel = (mp['sk'] | hair) & (np.hypot(xx - cx, yy - cy) <= ln / 2)
reg = ndi.binary_dilation(sel, np.ones((5, 5), bool))
m2 = d['master'].copy()
m2[reg] = L.gather(d['P'], mp['jb'])[reg]
f, resid = L.lut_fit(d['master'], d['result'].astype(np.float64))
panels = [f(d['master']), f(m2), f(c['rule'])]
win = [p[y:y + s, x:x + s] for p in panels]
row = np.concatenate([np.concatenate([w, np.full((s, 3, 3), 20000.0)], axis=1) for w in win], axis=1)[:, :-3]
im = (row / 257.0).clip(0, 255).astype(np.uint8)
if zoom > 1:
    im = im.repeat(zoom, 0).repeat(zoom, 1)
bx = d['box']
out = L.ROOT / 'look' / ('%s-%s-today-plantedbreak-rule-x%d-y%d-s%d%s.png' % (
    tag, name.split('-')[0], bx[0] + x, bx[1] + y, s, '' if zoom == 1 else '-x%dview' % zoom))
Image.fromarray(im).save(out)
print('saved', out, 'planted px', int(reg.sum()), 'at master', bx[0] + cx, bx[1] + cy, 'curve resid %.2f' % resid)

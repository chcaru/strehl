# python dumpcrop.py <out.png> <x> <y> <size> <label=dump prefix:field> [...]
"""Native crops of glint-layer dumps (plane grid, f32): fields e (the election's green), g (the
layer's green), core, mask, body. Origin and size in master px (halved to plane px; each plane
sample shown 2 x 2 so the panel matches a master crop). One transform: white at the FIRST panel's
99.5th percentile, sRGB curve (core and mask shown 0..1 linear)."""
import json, sys
import numpy as np
from PIL import Image, ImageDraw

out, X, Y, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
panels, white = [], None
for a in sys.argv[5:]:
    lab, spec = a.split('=', 1)
    prefix, field = spec.rsplit(':', 1)
    meta = json.loads(open(prefix + '.json').read())
    v = np.fromfile(f'{prefix}-{field}.f32', np.float32).reshape(meta['h'], meta['w'])
    c = v[Y // 2:(Y + S) // 2, X // 2:(X + S) // 2]
    c = np.repeat(np.repeat(c, 2, 0), 2, 1)
    if field in ('core', 'mask'):
        d = np.clip(c, 0, 1)
    else:
        if white is None:
            white = float(np.percentile(c, 99.5))
        d = np.clip(c / white, 0, 1)
        d = np.where(d <= 0.0031308, d * 12.92, 1.055 * d ** (1 / 2.4) - 0.055)
    panels.append((lab, (d * 255 + 0.5).astype(np.uint8)))
W = S * len(panels) + 4 * (len(panels) - 1)
img = Image.new('L', (W, S + 14), 0)
for i, (lab, p) in enumerate(panels):
    img.paste(Image.fromarray(p), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), f'{lab} ({X},{Y}) {S}px', fill=255)
img.save(out)
print(out, 'white', white)

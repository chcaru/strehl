"""qf-closeupp0: the dark end of finished HDR files, plain and lifted, side by side.

    python -I lift.py <out png> <gain> <x,y,size[,shown]> <label=export.avif[@reg.json]> [...]

Each file gives two panels of the same px: as displayed (pairs.show, white at 203 nits) and with its light multiplied by
<gain> (clipped): what the owner would see only by pulling the shadows up. @reg.json: the file is resampled (Lanczos)
onto the first file's px by M_close_to_wide. shown < size reduces the panels (orientation only).
"""
import json
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pairs as P

out, gain, box, *files = sys.argv[1:]
x, y, n, *s = (int(v) for v in box.split(','))
s, gain = (s[0] if s else n), float(gain)
row = []
for f in files:
    lab, p = f.split('=', 1)
    p, _, reg = p.partition('@')
    a = P.load(p)
    if reg:
        M = np.array(json.load(open(reg))['M_close_to_wide']) @ np.array([[1, 0, x], [0, 1, y], [0, 0, 1.0]])
        a = np.maximum(cv2.warpAffine(a, M, (n, n), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP), 0)
    else:
        a = a[y:y + n, x:x + n]
    if s != n:
        a = cv2.resize(a, (s, s * a.shape[0] // a.shape[1]), interpolation=cv2.INTER_AREA)
    row += [(lab, P.show(a)), (lab + ', light x%g' % gain, P.show(a * gain))]
im = Image.new('RGB', (len(row) * (s + 6) - 6, row[0][1].height + 18))
d = ImageDraw.Draw(im)
for k, (lab, q) in enumerate(row):
    im.paste(q, (k * (s + 6), 18))
    d.text((k * (s + 6) + 3, 3), lab, fill=(255, 255, 255))
im.save(out)
open(out + '.txt', 'w', newline='\n').write('origin (%d, %d), %d px shown at %d; gain %g\n' % (x, y, n, s, gain) + '\n'.join(files) + '\n')

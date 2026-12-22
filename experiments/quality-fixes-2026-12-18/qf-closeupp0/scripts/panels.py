"""qf-closeupp0: native crops of several masters side by side, one display transform.

    python -I panels.py <out png> <white> <size> <x,y | corner:tl|tr|bl|br> <label=master.tiff> [...]   [match=1]

Crops are cut from the linear masters without resampling, divided by <white> (linear), sRGB coded. match=1 moves each
later crop by whole pixels to the best correlation with the first (the renders differ in their coverage scale by a few
px); the shift is printed. A record line goes to <out png>.txt.
"""
import pathlib
import sys

import cv2
import numpy as np
import tifffile
from PIL import Image, ImageDraw

out, white, size, where, *rest = sys.argv[1:]
match = 'match=1' in rest
rest = [r for r in rest if r != 'match=1']
n, white = int(size), float(white)
ims, rec = [], []
ref = None
for r in rest:
    lab, p = r.split('=', 1)
    a = tifffile.memmap(p) if tifffile.TiffFile(p).pages[0].is_memmappable else tifffile.imread(p)
    H, W = a.shape[:2]
    if where.startswith('corner:'):
        c = where[7:]
        x, y = (0 if c[1] == 'l' else W - n), (0 if c[0] == 't' else H - n)
    else:
        x, y = (int(v) for v in where.split(','))
    if match and ref is not None:
        g = 60
        x0, y0 = max(x - g, 0), max(y - g, 0)
        b = np.log(np.maximum(np.asarray(a[y0:y0 + n + 2 * g, x0:x0 + n + 2 * g, 1]), 0) + 1e-3).astype(np.float32)
        q = cv2.matchTemplate(b, ref, cv2.TM_CCOEFF_NORMED)
        _, best, _, loc = cv2.minMaxLoc(q)
        x, y = x0 + loc[0], y0 + loc[1]
    t = np.asarray(a[y:y + n, x:x + n]).astype(np.float32)
    if ref is None:
        ref = np.log(np.maximum(t[..., 1], 0) + 1e-3).astype(np.float32)
    v = np.clip(t / white, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    ims.append((lab, Image.fromarray((v * 255 + 0.5).astype(np.uint8))))
    rec.append('%s: %s origin (%d, %d) size %d' % (lab, p, x, y, n))
im = Image.new('RGB', (len(ims) * (n + 6) - 6, n + 18))
d = ImageDraw.Draw(im)
for k, (lab, q) in enumerate(ims):
    im.paste(q, (k * (n + 6), 18))
    d.text((k * (n + 6) + 3, 3), lab, fill=(255, 255, 255))
im.save(out)
rec.append('white %g linear, sRGB coded' % white)
pathlib.Path(out + '.txt').write_text('\n'.join(rec) + '\n', newline='\n')
print('\n'.join(rec))

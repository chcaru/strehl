"""Native crops of linear masters side by side: python mcrop.py OUT.png <white in master units> <x>,<y>,<n>[;...] <label>=<master> ...
x, y is the crop's origin; light over `white`, clipped, sRGB coded; one row per place; nothing resampled."""
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw, ImageFont

out, white, places = sys.argv[1], float(sys.argv[2]), [tuple(map(int, p.split(','))) for p in sys.argv[3].split(';')]
M = [(a.split('=', 1)[0], tifffile.memmap(a.split('=', 1)[1], mode='r')) for a in sys.argv[4:]]
n = places[0][2]
s = Image.new('RGB', (len(M) * (n + 4) - 4, len(places) * (n + 20)), (40, 40, 40))
d = ImageDraw.Draw(s)
for j, (x, y, _) in enumerate(places):
    for i, (l, m) in enumerate(M):
        v = np.clip(np.asarray(m[y:y + n, x:x + n]).astype(float) / white, 0, 1)
        v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
        v = (v * 255 + .5).astype(np.uint8)
        v = np.pad(v, ((0, n - v.shape[0]), (0, n - v.shape[1]), (0, 0)))
        s.paste(Image.fromarray(v), (i * (n + 4), j * (n + 20) + 20))
        d.text((i * (n + 4) + 3, j * (n + 20) + 3), '%s (%d, %d)' % (l, x, y), (230, 230, 230), font=ImageFont.load_default(12))
s.save(out)

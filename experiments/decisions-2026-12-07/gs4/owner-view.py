"""The owner's view: native 1:1 crops of the delivered result (the sRGB result.tiff, the normal
display transform, no rescaling), side by side, one crop origin for every render.

  python owner-view.py <out.png> <x> <y> <size> <label>=<result.tiff> [<label>=<result.tiff> ...]

16-bit sRGB samples are shown as 8-bit by v / 257 (no other change).
"""
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

out, X, Y, S = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
panels = []
for a in sys.argv[5:]:
    lab, p = a.split('=', 1)
    t = tifffile.memmap(p)
    c = np.asarray(t[Y:Y + S, X:X + S, :3])
    if c.dtype == np.uint16:
        c = (c.astype(np.float32) / 257 + 0.5).astype(np.uint8)
    panels.append((lab, c))
img = Image.new('RGB', (len(panels) * (S + 4), S + 14), (0, 0, 0))
for i, (lab, c) in enumerate(panels):
    img.paste(Image.fromarray(c), (i * (S + 4), 14))
    ImageDraw.Draw(img).text((i * (S + 4) + 2, 1), f'{lab} ({X},{Y},{S}px)', fill=(255, 255, 255))
img.save(out)

"""Contact sheet of the owner's library result.tiff files (read only). Output in scratch."""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
OUT = pathlib.Path('C:/strehl-scratch/impl/screen-rest/thumbs.png')
tiles = []
for d in sorted(LIB.glob('strehl-179*')):
    r = d / 'result.tiff'
    if not r.exists():
        continue
    a = tifffile.imread(str(r))
    step = max(1, a.shape[1] // 380)
    t = a[::step, ::step, :3]
    if t.dtype == np.uint16:
        t = (t >> 8).astype(np.uint8)
    im = Image.fromarray(np.ascontiguousarray(t))
    im.thumbnail((380, 260))
    c = Image.new('RGB', (390, 290), (40, 40, 40))
    c.paste(im, (5, 5))
    ImageDraw.Draw(c).text((5, 270), f'{d.name[7:]} {a.shape[1]}x{a.shape[0]} {a.dtype}', fill=(255, 255, 0))
    tiles.append(c)
    print(d.name, a.shape, a.dtype, flush=True)
cols = 4
rows = (len(tiles) + cols - 1) // cols
sheet = Image.new('RGB', (cols * 390, rows * 290))
for i, t in enumerate(tiles):
    sheet.paste(t, ((i % cols) * 390, (i // cols) * 290))
sheet.save(OUT)
print('ok', OUT)
sys.exit(0)

"""Lane f4-proto: a contact sheet of tiles of the photograph, for choosing where to look.

  python sheet.py <tag> <tiles.json> <out.png> [reduce=2]

Each tile of the photograph (result.tiff, the engine's sRGB picture, no further transform) reduced by
`reduce` with a box mean, labelled by its index. Orientation only: reduced, not for judging detail.
"""
import json
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

ROOT = pathlib.Path('C:/strehl-scratch/impl/f4-proto')
tag, tiles, outp = sys.argv[1], json.loads(pathlib.Path(sys.argv[2]).read_text()), sys.argv[3]
red = int(sys.argv[4]) if len(sys.argv) > 4 else 2
r = tifffile.memmap(str(ROOT / 'out' / tag / 'result.tiff'), mode='r')
ims = []
for i, t in enumerate(tiles):
    s = t['size']
    a = np.asarray(r[t['y']:t['y'] + s, t['x']:t['x'] + s, :3], np.float32) / 257.0
    a = a.reshape(s // red, red, s // red, red, 3).mean(axis=(1, 3))
    im = Image.fromarray(a.clip(0, 255).astype(np.uint8))
    ImageDraw.Draw(im).text((3, 3), str(i), fill=(255, 255, 0))
    ims.append(im)
cols = 4
w = ims[0].width
sheet = Image.new('RGB', (cols * (w + 4), ((len(ims) + cols - 1) // cols) * (w + 4)), (40, 40, 40))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * (w + 4), (i // cols) * (w + 4)))
sheet.save(outp)
print('saved', outp, sheet.size)

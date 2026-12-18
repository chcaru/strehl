"""Orientation only (a resized overview is never evidence): python -I overview.py <image.avif> <out.png> [T1|T2]
Box-averaged by 8 in linear light, transform as crop.py, grid every 1024 px with x/y labels in px."""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from crop import read_region, show  # noqa: E402
import imagecodecs  # noqa: E402

src, out = sys.argv[1], sys.argv[2]
t = sys.argv[3] if len(sys.argv) > 3 else 'T1'
a = imagecodecs.avif_decode(pathlib.Path(src).read_bytes())
H, W, _ = a.shape
kind, lin = read_region(src, 0, 0, W, H)
f = 8
lin = lin[:H // f * f, :W // f * f].reshape(H // f, f, W // f, f, 3).mean(axis=(1, 3))
d = (show(kind, lin, t) * 255 + 0.5).astype(np.uint8)
im = Image.fromarray(d)
dr = ImageDraw.Draw(im)
for x in range(0, W, 1024):
    dr.line([(x // f, 0), (x // f, H // f)], fill=(255, 0, 0), width=1)
    dr.text((x // f + 2, 2), str(x), fill=(255, 80, 80))
for y in range(0, H, 1024):
    dr.line([(0, y // f), (W // f, y // f)], fill=(255, 0, 0), width=1)
    dr.text((2, y // f + 2), str(y), fill=(255, 80, 80))
im.save(out)
print(out, im.size)

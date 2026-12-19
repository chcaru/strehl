"""Lane qf-veil-surface: today's rebuild of a dump region, grey, with a master-px grid, for choosing points.

    python -I overview.py <dump prefix> <region> <out.png> [grid master px=100] [zoom=1]

Square-root stretch of the 1st to 99.5th percentile; grid lines every `grid` master px, labelled in master px.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / 'qf-veil' / 'scripts'))
sys.path.insert(0, str(HERE))
import dumplib as DL  # noqa: E402
import lowmem  # noqa: E402

d = DL.Dump(sys.argv[1], int(sys.argv[2]))
grid = int(sys.argv[4]) if len(sys.argv) > 4 else 100
z = int(sys.argv[5]) if len(sys.argv) > 5 else 1
a = DL.collapse(d, lowmem.fuse_levels(d))
c = d.meta[0]['cut']
lo, hi = np.percentile(a, 1), np.percentile(a, 99.5)
t = (np.sqrt(np.clip((a - lo) / (hi - lo), 0, 1)) * 255).astype(np.uint8)
t = np.kron(t, np.ones((z, z), np.uint8))
im = Image.fromarray(t).convert('RGB')
dr = ImageDraw.Draw(im)
for mx in range((2 * c[0] // grid + 1) * grid, 2 * c[2], grid):
    X = (mx // 2 - c[0]) * z
    dr.line([(X, 0), (X, im.height)], fill=(255, 60, 60))
    dr.text((X + 2, 2), str(mx), fill=(255, 255, 0))
for my in range((2 * c[1] // grid + 1) * grid, 2 * c[3], grid):
    Y = (my // 2 - c[1]) * z
    dr.line([(0, Y), (im.width, Y)], fill=(255, 60, 60))
    dr.text((2, Y + 2), str(my), fill=(255, 255, 0))
im.save(sys.argv[3])
print(sys.argv[3], im.size, 'cut', c)

"""Review qf-restack: look at listed tiles, a against b at native scale (1x), one row per tile.

    python -I sheet.py <tiles.txt> <a.npy> <b.npy> <out.png> <T> <n> [--shift dx dy] [--hint h] [--skip k]

Takes the first n listed tiles of tiles.py's table (optionally only one hint, after skipping k), and shows each
256 px tile from a and from b side by side through the review's transform T (rv.py: PQ to nits over 203,
Rec.2020 to Rec.709, knee at 0.8, sRGB). Origins are printed and written beside each row.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / 'qf-restack' / 'scripts'))
from rv import region, show709  # noqa: E402

args = sys.argv[1:]
tiles, a, b, out, t, n = args[:6]
n = int(n)
dx = dy = 0
hint, skip = None, 0
rest = args[6:]
i = 0
while i < len(rest):
    if rest[i] == '--shift':
        dx, dy = int(rest[i + 1]), int(rest[i + 2])
        i += 3
    elif rest[i] == '--hint':
        hint = rest[i + 1]
        i += 2
    elif rest[i] == '--skip':
        skip = int(rest[i + 1])
        i += 2
rows = []
for line in open(tiles, encoding='utf-8'):
    if line.startswith('#'):
        continue
    w = line.split()
    if hint and w[-1] != hint:
        continue
    rows.append((int(w[0]), int(w[1]), line.strip()))
rows = rows[skip:skip + n]
panels = []
for x, y, txt in rows:
    pa = show709(region(a, x, y, 256), t)
    pb = show709(region(b, x + dx, y + dy, 256) if dx or dy else region(b, x, y, 256), t)
    row = np.concatenate([pa, np.full((256, 4, 3), 255, np.uint8), pb, np.zeros((256, 180, 3), np.uint8)], 1)
    im = Image.fromarray(row)
    ImageDraw.Draw(im).text((520, 8), '\n'.join(txt.split(' ', 2)[:2] + [txt.split(' ', 2)[2][:40]]),
                            fill=(255, 255, 255))
    panels += [np.asarray(im), np.full((4, row.shape[1], 3), 255, np.uint8)]
    print(txt)
Image.fromarray(np.concatenate(panels[:-1], 0)).save(out)
print(out, t)

"""Side-by-side native crops for the owner: "A" today, "B" the arm, same places, one display transform.

    python -I crops.py <out dir> <name> <master A> <master B> <y,x> [<y,x> ...] [--size 400]

Each crop is SIZE x SIZE pixels of the linear masters at the given top-left corner, no resampling. One display
transform for both and for every place: divided by A's 99.9th percentile of the whole master's green (the
white), clipped to [0, 1], the sRGB curve, 8 bits. A letter in the top-left corner of each panel. Writes
<name>-y<y>-x<x>.png (A left, B right, a 4 px grey rule between) and <name>-places.txt.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image, ImageDraw

args = sys.argv[1:]
size = 400
if '--size' in args:
    i = args.index('--size')
    size = int(args[i + 1])
    del args[i:i + 2]
out, name, pa, pb = pathlib.Path(args[0]), args[1], args[2], args[3]
places = [tuple(int(v) for v in s.split(',')) for s in args[4:]]
out.mkdir(parents=True, exist_ok=True)


def load(p):
    a = tifffile.imread(p)
    if a.ndim == 3 and a.shape[0] in (3, 4) and a.shape[-1] not in (3, 4):
        a = np.moveaxis(a, 0, -1)
    return a[..., :3].astype(np.float32)


A, B = load(pa), load(pb)
white = float(np.percentile(A[::4, ::4, 1], 99.9))


def show(c):
    v = np.clip(c / white, 0.0, 1.0)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - 0.055)
    return (v * 255.0 + 0.5).astype(np.uint8)


def panel(img, letter):
    im = Image.fromarray(img)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 22, 22], fill=(0, 0, 0))
    d.text((6, 5), letter, fill=(255, 255, 255))
    return np.asarray(im)


lines = ['white (A green 99.9th percentile, master units) %.6f' % white, 'master A %s' % pa, 'master B %s' % pb]
for (y, x) in places:
    a = panel(show(A[y:y + size, x:x + size]), 'A')
    b = panel(show(B[y:y + size, x:x + size]), 'B')
    rule = np.full((size, 4, 3), 128, np.uint8)
    p = out / ('%s-y%d-x%d.png' % (name, y, x))
    Image.fromarray(np.concatenate([a, rule, b], axis=1)).save(p)
    lines.append('%s origin y %d x %d size %d' % (p.name, y, x, size))
(out / ('%s-places.txt' % name)).write_text('\n'.join(lines) + '\n')
print('\n'.join(lines))

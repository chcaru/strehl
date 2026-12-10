"""Colour-focus lane: an orientation thumbnail of one four-shot group (assembled RGB, 1/8 scale, grey-world
white balance, gamma 2.2, white at the 99.5th percentile) with the audit's 256 px tile grid drawn every
4 tiles. Orientation only, not for judging detail.

  python thumb.py <stack> <plane> <out png>
"""
import os
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure_rgb as mr  # noqa: E402
from measure_rgb import common, A7CR_SEQUENCE  # noqa: E402

stack, plane, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
G = [g for g in common.groups(stack) if g['tier'] == 'base' and g['members'] == 4 and g['plane'] == plane][-1]
tmp = common.SCRATCH / 'tmp' / ('t%d' % os.getpid())
cfas = []
for name in G['files']:
    c, k, pattern, meta = common.decode(stack, name, tmp)
    cfas.append(c)
p = mr.assemble_rgb(cfas, A7CR_SEQUENCE, pattern)
f = 8
H, W = p['R'].shape
H8, W8 = H // f, W // f


def small(a):
    return a[:H8 * f, :W8 * f].reshape(H8, f, W8, f).mean((1, 3))


rgb = np.stack([small(p['R']), small(0.5 * (p['Ga'] + p['Gb'])), small(p['B'])], -1)
lit = rgb[..., 1] > np.percentile(rgb[..., 1], 60)
wb = rgb[lit].mean(0)
rgb = rgb / wb * wb[1]
white = np.percentile(rgb[..., 1], 99.5)
img = (np.clip(rgb / white, 0, 1) ** (1 / 2.2) * 255).astype(np.uint8)
im = Image.fromarray(img)
d = ImageDraw.Draw(im)
for j in range(0, H // 256 + 1, 4):
    d.line([(0, j * 256 // f), (W8, j * 256 // f)], fill=(255, 255, 0), width=1)
    d.text((2, j * 256 // f + 2), 'j%d' % j, fill=(255, 255, 0))
for i in range(0, W // 256 + 1, 4):
    d.line([(i * 256 // f, 0), (i * 256 // f, H8)], fill=(255, 255, 0), width=1)
    d.text((i * 256 // f + 2, 2), 'i%d' % i, fill=(255, 255, 0))
im.save(out)
print(out, im.size, 'wb gains R,G,B', np.round(wb[1] / wb, 3))

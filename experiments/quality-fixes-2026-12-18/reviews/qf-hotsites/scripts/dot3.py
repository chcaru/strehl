"""The key's side effect at its worst, for the owner: one ground dot in three finished files, one display for all.

    python -B dot3.py <x> <y> <out png> <avif>=<name with _ for blanks> [...]

Top row: 400 px, native. Bottom row: the middle 50 px, each pixel drawn eight times as large, light unchanged."""
import sys

import numpy as np
from PIL import Image, ImageDraw

from finish import crop, load, show

x, y, out = float(sys.argv[1]), float(sys.argv[2]), sys.argv[3]
use = [a.rsplit('=', 1) for a in sys.argv[4:]]
im = Image.new('RGB', (406 * len(use) - 6, 838))
for i, (f, name) in enumerate(use):
    a = load(f)
    big, x0, y0 = crop(a, x, y)
    small, u0, v0 = crop(a, x, y, 50)
    d = ImageDraw.Draw(im)
    im.paste(show(big), (406 * i, 16))
    im.paste(show(small).resize((400, 400), Image.NEAREST), (406 * i, 438))
    d.text((406 * i + 3, 2), '%s  origin %d,%d' % (name.replace('_', ' '), x0, y0), fill=(255, 255, 255))
    d.text((406 * i + 3, 423), 'middle 50 px, drawn 8 times larger, origin %d,%d' % (u0, v0), fill=(255, 255, 255))
    c = small[13:37, 13:37].max(-1)
    print(name, 'brightest %.2f nits in the middle 24 px; pixels not black %d, over 0.5 nits %d; not black in the 400 px %d' % (
        c.max(), (c > 0).sum(), (c > .5).sum(), (big.max(-1) > 0).sum()))
im.save(out)

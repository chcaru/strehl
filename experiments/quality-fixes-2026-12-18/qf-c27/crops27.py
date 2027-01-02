"""Crop sheets of candidate 27: the same places and the same transform in every master.   python -B crops27.py beetle|specks [--without-new]

Places are in the upright picture (the master turned a quarter to the left): up[y, x] = master[x, 9503 - y].
Transform: linear BT.709 x gain, clipped, sRGB curve; one gain for a row. Enlarged by whole numbers with no smoothing.
"""
import pathlib, sys                     # noqa: E401
import numpy as np, tifffile            # noqa: E401
from PIL import Image, ImageDraw, ImageFont

G = pathlib.Path('G:/strehl-work')
NEW = G / 'qf-c27/masters'
BEETLE = [('today', 'C:/strehl-scratch/impl/qf-sternocera/stage-c/out/A/master.tiff'), ('ring only', G / 'qf-glintring/out/ring2-sternA/master.tiff'),
          ('ring + rule with floor', NEW / 'black-jewel-beetle/ring-floor/master.tiff')]
SCARAB = [('today', NEW / 'green-scarab/unset/master.tiff'), ('ring only', G / 'qf-glintring/out/ring-gs/master.tiff'),
          ('ring + rule with floor', NEW / 'green-scarab/ring-floor/master.tiff'), ('the same + hot-site guards', NEW / 'green-scarab/ring-floor-hot-sites/master.tiff')]
# name, centre x, y (upright), side of the crop, enlargement, gain
ROWS = [('shield, green patches', 2300, 2900, 400, 1, 12), ('shield, crescents', 2620, 2900, 400, 1, 12), ('shield, second patch', 3800, 3130, 400, 1, 12),
        ('square glints', 1770, 5302, 400, 1, 2), ('green mirror, block edges', 2250, 5500, 400, 1, 2)]
CLOSE = [('flat patch, x4', 2500, 2900, 100, 4, 12), ('red crescent, x4', 2255, 2850, 100, 4, 12), ('toothed rim, x4', 2378, 2835, 100, 4, 4),
         ('square glints, x4', 1770, 5302, 100, 4, 2)]
SPECKS = [('blue speck', 5203, 759, 100, 4, 24), ('green speck', 4704, 5754, 100, 4, 24)]
F = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', 17)


def upright(m, x, y, n):
    x0, y0 = x - n // 2, y - n // 2
    a = np.asarray(m[x0:x0 + n, 9503 - (y0 + n - 1):9503 - y0 + 1])      # columns of the master, reversed, are the rows
    return np.rot90(a, 1), x0, y0


def show(a, gain, k):
    a = np.clip(a * gain, 0, 1)
    a = np.where(a <= .0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - .055)
    return Image.fromarray((a * 255 + .5).astype(np.uint8)).resize((a.shape[1] * k, a.shape[0] * k), Image.NEAREST)


def sheet(rows, arms, out):
    ms = [(n, tifffile.memmap(p, mode='r')) for n, p in arms if pathlib.Path(p).exists()]
    w = 408
    im = Image.new('RGB', (w * len(ms) + 8, sum(r[3] * r[4] + 34 for r in rows) + 8), (32, 32, 32))
    d, y = ImageDraw.Draw(im), 4
    for name, cx, cy, n, k, gain in rows:
        for i, (arm, m) in enumerate(ms):
            assert m.shape == (6336, 9504, 3)
            a, x0, y0 = upright(m, cx, cy, n)
            im.paste(show(a, gain, k), (8 + i * w, y + 26))
            d.text((8 + i * w, y), '%s: %s' % (arm, name) if i == 0 else arm, font=F, fill=(230, 230, 230))
        print(out, name, 'origin', x0, y0, 'side', n, 'x', k, 'gain', gain)
        y += n * k + 34
    im.save(out, quality=88, subsampling=0)


if sys.argv[1] == 'beetle':
    sheet(ROWS, BEETLE, 'crops/beetle-full-size.jpg')
    sheet(CLOSE, BEETLE, 'crops/beetle-x4.jpg')
else:
    sheet(SPECKS, SCARAB, 'crops/scarab-specks-x4.jpg')
    for n, p in SCARAB:
        if pathlib.Path(p).exists():
            m = tifffile.memmap(p, mode='r')
            for s, cx, cy, *_ in SPECKS:
                a, x0, y0 = upright(m, cx, cy, 41)
                g = a.max(2); i = np.unravel_index(g.argmax(), g.shape); mid = np.median(a.reshape(-1, 3), 0)      # noqa: E702
                print(n, '|', s, 'highest at', x0 + i[1], y0 + i[0], 'rgb', a[i].round(5), 'ground', mid.round(5), 'times its own channel', round(float(g[i] / mid[a[i].argmax()]), 1))

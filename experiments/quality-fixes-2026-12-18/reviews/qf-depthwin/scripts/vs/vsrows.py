"""qf-review-depthwin, ruling A: row profiles and a zoomed native crop at the rows the lane named.

    python -I vsrows.py <out.txt> <crop dir> y [y ...]

Prints, for each row, luma every 4 px from x 680 to 840 in today, v5, P41to46, P47to52 and P10to20 (all on today's
grid). Crop: x 660..860, y 4120..4220, native, x3 nearest, the same transform (linear to white 0.12, sRGB), with a
red tick at the left margin on each named row; strip order today, v5, P41to46, P47to52, P10to20.
"""
import sys

import numpy as np
import tifffile
from PIL import Image

LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)
SRC = {
    'today': ('C:/strehl-scratch/impl/qf-review-depthwin/work/Coff/master.tiff', 0, 0),
    'v5': ('C:/strehl-scratch/impl/qf-veilseam/work/C5veil/master.tiff', 0, 0),
    'P41to46': ('C:/strehl-scratch/impl/qf-review-depthwin/work/P41to46/master.tiff', 27, -8),
    'P47to52': ('C:/strehl-scratch/impl/qf-review-depthwin/work/P47to52/master.tiff', 18, -6),
    'P10to20': ('C:/strehl-scratch/impl/qf-review-depthwin/work/P10to20/master.tiff', 55, -13),
}
Y0, Y1, X0, X1 = 4100, 4260, 640, 880
out = open(sys.argv[1], 'w')
ys = [int(v) for v in sys.argv[3:]]
img = {}
for k, (p, dx, dy) in SRC.items():
    m = tifffile.memmap(p, mode='r')
    img[k] = np.asarray(m[Y0 + dy:Y1 + dy, X0 + dx:X1 + dx, :3], dtype=np.float32).astype(np.float64) @ LUMA
xs = list(range(680, 841, 4))
out.write('x: ' + ' '.join('%6d' % x for x in xs) + '\n')
for y in ys:
    out.write('y %d\n' % y)
    for k, a in img.items():
        row = a[y - Y0]
        out.write('  %-8s ' % k + ' '.join('%6.3f' % row[x - X0] for x in xs) + '\n')
out.close()


def show(a, white=0.12):
    x = np.clip(a / white, 0, 1)
    x = np.where(x <= 0.0031308, 12.92 * x, 1.055 * x ** (1 / 2.4) - 0.055)
    return (x * 255 + 0.5).astype(np.uint8)


strip = []
for k in SRC:
    c = show(img[k][4120 - Y0:4220 - Y0, 660 - X0:860 - X0])
    c = np.repeat(np.repeat(c, 3, 0), 3, 1)
    rgb = np.stack([c, c, c], -1)
    for y in ys:
        if 4120 <= y < 4220:
            rgb[(y - 4120) * 3:(y - 4120) * 3 + 3, :12] = (255, 0, 0)
    for x in range(680, 860, 20):
        rgb[:6, (x - 660) * 3] = (0, 160, 255)
    strip += [rgb, np.full((rgb.shape[0], 6, 3), 255, np.uint8)]
Image.fromarray(np.hstack(strip[:-1])).save(
    sys.argv[2] + '/rows-today-v5-P41to46-P47to52-P10to20-x660-y4120-200x100-z3.png')

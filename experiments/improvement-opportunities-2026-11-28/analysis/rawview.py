"""Look at RAW frames with one display transform.

  python rawview.py overview <out.png> <gain> <max_side> <a.ARW> [b.ARW ...]   one row of overviews
  python rawview.py crops <out.png> <gain> x y w h <a.ARW> [b.ARW ...]          native crops side by side
  python rawview.py crops-norm <out.png> x y w h <a.ARW:gain> [b.ARW:gain ...]  per-frame gains

The transform: libraw's linear demosaic (camera white balance, no auto brightness), times
`gain`, clipped, sRGB curve. Crops are unresampled.
"""
import sys

import numpy as np
import rawpy
from PIL import Image


def linear(path):
    with rawpy.imread(str(path)) as raw:
        rgb = raw.postprocess(use_camera_wb=True, no_auto_bright=True, output_bps=16, gamma=(1, 1),
                              user_flip=0, highlight_mode=rawpy.HighlightMode.Clip)
    return rgb.astype(np.float32) / 65535.0


def srgb(a):
    a = np.clip(a, 0, 1)
    return (255 * np.where(a <= 0.0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - 0.055) + 0.5).astype(np.uint8)


def row(tiles, gap=6):
    h = max(t.shape[0] for t in tiles)
    w = sum(t.shape[1] for t in tiles) + gap * (len(tiles) - 1)
    sheet = np.full((h, w, 3), 255, np.uint8)
    x = 0
    for t in tiles:
        sheet[:t.shape[0], x:x + t.shape[1]] = t
        x += t.shape[1] + gap
    return sheet


def main():
    what, out = sys.argv[1], sys.argv[2]
    if what == 'overview':
        gain, side = float(sys.argv[3]), int(sys.argv[4])
        tiles = []
        for p in sys.argv[5:]:
            a = srgb(linear(p) * gain)
            s = side / max(a.shape[:2])
            tiles.append(np.asarray(Image.fromarray(a).resize((int(a.shape[1] * s), int(a.shape[0] * s)), Image.LANCZOS)))
        Image.fromarray(row(tiles)).save(out)
    elif what == 'crops':
        gain = float(sys.argv[3])
        x, y, w, h = map(int, sys.argv[4:8])
        Image.fromarray(row([srgb(linear(p)[y:y + h, x:x + w] * gain) for p in sys.argv[8:]])).save(out)
    elif what == 'crops-norm':
        x, y, w, h = map(int, sys.argv[3:7])
        tiles = []
        for item in sys.argv[7:]:
            p, g = item.rsplit(':', 1)
            tiles.append(srgb(linear(p)[y:y + h, x:x + w] * float(g)))
        Image.fromarray(row(tiles)).save(out)


main()

"""qf-hotsites: before and after, side by side, at native scale.

    python pairs.py <off avif> <on avif> <out dir> <prefix> <scale> <name=x,y> [...]

`x,y` are full-size picture pixels; `scale` is this file's width over the full picture's. Crops are 400 px (or what the
frame leaves), unresampled, both sides through one display transform (Rec.2020 to sRGB, 203 nits is white, clipped).
<name>-x8 is the same crop with both sides' light multiplied by eight, for the eye only."""
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image, ImageDraw

M709 = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]], np.float32)


def load(path):
    c1, c2, c3, m1, m2 = 3424 / 4096, 2413 / 128, 2392 / 128, 2610 / 16384, 2523 / 32
    p = np.power(np.arange(1024) / 1023, 1 / m2)
    lut = (10000 * np.power(np.maximum(p - c1, 0) / (c2 - c3 * p), 1 / m1)).astype(np.float32)
    return lut[imagecodecs.avif_decode(pathlib.Path(path).read_bytes())]


def show(a, gain=1):
    v = np.clip(a * gain / 203.0 @ M709.T, 0, 1)
    v = np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055)
    return Image.fromarray((v * 255 + .5).astype(np.uint8))


if __name__ == '__main__':
    off, on = load(sys.argv[1]), load(sys.argv[2])
    out, pre, scale = pathlib.Path(sys.argv[3]), sys.argv[4], float(sys.argv[5])
    out.mkdir(parents=True, exist_ok=True)
    assert off.shape == on.shape
    for s in sys.argv[6:]:
        name, at = s.split('=')
        x, y = (float(v) * scale for v in at.split(','))
        n = 400
        x0, y0 = min(max(int(x - n / 2), 0), off.shape[1] - n), min(max(int(y - n / 2), 0), off.shape[0] - n)
        for tag, gain in (('', 1), ('-x8', 8)):
            im = Image.new('RGB', (2 * n + 6, n + 16))
            for k, (a, label) in enumerate(((off, 'off'), (on, 'STREHL_HOT_SITES=stack'))):
                im.paste(show(a[y0:y0 + n, x0:x0 + n], gain), (k * (n + 6), 16))
                ImageDraw.Draw(im).text((k * (n + 6) + 3, 2), '%s, origin %d,%d%s' % (label, x0, y0, ', light x8' if gain > 1 else ''), fill=(255, 255, 255))
            im.save(out / ('%s-%s%s.png' % (pre, name, tag)))
        print(pre, name, x0, y0)

"""Native pairs: the same window of two or more finished pictures, one display transform, names in a strip outside the picture.

    python pairsheet.py <out.png> <size> <scale> <stops> <x,y> <label=HDR avif or .npy> [<label=...> ...]

(x, y) is the top left corner in master pixels. Scale 1 is native; a larger whole number repeats pixels (no resampling).
Transform: pairs.show, Rec.2020 to sRGB, white at 203 nits, clipped; `stops` multiplies the light of every panel alike.
`stops` written as `tone` shows bright places without clipping instead (`tone` below): light up to half of white is kept, the
rest is bent under white with the ratios of the channels kept, and colour outside sRGB is drawn toward grey of the same light.
Prints the origin, the size and the largest difference between the first panel and each other one, for the captions.
"""
import pathlib
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.dont_write_bytecode = True
import pairs as P  # noqa: E402


def load(f):
    c = pathlib.Path(f).with_suffix('.npy')
    if f.endswith('.npy') or c.exists():
        return np.load(f if f.endswith('.npy') else c, mmap_mode='r')
    a = P.load(f)
    np.save(c, a.astype(np.float32))
    return a


def tone(c, k=.5):
    v = np.maximum(c, 0) / 203 @ P.M709.T
    y = (v @ np.array([.2126, .7152, .0722], np.float32))[..., None]
    mn = v.min(-1, keepdims=True)
    v = y + (v - y) * np.clip(np.where(mn < 0, y / np.maximum(y - mn, 1e-9), 1), 0, 1)
    m = v.max(-1, keepdims=True)
    v = np.clip(v * np.where(m > k, k + (1 - k) * (1 - np.exp(-(m - k) / (1 - k))), m) / np.maximum(m, 1e-9), 0, 1)
    return Image.fromarray((np.where(v <= .0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - .055) * 255 + .5).astype(np.uint8))


if __name__ == '__main__':
    out, size, scale, ev, at = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5]
    x, y = (int(v) for v in at.split(','))
    items = [v.split('=', 1) for v in sys.argv[6:]]
    crops = [np.array(load(f)[y:y + size, x:x + size]) for _, f in items]
    s = size * scale
    sheet = Image.new('RGB', (len(items) * (s + 6) - 6, s + 22), (40, 40, 40))
    dr, font = ImageDraw.Draw(sheet), ImageFont.load_default(13)
    for i, ((name, _), c) in enumerate(zip(items, crops)):
        im = tone(c) if ev == 'tone' else P.show(c * 2 ** float(ev))
        sheet.paste(im.resize((s, s), Image.NEAREST) if scale > 1 else im, (i * (s + 6), 22))
        dr.text((i * (s + 6) + 4, 3), name, (230, 230, 230), font=font)
    sheet.save(out)
    print('%s origin (%d, %d) size %d scale %d stops %s; differs from the first by up to %s nits; peak %s nits' % (
        pathlib.Path(out).name, x, y, size, scale, ev, ', '.join('%.1f' % np.abs(c - crops[0]).max() for c in crops[1:]),
        ', '.join('%.0f' % c.max() for c in crops)))

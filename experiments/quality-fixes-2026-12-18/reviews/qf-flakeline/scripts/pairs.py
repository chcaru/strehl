"""Native crops of finished pictures (AVIF, Rec.2020, PQ) side by side, not resampled, one transform for all panels.

    python pairs.py <out folder> <name> <x>,<y>,<n> [gain=1] <label>=<file.avif> ...

x, y is the crop's origin in full-size pixels, n its side (400 or less). A panel from a smaller export shows the same
centre at its own native pixels. Light over 203 nits (times `gain`), Rec.2020 to sRGB, clipped, sRGB coded.
"""
import pathlib
import sys

import imagecodecs
import numpy as np
from PIL import Image, ImageDraw, ImageFont

M = np.array([[1.6605, -0.5876, -0.0728], [-0.1246, 1.1329, -0.0083], [-0.0182, -0.1006, 1.1187]])
CACHE = {}


def nits(path):
    if path not in CACHE:
        CACHE[path] = imagecodecs.avif_decode(pathlib.Path(path).read_bytes())[..., :3]
    return CACHE[path]


V = (np.arange(1024) / 1023) ** (32 / 2523)
LUT = 1e4 * (np.maximum(V - 3424 / 4096, 0) / (2413 / 128 - 2392 / 128 * V)) ** (16384 / 2610)


def show(q, gain):
    v = np.clip(LUT[q] / 203 * gain @ M.T, 0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + .5).astype(np.uint8)


def sheet(out, name, x, y, n, items, gain=1.0):
    P = []
    for label, f in items:
        a = nits(f)
        r = a.shape[1] / 9504
        x0, y0 = (x, y) if r == 1 else (int((x + n / 2) * r - n / 2), int((y + n / 2) * r - n / 2))
        x0, y0 = min(max(x0, 0), a.shape[1] - n), min(max(y0, 0), a.shape[0] - n)
        P.append((label, show(a[y0:y0 + n, x0:x0 + n], gain)))
    s = Image.new('RGB', (len(P) * (n + 4) - 4, n + 20), (40, 40, 40))
    d = ImageDraw.Draw(s)
    for i, (label, v) in enumerate(P):
        s.paste(Image.fromarray(v), (i * (n + 4), 20))
        d.text((i * (n + 4) + 3, 3), label, (230, 230, 230), font=ImageFont.load_default(13))
    p = pathlib.Path(out) / ('%s_x%d_y%d_%dx%d%s.png' % (name, x, y, n, n, '' if gain == 1 else '_light-x%g' % gain))
    p.parent.mkdir(parents=True, exist_ok=True)
    s.save(p)
    return p


if __name__ == '__main__':
    a = sys.argv[4:]
    gain = 1.0
    if a[0].startswith('gain='):
        gain = float(a.pop(0)[5:])
    print(sheet(sys.argv[1], sys.argv[2], *map(int, sys.argv[3].split(',')), [q.split('=', 1) for q in a], gain))

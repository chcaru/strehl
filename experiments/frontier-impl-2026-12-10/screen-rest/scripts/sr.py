"""Shared helpers for lane screen-rest: load developed pictures, cut native crops, write panels.

Every crop is native (no resampling) and goes through one display transform: the developed sRGB
picture's own values, 16 bit to 8 bit by rounding. Any enlarged view is nearest-neighbour and says so in
its file name (`xNview`); a gain, if ever used, is named in the file name too.
"""
import functools
import pathlib

import numpy as np
import tifffile
from PIL import Image, ImageDraw

SCR = pathlib.Path('C:/strehl-scratch/impl/screen-rest')
LIB = pathlib.Path('C:/Users/chris/Pictures/Strehl')
PICS = {
    'scarab': 'strehl-1796501579584-8236-0',
    'weevil': 'strehl-1796502948836-8236-1',
    'moth': 'strehl-1796662060204-26336-0',
    'harl': 'strehl-1795373067952-16708-0',
    'striped': 'strehl-1796517716087-30520-0',
}
CROPS = SCR / 'crops'
CROPS.mkdir(parents=True, exist_ok=True)
WEB_SCALE = 9504 / 2546


@functools.lru_cache(maxsize=4)
def load(tag, kind='full'):
    return tifffile.imread(str(SCR / 'dev' / tag / f'{kind}.tiff'))


def crop(a, x, y, s):
    return a[y:y + s, x:x + s]


def to8(a):
    if a.dtype == np.uint8:
        return a
    return np.clip(np.round(a.astype(np.float64) / 257.0), 0, 255).astype(np.uint8)


def panel(name, parts, labels=None, view=1):
    """Side by side native crops (each HxWx3), 6 px grey gap, labels under them."""
    parts = [to8(p) for p in parts]
    if view > 1:
        parts = [np.repeat(np.repeat(p, view, 0), view, 1) for p in parts]
    h = max(p.shape[0] for p in parts)
    w = sum(p.shape[1] for p in parts) + 6 * (len(parts) - 1)
    lab = 16 if labels else 0
    canvas = Image.new('RGB', (w, h + lab), (90, 90, 90))
    x = 0
    d = ImageDraw.Draw(canvas)
    for i, p in enumerate(parts):
        canvas.paste(Image.fromarray(np.ascontiguousarray(p)), (x, 0))
        if labels:
            d.text((x + 2, h + 2), labels[i], fill=(255, 255, 0))
        x += p.shape[1] + 6
    path = CROPS / f'{name}.png'
    canvas.save(path)
    return path


def full_and_web(tag, x, y, s, name, extra=None):
    """Native full-size crop at (x, y, s) beside the Web copy's native crop of the same place."""
    f = crop(load(tag, 'full'), x, y, s)
    wx, wy = int(round(x / WEB_SCALE)), int(round(y / WEB_SCALE))
    ws = max(8, int(round(s / WEB_SCALE)))
    w = crop(load(tag, 'web'), wx, wy, ws)
    p1 = panel(f'{name}-{tag}-full-x{x}-y{y}-s{s}', [f] + (extra or []))
    p2 = panel(f'{name}-{tag}-web-x{wx}-y{wy}-s{ws}', [w])
    return p1, p2


def luma(a):
    a = a.astype(np.float64) / 65535.0
    lin = np.where(a <= 0.04045, a / 12.92, ((a + 0.055) / 1.055) ** 2.4)
    return 0.2126 * lin[..., 0] + 0.7152 * lin[..., 1] + 0.0722 * lin[..., 2]

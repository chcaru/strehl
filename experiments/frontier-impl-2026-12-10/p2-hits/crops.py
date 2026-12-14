"""Lane p2-hits: A/B pairs of native crops from two arms' developed exports, one display transform for both.

    python -I crops.py <arm A> <arm B> <x> <y> <name> [size=200] [zoom=2] [stretch=1] [src=key-on]

Crops render/<arm>/<src>.tiff (16-bit sRGB; key-on = the desktop's default export) at origin (x, y), size x size
native pixels (never resampled), 8-bit codes multiplied by `stretch` (the same for both), enlarged by `zoom` with
nearest neighbour, side by side (A left, B right, a 4 px grey rule between). Writes
experiments/frontier-impl-2026-12-10/p2-hits/crops/<name>.png and prints the origin, size and transform.
"""
import pathlib
import sys

import numpy as np
import tifffile
from PIL import Image

ROOT = pathlib.Path('C:/strehl-scratch/impl/p2-hits/render')
OUT = pathlib.Path(__file__).resolve().parent / 'crops'
pos = [s for s in sys.argv[1:] if '=' not in s]
kv = dict(s.split('=', 1) for s in sys.argv[1:] if '=' in s)
a, b, x, y, name = pos[0], pos[1], int(pos[2]), int(pos[3]), pos[4]
size, zoom, stretch = int(kv.get('size', 200)), int(kv.get('zoom', 2)), float(kv.get('stretch', 1))
src = kv.get('src', 'key-on')
assert size <= 400


def crop(arm):
    m = tifffile.memmap(str(ROOT / arm / (src + '.tiff')), mode='r')
    c = np.asarray(m[y:y + size, x:x + size, :3]).astype(np.float32)
    if m.dtype == np.uint16:
        c = c / 257.0
    c = np.clip(np.round(c * stretch), 0, 255).astype(np.uint8)
    return np.repeat(np.repeat(c, zoom, axis=0), zoom, axis=1)


ca, cb = crop(a), crop(b)
rule = np.full((ca.shape[0], 4, 3), 128, np.uint8)
OUT.mkdir(exist_ok=True)
Image.fromarray(np.concatenate([ca, rule, cb], axis=1)).save(OUT / (name + '.png'))
print('%s.png: %s | %s, %s.tiff origin (%d, %d), %d x %d native px, codes x %g, nearest-neighbour x %d' % (
    name, a, b, src, x, y, size, size, stretch, zoom))

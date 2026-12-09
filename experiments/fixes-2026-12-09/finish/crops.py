"""Native crops of the desktop 8-bit view, two arms side by side, identical transforms.

python crops.py <label> <dump-a> <dump-b> <x0> <y0> [size=256] [stretch=8]
Writes C:/strehl-scratch/sw/shared/finish/<label>-x<x0>-y<y0>.png: arm a | arm b, native codes (no
resampling), then the same two with codes multiplied by <stretch> (clipped at 255) to show codes 0-31.
"""
import sys, json, pathlib
import numpy as np
from PIL import Image
label, a, b, x0, y0 = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
n = int(sys.argv[6]) if len(sys.argv) > 6 else 256
k = int(sys.argv[7]) if len(sys.argv) > 7 else 8
def crop(d):
    m = json.loads((d / 'meta.json').read_text()); W, H = m['width'], m['height']
    v = np.memmap(d / 'disp8.u8', np.uint8, mode='r').reshape(H, W, 3)
    return np.asarray(v[y0:y0 + n, x0:x0 + n])
ca, cb = crop(a), crop(b)
sep = np.full((n, 4, 3), 255, np.uint8)
st = lambda c: np.clip(c.astype(np.int32) * k, 0, 255).astype(np.uint8)
Image.fromarray(np.concatenate([ca, sep, cb, sep, st(ca), sep, st(cb)], 1)).save(
    f'C:/strehl-scratch/sw/shared/finish/{label}-x{x0}-y{y0}.png')
print('ok', label, x0, y0)

"""Banding witness: a native crop of the desktop view's green, without and with STREHL_DITHER=tpdf,
high-passed (code minus a Gaussian sigma 4 of the float view) x16 + 128, identical transforms.
python witness_banding.py <label> <dump-off> <dump-on> <x0> <y0> [size=256]
"""
import sys, json, pathlib
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
label, a, b, x0, y0 = sys.argv[1], pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5])
n = int(sys.argv[6]) if len(sys.argv) > 6 else 256
m = json.loads((a / 'meta.json').read_text()); W, H = m['width'], m['height']
f = np.asarray(np.memmap(a / 'disp.f32', np.float32, mode='r').reshape(H, W, 3)[y0:y0 + n, x0:x0 + n, 1]) * 255
base = ndi.gaussian_filter(f, 4)
tiles = []
for d in (a, b):
    c = np.asarray(np.memmap(d / 'disp8.u8', np.uint8, mode='r').reshape(H, W, 3)[y0:y0 + n, x0:x0 + n])
    tiles.append(c)
hp = [np.clip((t[..., 1].astype(np.float32) - base) * 16 + 128, 0, 255).astype(np.uint8) for t in tiles]
sep = np.full((n, 4, 3), 255, np.uint8)
g3 = lambda g: np.repeat(g[..., None], 3, -1)
Image.fromarray(np.concatenate([tiles[0], sep, tiles[1], sep, g3(hp[0]), sep, g3(hp[1])], 1)).save(
    f'C:/strehl-scratch/sw/shared/finish/{label}-dither-off-on-x{x0}-y{y0}-hp16.png')
print('ok')

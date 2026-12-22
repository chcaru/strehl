"""Cuts the committed crops: native pixels of the full-size export, origin and size in the name; the same place of the Web export.

    python crops.py <name> <x> <y> <size> <gain> [<gain> ...]
Files <name>_x<X>_y<Y>_<S>x<S>_x<gain>.png and <name>_web_x<X>_y<Y>_<s>x<s>_x<gain>.png (Web pixels, native, origin in Web pixels).
"""
import pathlib
import sys

import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

OUT = pathlib.Path(__file__).parents[1] / 'crops'
K = 9504 / 2546
name, x, y, s = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4])
a = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r')
b = np.load(V.W / 'work' / 'web.npy', mmap_mode='r')
wx, wy, ws = round(x / K), round(y / K), round(s / K)
for g in sys.argv[5:]:
    V.save(V.crop(a, x, y, s, gain=float(g)), OUT / ('%s_x%d_y%d_%dx%d_x%s.png' % (name, x, y, s, s, g)))
    V.save(V.crop(b, wx, wy, ws, gain=float(g)), OUT / ('%s_web_x%d_y%d_%dx%d_x%s.png' % (name, wx, wy, ws, ws, g)))
print(name, 'nits median %.3f, 1 %% %.3f, 99 %% %.2f' % tuple(np.percentile(a[y:y + s, x:x + s] @ V.LUM, (50, 1, 99))))

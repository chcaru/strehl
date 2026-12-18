"""Find the extreme of a quantity inside a tile: python -I locate.py <master.tiff|avif> <x> <y> <w> <h> <min|max> [Y|R|G|B]
Prints the position and value, and the 5 most extreme separated (>= 64 px) positions."""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from crop import read_region  # noqa: E402

p = sys.argv[1]
x, y, w, h = (int(v) for v in sys.argv[2:6])
mode = sys.argv[6]
ch = sys.argv[7] if len(sys.argv) > 7 else 'Y'
kind, a = read_region(p, x, y, w, h)
if ch == 'Y':
    v = a @ np.array([0.2627, 0.6780, 0.0593], np.float32)
else:
    v = a[..., 'RGB'.index(ch)]
v = v.copy()
out = []
for _ in range(5):
    i = np.nanargmin(v) if mode == 'min' else np.nanargmax(v)
    yy, xx = np.unravel_index(i, v.shape)
    out.append((x + xx, y + yy, float(v[yy, xx])))
    v[max(0, yy - 64):yy + 64, max(0, xx - 64):xx + 64] = np.nan
print(kind, ' '.join('(%d,%d) %.4g' % t for t in out))

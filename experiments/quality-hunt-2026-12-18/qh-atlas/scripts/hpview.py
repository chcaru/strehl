"""High-pass view (diagnostic display, not the picture): python -I hpview.py <out.png> <x> <y> <w> <h> <gain> <zoom> <img>...
Shows, per image, the PQ-coded green minus its 3x3 mean (top row) and coded R-G minus its 3x3 mean (bottom row),
times gain, around mid grey, nearest zoom. Also prints the power at 0.5 cycles/px (x, y, diagonal) of each."""
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi
from PIL import Image

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from crop import read_region  # noqa: E402
from atlas import rel_to_pq  # noqa: E402

out = sys.argv[1]
x, y, w, h = (int(v) for v in sys.argv[2:6])
gain, zoom = float(sys.argv[6]), int(sys.argv[7])
cols = []
for p in sys.argv[8:]:
    kind, a = read_region(p, x, y, w, h)
    pq = rel_to_pq(np.maximum(a, 0))
    g = pq[..., 1]
    c = pq[..., 0] - pq[..., 1]
    tiles = []
    for v in (g, c):
        hp = v - ndi.uniform_filter(v, 3)
        f = np.abs(np.fft.fft2(hp * np.hanning(h)[:, None] * np.hanning(w)[None, :])) ** 2
        nx, ny, nd = f[0, w // 2], f[h // 2, 0], f[h // 2, w // 2]
        print(pathlib.Path(p).name, 'G' if v is g else 'R-G', 'power at 0.5 x %.3g y %.3g diag %.3g; median %.3g' % (
            nx, ny, nd, np.median(f)))
        d = np.clip(128 + gain * hp, 0, 255).astype(np.uint8)
        tiles.append(d.repeat(zoom, 0).repeat(zoom, 1))
    cols.append(np.concatenate([tiles[0], np.full((4, w * zoom), 255, np.uint8), tiles[1]], axis=0))
    cols.append(np.full((cols[-1].shape[0], 4), 255, np.uint8))
Image.fromarray(np.concatenate(cols[:-1], axis=1)).save(out)
print(out)

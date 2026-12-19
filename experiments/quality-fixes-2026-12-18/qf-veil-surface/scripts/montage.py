"""Lane qf-veil-surface: a montage of single planes round one point, for reading its sharp plane by hand.

    python -I montage.py <singles.npy> <cut0 x> <cut0 y> <x> <y> <step> <out.png> [half=12]

x, y: MASTER px of the point (plane px = master / 2). The tiles are (2 half) plane px square round the point,
every `step`-th frame, each enlarged 3x by pixel repetition, with a cross-hair gap at the point's row and column
(two dark ticks at the tile's edges, not over the point). One grey stretch for all tiles of the montage: the 1st to
the 99.5th percentile of all tiles, square root. The frame number is written under each tile.
"""
import sys

import numpy as np
from PIL import Image, ImageDraw

st = np.load(sys.argv[1], mmap_mode='r')
frames = np.load(sys.argv[1].replace('.npy', '-frames.npy'))
cx0, cy0, x, y, step, outp = int(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]), \
    int(sys.argv[6]), sys.argv[7]
half = int(sys.argv[8]) if len(sys.argv) > 8 else 12
px, py = x // 2 - cx0, y // 2 - cy0
idx = list(range(0, len(frames), step))
tiles = np.array([st[i, py - half:py + half, px - half:px + half] for i in idx], np.float64)
lo, hi = np.percentile(tiles, 1), np.percentile(tiles, 99.5)
t = np.sqrt(np.clip((tiles - lo) / max(hi - lo, 1e-9), 0, 1))
n = 2 * half * 3
cols = int(np.ceil(np.sqrt(len(idx))))
rows = int(np.ceil(len(idx) / cols))
img = Image.new('L', (cols * (n + 4), rows * (n + 16)), 255)
dr = ImageDraw.Draw(img)
for j, (i, tl) in enumerate(zip(idx, t)):
    a = (np.kron(tl, np.ones((3, 3))) * 255).astype(np.uint8)
    a[:4, n // 2] = 0
    a[-4:, n // 2] = 0
    a[n // 2, :4] = 0
    a[n // 2, -4:] = 0
    X, Y = (j % cols) * (n + 4), (j // cols) * (n + 16)
    img.paste(Image.fromarray(a), (X, Y))
    dr.text((X + 2, Y + n + 2), str(int(frames[i])), fill=0)
img.save(outp)
print(outp, 'tiles', len(idx))

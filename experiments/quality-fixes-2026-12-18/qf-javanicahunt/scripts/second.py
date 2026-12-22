"""Sheets of the second pass: the animal's tiles only, light x3, native pixels enlarged twice by repetition, four tiles a sheet,
with faults planted at places kept in a key file that is not opened until the pass is over. The share found by eye is the pass's hit rate.

    python second.py <seed>
Plants, 8 of each, drawn over the animal's area: D one pixel at 5 times the largest light within 2 px; S a disc of radius 30 px
blurred by 5 px (texture gone); C a disc of radius 12 px with red and blue exchanged.
"""
import json
import pathlib
import sys

import cv2
import numpy as np

sys.dont_write_bytecode = True
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import view as V  # noqa: E402

a = np.load(V.W / 'work' / 'hdr.npy', mmap_mode='r')
tab = {(t['r'], t['c']): t for t in json.load(open(V.W / 'work' / 'tiles.json'))}
rng = np.random.default_rng(int(sys.argv[1]))
quads = [(r, c) for r in range(0, 16, 2) for c in range(0, 24, 2) if max(1 - tab[k]['black'] for k in ((r, c), (r, c + 1), (r + 1, c), (r + 1, c + 1))) > .1]
key = []
while len(key) < 24:
    r, c = quads[rng.integers(len(quads))]
    x, y = int(c * 400 + rng.integers(40, 760)), int(r * 400 + rng.integers(40, 760))
    if x < 9464 and y < 6296 and np.median(np.asarray(a[y - 30:y + 30, x - 30:x + 30]) @ V.LUM) > .2:
        key.append(('DSC'[len(key) % 3], x, y))
json.dump(key, open(V.W / 'work' / 'second-key.json', 'w'))
(V.W / 'second').mkdir(exist_ok=True)
for r, c in quads:
    y0, x0 = r * 400, c * 400
    b = np.array(a[y0:y0 + 800, x0:x0 + 800], np.float32)
    for k, x, y in key:
        i, j = y - y0, x - x0
        if 0 <= i < b.shape[0] and 0 <= j < b.shape[1]:
            yy, xx = np.mgrid[:b.shape[0], :b.shape[1]]
            d = np.hypot(yy - i, xx - j)
            if k == 'D':
                b[i, j] = 5 * b[i - 2:i + 3, j - 2:j + 3].max((0, 1))
            if k == 'S':
                b[d < 30] = cv2.GaussianBlur(b, (0, 0), 5)[d < 30]
            if k == 'C':
                b[d < 12] = b[d < 12][:, ::-1]
    v = V.show(b, 3)
    V.save(np.repeat(np.repeat(v, 2, 0), 2, 1), V.W / 'second' / ('p_r%02d_c%02d.png' % (r, c)))
print(len(quads), 'sheets')

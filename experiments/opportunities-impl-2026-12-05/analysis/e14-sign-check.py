# python e14-sign-check.py <scratch with base/ cube, glints.npz, e14-depth-wide.npz>
"""Which way is 'farther' in lens units (legs and the ground under them are farther than the
pronotum's crown), and does the glint offset grow with the glint's in-focus size?"""
import json, pathlib, sys
import numpy as np
from scipy import ndimage
E = pathlib.Path(sys.argv[1])
m = json.loads((E / 'base/meta.json').read_text())
c = np.load(E / 'base/cube.npy', mmap_mode='r')
black = m['black'][0]
s = 9504 / 1400
regions = {'pronotum crown': (690, 200), 'elytra crown': (690, 560), 'hind tarsus': (330, 740), 'fore tarsus': (1040, 520)}
for name, (x, y) in regions.items():
    X, Y = int(x * s) - 150, int(y * s) - 150
    e = []
    for i in range(0, len(m['frames']), 2):
        f = np.asarray(c[i, Y:Y + 300, X:X + 300]).astype(np.float32) - black
        f = f.reshape(150, 2, 150, 2).sum((1, 3))
        b = ndimage.gaussian_filter(f, 0.7) - ndimage.gaussian_filter(f, 1.6)
        e.append(float((b ** 2).mean() / max(f.mean(), 1) ** 2))
    i = int(np.argmax(e)) * 2
    print(f'{name:16s} sharpest at plane {m["frames"][i]["plane"]:3d}, focus {m["frames"][i]["focus"]}')
d = np.load(E / 'e14-depth-wide.npz')
g = np.load(E / 'glints.npz')
C = g['C'].astype(np.float64)
ok = d['okb']
off = (d['zg'] - d['zb'])[ok] / 6.0
idx = d['idx'][ok]
# in-focus size: the smallest measured size of the track
size = 0.5 * (C[idx, :, 0] + C[idx, :, 1])
s0 = np.nanmin(np.where(g['ok'][idx], size, np.nan), 1)
for lo, hi in ((0, 3), (3, 8), (8, 25)):
    sel = (s0 >= lo) & (s0 < hi)
    if sel.sum() >= 5:
        v = off[sel]
        print(f'in-focus size {lo:2d}-{hi:2d} px^2: n {sel.sum():3d}, offset median {np.median(v):+.2f} planes, '
              f'se {1.25 * 1.4826 * np.median(np.abs(v - np.median(v))) / np.sqrt(len(v)):.2f}')
r = np.corrcoef(np.sqrt(s0), off)[0, 1]
print('correlation of sqrt(size) with offset', round(float(r), 3), 'n', len(off))

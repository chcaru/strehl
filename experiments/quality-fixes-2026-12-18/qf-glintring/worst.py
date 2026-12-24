"""The places where an arm's ring stands worst against the default's.   python worst.py <subject> <arm> <how many> <gain> OUT.png

From measure.py's distances a glint (mean over 1 to 6 px outside it, share of the core's light). Rows: the places. Columns: the glint's own
sharpest plane | default | ring | rim | both, 48 px at x4; under them the same rows at native size. One display
transform a row: <gain>, or with `auto` the gain that puts the plane's glint (its core's 4th brightest green pixel) at white; it is printed."""
import json
import sys

import numpy as np
import tifffile
from PIL import Image

from measure import G

name, arm, n, gain, out = sys.argv[1], sys.argv[2], int(sys.argv[3]), sys.argv[4], sys.argv[5]
d = np.load(G / 'measure' / (name + '-ring.npz'))
s = json.load(open(G / 'scan' / (name + '.json')))
o = np.argsort(-np.where(d['ok'], np.nan_to_num(d[arm] - d['default'], nan=-1), -1))[:n]
z = np.load(G / 'scan' / (name + '.npz'))
M = np.array(json.load(open(G / 'measure' / (name + '.json')))['matrix'], np.float32)
at = {(int(u), int(v)): i for i, (u, v) in enumerate(zip(z['x'], z['y']))}
rows = []
for i in o:
    x, y = int(d['x'][i]), int(d['y'][i])
    print('   ', (x, y), 'plane', int(d['plane'][i]), {a: round(float(d[a][i]), 3) for a in ('default', 'ring', 'rim', 'both')}, 'clips' if d['clip'][i] else '')
    one = z['crop'][at[x, y]] @ M
    r = one.shape[0] // 2
    k = float(gain) if gain != 'auto' else 1 / float(np.sort(one[r - 5:r + 6, r - 5:r + 6, 1].ravel())[-4])
    print('        gain %.2f' % k)
    rows.append([k * one[r - 24:r + 24, r - 24:r + 24]] + [k * np.array(tifffile.memmap(s['arms'][a], mode='r')[y - 24:y + 24, x - 24:x + 24, :3]) for a in ('default', 'ring', 'rim', 'both')])
join = lambda z: np.concatenate([np.concatenate([np.pad(np.clip(q, 0, 1).repeat(z, 0).repeat(z, 1), ((0, 4), (0, 4), (0, 0)), constant_values=.2) for q in r], 1) for r in rows])      # noqa: E731
big, small = join(4), join(1)
v = np.concatenate([big, np.pad(small, ((0, 0), (0, big.shape[1] - small.shape[1]), (0, 0)))])
Image.fromarray(np.round(255 * np.where(v <= .0031308, 12.92 * v, 1.055 * np.power(v, 1 / 2.4) - .055)).astype(np.uint8)).save(out)

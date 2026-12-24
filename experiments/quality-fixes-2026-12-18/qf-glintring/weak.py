"""The weak channel at the default's outlined glints, over the glint's own single plane.   python weak.py <subject>

light.py compares an arm with the default, whose outline lends green's light to red and blue. This asks which is right: red, green and
blue in the 15 px box, over the same box of the plane (planescan.py's crop in the master's colours), for the outlined glints that
planescan.py also measured (nearest within 6 px). Printed: the sums' ratios, and the median glint's."""
import json
import sys

import numpy as np

import measure as Q

s = json.load(open(Q.G / 'scan' / (sys.argv[1] + '.json')))
z = np.load(Q.G / 'scan' / (sys.argv[1] + '.npz'))
M = np.array(json.load(open(Q.G / 'measure' / (sys.argv[1] + '.json')))['matrix'], np.float32)
out = [(g['x'], g['y']) for g in json.load(open(Q.G / 'counts' / (sys.argv[1] + '-default.json')))['list']]
ok = (z['plane'] > 0) & (z['plane'] < int(z['last']) - 2)
x, y = z['x'].astype(int), z['y'].astype(int)
i = sorted({int(j) for a, b in out for j in [np.argmin(np.hypot(x - a, y - b) + 1e9 * ~ok)] if np.hypot(x[j] - a, y[j] - b) < 6})
print(sys.argv[1], 'outlined', len(out), 'of them measured in the planes', len(i))
if i:
    box = slice(Q.R - 7, Q.R + 8)
    one = (z['crop'][i] @ M)[:, box, box].sum((1, 2))
    for a, p in s['arms'].items():
        c = Q.crops(p, x[i], y[i])[:, box, box].sum((1, 2))
        print('  %-8s R G B, sums %s  median %s' % (a, (c.sum(0) / one.sum(0)).round(3).tolist(), np.median(c / one, 0).round(3).tolist()))

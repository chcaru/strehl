"""Question 3: which reading parts the 85 from the 19, and what does the repair change in the picture?   python hotguard.py HOTOWN.npz B.tiff BHOT.tiff DEPTH.json MAP.txt"""
import json
import struct
import sys

import numpy as np
import tifffile
from scipy import ndimage as nd

z = np.load(sys.argv[1])
n = len(z['X'])
hot = z['hot'][:n]
e, l = np.median(z['Be'][:, :n], 0), np.median(z['Bl'][:, :n], 0)
q = lambda v: np.percentile(v, [0, 10, 50, 90, 100]).round(3).tolist()      # noqa: E731
print('level round the site, DN: hot', q(l[hot]), 'not', q(l[~hot]))
print('excess over level: hot', q((e / np.maximum(l, 1))[hot]), 'not', q((e / np.maximum(l, 1))[~hot]))
rel = lambda k: np.array([np.std(z['Be'][:, i]) / abs(np.mean(z['Be'][:, i])) for i in np.where(k)[0]])      # noqa: E731
print('spread of the excess over the eight groups, over its mean: hot', q(rel(hot)), 'not', q(rel(~hot)))
for t in (500, 1000, 2000, 4000):
    print('a map without sites whose surroundings read over %d DN: hot kept %d of %d, not hot kept %d of %d' % (t, (l[hot] < t).sum(), hot.sum(), (l[~hot] < t).sum(), (~hot).sum()))
a, b = (np.array(tifffile.memmap(f)) for f in sys.argv[2:4])
d = np.abs(b - a).max(-1)
s = nd.uniform_filter(a.max(-1), 9)
print('pixels that differ at all %d, by over 5 %% of the 9 px level and over 0.0005: ' % (d > 0).sum(), ((d > .05 * s) & (d > 5e-4)).sum())
lab, m = nd.label(nd.binary_dilation((d > .05 * s) & (d > 5e-4), iterations=6))
print('places', m)
o = nd.find_objects(lab)
r = sorted(((float((d / np.maximum(s, 1e-4))[k].max()), float(d[k].max()), k[1].start, k[0].start, k[1].stop - k[1].start, k[0].stop - k[0].start) for k in o), key=lambda v: -v[1])
# where the false sites lie in the picture, plane by plane
t = {int(x[0]): [struct.unpack('>d', bytes.fromhex(v))[0] for v in x[2:6]] for x in (y.split() for y in open(sys.argv[5]) if y[0].isdigit())}
c = json.load(open(sys.argv[4]))['cover']['k']
near = {}
for i in np.where(~hot)[0]:
    for p in (0, 42, 84, 126, 168):
        ar, ai, br, bi = t[p]
        w = ((complex((z['X'][i] - 4751.5) / 2, (z['Y'][i] - 3167.5) / 2) - complex(br, bi)) / complex(ar, ai)) / c
        near.setdefault(i, []).append((2 * w.real + 4751.5, 2 * w.imag + 3167.5))
hits = 0
for v in r[:40]:
    f = min(min(np.hypot(x - v[2] - v[4] / 2, y - v[3] - v[5] / 2) for x, y in w) for w in near.values())
    print('change %.2f of the level, %.4f, at x %d y %d, %d x %d px; nearest place of a false site %.0f px' % (*v, f))
B = [[a[int(y) - 4:int(y) + 5, int(x) - 4:int(x) + 5].mean((0, 1)), b[int(y) - 4:int(y) + 5, int(x) - 4:int(x) + 5].mean((0, 1)), d[int(y) - 4:int(y) + 5, int(x) - 4:int(x) + 5].max() / a[int(y) - 4:int(y) + 5, int(x) - 4:int(x) + 5].max()] for w in near.values() for x, y in w]
print('at the false sites\' own places: largest change over the local maximum', q([v[2] for v in B]))

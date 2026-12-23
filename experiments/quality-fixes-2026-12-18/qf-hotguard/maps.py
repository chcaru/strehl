"""Today's map and the new one against a dark set.   python maps.py TODAY.txt NEW.txt TELL.json DARKSCAN.npz SCAN.npz

Found, real and false by tell.json's truth (the dark set's own samples at each site). Missed: sites that stand out in every one of the dark
set's sampled groups of its shortest time, whose excess brought to the pass's 2.5 s is over the level given, and that the new map does not
hold. The share of them that today's map held is given too, and in how many of the pass's eight groups each stood out."""
import json
import sys

import numpy as np

at = lambda f: {(int(v[0]), int(v[1])): v[2:] for v in (l.split() for l in open(f).read().split('\n')[2:]) if v}      # noqa: E731
a, b = at(sys.argv[1]), at(sys.argv[2])
hot = {(r['x'], r['y']): r['hot'] for r in json.load(open(sys.argv[3]))}
for name, m in (('today', a), ('new', b)):
    print('%-5s sites %4d: real %d, false %d, not judged %d' % (name, len(m), sum(hot.get(p) is True for p in m), sum(hot.get(p) is False for p in m), sum(p not in hot for p in m)))
print('kept with the same range: %d; with another %d; dropped %d (real %d); added %d' % (
    sum(a.get(p) == v for p, v in b.items()), sum(p in a and a[p] != v for p, v in b.items()), len(a.keys() - b.keys()), sum(bool(hot.get(p)) for p in a.keys() - b.keys()), len(b.keys() - a.keys())))
d, z = np.load(sys.argv[4]), np.load(sys.argv[5])
r, n = d['rows'], len(d['groups'])
u, i, c = np.unique(r[:, 2].astype(np.int64) * 9504 + r[:, 1].astype(np.int64), return_inverse=True, return_counts=True)
e = np.bincount(i.ravel(), r[:, 4]) / c * 2.5 / float(d['shutter'])
seen = dict(zip(z['key'].tolist(), z['count'].tolist()))
for t in (10, 15, 20, 30, 60):
    k = np.flatnonzero((c == n) & (e >= t))
    p = [(int(v % 9504), int(v // 9504)) for v in u[k]]
    miss = [(q, round(float(x)), seen.get(q[1] * 9504 + q[0], 0)) for q, x in zip(p, e[k]) if q not in b]
    print('dark sites over %3d DN at 2.5 s: %4d; in the new map %4d, in today\'s %4d; missed %d%s' % (t, len(p), sum(q in b for q in p), sum(q in a for q in p), len(miss), ', '.join([''] + [str(m) for m in sorted(miss, key=lambda m: -m[1])[:14]]) if t >= 20 else ''))

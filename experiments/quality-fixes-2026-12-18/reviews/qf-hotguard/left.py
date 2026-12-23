"""Question 1: which real hot sites are still in the finished picture?   python left.py MATCH.npz PASS(A|B) OFF.tiff NEW.tiff MAP.txt OUT.json

Every photosite that the dark sets say is over 10 DN at 2.5 s draws a line in the picture: one dot a plane, where the alignment puts the site in that plane. The line is laid out from the render's own map. In the
site's own colour, the picture on the line less the mean of the picture 4 px to either side (across the line), averaged over the planes' dots (3 x 3 px round each). In 1e-5 of white. The unit is the same reading of
forty lines moved away by 12 to 60 px in both directions: `score` = the site's figure less their median, over their spread (half of the 16 to 84 % range). A site the sharp plane never chooses leaves no line,
whatever is on the sensor. The positive control is the off picture: sites of the map must show there and be gone in the new one."""
import json
import struct
import sys

import numpy as np
import tifffile

from common import hs, peak, sites

z = np.load(sys.argv[1])
pas = sys.argv[2]
x, y, e, inn = (z[pas + '_' + k] for k in ('x', 'y', 'e', 'in'))
k = e > 10
x, y, e, inn = x[k], y[k], e[k], inn[k]
T = np.array([[struct.unpack('>d', bytes.fromhex(q))[0] for q in l.split()[2:6]] for l in open(sys.argv[5]) if l[0].isdigit() and l.split()[1] == 'placed'])
a, b = T[:, 0] + 1j * T[:, 1], T[:, 2] + 1j * T[:, 3]
p = ((x[:, None] - 4751.5) + 1j * (y[:, None] - 3167.5)) / 2
q = (p - b[None]) / a[None] * 2          # plane px about the centre to master px
X, Y = q.real + 4751.5, q.imag + 3167.5
rng = np.random.default_rng(1)
res = []
col = np.where((x + y) % 2 == 1, 1, np.where(y % 2 == 0, 0, 2))
V = {n: tifffile.memmap(f) for n, f in (('off', sys.argv[3]), ('new', sys.argv[4]))}
for i in range(len(x)):
    d = np.array([X[i, -1] - X[i, 0], Y[i, -1] - Y[i, 0]])
    L = np.hypot(*d)
    nrm = np.array([-d[1], d[0]]) / max(L, 1e-6)
    r = {'x': int(x[i]), 'y': int(y[i]), 'dark_dn': round(float(e[i]), 1), 'mapped': bool(inn[i]), 'line_px': round(float(L), 1), 'at': [round(float(X[i].mean())), round(float(Y[i].mean()))]}
    x0, x1, y0, y1 = int(X[i].min()) - 80, int(X[i].max()) + 81, int(Y[i].min()) - 80, int(Y[i].max()) + 81
    if x0 < 0 or y0 < 0 or x1 > 9504 or y1 > 6336:
        continue
    for n, v in V.items():
        c = np.array(v[y0:y1, x0:x1, col[i]], np.float32)

        def at(ox, oy):
            u, w = np.rint(X[i] - x0 + ox).astype(int), np.rint(Y[i] - y0 + oy).astype(int)
            return np.mean([c[w + p, u + s] for p in (-1, 0, 1) for s in (-1, 0, 1)], 0)

        def read(ox, oy):
            return float(np.mean(at(ox, oy) - (at(ox + 4 * nrm[0], oy + 4 * nrm[1]) + at(ox - 4 * nrm[0], oy - 4 * nrm[1])) / 2)) * 1e5
        o = [read(*(m * np.array([np.cos(t), np.sin(t)]))) for m, t in zip(rng.uniform(12, 60, 40), rng.uniform(0, 6.283, 40))]
        lo, md, hi = np.percentile(o, [16, 50, 84])
        r[n], r[n + '_score'], r['level'] = round(read(0, 0) - md, 2), round((read(0, 0) - md) / max((hi - lo) / 2, .02), 1), round(float(np.median(c)) * 1e5, 1)
    res.append(r)
print(pas, 'dark sites over 10 DN looked at:', len(res), '; mapped', sum(r['mapped'] for r in res))
for nme, g in (('mapped', [r for r in res if r['mapped']]), ('not mapped', [r for r in res if not r['mapped']])):
    for t in (3, 5):
        print('  %-10s %3d: score over %d in the off picture %d, in the new one %d' % (nme, len(g), t, sum(r['off_score'] > t for r in g), sum(r['new_score'] > t for r in g)))
print('worst in the new picture:')
for r in sorted(res, key=lambda r: -r['new_score'])[:14]:
    print('  ', r)
json.dump(res, open(sys.argv[6], 'w'), indent=0)
print('peak GB %.1f' % peak[0])

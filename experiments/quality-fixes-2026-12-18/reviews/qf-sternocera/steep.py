"""Question 1, steep places and outlines, from the cells dose.py kept: python steep.py DOSE.npz OUT.json ARM[ ARM ...]

Places are drawn from the depth map and the body's outline only, before any thinned arm is read: (a) the steepest twentieth of the body's cells, (b) cells the outline crosses (hairs, leg edges, the rim: 10 to 90 % body),
(c) cells whose depth jumps by over 48 units. Fixed seed. Prints the gains of each class and the corners of eight crops (three steep, three outline, two jumps)."""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
H, V = int(z['H']), int(z['V'])
g0 = np.median(z['pW'][z['ins'] == 0], 0)
corr = z['xF'].sum(1) / np.sqrt(z['pF'].sum(1) * z['pW'].sum(1))
fine = (z['pW'][:, 2] > 50 * g0[2]) & (corr > .7)
s = (z['ins'] == 1) & fine & z['good']
lim = np.percentile(z['slope'][s], 95)
cls = {'steepest twentieth (over %.2f units a px)' % lim: s & (z['slope'] >= lim), 'outline (10 to 90 % body)': fine & (z['ins'] > .1) & (z['ins'] < .9),
       'depth spans over 48 units': (z['ins'] == 1) & fine & (z['span'] > 48), 'all of the body': s}
rng = np.random.default_rng(11)
res, at = {}, []
for (n, k), take in zip(cls.items(), (3, 3, 2, 0)):
    i = np.where(k)[0]
    r = {'cells': len(i)}
    for a in sys.argv[3:]:
        x = z['x' + a][i] / z['pW'][i]
        f = z['xF'][i] / z['pW'][i]
        j = rng.integers(0, len(i), (300, len(i)))
        b = x[j].sum(1) / f[j].sum(1)
        q = (z['x' + a][i] / z['xF'][i])[:, 2]
        r[a] = {'gain': (x.sum(0) / f.sum(0)).round(3).tolist(), '+-': ((np.percentile(b, 97.5, 0) - np.percentile(b, 2.5, 0)) / 2).round(3).tolist(), 'finest band, cell by cell, 10 50 90 %': np.percentile(q, [10, 50, 90]).round(3).tolist()}
    res[n] = r
    for c in rng.choice(i, take, replace=False):
        y, x = divmod(int(c), V)
        at.append((n.split(' ')[0], x * 64 - 48, y * 64 - 48))
print(json.dumps(res, indent=1))
json.dump({'classes': res, 'crops, corner as shot, 160 px': at}, open(sys.argv[2], 'w'), indent=1)
print(' '.join('%d,%d' % (max(0, a[1]), max(0, a[2])) for a in at))

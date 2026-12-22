"""qf-specks: each ground dot of a published picture, read with the switch off and on at the same places.

    python -I beforeafter.py <dots csv> <off full> <on full> <off web> <on web> <out txt>

Peak nits within 3 px, at both sizes. kinds as dots.py. Control: the picture's 200 brightest glints (full size), and
dust, which the switch must leave as they are. aside: the places 200 px beside each dot (dots.py's control)."""
import csv
import sys
import numpy as np
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic

rows = list(csv.DictReader(open(sys.argv[1])))
I = [pic.nits(f).max(2) for f in sys.argv[2:6]]
r = I[2].shape[1] / I[0].shape[1]


def code(n):
    t = (np.asarray(n, np.float64) / 10000) ** .1593017578125
    return 1023 * ((.8359375 + 18.8515625 * t) / (1 + 18.6875 * t)) ** 78.84375


def peak(a, x, y):
    x, y = int(round(x)), int(round(y))
    return float(a[max(y - 3, 0):y + 4, max(x - 3, 0):x + 4].max())


L = ['off %s, on %s' % tuple(f.replace('\\', '/').rsplit('/', 1)[-1] for f in sys.argv[2:4]),
     'kind      x    y | full nits off -> on | Web nits off -> on']
S = {}
for d in rows:
    x, y = float(d['x']), float(d['y'])
    u, v = (x + .5) * r - .5, (y + .5) * r - .5
    p = [peak(I[0], x, y), peak(I[1], x, y), peak(I[2], u, v), peak(I[3], u, v)]
    k = d['kind'] if d['control'] == '0' else 'aside'
    S.setdefault(k, []).append(p)
    L.append('%-7s %5d %4d | %8.3f -> %8.3f | %7.3f -> %7.3f' % (k, x, y, *p))
for k, p in S.items():
    p = np.array(p)
    L.append('%s: %d; full brightest %.2f -> %.2f, over 0.1 nits %d -> %d; Web brightest %.3f -> %.3f, over 0.1 nits %d -> %d; largest change %.3g nits' % (
        k, len(p), p[:, 0].max(), p[:, 1].max(), (p[:, 0] > .1).sum(), (p[:, 1] > .1).sum(), p[:, 2].max(), p[:, 3].max(), (p[:, 2] > .1).sum(), (p[:, 3] > .1).sum(), np.abs(p[:, 0] - p[:, 1]).max()))
a, c = I[0].copy(), []
for _ in range(200):
    y, x = np.unravel_index(np.argmax(a), a.shape)
    c.append((I[0][y, x], I[1][y, x]))
    a[max(y - 15, 0):y + 16, max(x - 15, 0):x + 16] = 0
c = np.array(c)
q = np.round(code(c)).astype(int)
L.append('200 brightest glints, %.0f to %.0f nits: largest change %.3g nits; in 10-bit PQ codes: %s' % (
    c[:, 0].min(), c[:, 0].max(), np.abs(c[:, 0] - c[:, 1]).max(), dict(zip(*[t.tolist() for t in np.unique(q[:, 1] - q[:, 0], return_counts=True)]))))
e = np.abs(np.round(code(I[1])).astype(int) - np.round(code(I[0])).astype(int))
L.append('full size, pixels by codes changed: 1 %d, 2 %d, 3 to 5 %d, more %d; the brightest place changed by over 5 codes %.1f nits' % (
    (e == 1).sum(), (e == 2).sum(), ((e > 2) & (e < 6)).sum(), (e > 5).sum(), I[0][e > 5].max(initial=0)))
L.append('pixels that differ: full %.4f %%, Web %.4f %%' % (100 * (I[0] != I[1]).mean(), 100 * (I[2] != I[3]).mean()))
open(sys.argv[6], 'w', newline='\n').write('\n'.join(L) + '\n')
print('\n'.join(L))

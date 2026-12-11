"""Review of p4b, question 3: bar 3 by ring. bars.py noise compares whole-band spatial variances of the
difference of two groups' flat tiles; a tile with structure, or two arms registered differently (the exact plane at
member 1's frame, the nominal plane at the members' mean), puts scene into that variance. Here: the same ratio per
ring (Hann window, central 256), predicted by a white-noise Monte Carlo through each group's Rust weights, for every
pair; and the worst pair (2, 10) tile by tile.

  python noise_rings.py <p4b dir> <crops dir> <rust-design.json>
"""
import json
import pathlib
import sys

sys.path.insert(0, sys.argv[1])
import numpy as np  # noqa: E402

import bars  # noqa: E402
from bars import ea, N, P, PATTERN, COLOURS  # noqa: E402

cd = pathlib.Path(sys.argv[2])
rd = {s['name']: s for s in json.load(open(sys.argv[3]))['sets']}
meta, nt = bars.load_crops(cd)
flat = [t for t, k in enumerate(meta['kind']) if k == 'flat']
RINGS = [(0.05, 0.15), (0.15, 0.25), (0.25, 0.35), (0.35, 0.45)]
fr = ea.FRT


def rings(img):
    pw = ea.power(img)
    return np.array([pw[(fr >= lo) & (fr < hi)].mean() for lo, hi in RINGS])


rng = np.random.default_rng(3)
pred = {}
for g in meta['groups']:
    gi = g['index']
    p = []
    for c in range(3):
        num = np.zeros(4)
        den = np.zeros(4)
        for _ in range(2):
            cr = [rng.standard_normal((N, N)) for _ in range(4)]
            k = bars.apply_rust(cr, rd['g%02d' % gi]['colours'][c])[P:N - P, P:N - P]
            n = ea.nominal(cr, ea.sites(PATTERN, COLOURS[c]))[P:N - P, P:N - P]
            num += rings(k)
            den += rings(n)
        p.append(num / den)
    pred[gi] = np.array(p)
planes, noms = {}, {}
for g in meta['groups']:
    crops, rust = bars.group_arrays(cd, g['index'], nt)
    planes[g['index']] = rust[flat].astype(float)
    noms[g['index']] = np.stack([np.stack([ea.nominal([crops[t, k].astype(float) for k in range(4)],
                                                      ea.sites(PATTERN, colour)) for colour in COLOURS]) for t in flat])
idx = [g['index'] for g in meta['groups']]
res = {c: [] for c in range(3)}
per_tile = {}
for a in range(len(idx)):
    for b in range(a + 1, len(idx)):
        i, j = idx[a], idx[b]
        for c in range(3):
            num = np.zeros(4)
            den = np.zeros(4)
            for t in range(len(flat)):
                sl = (slice(P, N - P), slice(P, N - P))
                dk = rings(planes[i][t, c][sl] - planes[j][t, c][sl])
                dn = rings(noms[i][t, c][sl] - noms[j][t, c][sl])
                num += dk
                den += dn
                if (i, j) == (2, 10) and c == 1:
                    per_tile[t] = (dk / dn) / ((pred[i][c] + pred[j][c]) / 2)
            res[c].append((i, j, (num / den) / ((pred[i][c] + pred[j][c]) / 2)))
f = lambda v: ' / '.join('%.3f' % x for x in v)
for c in range(3):
    r = np.array([x[2] for x in res[c]])
    worst = res[c][int(np.argmax(r.max(1)))]
    print('%-5s measured over predicted per ring %s: median %s, 5th %s, 95th %s, largest pair %s at %s' % (
        COLOURS[c], RINGS, f(np.median(r, 0)), f(np.percentile(r, 5, 0)), f(np.percentile(r, 95, 0)), worst[:2], f(worst[2])))
print('pair (2, 10), green, per flat tile (centre y, x):')
for t, v in per_tile.items():
    y, x = meta['tiles'][flat[t]]
    print('  tile %2d (%5d, %5d): %s' % (t, y, x, f(v)))
print('predicted kernel noise over nominal, green, per ring: g02 %s  g10 %s' % (f(pred[2][1]), f(pred[10][1])))

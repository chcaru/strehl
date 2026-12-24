"""After the author's answer, question 1: which real sites does a wrong white balance leave in the picture?   python balance.py NAME=GLINTS.npz,SCAN.npz ...

My own arithmetic on the kept samples of every place that stood out in the sampled groups (as ratio.py). A recurring place (five groups or more) is mapped when at least two groups can be read (nothing the
rule reads is clipped, and a quarter of the excess stands over the witnesses' noise) and the median share is a quarter at most. Reference: the version without a floor. Then with the floor at the as-shot
gains (1.784, 1, 2.573), and with gains that are wrong. Printed: how many sites of the reference are no longer mapped, and the excess of the strongest of them."""
import sys

import numpy as np

import common  # noqa: F401  the memory stop

RB = [(-2, -2), (-2, 0), (-2, 2), (0, -2), (0, 2), (2, -2), (2, 0), (2, 2)]
GR = [(-1, -1), (-1, 1), (1, -1), (1, 1), (-2, 0), (2, 0), (0, -2), (0, 2)]
FAR = [(y, x) for y in range(-3, 4) for x in range(-3, 4) if 4 <= y * y + x * x <= 9 and (y + x) % 2]
TOUCH = [(0, -1), (0, 1), (-1, 0), (1, 0)]
R0, G, CLIP = 1.334, .404, .95 * (15360 - 512)
AS = (1.7842, 1., 2.5732)
CASES = [('no floor', None), ('as shot', AS), ('no balance known', (1, 1, 1)), ('gains x 0.5', (AS[0] / 2, 1, AS[2] / 2)), ('gains x 0.25', (AS[0] / 4, 1, AS[2] / 4)), ('gains x 2', (AS[0] * 2, 1, AS[2] * 2)),
         ('gains x 4', (AS[0] * 4, 1, AS[2] * 4)), ('gains x 8', (AS[0] * 8, 1, AS[2] * 8)), ('candle: 1.0, 5.0', (1., 1, 5.)), ('deep shade: 3.2, 1.2', (3.2, 1, 1.2)), ('two at red and blue', 'two')]
for a in sys.argv[1:]:
    name, f = a.split('=')
    f, s = f.split(',')
    p, z = np.load(f)['p'], np.load(s)
    r = z['rows']
    x, y = r[:, 1].astype(int), r[:, 2].astype(int)
    n = z['count'][np.searchsorted(z['key'], y.astype(np.int64) * 9504 + x)]
    k = (x > 3) & (y > 3) & (x < 9500) & (y < 6332) & (n >= 5)
    p, x, y = p[k], x[k], y[k]
    m, t = p.astype(np.float32).mean(1), p.max(1)
    at = lambda v, o: v[:, 4 + o[0], 4 + o[1]]      # noqa: E731
    green, red = (x + y) % 2 == 1, (y % 2 == 0) & (x % 2 == 0)
    ring = np.where(green, np.median([at(m, o) for o in GR], 0), np.median([at(m, o) for o in RB], 0))
    own = m[:, 4, 4] - ring
    clip = np.max([at(t, o) for o in FAR + TOUCH + [(0, 0)]], 0) >= CLIP
    clip |= np.where(green, np.max([at(t, o) for o in GR], 0), np.max([at(t, o) for o in RB], 0)) >= CLIP
    key = y.astype(np.int64) * 9504 + x
    o = np.argsort(key, kind='stable')
    split = [g for g in np.split(o, np.flatnonzero(np.diff(key[o])) + 1)]

    def mapped(gain):
        e, noise = [], 0
        for q in TOUCH:
            base = np.where(green, np.median([at(m, v) for v in FAR if (v[0] - q[0]) % 2 == 0], 0), np.median([at(m, v) for v in FAR], 0))
            w = (np.maximum(ring, 0) + R0) / (np.maximum(base, 0) + R0)
            if gain:
                lamp = 1 / np.array(AS if gain == 'two' else gain)
                tred = ((y + q[0]) % 2 == 0) & ((x + q[1]) % 2 == 0)
                if gain == 'two':          # a floor of two at red and blue sites, the lamp's own at green ones
                    w = np.where(green, w, np.maximum(w, 2))
                w = np.maximum(w, np.where(green, lamp[1] / np.where(tred, lamp[0], lamp[2]), np.where(red, lamp[0], lamp[2]) / lamp[1]))
            e.append((at(m, q) - base) * w)
            noise = noise + w * np.sqrt(R0 ** 2 + G * np.maximum(base, 0)) / 8
        share, can = np.median(e, 0) / own, ~clip & (.25 * own >= .7 * noise)
        out = {}
        for g in split:
            v = g[can[g]]
            out[int(key[g[0]])] = len(v) >= 2 and np.median(share[v]) <= .25
        return out
    exc = {int(key[g[0]]): float(np.median(own[g])) for g in split}
    col = {int(key[g[0]]): 'RGB'[1 if green[g[0]] else 0 if red[g[0]] else 2] for g in split}
    ref = {q for q, v in mapped(None).items() if v}
    print('== %s: recurring %d, mapped with no floor %d, of them %d at 20 DN or more' % (name, len(split), len(ref), sum(exc[q] >= 20 for q in ref)))
    for label, gain in CASES[1:]:
        now = mapped(gain)
        lost = sorted((exc[q] for q in ref if not now[q]), reverse=True)
        c = ''.join(sorted(col[q] for q in ref if not now[q]))
        print('   %-22s lost %4d (R %d G %d B %d), at 20 DN or more %3d, the strongest %s' % (label, len(lost), c.count('R'), c.count('G'), c.count('B'), sum(v >= 20 for v in lost), [round(v) for v in lost[:4]]))

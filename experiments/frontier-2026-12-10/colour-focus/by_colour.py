"""Colour-focus lane: does the measured offset depend on the tile's colour?

  python by_colour.py <results json> [...]

A tile whose red comes from another surface than its green (glints on a coloured body) would read a
depth difference as axial colour. Tiles are split by their mean raw R/G against the neutral ratio of
this body under this lamp (M1's grey target: R/G 0.475, B/G 0.452) and the offsets are listed per
split, per band. If the neutral tiles and the coloured tiles agree, the offset is the lens's.
"""
import json
import sys

import numpy as np

NEUTRAL = {'R': 0.475, 'B': 0.452}
SPLITS = (('neutral (within 15 %)', 0.85, 1.15), ('colour weak (under 0.85)', 0.0, 0.85), ('colour strong (over 1.15)', 1.15, 99.0))

for path in sys.argv[1:]:
    J = json.load(open(path))
    print('==', J['summary']['label'])
    for bn in ('B1', 'B2', 'B3'):
        for c in ('R', 'B'):
            rows = []
            for t in J['tiles']:
                e = t['bands'].get(bn)
                if not e or c not in e:
                    continue
                rel = t['level'][c] / max(t['level']['G'], 1e-6) / NEUTRAL[c]
                relo = t['level']['B' if c == 'R' else 'R'] / max(t['level']['G'], 1e-6) / NEUTRAL['B' if c == 'R' else 'R']
                rows.append((rel, relo, e[c]['z0'] - e['G']['z0']))
            if len(rows) < 10:
                continue
            a = np.array(rows)
            line = ' %s %s:' % (bn, c)
            for name, lo, hi in SPLITS:
                m = (a[:, 0] >= lo) & (a[:, 0] < hi)
                if name.startswith('neutral'):
                    m &= (a[:, 1] >= 0.85) & (a[:, 1] < 1.15)
                if m.sum() >= 5:
                    v = a[m, 2]
                    line += ' | %s: %+.1f (%+.1f..%+.1f) n %d' % (name, np.median(v), *np.percentile(v, [16, 84]), m.sum())
            print(line)

"""Lane frame-blur: planted smears of known length through the detector.

  python fb_plants.py <rows.jsonl.gz> <plants.jsonl.gz> --tau <tau>

Each planted member replaces its real self in its group (the other members are real); the detector (fb_detect's,
unchanged) then judges the group. Printed per kind and length: planted members caught (s < tau), median s, median
y-sector amplitude q_y, the reviewer's measure for the planted member, and how often an unplanted member of the same
group is flagged (it must not be: a plant must not make the others look smeared).
"""
import collections
import gzip
import json
import sys

import numpy as np

import fb_detect as fd

args = sys.argv[1:]
tau = float(args[args.index('--tau') + 1])
rows = fd.load([args[0]])
for r in rows:
    r['tier'] = 'base'
best = fd.reviewer_best(rows)
by = {(r['tag'], r['ordinal'], r['group'], r['member']): r for r in rows}
plants = []
with gzip.open(args[1], 'rt') as f:
    plants = [json.loads(l) for l in f]
res = collections.defaultdict(list)
for p in plants:
    mem = [dict(by[k]) for k in sorted(by) if k[0] == p['tag'] and k[1] == p['ordinal'] and k[2] == p['group']]
    i = [m['member'] for m in mem].index(p['member'])
    planted = dict(mem[i])
    for k in ('sec', 'secf', 'fine', 'clip', 'dir', 's_mid', 's_hi', 'level'):
        planted[k] = p[k]
    mem[i] = planted
    d = fd.detector(mem, 'sec')
    rv = fd.reviewer(mem, best)
    others = [d['s'][j] < tau and d['aniso'][j] < 0.96 for j in range(len(mem)) if j != i]
    res[(p['kind'], p['length'])].append(dict(s=d['s'][i], an=d['aniso'][i], qy=np.sqrt(d['q'][i][2]), axis=d['axis'][i],
                                              rev=None if rv is None else rv[i], others=any(others)))
print('kind     length(px)  caught   median s  median q_y  median rev  others flagged (both rules)  axis y  caught(s<tau and aniso<0.96)')
for (kind, L), v in sorted(res.items()):
    s = np.array([x['s'] for x in v])
    rvs = [x['rev'] for x in v if x['rev'] is not None]
    print('%-8s %6.1f  %4d/%-4d  %8.3f  %9.3f  %9s  %6d  %6d  %6d' % (
        kind, L, int((s < tau).sum()), len(s), float(np.median(s)), float(np.median([x['qy'] for x in v])),
        '%.3f' % float(np.median(rvs)) if rvs else '-', sum(x['others'] for x in v), sum(x['axis'] == 2 for x in v),
        sum(x['s'] < tau and x['an'] < 0.96 for x in v)))

"""Review of lane p4a: each estimator's member positions against the green witness's pair shift.

  python pairtruth.py <record.four-shot-groups.json> <memberstack.json> <name=probe.txt> [<name=probe.txt> ...]

The witness pair shift is colour-exact (two greens at the same site, unresampled) and measured on the
whole frame's high-gradient green sites: an instrument independent of the window estimators. For each
group with a witness, class c's pair (members a < b delivering green at site (c, 0) at the witness's
integer offsets) has pair_shift = r_b - r_a in the gate's convention (r = position - offset). Each
estimator predicts r_b - r_a from its positions; the difference is reported.
"""
import json
import re
import sys

import numpy as np

rec = json.load(open(sys.argv[1]))
ms = {g['group']: g for g in json.load(open(sys.argv[2]))['groups']}
probes = {}
pat = re.compile(r'\(([+-]?\d+\.\d+), ([+-]?\d+\.\d+)\) \+- \(([\d.]+), ([\d.]+)\)')
for arg in sys.argv[3:]:
    name, path = arg.split('=', 1)
    rows = {}
    for line in open(path):
        m = re.match(r'group\s+\d+ plane\s+(\d+):', line)
        if not m:
            continue
        w = line.split('; windows ', 1)[1]
        rows[int(m.group(1))] = [(float(a), float(b)) for a, b, _, _ in pat.findall(w)]
    probes[name] = rows


def colour(x, y):
    return {(0, 0): 0, (1, 1): 2}.get((x % 2, y % 2), 1)


def pair(offsets, c):
    greens = [k for k, o in enumerate(offsets) if colour(c + o[0], o[1]) == 1]
    return greens[0], greens[1]


est_err = {}
for g in rec['groups']:
    w = g.get('witness')
    if not w or len(g['members']) != 3:
        continue
    offs = [(0, 0)] + [tuple(m['offset']) for m in g['members']]
    pos = {'witness-fit': [(0.0, 0.0)] + [tuple(m['position']) for m in g['members']]}
    for name, rows in probes.items():
        if g['plane'] in rows and len(rows[g['plane']]) == 3:
            pos[name] = [(0.0, 0.0)] + rows[g['plane']]
    r = ms.get(g['group_id'])
    if r and all(m['median'] is not None for m in r['members']):
        pos['python'] = [(0.0, 0.0)] + [(-m['median'][1], -m['median'][0]) for m in r['members']]
    for c in range(2):
        a, b = pair(offs, c)
        d = w['pair_shift'][c]
        if d[0] is None:
            continue
        for name, p in pos.items():
            pred = [(p[b][i] - offs[b][i]) - (p[a][i] - offs[a][i]) for i in range(2)]
            e = [pred[i] - d[i] for i in range(2)]
            est_err.setdefault(name, []).append((g['plane'], c, a + 1, b + 1, d, pred, e, g['verdict']))

for name, rows in est_err.items():
    e = np.array([r[6] for r in rows])
    d = np.array([r[4] for r in rows])
    p = np.array([r[5] for r in rows])
    # Scale: least-squares slope of the prediction on the witness, per axis.
    sl = [float((p[:, i] * d[:, i]).sum() / (d[:, i] ** 2).sum()) for i in range(2)]
    print('%-12s %3d pairs: error rms (x %.3f, y %.3f), mean (x %+.3f, y %+.3f), |err| > 0.05: %4.1f %%, '
          'prediction / witness slope (x %.2f, y %.2f)' % (
              name, len(rows), np.sqrt((e[:, 0] ** 2).mean()), np.sqrt((e[:, 1] ** 2).mean()),
              e[:, 0].mean(), e[:, 1].mean(), 100 * (np.abs(e) > 0.05).mean(), sl[0], sl[1]))
if False:
    names = list(est_err)
    print('\nplane class pair | witness pair shift | ' + ' | '.join(names))
    by = {}
    for name in names:
        for r in est_err[name]:
            by.setdefault((r[0], r[1]), {})[name] = r
    for (plane, c), d in sorted(by.items()):
        any_ = next(iter(d.values()))
        print('%3d %d %d-%d %-9s | (%+.3f, %+.3f) | ' % (plane, c, any_[2], any_[3], any_[7], *any_[4]) +
              ' | '.join('(%+.3f, %+.3f)' % tuple(d[n][5]) if n in d else '-' for n in names))
print('after each estimator\'s own scale against the witness (rms of prediction - slope * witness):')
for name, rows in est_err.items():
    d = np.array([r[4] for r in rows]); p = np.array([r[5] for r in rows])
    out = []
    for i in range(2):
        s = (p[:, i] * d[:, i]).sum() / (d[:, i] ** 2).sum()
        out.append(np.sqrt(((p[:, i] - s * d[:, i]) ** 2).mean()))
    print('  %-12s x %.4f  y %.4f' % (name, *out))

"""Review of lane p4a: the calibration sweep's members, accepted only: error against the true residual."""
import re
import sys
from collections import defaultdict

import numpy as np

rows = []
for line in open(sys.argv[1]):
    m = re.match(r'(\S+) L(\S+) n(\S+) r(\S+) s(\d): (\d+) windows;', line)
    if not m:
        continue
    name, level, noise, r = m.group(1), float(m.group(2)), float(m.group(3)), float(m.group(4))
    shifts = [[0.03, -1.0 + r], [1.0 - 0.3 * r, -1.0 - r], [1.1, 0.8 * r]]
    for k, mm in enumerate(re.finditer(
            r'm(\d) err \(([+-][\d.]+|NaN), ([+-][\d.]+|NaN)\) spread \(([\d.]+|NaN), ([\d.]+|NaN)\) binned err '
            r'\(([+-][\d.]+|NaN), ([+-][\d.]+|NaN)\)( NOT)?;', line)):
        e = [float(mm.group(2)), float(mm.group(3))]
        s = [float(mm.group(4)), float(mm.group(5))]
        acc = mm.group(8) is None
        for a in range(2):
            t = shifts[k][a]
            res = t - round(t) if abs(t - round(t)) != 0.5 else 0.5 * np.sign(t - np.floor(t) - 0.5 + 1e-9)
            res = t - np.round(t)
            rows.append(dict(name=name, level=level, noise=noise, r=r, acc=acc, res=res, e=e[a], s=s[a],
                             nw=int(m.group(6))))


def show(label, sel):
    sel = [x for x in sel if x['acc'] and np.isfinite(x['e'])]
    if not sel:
        return
    e = np.array([x['e'] for x in sel])
    s = np.array([x['s'] for x in sel])
    res = np.array([x['res'] for x in sel])
    nw = np.array([x['nw'] for x in sel])
    slope = (e * res).sum() / max((res * res).sum(), 1e-12)
    resid = e - slope * res
    sm = 1.2533 * s / np.sqrt(nw)
    print('%-26s n %3d  rms %.4f  worst %.4f  scale bias %+.3f (error per unit residual)  rms after scale %.4f  '
          '| within 2 spreads %3.0f %%  within 2 median errors %3.0f %%  (bias removed: %3.0f %% / %3.0f %%)' % (
              label, len(e), np.sqrt((e ** 2).mean()), np.abs(e).max(), slope, np.sqrt((resid ** 2).mean()),
              100 * (np.abs(e) <= 2 * s).mean(), 100 * (np.abs(e) <= 2 * sm).mean(),
              100 * (np.abs(resid) <= 2 * s).mean(), 100 * (np.abs(resid) <= 2 * sm).mean()))


show('all accepted', rows)
for n in sorted({x['name'] for x in rows}):
    show(n, [x for x in rows if x['name'] == n])
for lv in sorted({(x['level'], x['noise']) for x in rows}):
    show('L%g n%g' % lv, [x for x in rows if (x['level'], x['noise']) == lv])
for n in ('fine', 'colour-fine', 'mid'):
    for lv in sorted({(x['level'], x['noise']) for x in rows}):
        show('%s L%g n%g' % ((n,) + lv), [x for x in rows if x['name'] == n and (x['level'], x['noise']) == lv])
print('\naccepted but off by more than 0.05:')
for x in rows:
    if x['acc'] and abs(x['e']) > 0.05:
        print('  ', x)
na = [x for x in rows if not x['acc']]
print('not accepted: %d values; of them off by more than 0.05: %d' % (len(na), sum(abs(x['e']) > 0.05 for x in na if np.isfinite(x['e']))))

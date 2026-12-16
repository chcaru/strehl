"""Review step-pair: crop places by rule (fixed before any crop was looked at), from the review's pairs.

    python -I places.py <out places.json>

1 bright-worst: bright-third detail tile with the lowest rho2 for C1 against F1, among tiles where the null (F2
  against F1) reads at or above its own bright-third median (so the place is C1's, not an unstable reference);
  shown twice: subject gain, and peak gain;
2 detail-worst: dim or middle-third detail tile with the lowest T2 for C1 against F1, the null at or above its
  median there;
3 glint-worst: glint tile (brightest 5 %) with the lowest rho2 for C1 against F1; peak gain;
4 texture: the detail tile with the most B2 power over its floor in F1 (where a step loss should show first).
Places at least 300 px apart (a later rule takes its next candidate).
"""
import json
import pathlib
import sys

import numpy as np

AN = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/an')
sel = {k: v for k, v in np.load(AN / 'select.npz').items()}
c = np.load(AN / 'pairs' / 'F1__C1.npz')
n = np.load(AN / 'pairs' / 'F1__F2.npz')
use = c['use']
ys, xs = sel['ys'][use] + 32, sel['xs'][use] + 32
det = sel['detail'][use]
mx = sel['mx'][use]
foc = sel['foc'][use]
bright = det & (mx >= sel['t2'])
lowmid = det & (mx < sel['t2'])
glint = det & (mx >= sel['gthr'])
chosen = []


def far_enough(i):
    return all(np.hypot(ys[i] - ys[j], xs[i] - xs[j]) >= 300 for j in chosen)


def pick(mask, score):
    order = np.argsort(np.where(mask, score, np.inf))
    for i in order:
        if not mask[i]:
            break
        if far_enough(i):
            chosen.append(i)
            return int(i)
    raise SystemExit('no place')


out = []
nb = n['RB2'][bright]
i = pick(bright & (n['RB2'] >= np.median(nb)), c['RB2'])
for g in ('subject', 'peak'):
    out.append(dict(name='bright-worst-%s' % g, x=int(xs[i]), y=int(ys[i]), gain_rule=g, focus=float(foc[i]),
                    rule='bright-third tile, lowest rho2 C1/F1 where the null is at or above its median',
                    C1_rho2=float(c['RB2'][i]), C1_T2=float(c['TB2'][i]), F2_rho2=float(n['RB2'][i]),
                    F2_T2=float(n['TB2'][i]), max=float(mx[i])))
nt = n['TB2'][lowmid]
i = pick(lowmid & (n['TB2'] >= np.median(nt)), c['TB2'])
out.append(dict(name='detail-worst', x=int(xs[i]), y=int(ys[i]), gain_rule='subject', focus=float(foc[i]),
                rule='dim or middle-third tile, lowest T2 C1/F1 where the null is at or above its median',
                C1_rho2=float(c['RB2'][i]), C1_T2=float(c['TB2'][i]), F2_rho2=float(n['RB2'][i]),
                F2_T2=float(n['TB2'][i]), max=float(mx[i])))
i = pick(glint, c['RB2'])
out.append(dict(name='glint-worst', x=int(xs[i]), y=int(ys[i]), gain_rule='peak', focus=float(foc[i]),
                rule='glint tile, lowest rho2 C1/F1', C1_rho2=float(c['RB2'][i]), C1_T2=float(c['TB2'][i]),
                F2_rho2=float(n['RB2'][i]), F2_T2=float(n['TB2'][i]), max=float(mx[i])))
pw = (sel['P2F1'] / sel['floorF1'])[use]
i = pick(det, -pw)
out.append(dict(name='texture', x=int(xs[i]), y=int(ys[i]), gain_rule='subject', focus=float(foc[i]),
                rule='detail tile with the most B2 power over its floor in F1', C1_rho2=float(c['RB2'][i]),
                C1_T2=float(c['TB2'][i]), F2_rho2=float(n['RB2'][i]), F2_T2=float(n['TB2'][i]), max=float(mx[i])))
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1) + '\n')
print(json.dumps(out, indent=1))

"""The engine's folds against the pit lane's replay: the four lines of the record, section 2.    python against.py <program>:<window> ...
Then the same lines on what must fail them: today's picture, the placebo, Q1."""
import os
import sys

import numpy as np
from pic import REF, fold, inner, mask

A = dict(beetle=.18, scarab=.48, dragonfly=.29)
Q1 = 'G:/strehl-work/qf-pitdiscs/r2/run/%s/out/v-Q1.npy'
load = lambda p, w: inner(np.load(p), w)
for job in sys.argv[1:]:
    who, w = job.split(':')
    today, form, m = load(REF / f'{w}-today.npy', w), load(REF / f'{w}-q3.npy', w), load(REF / f'{w}-q3-mask.npy', w)
    moved = np.abs(form - today) > .5
    d = np.abs(inner(fold(f'{who}-{w}-today'), w) - today)
    print('%s: today, engine against replay: 99 %% within %.3f DN, farthest %.2f; the form moves %.1f %% of the values by over 0.5 DN'
          % (w, np.quantile(d, .99), d.max(), 100 * moved.mean()))
    arms = {'the form': inner(fold(f'{who}-{w}-pits'), w), 'today (must fail)': today}
    if os.path.exists(f'G:/strehl-work/qf-pitfit/folds/{who}-{w}-placebo/fold.json'):
        arms['the placebo (must fail)'] = inner(fold(f'{who}-{w}-placebo'), w)
    if os.path.exists(Q1 % w):
        arms['Q1 (must fail)'] = load(Q1 % w, w)
    for name, a in arms.items():
        d = np.abs(a - form)
        a99, (half, b99), far = np.quantile(d, .99), np.quantile(d[moved], (.5, .99)), 1e4 * (d > 5).mean()
        ok = [a99 <= A[w], half <= .02 and b99 <= 1, far <= 1]
        says = ['A %.3f DN' % a99, 'B %.4f and %.3f DN' % (half, b99), 'C %.2f in 10,000, farthest %.1f DN' % (far, d.max())]
        if name == 'the form':
            e = np.abs(inner(mask(f'{who}-{w}-pits'), w) - m)
            off = float(inner(mask(f'{who}-{w}-pits'), w).mean() - m.mean())
            ok.append(np.quantile(e, .99) <= .05 and abs(off) <= .002)
            says.append('D 99 %% within %.4f, mean %.4f off %+.5f' % (np.quantile(e, .99), m.mean(), off))
        print('   %-24s' % name, '; '.join(s + (' PASS' if o else ' FAIL') for s, o in zip(says, ok)))

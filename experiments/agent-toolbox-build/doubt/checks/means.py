"""Does "sure" mean anything? How often the first name is right, by what the search holds it for, and by its lead over the second name.

    python means.py [FORM [MANY]]       on the ways of asking, each left out, and on the kept questions, which nothing was fitted on

A question counts here where it has a right call and the search names calls for it. `chance` is that of the first name; `lead` is first over
second; `gap` first less second. AUC: how often a right first name has the higher value than a wrong one, .5 for a coin.
"""
import sys

import numpy as np

from common import A, cards, kept
from forms import form

name, many = (sys.argv[1:] + ['today'])[0], int((sys.argv[2:] + [82])[0])
m = form(name, many)
asker = m.Asked(cards())


def row(question, right, without=()):
    found = asker.ask(question, without=without)
    how, _, some = m.read(found)
    if found.act or how not in ('sure', 'doubt'):
        return None
    a, b = some[0][0], some[1][0] if len(some) > 1 else 0
    return a, a / max(b, 1e-3), a - b, some[0][1] in right


def auc(v, y):
    a, b = v[y], v[~y]
    return ((a[:, None] > b).mean() + (a[:, None] == b).mean() / 2) if len(a) and len(b) else float('nan')


def tell(what, rows):
    r = np.array([x for x in rows if x], float)
    y = r[:, 3] == 1
    print(f'\n{what}: {len(r)} answers that name calls, first name right {y.sum()} = {y.mean():.3f}')
    print('  AUC: ' + ', '.join(f'{n} {auc(r[:, k], y):.3f}' for k, n in enumerate(('chance', 'lead', 'gap'))) + f'; log loss of the chance {-np.log(np.where(y, r[:, 0], 1 - r[:, 0]).clip(1e-6)).mean():.3f}'
          f', of the one share for all {-(y.mean() * np.log(y.mean()) + (1 - y.mean()) * np.log(1 - y.mean())):.3f}')
    for lo, hi in ((.1, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
        s = (r[:, 0] >= lo) & (r[:, 0] < hi)
        if s.any():
            p, k = y[s].mean(), s.sum()
            print(f'  held for {lo:.1f} to {min(hi, 1):.1f}: {k:4} answers, right {y[s].sum():4} = {p:.2f} (give or take {2 * (p * (1 - p) / k + .25 / k ** 2) ** .5:.2f}), said {r[s, 0].mean():.2f}')
    s = r[:, 0] >= m.SURE
    print(f'  sure {s.sum()}, right {y[s].sum()} = {y[s].mean():.3f}; a guess {(~s).sum()}, right {y[~s].sum()} = {y[~s].mean():.3f}')
    for k, n in ((1, 'lead'), (2, 'gap')):                           # as many sure answers as the chance gives, by the other sign
        at = np.sort(r[:, k])[::-1][s.sum() - 1]
        t = r[:, k] >= at
        print(f'  as many by the {n} (from {at:.2f}): right {y[t].sum()} = {y[t].mean():.3f}')


same = {}
for k, (_, way) in enumerate(asker.ways):
    same.setdefault(way, []).append(k)
print(f'form {name}, {many}')
tell('ways of asking, each left out', [row(way, [n], same[way]) for n, some in asker.kept.items() if not n.startswith(A.OUTSIDE_IS) for way in some])
right, sets = kept()
for what, begins in (('build and held sets', ('build', 'held')), ('build set', ('build',)), ('held-out sets', ('held',)), ('kept by tests', ('kept',))):
    tell(what, [row(q, right[q]) for n, qs in sets.items() if n.startswith(begins) for q in qs if right[q]])

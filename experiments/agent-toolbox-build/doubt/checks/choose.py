"""Choose the fixed number of calls on one half of the ways of asking, and tell it on the other. No kept question is read.

    python choose.py            each way is asked with itself left out; the halves are parted by chance, seed 1
"""
import sys

import numpy as np

from common import A, cards
from forms import form

base = cards()
n = len(A.Asked(base).names)


def told(module, half, power=1):
    asker = module.Asked(base)
    same = {}
    for k, (_, way) in enumerate(asker.ways):
        same.setdefault(way, []).append(k)
    asked = [(way, name) for name, some in asker.kept.items() for way in some]
    part = np.random.default_rng(1).integers(0, 2, len(asked))
    out = []
    for (way, name), p in zip(asked, part):
        if p != half:
            continue
        found = asker.ask(way, without=same[way])
        if power != 1:
            total = sum(s ** power for s, _ in found) or 1
            found[:] = [(s ** power / total, m) for s, m in found]
        how, about, some = module.read(found)
        chance = dict((m, s) for s, m in found)
        out.append((how == 'sure', some[0][0] if some else 0, bool(some) and some[0][1] == name, name.startswith(A.OUTSIDE_IS), how in ('outside', 'nothing'),
                    -np.log(chance.get(name, 0) + 1e-6), sum(some[k][0] / some[0][0] if len(some) > k and some[0][0] else 0 for k in (1,)), found.act != ''))
    return np.array(out, float)


def line(name, r):
    r = r[r[:, 7] == 0]                                             # guards first by the rule of form is no chance
    call, sure = r[:, 3] == 0, r[:, 0] == 1
    none = r[:, 4] == 1
    first = np.where(call, (r[:, 2] == 1) & ~none, none)
    gap = r[sure, 1].mean() - (r[sure, 2] == 1)[...].mean()
    print(f'{name:14} cost {r[:, 5].mean():.4f}  right first {first.sum()} of {len(r)}  sure {sure.sum()}, right {(r[sure, 2] == 1).sum()} = {(r[sure, 2] == 1).mean():.4f}, held for {r[sure, 1].mean():.4f}, apart {gap:+.4f}')


if __name__ == '__main__':
    for half in (0, 1):
        print(f'half {half + 1}, {"to choose on" if not half else "to tell on"}; {n} names today')
        line('today', told(form('today'), half))
        for many in (20, 41, 60, 82, 110, 164, 328, 1000):
            line(f'both {many}', told(form('both', many), half))
        line('sharing 82', told(form('sharing', 82), half))
        line('power of 3', told(form('today'), half, 3))

"""Does another fixed number want other weights? Fitted on the first half of the ways of asking, told on the second. No kept question is read.

    python refit.py [NUMBER ...]        `today` reckons with the number of calls there are
"""
import sys

import numpy as np

from common import A, ROOT, cards
from forms import form

text = (ROOT / 'experiments/agent-toolbox-build/find/weights.py').read_text(encoding='utf-8')
ns = {'__file__': str(ROOT / 'experiments/agent-toolbox-build/find/weights.py'), '__name__': 'weights'}
exec(compile(text.rpartition('\nmain()')[0], 'weights.py', 'exec'), ns)
fit, chances = ns['fit'], ns['chances']
base = cards()


def ready(module):
    asker = module.Asked(base)
    same, place = {}, {n: k for k, n in enumerate(asker.names)}
    for k, (_, way) in enumerate(asker.ways):
        same.setdefault(way, []).append(k)
    asked = [(way, name) for name, some in asker.kept.items() for way in some]
    return asker, np.stack([asker.held(way, same[way]) for way, _ in asked]).astype(np.float32), np.array([place[n] for _, n in asked])


def tell(what, asker, held, right, w):
    p, k = chances(held.astype(float), w), np.arange(len(right))
    call = asker.inside[right]
    of, out = np.where(asker.inside, p, -1), p[:, ~asker.inside].sum(1)
    best, order = of.max(1), np.argsort(-of, 1)[:, :3]
    none = (out > best) & (out >= A.OUTSIDE) | (best < A.ENOUGH)
    first, three = (order[:, 0] == right) & ~none, (order == right[:, None]).any(1) & ~none
    sure = (best >= A.SURE) & ~none
    print(f'{what:26} cost {-np.log(p[k, right] + 1e-12).mean():.4f}  first {first[call].sum()} three {three[call].sum()} of {call.sum()}, told {none[~call].sum()} of {(~call).sum()}; '
          f'sure {sure.sum()}, right {first[sure].sum()} = {first[sure].mean():.4f}, held for {best[sure].mean():.4f}', flush=True)


if __name__ == '__main__':
    now = np.array([A.WEIGHTS[s] for s in A.SIGNS])
    part = None
    for number in sys.argv[1:] or ('today', '82', '164', '328', '1000', '4000'):
        module = form('today') if number == 'today' else form('both', int(number))
        asker, held, right = ready(module)
        part = np.random.default_rng(1).integers(0, 2, len(right))
        w = fit(held[part == 0].astype(float), right[part == 0])
        for half in (0, 1):
            tell(f'{number}, half {half + 1}, as it is', asker, held[part == half], right[part == half], now)
            tell(f'{number}, half {half + 1}, refitted', asker, held[part == half], right[part == half], w)
        print('   ', ', '.join(f'{x:.2f}' for x in w))

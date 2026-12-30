"""What does a form do when the bench grows after its number was fixed? Lines D2. No kept question is read.

    python grow.py              ten benches of half the calls, fitted there on the first half of the ways, then grown to today's
    python grow.py twice        today's bench, then each call parted in two: every second way of asking to another call
"""
import sys

import numpy as np

import refit as R
from common import A, cards
from forms import form

base, (asked, says) = cards(), A.ways()
text = lambda blocks: '\n'.join(line for n, some in blocks.items() for line in (f'[{n}]', *([f'say: {says[n]}'] if n in says else []), *some))
same_words = (A.HERE / 'same-words.txt').read_text(encoding='utf-8')
FORMS = ('today', 'as many as that day', 164, 1000)


def signs(module, some, blocks, ways):
    """(the search, the signs of each way asked with itself left out, whose it is)"""
    asker = module.Asked(some, text(blocks), same_words)
    same = {}
    for k, (_, way) in enumerate(asker.ways):
        same.setdefault(way, []).append(k)
    place = {n: k for k, n in enumerate(asker.names)}
    return asker, np.stack([asker.held(way, same.get(way, ())) for way, _ in ways]).astype(np.float32), np.array([place[n] for _, n in ways])


every = [(way, n) for n, some in asked.items() for way in some]
half = np.random.default_rng(1).integers(0, 2, len(every))
one, two = ([w for w, h in zip(every, half) if h == k] for k in (0, 1))
of = lambda which, now: form('today') if which == 'today' else form('both', now if isinstance(which, str) else which)


def right(asker, held, whose, w, twin=None):
    p = R.chances(held.astype(float), w)
    calls, out = np.where(asker.inside, p, -1), p[:, ~asker.inside].sum(1)
    best = calls.max(1)
    none = (out > best) & (out >= A.OUTSIDE) | (best < A.ENOUGH)
    first = calls.argmax(1)
    hit = np.where(asker.inside[whose], ((first == whose) | (first == (whose if twin is None else twin))) & ~none, none)
    sure = (best >= A.SURE) & ~none
    return hit.mean(), sure.sum(), hit[sure].mean(), best[sure].mean()


if 'twice' in sys.argv:
    blocks, more = {}, []
    for n, some in asked.items():
        blocks[n] = some if n in says else some[::2]
        if n not in says:
            blocks[f'{n}q'] = some[1::2]
    for n, much, little in base:                            # its phrases and its small print are parted as well
        p, s = A.phrases(much), little.split()
        more += [(n, ', '.join(p[::2]), ' '.join(s[::2])), (f'{n}q', ', '.join(p[1::2]), ' '.join(s[1::2]))]
    whose_now = {way: n for n, some in blocks.items() for way in some}
    for which in FORMS:
        m = of(which, 82)
        a, h, r = signs(m, base, asked, one)
        w = R.fit(h.astype(float), r)
        a, h, r = signs(m, base, asked, two)
        print(f'{which}: today {" ".join(f"{x:.4f}" for x in right(a, h, r, w))}', end='; ')
        a, h, r = signs(m, more, blocks, [(way, whose_now[way]) for way, _ in two])
        place = {n: k for k, n in enumerate(a.names)}
        twin = np.array([place.get(n[:-1] if n.endswith('q') and n[:-1] in place else f'{n}q', k) for k, n in enumerate(a.names)])
        print(f'twice {" ".join(f"{x:.4f}" for x in right(a, h, r, w, twin[r]))}', flush=True)
    sys.exit()

got = {which: [] for which in FORMS}
for seed in range(10):
    names = [n for n, *_ in base]
    few = set(np.random.default_rng(seed).permutation(names)[:len(names) // 2])
    small, blocks = [c for c in base if c[0] in few], {n: s for n, s in asked.items() if n in few or n in says}
    for which in FORMS:
        m = of(which, len(blocks))
        a, h, r = signs(m, small, blocks, [w for w in one if w[1] in blocks])
        w = R.fit(h.astype(float), r)
        a, h, r = signs(m, base, asked, two)
        got[which].append(right(a, h, r, w))
    print(seed, len(blocks), 'names; right after growth:', ', '.join(f'{k} {v[-1][0]:.4f}' for k, v in got.items()), flush=True)
for which, v in got.items():
    print(f'{which}: right {np.mean([x[0] for x in v]):.4f}, sure {np.mean([x[1] for x in v]):.0f}, of these right {np.mean([x[2] for x in v]):.4f}, held for {np.mean([x[3] for x in v]):.4f}')

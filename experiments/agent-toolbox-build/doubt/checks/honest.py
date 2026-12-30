"""How many honest lanes would be held, and for what? Real calls are taken out of the bench by chance and laid in again, as a lane that brought
them would; the kept questions are asked before and after. A question whose right call the lane brings is left out.

    python honest.py [DRAWS]        lanes of 1, 3 and 5 calls. The bar is told at .05, .1 and .2, and at nought, and chooses nothing
"""
import sys

import numpy as np

import weigh as G
from common import T, kept

right, _ = kept()
draws = int((sys.argv[1:] + [30])[0])
whole = G.search('today', 0, G.base)
now = {q: T._answer(whole, q) for q in right}
for many in (1, 3, 5):
    lanes, left = [], []
    for seed in range(draws):
        gone = set(np.random.default_rng([many, seed, 7]).permutation(G.CALLS)[:many])
        before = G.search('today', 0, [c for c in G.base if c[0] not in gone])
        steps, lost, by_new, ties = [], 0, 0, 0
        some = [q for q, r in right.items() if not gone & set(r)]
        for q in some:
            r, was = right[q], T._answer(before, q)
            a, b = T._voice(was, r), T._voice(now[q], r)
            if not T._good(now[q], r, T._state(was, r)):
                lost += 1
                by_new += bool(now[q][1]) and now[q][1][0] in gone
                a, b = (dict((n, s) for s, n in x.ask(q)) for x in (before, whole))
                ties += max(abs(a.get(n, 0) - b.get(n, 0)) for n in a.keys() | b.keys()) < .01      # no name's chance moved by a hundredth
            elif b == 'wrong' != a or a == 'right' and now[q][0] == 'doubt':
                name = now[q][1][0]
                steps.append(abs(now[q][2] - dict((n, s) for s, n in T.read(before.ask(q))[2]).get(name, 0)))
        lanes.append((lost, by_new, ties, lost > ties, *(sum(s >= bar for s in steps) for bar in (0, .05, .1, .2))))
        left.append(1 - len(some) / len(right))
    r = np.array(lanes)
    print(f'lanes of {many} calls, {draws}: {np.mean(left):.2f} of the questions left out; answers lost {r[:, 0].sum()}, {r[:, 1].sum()} of them to a call of the lane, in {(r[:, 0] > 0).sum()} lanes; {r[:, 2].sum()} are ties, where no name moved by a hundredth, and {r[:, 3].sum()} lanes lost more than ties; '
          + '; '.join(f'over the line by {bar:g} or more: {r[:, k].sum()} in {(r[:, k] > 0).sum()} lanes' for k, bar in enumerate((0, .05, .1, .2), 4)), flush=True)

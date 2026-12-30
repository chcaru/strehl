"""What does a search that reckons with 1,000 calls make of a word that most calls truly have? No kept question is asked. The reader's own.

    python most.py TREE

Searches: today's, and those held at 164 and at 1,000 in both places, each with the weights as they are and with weights fitted on the first half
of the ways of asking (find/weights.py). The second half is asked, each way with itself left out: as it is, and with words behind it that most
calls have. Nothing is written. No program, no card.
"""
import pathlib
import sys
source = pathlib.Path(__file__).with_name('frozen.py').read_text(encoding='utf-8').split('today = form()')[0]
exec(compile(source, 'frozen.py', 'exec'))          # its first part: the tree, form, make
import numpy as np  # noqa: E402
ns = {'__file__': str(TREE / 'experiments/agent-toolbox-build/find/weights.py'), '__name__': 'weights'}
exec(compile(pathlib.Path(ns['__file__']).read_text(encoding='utf-8').rpartition('\nmain()')[0], 'weights.py', 'exec'), ns)
A = form()
BEHIND = ('',) if '--short' in sys.argv else ('', ' in this picture', ' and show me which one it is', ' and what does the whole picture look like from there')
ways = [(w, n) for n, some in make(A).kept.items() for w in some]
half = np.random.default_rng(1).integers(0, 2, len(ways))
for label, n in (('today', None), ('164', 164), ('1,000', 1000)):
    s = make(form(n))
    many = (s.much | np.array([[False] * len(s.known)] * len(s.names))).copy()
    for k, (own, w) in enumerate(s.ways):
        many[s.names.index(own), [s.known[v] for v in A.words(w)]] = True
    many = many.sum(0)
    words = {v: k for v, k in s.known.items()}
    top = sorted((v for v in words if v not in A.STILL), key=lambda v: -many[words[v]])[:6]
    print(f'{label}: worth of ' + ', '.join(f'{v} ({many[words[v]]} names) {s.worth[words[v]]:.2f}' for v in [*top, 'what', 'which', 'the'])
          + f'; of a word that one name has {max(s.worth[many == 1]):.2f}')
    same, place = {}, {m: k for k, m in enumerate(s.names)}
    for k, (_, w) in enumerate(s.ways):
        same.setdefault(w, []).append(k)
    right = np.array([place[m] for _, m in ways])
    signs = lambda which, more='': np.stack([s.held(ways[k][0] + more, same[ways[k][0]]) for k in which])
    one, two = np.flatnonzero(half == 0), np.flatnonzero(half == 1)
    weights = {'as they are': np.array([A.WEIGHTS[x] for x in A.SIGNS]), 'refitted': ns['fit'](signs(one), right[one])}
    first = {}
    for more in BEHIND:
        held = signs(two, more)
        for how, w in weights.items():
            p = ns['chances'](held, w)
            calls, out = np.where(s.inside, p, -1), p[:, ~s.inside].sum(1)
            best, name = calls.max(1), calls.argmax(1)
            none = (out > best) & (out >= A.OUTSIDE) | (best < A.ENOUGH)
            inside = s.inside[right[two]]
            hit, sure = (name == right[two]) & ~none & inside, (best >= A.SURE) & ~none
            first.setdefault(how, hit)
            print(f'  {how:11} "{more.strip()}": right {hit.sum()} of {inside.sum()}, lost by the words behind {(first[how] & ~hit).sum()}; '
                  f'told {(none & ~inside).sum()} of {(~inside).sum()}; sure {sure.sum()}, right {hit[sure].sum()}, {hit[sure].mean():.3f}', flush=True)
            for lo, hi in ((1, 7), (8, 11), (12, 99)) if not more else ():
                long = np.array([lo <= len(ways[k][0].split()) <= hi for k in two])
                print(f'      of {lo} to {hi} words: right {(hit & long).sum()} of {(inside & long).sum()}')

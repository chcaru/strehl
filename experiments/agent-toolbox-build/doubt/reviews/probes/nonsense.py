"""Do the seeds of the nonsense differ, does one call of it turn an answer, and does line C hold today? The reader's own.

    python nonsense.py TREE

Nothing is written. No program, no card.
"""
import importlib.util
import pathlib
import random
import sys
spec = importlib.util.spec_from_file_location('frozen_parts', pathlib.Path(__file__).with_name('frozen.py'))
source = pathlib.Path(spec.origin).read_text(encoding='utf-8').split('today = form()')[0]
exec(compile(source, 'frozen.py', 'exec'))          # its first part: the tree, the sets, form, make
import numpy as np  # noqa: E402


def with_nonsense(m, n, seed):
    """The search with n calls of nonsense, twelve phrases each, of words that nothing here has."""
    rng, known, more = random.Random(seed), make(m).known, []

    def word():
        while True:
            w = ''.join(rng.choice('bdfgklmnprstvz') + rng.choice('aeiou') for _ in range(4))
            if not set(m.words(w)) & set(known):
                return w
    for k in range(n):
        more.append((f'zq{k}zq', ', '.join(' '.join(word() for _ in range(4)) for _ in range(12)), ' '.join(word() for _ in range(20))))
    return m.Asked([*CARDS, *more], TEXT, SAME)


m = form()
whole = make(m)
base = answers(whole, RIGHT)
print('1. Calls of nonsense, by seed: voices or first names that turn, and the furthest move of a chance')
kept = {}
for n in (1, 2, 5, 50):
    for seed in range(3):
        some = answers(with_nonsense(m, n, seed), RIGHT)
        kept[n, seed] = some
        turned = [q for q in RIGHT if some[q][0] != base[q][0] or some[q][1][:1] != base[q][1][:1]]
        inside = [q for q in turned if q in OF_FIGURE and 'sure' in (some[q][0], base[q][0])]
        apart = max(abs(some[q][2] - kept[n, 0][q][2]) for q in RIGHT)
        print(f'  {n:2} calls, seed {seed}: {len(turned)} turn, {len(inside)} of them in the figure; furthest {max(abs(some[q][2] - base[q][2]) for q in RIGHT):.4f}; '
              f'furthest from seed 0 {apart:.1e}')

print('\n2. Line C on today\'s search: ways of asking, each left out, where the search is sure')
same = {}
for k, (_, w) in enumerate(whole.ways):
    same.setdefault(w, []).append(k)
rows = []
for name, some in whole.kept.items():
    for w in some if name in whole.cards else ():
        how, _, calls = T.read(whole.ask(w, without=same[w]))
        rows.append((how, calls[0][0] if calls else 0, bool(calls) and calls[0][1] == name))
half = np.random.default_rng(1).integers(0, 2, len(rows))
for part in (0, 1):
    for voice in ('sure', 'doubt'):
        s = [(c, r) for (how, c, r), h in zip(rows, half) if h == part and how == voice]
        print(f'  half {part + 1}, {voice}: {sum(r for _, r in s)} of {len(s)} right, {np.mean([r for _, r in s]):.3f}; mean chance {np.mean([c for c, _ in s]):.3f}')
for voice in ('sure', 'doubt'):
    s = [(base[q][2], base[q][1][0] in RIGHT[q]) for q in OF_FIGURE if base[q][0] == voice]
    print(f'  the kept questions of the figure, {voice}: {np.mean([r for _, r in s]):.3f}; mean chance {np.mean([c for c, _ in s]):.3f}')
    s = [(base[q][2], base[q][1][0] in RIGHT[q]) for name, some in SETS.items() if name.startswith('held-2') for q, r in some if r and base[q][0] == voice]
    print(f'  the second held-out set alone, {voice}: {sum(r for _, r in s)} of {len(s)}')
s = [T._state(base[q], r)[0] for q, r in RIGHT.items() if base[q][0] == 'sure']
print(f'  all kept questions that are answered sure, those without a call among them: {sum(s)} of {len(s)}')

print('\n3. A search that is sure of everything it names: lines A to C')
low = answers(whole, RIGHT)
print(f'  first names right {sum(T._state(a, RIGHT[q])[0] for q, a in low.items())}, as today; of the figure sure and right '
      f'{sum(low[q][0] in ("sure", "doubt") and low[q][1][0] in RIGHT[q] for q in OF_FIGURE)}, sure and wrong '
      f'{sum(low[q][0] in ("sure", "doubt") and low[q][1][0] not in RIGHT[q] for q in OF_FIGURE)}')
s = [(c, r) for (how, c, r), h in zip(rows, half) if h == 1 and how in ('sure', 'doubt')]
print(f'  the second half: {np.mean([r for _, r in s]):.3f} right, mean chance {np.mean([c for c, _ in s]):.3f}')

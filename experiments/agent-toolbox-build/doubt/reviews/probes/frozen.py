"""What a fixed number of calls does when the bench truly grows, and what a sure first name is worth. The reader's own, for lines-read.md.

    python frozen.py TREE [draws]

It makes the search of TREE in four forms, from the text of its asked.py: as it is; with the number of calls held at today's in both places
(`worth`, `usual`); the same held at half of today's, which is what a bench frozen now is at twice its calls; and held at ten. It takes true
calls away by chance. A question is left out of a draw where a call that is right for it, or is among its first three today, was taken.
Nothing is written. No program, no card.
"""
import os
import pathlib
import random
import sys
import types
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD'])
    import memguard
    memguard.limit(2.5)
TREE = pathlib.Path(sys.argv[1]).resolve()
DRAWS = int(sys.argv[2]) if len(sys.argv) > 2 else 6
sys.path.insert(0, str(TREE / 'scripts'))
import bench  # noqa: E402, F401
from bench import taken as T  # noqa: E402

H = sys.modules['bench.help']
CARDS = [(name, f'{sentence}, {said}', little) for kind, name, sentence, said, little in H._cards() if kind != 'word']
CODE = (TREE / 'scripts/bench/asked.py').read_text(encoding='utf-8')
WORTH, USUAL = 'np.log((len(self.names) + 1) / (with_it + 0.5)) / math.log(2 * len(self.names) + 2)', 'often.mean(0)'
assert CODE.count(WORTH) == 1 and CODE.count(USUAL) == 1


def form(n=None):
    """The class `Asked` of the tree, with the number of calls held at n."""
    code = CODE if n is None else CODE.replace(WORTH, WORTH.replace('len(self.names)', str(n))).replace(USUAL, f'(often.sum(0) / {n})')
    m = types.ModuleType('bench.asked_form')
    m.__package__, m.__file__ = 'bench', str(TREE / 'scripts/bench/asked.py')
    exec(compile(code, 'asked_form', 'exec'), m.__dict__)
    return m


TEXT = (TREE / 'scripts/bench/asked.txt').read_text(encoding='utf-8')
SAME = (TREE / 'scripts/bench/same-words.txt').read_text(encoding='utf-8')
SETS = T.kept(TREE)
RIGHT = {q: r for rows in SETS.values() for q, r in rows}
OF_FIGURE = [q for name, rows in SETS.items() if name.startswith(('build', 'held')) for q, r in rows if r]


def make(m, gone=frozenset()):
    blocks = {n: w for n, w in T._blocks(TEXT).items() if n not in gone}
    return m.Asked([c for c in CARDS if c[0] not in gone], '\n'.join(l for n, some in blocks.items() for l in (f'[{n}]', *some)), SAME)


def answers(asker, questions):
    out = {}
    for q in questions:
        how, _, calls = T.read(asker.ask(q))
        out[q] = how, [n for _, n in calls[:3]], calls[0][0] if calls else 0
    return out


def told(some):
    """(first names right or rightly told, sure ones of the figure, right ones among them)"""
    sure = [q for q in OF_FIGURE if q in some and some[q][0] == 'sure']
    return sum(T._state(a, RIGHT[q])[0] for q, a in some.items()), len(sure), sum(some[q][1][0] in RIGHT[q] for q in sure)


today = form()
whole = make(today)
N = len(whole.names)
base = answers(whole, RIGHT)
print(f'{N} names, {len(CARDS)} cards, {len(whole.ways)} ways, {len(RIGHT)} kept questions; first right {told(base)[0]}, sure {told(base)[1]}, right {told(base)[2]}')

print('\n1. What a voice is worth, by set: right of all, where it is sure and where it is a guess')
for name, rows in SETS.items():
    s = {how: [base[q][1][0] in r for q, r in rows if r and base[q][0] == how] for how in ('sure', 'doubt')}
    none = [q for q, r in rows if not r and base[q][0] == 'sure']
    print(f'  {name:13} sure {sum(s["sure"]):3} of {len(s["sure"]):3}; a guess {sum(s["doubt"]):3} of {len(s["doubt"]):3}; no call is right and it is sure {len(none)} of {sum(not r for _, r in rows)}')
print('  by chance, on the sets of the figure:')
for lo, hi in ((.1, .3), (.3, .4), (.4, .5), (.5, .6), (.6, .7), (.7, .8), (.8, .9), (.9, 1.01)):
    some = [(base[q][2], base[q][1][0] in RIGHT[q]) for q in OF_FIGURE if base[q][0] in ('sure', 'doubt') and lo <= base[q][2] < hi]
    if some:
        print(f'    {lo:.1f} to {min(hi, 1):.1f}: {sum(r for _, r in some):3} of {len(some):3} right, mean chance {sum(c for c, _ in some) / len(some):.2f}')

print('\n2. Words that weigh less than nothing')
for n in (N, N // 2, 10):
    a = make(form(n))
    below = [w for w, k in a.known.items() if a.worth[k] < 0]
    print(f'  held at {n:3}: {len(below)}, {" ".join(sorted(below, key=lambda w: a.worth[a.known[w]])[:14])}')

print('\n3. The whole bench under a number that was fixed when it had half its calls, a tenth fewer, and ten')
for n in (N, round(N * .9), N // 2, 10):
    some = answers(make(form(n)), RIGHT)
    lost = sum(T._state(base[q], RIGHT[q])[0] and not T._state(some[q], RIGHT[q])[0] for q in RIGHT)
    print(f'  held at {n:3}: first right {told(some)[0]}, lost {lost}, sure {told(some)[1]}, right {told(some)[2]}, another voice {sum(some[q][0] != base[q][0] for q in RIGHT)}')

print('\n4. True calls taken away by chance. For each form, against its own answers with all calls: [another voice, another first name, sure and wrong that was not, lost]')
forms = {'today': today, f'held at {N}': form(N), 'held at 10': form(10)}
full = {k: answers(make(m), RIGHT) for k, m in forms.items()}
names = [c[0] for c in CARDS]
for many in (10, 20, 40, len(names) // 2):
    sums, asked = {k: [0] * 4 for k in forms}, 0
    each = {k: [] for k in forms}
    for seed in range(DRAWS):
        gone = frozenset(random.Random(1000 * many + seed).sample(names, many))
        left = [q for q in RIGHT if not gone & {*RIGHT[q], *base[q][1]}]
        asked += len(left)
        for k, m in forms.items():
            now, was = answers(make(m, gone), left), full[k]
            wrong = lambda a, q: a[0] == 'sure' and a[1][0] not in RIGHT[q]
            row = [sum(now[q][0] != was[q][0] for q in left), sum(now[q][1][:1] != was[q][1][:1] for q in left),
                   sum(wrong(now[q], q) and not wrong(was[q], q) for q in left),
                   sum(T._state(was[q], RIGHT[q])[0] and not T._state(now[q], RIGHT[q])[0] for q in left)]
            sums[k] = [a + b for a, b in zip(sums[k], row)]
            each[k].append(row[0])
    print(f'  {many:3} taken, {asked} asked in {DRAWS} draws')
    for k in forms:
        print(f'      {k:12} {sums[k]}   voices by draw {each[k]}')

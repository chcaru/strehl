"""Which sure and wrong answers does a tree have, and what tips one: a lane's words, or any words in their number?

    python cliff.py MAIN APART SHELF JOINED        four unpacked trees. JOINED has both lanes, the others what their name says

The control lays nonsense in place of the shelf lane's lines: as many, as long, of words that nobody asks for. Nothing is written.
"""
import importlib, os, pathlib, random, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
folders = dict(zip(('main', 'apart', 'shelf', 'joined'), sys.argv[1:5]))
sys.path.insert(0, folders['joined'] + '/scripts')
T = importlib.import_module('bench.taken')
sets = T.kept(folders['main']); right = {q: r for rows in sets.values() for q, r in rows}
measured = [q for name, rows in sets.items() if name.startswith(('build', 'held')) for q, r in rows if r]
tree = {n: T.Tree(f, list(right)) for n, f in folders.items()}
wrong = {}
for n, t in tree.items():
    some = dict(zip(right, t.answers)); a, b = T.figure(sets, some)
    wrong[n] = {q for q in measured if some[q][0] == 'sure' and some[q][1][0] not in right[q]}
    print(f'{n}: {a} of {b}, {a / b:.3f}; first names right {sum(T._state(some[q], r)[0] for q, r in right.items())}')
tipped = sorted(wrong['joined'] ^ wrong['main'])
def say(asker, q):
    how, _, calls = T.read(asker.ask(q)); return f'{calls[0][1]} {calls[0][0]:.5f} {how}; ' + ' '.join(f'{c} {dict((b, a) for a, b in calls).get(c, 0):.3f}' for c in right[q])
for q in tipped:
    print(f'\n"{q}", right: {right[q]}, in', [n for n, w in sorted(sets.items()) if q in dict(w)])
    for n, t in tree.items(): print(f'  {n:7} {say(T.Asked(t.cards, t.asked, t.same), q)}')
L = T.Lines(tree['apart'], tree['joined'])
print('\nthe shelf lane beside the other:', [(k, n, w[:60]) for k, n, w in L.all])
def nonsense(line, rng): return ' '.join(''.join(rng.choice('bdfgklmnprstvz') + rng.choice('aeiou') for _ in range(rng.randint(2, 3))) for _ in line.split())
for q in tipped:
    print(f'\n"{q}"')
    print('  joined without all of it:', say(L.without(L.all), q))
    for kind in dict.fromkeys(k for k, _, _ in L.all): print(f'  without its lines of kind {kind}:', say(L.without([l for l in L.all if l[0] == kind]), q))
    for l in L.all if '--each' in sys.argv else (): print(f'  without {l[0]}, {l[1]}, "{l[2][:50]}":', say(L.without([l]), q))
    for seed in range(5):
        rng = random.Random(seed); own = [l for l in L.all if l[0] in ('way', 'phrase')]
        print(f'  its {len(own)} lines as nonsense, seed {seed}:', say(L._make((), {l: nonsense(l[2], rng) for l in own}), q))
        back = frozenset(l for l in L.all if l[0].startswith('gone'))
        print('    and what it took off its pages put back:', say(T.Asked(*L._texts(back, {l: nonsense(l[2], random.Random(seed)) for l in own})), q))
    a = tree['apart']
    for n in (0, 1, 2, 4, 8):
        rng = random.Random(9); more = [(f'zz{k}', ', '.join(nonsense('one two three four', rng) for _ in range(12)), nonsense('a ' * 20, rng)) for k in range(n)]
        print(f'  the tree before, and {n} calls of nonsense:', say(T.Asked([*a.cards, *more], a.asked, a.same), q))

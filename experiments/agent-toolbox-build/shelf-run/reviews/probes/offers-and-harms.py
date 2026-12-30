"""Every offer over the kept questions, read as one line: does it name a harm where the tool did harm, and what is held back?

    python offers-and-harms.py TREE        TREE: a checkout, or a copy where every program is signed

"carried off" below is what the reviewer saw in native px in the runs of places.py, and not what a card says.
"""
import collections, contextlib, importlib, io, os, pathlib, sys
if os.environ.get('MEMGUARD'):
    sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2.5)
sys.dont_write_bytecode = True
tree = pathlib.Path(sys.argv[1]).resolve(); sys.path.insert(0, str(tree / 'scripts')); importlib.import_module('bench'); S = sys.modules['bench.shelf']
os.environ.pop('BENCH_SHELF', None)
asked = [r.strip() for r in (tree / 'scripts/bench/asked.txt').read_text('utf-8').splitlines() if r.strip() and r.strip()[0] not in '#[']
SEEN = {'roll-off': 'flat white plates with borders', 'dust-list': 'near-black specks and a smear on a vein', 'glint-ring': 'straight pale seams one px wide',
        'focus-chosen': 'a wrong shot chosen, all drawing lost', 'outline': 'it cut hairs, a rim of ground', 'haze': 'false green patches', 'soft-floor': 'a faint hem',
        'things-tree': 'it took the eye', 'like-these': 'dust and hairs not told apart', 'pure': 'the sheen went dull'}
n, bare, sample, held = collections.Counter(), collections.Counter(), {}, collections.Counter()
for q in asked:
    with contextlib.redirect_stdout(io.StringIO()) as out: S.shelf(q)
    for r in out.getvalue().splitlines():
        if ') loads it' in r:
            t = r.split("use('", 1)[1].split("'", 1)[0]; n[t] += 1; sample.setdefault(t, r.strip())
            bare[t] += not any(w in r for w in ('It harmed', 'harmed:', 'spoiled'))
        if 'NOT OFFERED' in r: held[r.strip()[:150]] += 1
for t, k in n.most_common(): print(f'{t}: offered {k} times, {bare[t]} without any harm named; seen by the reviewer: {SEEN.get(t, "-")}\n    {sample[t][:330]}')
print('held back:'); [print('   ', k, r) for r, k in held.most_common(12)]
for e in S.cards().values():
    if e.kind == 'tool' and getattr(e, 'spoiled', None): print('spoiled by its card:', e.name, '| rows:', [r.get('result') for r in e.card.get('uses', [])])

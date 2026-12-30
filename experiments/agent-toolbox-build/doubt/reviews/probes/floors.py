"""Do the floors under the kept sets hold when the bench grows, and fall when the search is broken? The reader's own.

    python floors.py TREE [MORE_ASKED.txt ...]      MORE_ASKED: the asked.txt of other lanes, whose new ways are laid in

Nothing is written. No program, no card.
"""
import pathlib
import random
import re
import sys
source = pathlib.Path(__file__).with_name('frozen.py').read_text(encoding='utf-8').split('today = form()')[0]
given, sys.argv = sys.argv[2:], sys.argv[:2]
exec(compile(source, 'frozen.py', 'exec'))
import numpy as np  # noqa: E402
test = (TREE / 'scripts/test-help.py').read_text(encoding='utf-8')
FLOOR = eval(re.search(r'FLOOR = (\{.*?\})', test, re.S).group(1))
A = form()


def count(ask):
    """{set: (among three, told)} and (first, among three, sure and right) of the set that was sealed, and what falls under a floor"""
    out, sealed, sure = {}, [0, 0, 0], [0, 0]
    for name, rows in SETS.items():
        led = told = 0
        for q, right in rows:
            how, _, calls = T.read(ask(q))
            names, none = [n for _, n in calls[:3]], how in ('nothing', 'outside')
            led += bool(right) and not none and bool(set(names) & set(right))
            told += not right and none
            if right and name.startswith('held-3'):
                ok = not none and names[:1] != [] and names[0] in right
                sealed = [sealed[0] + ok, sealed[1] + (not none and bool(set(names) & set(right))), sealed[2] + (ok and how == 'sure')]
            if right and how == 'sure' and name.startswith(('build', 'held')):
                sure = [sure[0] + (names[0] in right), sure[1] + 1]
        out[name] = led, told
    under = [n for n, (a, b) in out.items() if a < FLOOR[n][0] or b < FLOOR[n][1]] + [w for w, a, b in zip(('first', 'three', 'sure'), sealed, (96, 114, 69)) if a < b]
    under += ['.82'] if sure[1] and sure[0] / sure[1] <= .82 else []
    return out, sealed, sure, under


def tell(what, ask):
    out, sealed, sure, under = count(ask)
    print(f'{what:34} sealed {sealed}; sure {sure[0]} of {sure[1]}; spare ' + ' '.join(f'{n}:{a - FLOOR[n][0]},{b - FLOOR[n][1]}' for n, (a, b) in out.items()) + f'; UNDER: {" ".join(under) or "none"}', flush=True)


def junk(n, seed=5):
    rng = random.Random(seed)
    word = lambda: ''.join(rng.choice('bdfgklmnprstvz') + rng.choice('aeiou') for _ in range(4))
    return [(f'zq{k}zq', ', '.join(' '.join(word() for _ in range(4)) for _ in range(12)), ' '.join(word() for _ in range(20))) for k in range(n)]


whole = A.Asked(CARDS, TEXT, SAME)
tell('as it is', whole.ask)
for n in (3, 8, 20, 50):
    tell(f'{n} calls of nonsense', A.Asked([*CARDS, *junk(n)], TEXT, SAME).ask)
mine = T._blocks(TEXT)
for f in given:
    for name, some in T._blocks(pathlib.Path(f).read_text(encoding='utf-8')).items():
        mine[name] = list(dict.fromkeys([*mine.get(name, []), *some]))
    tell(f'and the ways of {pathlib.Path(f).parts[-4]}', A.Asked(CARDS, '\n'.join(l for n, some in mine.items() for l in (f'[{n}]', *some)), SAME).ask)
print('\nBroken on purpose:')
for what, how in (('the pairs weigh nothing', {'pairs': 0}), ('the nearest ways weigh nothing', {'nearest': 0}), ('met weighs nothing', {'met': 0}), ('together weighs nothing', {'together': 0})):
    keep = dict(A.WEIGHTS)
    A.WEIGHTS.update(how)
    tell(what, whole.ask)
    A.WEIGHTS.update(keep)
tell('no word means another', A.Asked(CARDS, TEXT, '').ask)
tell('every fourth way of asking is gone', A.Asked(CARDS, '\n'.join(l for n, some in T._blocks(TEXT).items() for l in (f'[{n}]', *(w for k, w in enumerate(some) if k % 4 or w.startswith('say: ')))), SAME).ask)
tell('the pages alone', A.Asked(CARDS, '', SAME).ask)
tell('always sure', lambda q: [(1., n) if k == 0 else (0., n) for k, (_, n) in enumerate(whole.ask(q))])

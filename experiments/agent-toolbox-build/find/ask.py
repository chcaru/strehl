"""Ask the bench a set of questions and count. Needs no program and no card.

    python ask.py [--tree FOLDER] [--misses] [--was FILE] [--out FILE] SET ...

SET is build-set.txt, a held-out set, or `kept` for the questions that scripts/test-help.py keeps (PHRASES of THIS tree,
whatever tree is asked). --tree names the tree whose bench answers; without it, the one that this file lies in. --out writes
what was found, --was reads such a file and names each question that found its call there and does not now; those of luck.txt,
where the finding was luck or half a help, apart.

A question is FOUND if one of its right calls is among the first three that are named AND the answer does not say that
nothing fits; where it calls its names a guess it is found, and counted apart. A question with `none` is TOLD if the answer says that nothing fits, whatever it names under that.
`shelf:NAME` as a right answer is that tool on the shelf: it counts if the shelf's part of the answer shows it. A question
whose right answers are all of that kind is counted apart, for no call answers it.
"""
import os
os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
import argparse
import ast
import json
import pathlib
import re
import sys
import tempfile
import time

HERE = pathlib.Path(__file__).resolve().parent
OWN = HERE.parents[2]
NAMED = re.compile(r'^  (\w+) \((?:a call|a page|not built yet|for a photograph with a history|what cannot[^)]*)\):', re.M)
NOTHING = ('Nothing here fits', 'No call fits')
GUESS = 'but this is a guess'


def kept():
    tree = ast.parse((OWN / 'scripts/test-help.py').read_text(encoding='utf-8'))
    sets = ast.literal_eval(next(n.value for n in tree.body if isinstance(n, ast.Assign) and n.targets[0].id == 'PHRASES'))
    return [(q, c.split(), who) for who, wishes, _ in sets for q, c in wishes.items()] + [(q, [], who) for who, _, none in sets for q in none]


def read(name):
    if name == 'kept':
        return kept()
    rows = [[p.strip() for p in line.split(' | ')] for line in pathlib.Path(name).read_text(encoding='utf-8').splitlines()
            if line.strip() and line[0] != '#']
    return [(q, [] if calls == 'none' else calls.split(), ' '.join(rest)) for q, calls, *rest in rows]


def verdict(text, calls):
    """(kind, right, the first three names)"""
    names, says = NAMED.findall(text)[:3], text.startswith(NOTHING)
    if not calls:
        return 'none', says, names
    tools = [c[6:] for c in calls if c.startswith('shelf:')]
    shown = any(re.search(rf'^  (?:tool|study|finish) \| {re.escape(t)} \|', text, re.M) for t in tools)
    if len(tools) == len(calls):
        return 'shelf', shown, names
    return 'call', bool(set(names) & set(calls)) and not says or shown, names


def main():
    a = argparse.ArgumentParser()
    a.add_argument('sets', nargs='+'), a.add_argument('--tree', type=pathlib.Path, default=OWN), a.add_argument('--misses', action='store_true')
    a.add_argument('--was', type=pathlib.Path), a.add_argument('--out', type=pathlib.Path)
    a = a.parse_args()
    sys.path.insert(0, str(a.tree / 'scripts'))
    found, slow = {}, []
    was = json.loads(a.was.read_text('utf-8')) if a.was else {}
    with tempfile.TemporaryDirectory() as t:
        os.environ['BENCH_STORE'] = t
        os.environ.pop('BENCH_SHELF', None)
        import bench
        H = sys.modules['bench.help']
        assert pathlib.Path(H.__file__).is_relative_to(a.tree.resolve()), H.__file__
        for name in a.sets:
            count, wrong = {'call': [0, 0], 'none': [0, 0], 'shelf': [0, 0]}, 0
            guess = {True: 0, False: 0}
            for q, calls, _ in read(name):
                began = time.perf_counter()
                text = H.search(q)
                slow.append(time.perf_counter() - began)
                kind, right, names = verdict(text, calls)
                count[kind][0] += right
                count[kind][1] += 1
                guess[bool(right)] += GUESS in ' '.join(text.split()) and kind != 'shelf'
                wrong += kind == 'call' and not right and not text.startswith(NOTHING)
                found[q] = bool(right)
                if a.misses and not right:
                    says = 'says nothing fits; ' if text.startswith(NOTHING) else ''
                    print(f'  {"MISSED" if calls else "CLAIMED"}: {q} -> {says}{" ".join(names) or "-"}   (wanted {" ".join(calls) or "none"})')
            c, n, s = count['call'], count['none'], count['shelf']
            print(f'{pathlib.Path(name).name}: call among three {c[0]} of {c[1]}' + (f' ({100 * c[0] / c[1]:.0f} %)' if c[1] else '')
                  + f'; a wrong call named {wrong}; nothing fits, told {n[0]} of {n[1]}'
                  + (f' ({100 * n[0] / n[1]:.0f} %)' if n[1] else '') + (f'; by the shelf alone {s[0]} of {s[1]}' if s[1] else '')
                  + f'; called a guess: {guess[True]} that were right and {guess[False]} that were not')
    if was:
        lost = [q for q, ok in found.items() if was.get(q) and not ok]
        luck = dict(line.split(' | ')[:2] for line in (HERE / 'luck.txt').read_text(encoding='utf-8').splitlines() if line and line[0] != '#')
        for kind in ('luck', 'half'):
            some = [q for q in lost if luck.get(q) == kind]
            print(f'found before by {kind} and not now: {len(some)}', *some, sep='\n  ')
        lost = [q for q in lost if q not in luck]
        print(f'lost since {a.was.name}: {len(lost)} of {sum(was.get(q, False) for q in found)}', *lost, sep='\n  ')
    if a.out:
        a.out.write_text(json.dumps(found, indent=0, ensure_ascii=False), 'utf-8')
    slow.sort()
    print(f'a search took {1000 * slow[len(slow) // 2]:.0f} ms in the middle, {1000 * slow[-1]:.0f} ms at most')


main()

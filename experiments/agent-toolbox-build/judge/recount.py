"""Line d: the published counts of two reviews, given again by `judge`'s own counting from their committed keys and answers.
    python -B experiments/agent-toolbox-build/judge/recount.py        from the folder of the repository"""
import collections
import json
import pathlib
import re
import sys

R = pathlib.Path(__file__).resolve().parents[3]
sys.path.insert(0, str(R / 'scripts'))
import bench                                                                    # noqa: E402,F401

count = sys.modules['bench.judge'].count
Q = R / 'experiments/quality-fixes-2026-12-18'
SAID = {'A': 'A', 'B': 'B', '-': 'alike'}


def second():
    """The second beetle: key, answers and the places that were alike by numbers are all committed."""
    f = Q / 'qf-second'
    key, answers, dropped = (json.loads((f / n).read_text('utf-8')) for n in ('key.json', 'answers.json', 'by-numbers.json'))
    said = {int(n): SAID[a[0]] for n, a in answers.items()}
    kind = lambda k: 'largest' if k in ('light', 'fine') else 'by lot' if k == 'lot' else k
    pairs = collections.defaultdict(list)
    first = {(q['c'], *sorted(q['pair']), q['x'], q['y']): q['n'] for q in key if q['check'] == ''}
    for q in key:
        new = q['pair'][1]
        row = {'n': q['n'], 'kind': kind(q['kind']), 'check': {'same': 'twin', 'blur': 'blurred', 'light': 'planted'}.get(q['check'], q['check']),
               'a': int(q['two'][0] == new), 'false': 'AB'[q['side']] if q.get('side') is not None else ''}
        if row['check'] == 'again':
            row['of'] = first[(q['c'], *sorted(q['pair']), q['x'], q['y'])]
        pairs[q['c'], *q['pair']].append(row)
    for q in dropped:
        pairs[q['c'], *q['pair']].append({'n': None, 'kind': kind(q['kind']), 'check': '', 'a': 0})
    every = [q for rows in pairs.values() for q in rows]
    return pairs, said, every


def published(file):
    """The review's own table: the last lines of its blind-tell.txt."""
    out = {}
    for line in file.read_text('utf-8').splitlines():
        m = re.match(r"(harsh|crossed) (\S+)/(\S+) (.+?) (\{.*\})$", line)
        if m:
            t = json.loads(m[5].replace("'", '"'))
            out[(m[1], m[2], m[3]), {'lot': 'by lot'}.get(m[4], m[4])] = [t[k] for k in ('nearer', 'alike', 'farther', 'numbers')]
    return out


def scarab():
    """The scarab's third cure. Its key is NOT committed, only `blind-tell.txt`, which names who was nearer on each cell. So the sides cannot be
    checked: the new one is written here as A, and the review's own word is turned back into an answer."""
    f = Q / 'reviews/qf-pitcard/scarab3'
    pairs, said, words = collections.defaultdict(list), {}, []
    for line in (f / 'blind-tell.txt').read_text('utf-8').splitlines():
        m = re.match(r'\s*(\d+) (\S+)/(\S+) (\d+),(\d+) (.+?) +(?:ground|scarab|faults) shot \d+: (\S+) +(.*)$', line)
        if m:
            n, old, new, x, y, kind, who, why = int(m[1]), m[2], m[3], int(m[4]), int(m[5]), m[6].strip(), m[7], m[8]
            check = {'again': 'again', 'same': 'twin'}.get(kind, '')
            pairs[old, new].append({'n': n, 'kind': {'lot': 'by lot'}.get(kind, kind), 'check': check, 'a': 1, 'x': x, 'y': y})
            said[n] = 'alike' if who == 'alike' else 'A' if who == new else 'B'
            words.append((who == 'alike', why.strip()))
    for (old, new), rows in pairs.items():
        for q in rows:
            if q['check'] == 'again':
                q['of'] = next(p['n'] for p in rows if not p['check'] and (p['x'], p['y']) == (q['x'], q['y']))
    answers = json.loads((f / 'answers.json').read_text('utf-8'))
    same = collections.Counter(words) == collections.Counter((a == '-', w.strip()) for a, w in answers.values())
    return pairs, said, same


if __name__ == '__main__':
    pairs, said, every = second()
    want, bad = published(Q / 'qf-second/blind-tell.txt'), 0
    print('THE SECOND BEETLE: nearer, alike, farther, alike by numbers')
    for p, rows in sorted(pairs.items()):
        table, _, _ = count(rows, said)
        for kind, got in sorted(table.items()):
            ok = want.pop((p, kind), None) == got
            bad += not ok
            print(f'  {" ".join(p):<28} {kind:<10} {got} {"as published" if ok else "NOT AS PUBLISHED"}')
    _, checks, passed = count(every, said)
    print('  checks', checks, 'passed' if passed else 'REFUSED', '| published rows that were not met:', len(want))
    rows = pairs['harsh', 'unset', 'cure']
    two = [q['n'] for q in rows if not q['check'] and q['n'] and said[q['n']] != 'alike'][:2]
    turned = [q | {'a': 1 - q['a']} if q['n'] in two else q for q in rows]
    print('  must fail, two sides changed in the key:', 'other counts' if count(turned, said)[0] != count(rows, said)[0] else 'THE SAME COUNTS')
    pairs, said, same = scarab()
    print('THE SCARAB, THIRD CURE (from blind-tell.txt: the key is not committed)')
    for p, rows in sorted(pairs.items()):
        table, checks, _ = count(rows, said)
        whole = [sum(v[k] for v in table.values()) for k in range(4)]
        print(f'  {"/".join(p):<8} {table} all {whole} checks {checks}')
        bad += {('C', 'K3'): [24, 4, 0, 0], ('K2', 'K3'): [16, 12, 0, 0]}.get(p, whole) != whole
    print('  the committed answers hold the same words, as often alike:', same)
    bad += len(want) + (not same)
    print('ALL AS PUBLISHED' if not bad else f'{bad} NOT AS PUBLISHED')
    sys.exit(bool(bad))

"""How far does the chance of each kept question move when calls of nonsense are added, 0 to 50?

    python drift.py [--each]            DOUBT_TREE names another tree whose search is asked
"""
from common import A, LINES, calls, cards, kept, nonsense, voice, T
import sys

right, sets = kept()
base = cards()
first = A.Asked(base)
inside = lambda q, v: 'sure' if v[0] == 'sure' and right[q] and v[1] in right[q] else 'wrong' if v[0] == 'sure' and right[q] else v[0]
was = {q: voice(first.ask(q)) for q in right}
judged = [q for n, qs in sets.items() if n.startswith(('build', 'held')) for q in qs if right[q]]
print(f'{len(first.names)} names; {len(right)} kept questions; sure and right {sum(inside(q, was[q]) == "sure" for q in judged)}, sure and wrong {sum(inside(q, was[q]) == "wrong" for q in judged)}')


def near(v):
    """The lines that lie within .1 of what decides: the best call for SURE and ENOUGH, and EVEN_SO where it is told to lie outside; all that is outside for OUTSIDE."""
    how, _, call, out = v
    return [n for n, x in LINES.items() if abs((out if n == 'OUTSIDE' else call) - x) < .1 and (n != 'EVEN_SO' or how == 'outside')]


steps = (0, 1, 2, 5, 10, 20, 30, 40, 50) if '--each' not in sys.argv else range(51)
rows = {q: {} for q in right}
for seed in (1, 2, 3):
    more = calls(nonsense(first, right, seed), 50)
    for n in steps:
        asker = A.Asked([*base, *more[:n]])
        for q in right:
            rows[q][seed, n] = voice(asker.ask(q))
change = {q: [k for k, v in r.items() if v[:2] != was[q][:2]] for q, r in rows.items()}
most = max(abs(v[k] - was[q][k]) for q, r in rows.items() for v in r.values() for k in (2, 3))
print(f'the furthest that a chance moves: {most:.2e}; another verdict or first name for {sum(map(bool, change.values()))} questions')
up = sum(rows[q][1, 50][2] > was[q][2] + 1e-9 for q in right); down = sum(rows[q][1, 50][2] < was[q][2] - 1e-9 for q in right)
print(f'the best call after 50: likelier for {up}, less likely for {down}')
for line in LINES:
    some = [q for q in right if line in near(was[q])]
    k = 3 if line == 'OUTSIDE' else 2
    end = {q: sum(rows[q][s, 50][k] for s in (1, 2, 3)) / 3 - was[q][k] for q in some}
    print(f'\n{line} {LINES[line]}: {len(some)} questions lie within .1; {sum(e > 1e-6 for e in end.values())} go up, {sum(e < -1e-6 for e in end.values())} down; {sum(bool(change[q]) for q in some)} change their voice or name')
    for q in sorted(some, key=lambda q: -abs(end[q])) if '-v' in sys.argv else ():
        at = min((n for s, n in change[q]), default=None)
        print(f'  {was[q][k]:.4f} ' + ' '.join(f'{rows[q][1, n][k]:.4f}' for n in (1, 5, 10, 20, 50)) + f'  {was[q][0]:7} {was[q][1]:14} {"" if at is None else f"turns at {at}"}  "{q}" ({" ".join(right[q]) or "none"})')
print('\nVoices that turn:')
for q, some in change.items():
    if some:
        n = min(n for _, n in some); v = next(rows[q][s, n] for s, m in some if m == n)
        print(f'  from {n}: {was[q][0]} {was[q][1]} {was[q][2]:.3f} -> {v[0]} {v[1]} {v[2]:.3f}  "{q}" ({" ".join(right[q]) or "none"})')

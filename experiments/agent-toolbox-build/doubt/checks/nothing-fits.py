"""What no call does: which kept questions of that kind are led to a call all the same, and what other values of OUTSIDE and ENOUGH would do.

    python nothing-fits.py

It changes nothing and nothing is fitted. The build set is left out.
"""
from common import A, ROOT, T, cards

asker = A.Asked(cards())
rows = []                       # is it of the set that was sealed, its right calls, the chance that it lies outside, that of the best call, the answer, is it right, the question
for name, kept in T.kept(ROOT).items():
    if name.startswith('build'):
        continue
    for q, right in kept:
        found = asker.ask(q)
        out = sum(s for s, n in found if n.startswith(T.OUTSIDE_IS))
        call = max((s for s, n in found if not n.startswith(T.OUTSIDE_IS)), default=0)
        answer = T._answer(asker, q)
        rows.append((name.startswith('held-3'), right, out, call, answer[0], T._state(answer, right)[0], q))

print('Of the set that was sealed, led to a call though none does it: the chance that it lies outside, that of the best call')
for sealed, right, out, call, how, ok, q in rows:
    if sealed and not right and not ok:
        print(f'  {out:.2f} {call:.2f} {how:5} {q}')
for sealed in (True, False):
    none, calls = ([r for r in rows if r[0] == sealed and bool(r[1]) == has] for has in (False, True))
    print(f'{"the set that was sealed" if sealed else "the older sets"}: {len(none)} for none, {len(calls)} for a call')
    for outside, enough in ((.3, .1), (.2, .1), (.15, .1), (.1, .1), (.3, .15), (.3, .2), (.3, .3)):
        told = [sum(r[2] >= outside and r[2] > r[3] or r[3] < enough for r in some) for some in (none, calls)]
        print(f'  OUTSIDE {outside:g}, ENOUGH {enough:g}: rightly told that nothing fits {told[0]}, a question for a call sent away {told[1]}')

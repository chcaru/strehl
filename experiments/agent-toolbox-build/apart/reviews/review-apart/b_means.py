"""What "a real undo" is: pile two with its exposure off, against the same photograph on which that step was never done, all others done by the same calls."""
from common import *
from bench import compose

ref = WORK / 'ref'
for pile, k in (('two', 3), ('two', 1), ('one', 1)):
    never = copy(pages.done(pile, ref, k - 1))
    with pages.at(never):
        for step in pages.PILES[pile][k:]:
            quiet(step, quiet(pages.opened)[0])
    with pages.at(copy(pages.done(pile, ref))):
        S = quiet(pages.opened)[0]
        c = quiet(lambda: compose(S, 'p', S.steps()))[0]
        name = next(q.name for q in S.steps().sheets if k in (q.ns or ()))
        quiet(c.pane, name, None)
        a = quiet(c.picture)[0]
        d = off(a, export(never))
        print(f'pile {pile}, {name!r} off, against never done: (dots that differ, most codes of 65,535) {d}, of {a.shape[0] * a.shape[1]}')
        print('   the page says:', [l.strip()[:260] for l in repr(c).splitlines() if 'before' in l and 'off' in l or 'would' in l or 'still show' in l])

"""Another photograph's step laid on this one's page, by every road there is; and a page saved before."""
from common import *
from bench import compose, stack
from bench.history import record

s = copy(pages.done('one', WORK / 'ref'))
with pages.at(s):
    S = quiet(pages.opened)[0]
    T = quiet(stack, 'made', author=pages.AGENT)[0]
    for v in (-.9, .4, .7):
        quiet(record, T, {'exposure': v}, name=f'theirs {v}')
    U = quiet(stack, 'made', author=pages.AGENT)[0]
    mine, theirs = quiet(S.steps)[0], quiet(T.steps)[0]
    print([(q.n, q.name) for q in mine], [(q.n, q.name) for q in theirs])
    c = quiet(lambda: compose(S, 'p', mine))[0]
    a = quiet(c.picture)[0]
    tried('a Step of the other', lambda: c.pane('x', theirs[0]))
    tried('a sheet of the other', lambda: c.pane('x', theirs.sheets[1]))
    tried('its lowest sheet', lambda: c.pane('x', theirs.sheets[0]))
    tried('all of them, the same page', lambda: compose(S, 'p', theirs))
    tried('all of them, a new page', lambda: compose(S, 'q', theirs))
    print('  is there a page q with sheets:', [n for n in quiet(lambda: compose(S, 'q'))[0]._read()['panes']])
    tried('in a pen', lambda: c.pane('x', lambda g: g.picture(theirs[0], (5, 5, 20, 20))))
    print('  the page is as it was:', off(a, quiet(c.picture)[0]))
    d = quiet(lambda: compose(T, 'r'))[0]
    tried('the same photograph, opened twice', lambda: d.pane('x', U.steps()[1]))
    got = d._read()['panes'].get('x')
    print('  laid as', got and got['code'].get('of', {}).get('ns') if got else None, 'wanted', [U.steps()[1].n])

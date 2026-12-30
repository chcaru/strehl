"""Steps called as the page calls its own layers, or as a pane that is there."""
from common import *
from bench import compose
from bench.history import record
for name in ('frames', 'the page itself', 'threads and names', 'before the steps', 'title', ' '):
    s = copy(pages.done('one', WORK / 'ref', 0))
    with pages.at(s):
        S = quiet(pages.opened)[0]
        c = quiet(lambda: compose(S, 'p'))[0]
        quiet(c.pane, 'title', 'my own title', box=(5, 5))
        tried(f'a step called {name!r}: recorded', lambda: record(S, {'exposure': -.3}, name=name))
        tried('   laid', lambda: str(list(compose(S, 'p', S.steps())._read()['panes'])))
        print('     title is now', compose(S, 'p')._read()['panes']['title']['code']['kind'])

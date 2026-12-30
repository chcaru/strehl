"""A page on which a step is off, and only then something comes in the way of a real undo. Can the page still be opened, seen, and put right?"""
from common import *
from bench import compose, develop
from bench.history import _place, record, undo

for way in ('a hold of the person', 'a step of the person that rests on it', 'the history can no longer be read'):
    print(way)
    s = copy(pages.done('one', WORK / 'ref'))
    with pages.at(s):
        S = quiet(pages.opened)[0]
        c = quiet(lambda: compose(S, 'p', S.steps()))[0]
        quiet(c.pane, 'calm skin', None)
        before = quiet(c.picture)[0]
        if way.startswith('a hold'):
            quiet(pages.person, S, 'hold', place=_place(S, (300, 620, 20, 20)), name='the skin')
        elif way.startswith('a step'):
            now = pages.person(S, 'begin')['settings']
            now['layers'] = [q | {'strength': .5} if q['name'] == 'calm skin' else q for q in now['layers']]
            tried('the person changes that layer', lambda: pages.person(S, 'step', settings=now))
        else:
            for name in ('master.strehl-history.jsonl', 'master.strehl-history.spare.jsonl'):
                f = s / 'made-with-settings' / name
                lines = f.read_bytes().splitlines(keepends=True)
                f.write_bytes(b''.join([*lines[:2], lines[2][:50] + b'\n', *lines[3:]]))
        S = quiet(pages.opened)[0]
        tried('compose(S, page)', lambda: compose(S, 'p'))
        tried('compose(S, page, S.steps())', lambda: compose(S, 'p', S.steps()))
        c._told = None
        tried('the old c: its picture', lambda: off(c.picture(), before))
        tried('the old c: c on the screen', lambda: repr(c)[:80])
        tried('the old c: the step on again', lambda: c.pane('calm skin', S.steps()[1]))
        tried('the old c: a title', lambda: c.pane('title', 'words', box=(5, 5)))
        tried('the old c: c.apart = 1', lambda: setattr(c, 'apart', 1))

print('two steps off, a hold in the way of both')
s = copy(pages.done('one', WORK / 'ref'))
with pages.at(s):
    S = quiet(pages.opened)[0]
    c = quiet(lambda: compose(S, 'p', S.steps()))[0]
    for n in ('calm skin', 'dim spot'):
        quiet(c.pane, n, None)
    for i, place in enumerate(((300, 620, 20, 20), (440, 320, 20, 20))):
        quiet(pages.person, S, 'hold', place=_place(S, place), name=f'held {i}')
    S = quiet(pages.opened)[0]
    rows = S.steps()
    tried('compose(S, page, S.steps())', lambda: compose(S, 'p', S.steps()))
    tried('the first on again', lambda: c.pane('calm skin', rows[1]))
    tried('the second on again', lambda: c.pane('dim spot', rows[2]))

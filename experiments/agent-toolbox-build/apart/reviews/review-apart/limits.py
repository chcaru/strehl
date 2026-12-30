"""A limit that its person sets on a healthy history: what the photograph still offers, and what a page of its steps says. Smallest cases of what fuzz.py found."""
from common import *
from bench import compose, history as h, stack, steps
import subprocess as sp


def person(S, what, **ask):
    run = sp.run([str(h._program()), '--person'], input=json.dumps({'call': what, 'edits': h._edits(S)} | ask), capture_output=True, text=True, encoding='utf-8')
    got = json.loads(run.stdout)
    if 'refused' in got:
        raise h.Refused(got['refused'])
    return got


opened = lambda who='night agent': quiet(stack, 'made with settings', author=who)[0]
region = {'id': 'r', 'name': 'r', 'note': '', 'feather': .2, 'enabled': True, 'adjustments': {'exposure': .4}, 'shape': {'kind': 'ellipse', 'center': [.5, .5], 'radius': [.1, .1]}}
top = lambda S: h.record(S, {'exposure': -.3}, name='deeper')
contrast = lambda S: h.record(S, {'contrast': 8.}, name='harder')
reg = lambda S: h.record(S, {'regions': [region]}, name='region')
lim = lambda place=None, only='toned': lambda S: person(S, 'limit', only=only, **({'place': h._place(S, place)} if place else {}))
hold = lambda S: person(S, 'hold', place=h._place(S, (100, 100, 60, 60)))
last = lambda S: person(S, 'undo', number=max(r.n for r in h.Kept.history(S) if r.act == 'limit'))


def theirs(S):
    f = pathlib.Path(h._edits(S))
    full = json.loads(f.read_text('utf-8'))
    full['global']['whites'] = 4.0
    f.write_text(json.dumps(full), 'utf-8')
    quiet(h.Kept.history, S)


PART = (0, 0, 300, 400)
for what, does in {'a step, then a limit on all': (top, lim()), 'a step, then a limit in a part': (top, lim(PART)), 'the limit, then a step': (lim(), top), 'the limit in a part, then a step': (lim(PART), top),
                   'step, limit, its person takes the limit back': (top, lim(), last), 'step, limit in a part, taken back': (top, lim(PART), last), 'step, limit, taken back, step': (top, lim(), last, contrast),
                   'two steps, a limit': (top, contrast, lim()), 'a limit of chosen only, after a step': (top, lim(None, 'chosen')), 'a region, then a limit in a part': (reg, lim(PART)),
                   'hold, limit, step': (hold, lim(), top), 'step, hold, limit': (top, hold, lim()), 'step, limit, hold': (top, lim(), hold), 'only a limit': (lim(),),
                   'STEP, HOLD, LIMIT OF CHOSEN ONLY': (top, hold, lim(None, 'chosen')), 'step, limit of chosen only, hold': (top, lim(None, 'chosen'), hold),
                   'two steps, the first beyond the limit by its place, hold': (reg, hold, lim(PART, 'chosen')),
                   'a step, then what another program wrote, then a hold': (top, theirs, hold), 'the same, undone by its person': (theirs, top, hold, lambda S: person(S, 'undo', number=2))}.items():
    s = copy(pages.done('one', WORK / 'ref', 0))
    with pages.at(s):
        for f in does:
            try:
                quiet(f, opened())
            except (h.Refused, ValueError) as why:
                print('   (not done:', str(why)[:110] + ')')
        S = opened()
        print(what, [(q.n, q.act, q.state) for q in h.Kept.history(S)])
        tried('   offered', lambda: str({k: v for k, v in quiet(h.offered, S)[0][0]['global'].items() if v}))
        tried('   S.steps()', lambda: [q.n for q in quiet(S.steps)[0]])
        tried('   the page', lambda: list(quiet(lambda: compose(S, 'p', S.steps()))[0]._read()['panes']))
        tried('   its picture', lambda: off(quiet(lambda: compose(S, 'p').picture())[0], export(copy(s))))

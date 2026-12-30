"""Line B and the first point of the author's list, on histories that nobody chose: for each step that is on, and for some pairs, what the page answers with it off
against the real undo on a copy. No picture is developed: the settings are compared, and a refusal against a refusal.
    fuzz.py SEED HOW_MANY [placed]      placed: a photograph without a settings file, whose copy is written anew (`_of_no_place`)."""
from common import *
import random
import shutil
from bench import history as h, stack, steps

seed, many, placed = int(sys.argv[1]), int(sys.argv[2]), len(sys.argv) > 3
r = random.Random(seed)
h._lit_ground = lambda *a: None                     # a develop, and no part of the question
NAME = 'made' if placed else 'made with settings'
opened = lambda who='night agent': quiet(stack, NAME, author=who)[0]


def person(S, what, **ask):
    run = subprocess.run([str(h._program()), '--person'], input=json.dumps({'call': what, 'edits': h._edits(S)} | ask), capture_output=True, text=True, encoding='utf-8')
    got = json.loads(run.stdout)
    if 'refused' in got:
        raise h.Refused(got['refused'])
    return got


def region(i):
    return {'id': f'r{i}', 'name': f'r{i}', 'note': '', 'feather': .2, 'enabled': True, 'adjustments': {'exposure': r.uniform(-1, 1)},
            'shape': {'kind': 'ellipse', 'center': [r.random(), r.random()], 'radius': [.1, .1]}}


def one(S):
    who = r.choice(['night agent', 'night agent', 'second agent'])
    T = opened(who)
    now = lambda: json.loads(json.dumps(h._stands(T)))
    slider = lambda: {r.choice(h.SLIDERS[:8]): round(r.uniform(-20, 20) / 10, 2)}
    what = r.choice(['slide', 'slide', 'theirs', 'layer', 'region', 'change', 'relief', 'heal', 'group', 'undo', 'their undo', 'hold', 'hold step', 'my hold', 'limit', 'keep', 'rule', 'file'])
    if what == 'slide':
        h.record(T, slider(), name=r.choice(['', 'a', 'b']))
    elif what == 'theirs':
        full = person(S, 'begin')['settings']
        full['global'] |= slider()
        person(S, 'step', settings=full)
    elif what == 'layer' and not placed:
        x, y = r.randrange(0, 500), r.randrange(0, 800)
        h.layer(T, np.full((40, 40, 3), r.random(), np.float32), at=(x, y), marks=r.choice([['toned'], ['drawn'], []]), after=r.choice([None, 'curve']), name='l')
    elif what == 'region':
        h.record(T, {'regions': [*now().get('regions', []), region(r.randrange(10 ** 6))]})
    elif what == 'change' and now().get('regions'):
        some = now()['regions']
        r.choice(some)['adjustments']['exposure'] = r.uniform(-1, 1)
        if r.random() < .5:
            h.record(T, {'regions': some})
        else:
            person(S, 'step', settings=person(S, 'begin')['settings'] | {'regions': some})
    elif what == 'relief':
        h.record(T, {'relief': round(r.random(), 2)})
    elif what == 'heal':
        h.record(T, {'heals': [*now().get('heals', []), {'center': [r.random(), r.random()], 'radius': [.02, .02], 'source_offset': [.05, 0.0]}][-4:]})
    elif what == 'group':
        with h.step('legs'):
            for _ in range(r.randrange(2, 4)):
                h.record(T, slider())
    elif what in ('undo', 'their undo', 'hold step'):
        rows = [q for q in h.Kept.history(S) if q.act in ('step', 'undo') and q.state in ('on', 'off')]
        if rows:
            n = r.choice(rows).n
            h.undo(T, step=n) if what == 'undo' else person(S, 'undo', number=n) if what == 'their undo' else person(S, 'hold', steps=[n])
    elif what == 'hold':
        person(S, 'hold', place=h._place(S, (r.randrange(500), r.randrange(800), 60, 60)))
    elif what == 'my hold':
        h.keep(opened('second agent'), hold=(r.randrange(500), r.randrange(800), 60, 60))
    elif what == 'limit' and r.random() < .5:
        person(S, 'limit', only=r.choice(['toned', 'chosen']), **({'place': h._place(S, (0, 0, 300, 400))} if r.random() < .5 else {}))
    elif what == 'keep':
        h.keep(T, f'v{r.randrange(10 ** 9)}')
    elif what == 'rule':
        h.record(T, None, kind='rule', what={'rule': 'x'}, marks=['chosen'])
    elif what == 'file' and not placed:             # another program writes the settings file
        f = pathlib.Path(h._edits(S))
        full = json.loads(f.read_text('utf-8'))
        full['global']['whites'] = round(r.uniform(-9, 9), 1)
        f.write_text(json.dumps(full), 'utf-8')


def bare(s):
    return {k: v for k, v in s.items() if k not in ('crop', 'plate')}


count = dict.fromkeys(('histories', 'asked', 'both the same', 'both refused in the same words', 'both refused in other words', 'ONLY THE PAGE REFUSES', 'ONLY UNDO REFUSES', 'OTHER SETTINGS', 'S.steps() refuses', 'S.steps() answers, the pile has no picture', 'A BROKEN'), 0)
base = store()
base.mkdir()
with pages.at(base):
    opened()
for i in range(many):
    s = store()
    shutil.copytree(base, s)
    with pages.at(s):
        S = opened()
        for _ in range(r.randrange(3, 12)):
            try:
                quiet(one, S)
            except (h.Refused, ValueError):
                pass
        S = opened()
        count['histories'] += 1
        try:
            its = quiet(S.steps)[0]
        except ValueError as why:
            count['S.steps() refuses'] += 1
            print('  S.steps() refuses:', str(why)[:200], '|', [(q.n, q.by, q.act, q.state) for q in h.Kept.history(S)][:12])
            continue
        if not h.Kept.history(S):
            continue
        try:
            whole = steps.settings(S)
        except LookupError as why:
            count['S.steps() answers, the pile has no picture'] += 1
            print('  NO PICTURE:', str(why)[:160], '|', [(q.n, q.by, q.act, q.state) for q in h.Kept.history(S)][:12])
            continue
        if bare(quiet(h.offered, opened())[0][0]) != whole:
            count['A BROKEN'] += 1
            print('  A: the pile is not what is offered', s.name)
        mine = [t for t in its.sheets if t.ns]
        some = [[t] for t in mine] + [r.sample(mine, 2) for _ in range(2) if len(mine) > 1]
        for off in some:
            ns = sorted({n for t in off for n in t.ns})
            count['asked'] += 1
            try:
                page = steps.settings(S, None, ns)
            except (h.Refused, LookupError) as why:
                page = str(why)
            t = store()
            shutil.copytree(s, t)
            if placed:                              # where it lies is part of its history: the real undo is done in the first, and the copy comes back
                s, t = t, s
            with pages.at(t):
                T = opened()
                try:
                    for n in reversed(ns):
                        quiet(h.undo, T, step=n)
                    real = bare(quiet(h.offered, opened())[0][0])
                except h.Refused as why:
                    real = str(why)
            shutil.rmtree(t, ignore_errors=True)
            if placed:
                s.rename(t)
                s = t
            key = ('both refused in the same words' if page.rstrip('.') == real.rstrip('.') else 'both refused in other words') if isinstance(page, str) and isinstance(real, str) else \
                'ONLY THE PAGE REFUSES' if isinstance(page, str) else 'ONLY UNDO REFUSES' if isinstance(real, str) else 'both the same' if page == real else 'OTHER SETTINGS'
            count[key] += 1
            if key.isupper() or 'other words' in key:
                print(f'  {key}: {s.name}, off {ns} of {[q.n for q in its]}: {str(page)[:230] if isinstance(page, str) else ""} | {str(real)[:230] if isinstance(real, str) else ""}'
                      + (str({k: (page.get(k), real.get(k)) for k in {*page, *real} if page.get(k) != real.get(k)})[:300] if key == 'OTHER SETTINGS' else ''))
    if i % 10 != 0:
        shutil.rmtree(s, ignore_errors=True)
print(seed, 'placed' if placed else '', count)

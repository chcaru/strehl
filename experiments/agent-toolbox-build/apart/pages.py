"""What the lines of this step are held against: four piles of steps on the made photograph, and six pages. Fixed before the first
page was made.

    python experiments/agent-toolbox-build/apart/pages.py <an empty folder> [the folder scripts/ of main]

makes the references of the four piles there and prints the numbers that stand below as COUNTED. With main's scripts named it runs on
main's bench alone. It uses nothing of the new code: the steps are really done, each on copies that stop there. A person's steps are
signed as a person's by this program, on the made photograph alone; the page's own code signs as nobody.

    python experiments/agent-toolbox-build/apart/pages.py --export <a store> <the file to write> [how] [a frame, as JSON] [the photograph] [its master, as JSON]

writes one export, in a process of its own, with the bench whose scripts/ APART_MAIN names, or with this tree's.

    python experiments/agent-toolbox-build/apart/pages.py --page <one of the six> <an empty folder> [mm that its pane is moved by]

draws one of the six pages with that same bench: its picture, its .png, .svg and .pdf, and each pane alone on black and on white.
"""
import contextlib
import json
import os
import pathlib
import shutil
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve()
if 'bench' not in sys.modules:
    _named = os.environ.get('APART_MAIN') or (sys.argv[2] if len(sys.argv) > 2 and sys.argv[1][:2] != '--' else None)
    sys.path.insert(0, _named if __name__ == '__main__' and _named else str(HERE.parents[3] / 'scripts'))
import numpy as np                                                                      # noqa: E402

AGENT, OTHER = 'night agent', 'second agent'


# ---- a photograph for each question ------------------------------------------------------------------------

@contextlib.contextmanager
def at(store):
    """The bench with a store of its own."""
    before = os.environ.get('BENCH_STORE')
    pathlib.Path(store).mkdir(parents=True, exist_ok=True)
    os.environ['BENCH_STORE'] = str(store)
    try:
        yield
    finally:
        os.environ.pop('BENCH_STORE') if before is None else os.environ.update(BENCH_STORE=before)


def opened(author=AGENT):
    from bench import stack
    return stack('made with settings', author=author)


def without_an_engine():
    """For the tests, where BENCH_PROGRAM names no strehl: whatever asks for a photograph's dots ends its test there, in plain words. Where
    a pane of it lies is read off the developed picture too. The other tests, and the other parts of a test, run."""
    if os.environ.get('BENCH_PROGRAM'):
        return
    import unittest
    import bench                                                                # noqa: F401

    def none(*given, **named):
        raise unittest.SkipTest(NO_ENGINE)
    sys.modules['bench.develop']._program = none


NO_ENGINE = 'NOT RUN: BENCH_PROGRAM names no strehl'


def copied(store, to):
    """The photograph's folder alone, in another store: no picture that somebody made of it goes along."""
    shutil.copytree(pathlib.Path(store) / 'made-with-settings', pathlib.Path(to) / 'made-with-settings')
    return to


def person(S, what, **ask):
    """The person's hand, on a made photograph, as the desktop has it."""
    from bench import history as h
    if S.name != 'made with settings':
        raise ValueError('a test signs for a person on the made photograph, and on no other')
    ask = {'call': what, 'edits': h._edits(S)} | ask
    run = subprocess.run([str(h._program()), '--person'], input=json.dumps(ask), capture_output=True, text=True, encoding='utf-8')
    got = json.loads(run.stdout)
    if 'refused' in got:
        raise h.Refused(got['refused'])
    return got


def slide(S, **sliders):
    now = person(S, 'begin')['settings']
    now['global'] |= sliders
    return person(S, 'step', settings=now)


# ---- the piles ---------------------------------------------------------------------------------------------

def _record(S, settings, name, why='', author=None):
    from bench.history import record
    record(opened(author) if author else S, settings, name=name, why=why)


def _layer(S, *a, **k):
    from bench.history import layer
    layer(S, *a, marks=['toned'], **k)


def soft(h, w):
    y, x = np.mgrid[:h, :w]
    return np.clip(1.4 - 1.4 * np.hypot((x - w / 2) / (w / 2), (y - h / 2) / (h / 2)), 0, 1).astype(np.float32)


def answer(S):
    """The history's own answer as a file: the settings of the photograph as it stands, within its person's limits."""
    import tempfile
    from bench.history import offered
    file = pathlib.Path(tempfile.mkdtemp(prefix='answer-', dir=pathlib.Path(os.environ['BENCH_STORE']))) / 'as-it-stands.json'
    file.write_text(json.dumps(offered(S)[0]), 'utf-8')
    return file


def shown(S, x, y, w, h):
    from bench import develop
    return develop(S, answer(S)).whole()[y:y + h, x:x + w] / 65535.


def heal(S):
    lx, ly, _, _ = S.lies((180, 430, 1, 1))
    W, H = S.lying
    _record(S, {'heals': [{'center': [(lx + .5) / W, (ly + .5) / H], 'radius': [20 / W, 20 / H], 'source_offset': [60 / W, 0.0]}]}, 'a pit')


def undone(S):
    from bench.history import undo
    undo(S, step='calm skin', why='not needed')


PILES = {
    'one': [
        lambda S: _record(S, {'exposure': -.3}, 'deeper', 'less light'),
        lambda S: _layer(S, S.light[600:680, 280:360] * .6, at=(280, 600), name='calm skin'),
        lambda S: _layer(S, shown(S, 420, 300, 60, 60) * .5, at=(420, 300), inside=soft(60, 60), after='curve', name='dim spot')],
    'two': [
        heal,
        lambda S: _layer(S, shown(S, 150, 560, 180, 120) * .7, at=(150, 560), after='curve', name='first shade'),
        lambda S: _record(S, {'exposure': -.3}, 'deeper'),
        lambda S: _record(S, {'relief': .8}, 'relief'),
        lambda S: _layer(S, S.light[600:700, 80:230] * .5, at=(80, 600), name='over the edge'),
        lambda S: _layer(S, lambda p: p.picture * .8, inside=(170, 640, 120, 100), after='curve', name='last shade')],
    'three': [
        lambda S: _record(S, {'exposure': -.3}, 'deeper'),
        lambda S: slide(S, contrast=20.0),
        lambda S: _layer(S, S.light[600:680, 280:360] * .6, at=(280, 600), name='calm skin'),
        lambda S: slide(S, exposure=.2),
        lambda S: _record(S, {'vibrance': 30}, 'more colour', author=OTHER)],
    'four': [
        lambda S: _record(S, {'exposure': -.3}, 'deeper'),
        lambda S: _layer(S, S.light[600:680, 280:360] * .6, at=(280, 600), name='calm skin'),
        lambda S: slide(S, contrast=20.0),
        undone]}
TYPED = {
    'one': {'sliders': {'exposure': -.3}, 'heals': 0, 'relief': 0, 'layers': ['calm skin', 'dim spot']},
    'two': {'sliders': {'exposure': -.3}, 'heals': 1, 'relief': .8, 'layers': ['first shade', 'over the edge', 'last shade']},
    'three': {'sliders': {'exposure': .2, 'contrast': 20.0, 'vibrance': 30.0}, 'heals': 0, 'relief': 0, 'layers': ['calm skin']},
    'four': {'sliders': {'exposure': -.3, 'contrast': 20.0}, 'heals': 0, 'relief': 0, 'layers': []}}
BOX = {'over the edge': (80, 600, 150, 100)}

# The sheets above the lowest: (the name, whose, the numbers of its lines), typed by hand.
SHEETS = {
    'one': [('deeper', AGENT, [1]), ('calm skin', AGENT, [2]), ('dim spot', AGENT, [3])],
    'two': [('a pit', AGENT, [1]), ('first shade', AGENT, [2]), ('deeper', AGENT, [3]), ('relief', AGENT, [4]), ('over the edge', AGENT, [5]),
            ('last shade', AGENT, [6])],
    'three': [('deeper', AGENT, [1]), ('step 2', 'the person', [2]), ('calm skin', AGENT, [3]), ('step 4', 'the person', [4]),
              ('more colour', OTHER, [5])],
    'four': [('deeper', AGENT, [1]), ('step 3', 'the person', [3])]}


def done(pile, folder, steps=None):
    """The photograph of a pile with its first `steps` steps, in a store of its own: its store. Made once."""
    many = len(PILES[pile]) if steps is None else steps
    store = pathlib.Path(folder) / f'{pile}-{many}'
    if not (store / 'made-with-settings').is_dir():
        part = store.with_name(store.name + '-part')
        shutil.rmtree(part, ignore_errors=True)
        if many:
            copied(done(pile, folder, many - 1), part)
        with at(part):
            S = opened()
            if many:
                PILES[pile][many - 1](S)
        copied(part, store)
        shutil.rmtree(part, ignore_errors=True)
    return store


def export(store, settings=None, name='export', S=None):
    """The export of the photograph as its history has it, a file, read back. Kept beside, so that it is made once. The store is one that
    no page sees."""
    import tifffile
    from bench import develop
    file = pathlib.Path(store) / f'{name}.tiff'
    if not file.is_file():
        with at(store):
            T = S or opened()
            develop(T, settings or answer(T), out=file)
    return tifffile.imread(file)


def written(store, out, how='the history', frame='null', name='made with settings', master='null'):
    """One export of the photograph of a store, as `how` says: 'the history' is the reference; the two others are planted faults."""
    from bench import develop, stack
    from bench.history import offered
    with at(store):
        S = stack(name, author=AGENT)
        if json.loads(master):
            S.master = json.loads(master)
        S.frame = json.loads(frame) or S.frame
        develop(S, {'the history': answer, 'the settings file': lambda S: None, 'a dict': lambda S: offered(S)[0]}[how](S), out=out)


def references(pile, folder):
    """R0 to Rn."""
    return [export(done(pile, folder, k)) for k in range(len(PILES[pile]) + 1)]


def bare_contrast(folder):
    """Pile four without its layer ever: the exposure, then the contrast."""
    store = pathlib.Path(folder) / 'four-bare'
    if not store.is_dir():
        copied(done('four', folder, 1), store)
        with at(store):
            slide(opened(), contrast=20.0)
    return export(store)


def typed(pile, store):
    """What of the settings of a pile is not as it was typed by hand."""
    with at(store):
        got = json.loads(answer(opened()).read_text('utf-8'))
    sliders = {k: v for k, v in got['global'].items() if abs(v) > 1e-9}
    has = {'sliders': {k: round(v, 4) for k, v in sliders.items()}, 'heals': len(got.get('heals') or []), 'relief': round(got.get('relief') or 0, 4),
           'layers': [q['name'] for q in got.get('layers') or []]}
    return {k: (v, TYPED[pile][k]) for k, v in has.items() if v != TYPED[pile][k]}


def last_changed(R):
    """For each step: in how many pixels it was the last to change anything."""
    top = np.zeros(R[0].shape[:2], np.uint8)
    for k in range(1, len(R)):
        top[(R[k] != R[k - 1]).any(-1)] = k
    return [int((top == k).sum()) for k in range(1, len(R))]


def count(folder):
    out = {}
    for pile in PILES:
        R = references(pile, folder)
        if wrong := typed(pile, copied(done(pile, folder), pathlib.Path(folder) / f'{pile}-typed')):
            raise SystemExit(f'pile {pile}: the history answers other settings than were typed by hand: {wrong}')
        out[pile] = {'changed': [int((a != b).any(-1).sum()) for a, b in zip(R[1:], R[:-1])], 'the last to change': last_changed(R)}
        if pile == 'two':
            x, y, w, h = BOX['over the edge']
            there = (R[5] != R[4]).any(-1)
            there[y:y + h, x:x + w] = False
            out[pile]['outside the box of step 5'] = int(there.sum())
        if pile == 'four':
            bare = bare_contrast(folder)
            out[pile] |= {'of the contrast alone': int((bare != R[1]).any(-1).sum()), 'and that is the end': bool((bare == R[-1]).all())}
    return out


# Printed by this program on main's bench of 2e07d6ec9 on 2026-12-29, before the first page was made.
COUNTED = {
    'one': {'changed': [244388, 6394, 2809], 'the last to change': [235192, 6394, 2809]},
    'two': {'changed': [1245, 21600, 222788, 231497, 215130, 12000], 'the last to change': [0, 16800, 124, 16428, 207931, 12000],
            'outside the box of step 5': 210283},
    'three': {'changed': [244388, 244332, 6392, 241753, 237897], 'the last to change': [0, 2615, 0, 3916, 237897]},
    'four': {'changed': [244388, 6394, 244339, 6392], 'the last to change': [56, 0, 237948, 6392], 'of the contrast alone': 244332,
             'and that is the end': True}}


# ---- the six pages -------------------------------------------------------------------------------------------
# Each takes a page that is begun, the photograph `stack('made')`, a way (.1 mm, or 0) that one named pane is moved by, and the groups,
# {pane: group}, which main has not. The names stand in their order, the lowest first; a place is left, top, width, height in mm where a
# sum on paper gives it, and None where the type of this PC does.

def _in(groups, name):
    return {'group': groups[name]} if name in groups else {}


def plate(c, S, by=0, groups={}):
    c.pane('beetle', S, box=(30, 6, 60, 90), **_in(groups, 'beetle'))
    c.pane('mirror', 'mirror', on='beetle', at=(380, 420), source='seen', **_in(groups, 'mirror'))
    c.pane('pit', 'pit', on='beetle', at=(180, 430), source='record: a list of parts', **_in(groups, 'pit'))
    c.pane('species', 'species?', on='beetle', at=(300, 640), source='open', **_in(groups, 'species'))
    c.pane('title', 'A made beetle', box=(5 + by, 4), size=16, **_in(groups, 'title'))
    c.bar(on='beetle', box=(30, 100), **_in(groups, 'bar'))
    c.sources(box=(92, 78, 26), **_in(groups, 'sources'))


def drawing(c, S, by=0, groups={}):
    c.pane('triangle', lambda g: g.area([(10 + by, 10), (50, 20), (30, 60)], 'blue', .5), **_in(groups, 'triangle'))
    c.pane('strokes', lambda g: (g.line([(5, 5), (100, 90)], 1.0, 'amber', dash=(6, 3)), g.words('by a pen', (20, 80), size=20, turn=-20)), **_in(groups, 'strokes'))


def masked(c, S, by=0, groups={}):
    W, H = S.size
    y, x = np.mgrid[:H, :W].astype(np.float32)
    round_ = np.clip(1.5 - np.hypot(x - 380, y - 420) / 100, 0, 1).astype(np.float32)
    c.pane('beetle', S, box=(20, 5, 66.0, 99.0), **_in(groups, 'beetle'))
    c.pane('dim', lambda g: g.behind([(200, 500), (400, 500), (400, 700), (200, 700)], gain=.3), on='beetle')
    c.pane('mask', lambda g: g.area(round_, '#cc3322', .5), on='beetle', **_in(groups, 'mask'))
    c.pane('map', lambda g: g.area(np.ones((H, W), np.float32), 'amber', .4, values=(x - 300) / 300 * (y > 600)), on='beetle', **_in(groups, 'map'))
    c.pane('edge', lambda g: g.line([(2 + by, 2), (2 + by, 108)], .5, 'ink'), **_in(groups, 'edge'))


def two(c, S, by=0, groups={}):
    c.pane('lower', S, box=(5, 5, 60, 90), **_in(groups, 'lower'))
    c.pane('upper', S, box=(45 + by, 15, 60, 90), strength=.6, **_in(groups, 'upper'))


def detail(c, S, by=0, groups={}):
    c.pane('beetle', S, box=(5, 5, 60, 90), **_in(groups, 'beetle'))
    c.pane('eye', S, at=(380, 420), size=200, box=(75 + by, 5, 40, 40), **_in(groups, 'eye'))


def pale(c, S, by=0, groups={}):
    c.pane('beetle', S, box=(5, 5, 60, 90), **_in(groups, 'beetle'))
    c.pane('long', 'words that run over the edge of the page', box=(70 + by, 50), size=24, **_in(groups, 'long'))


# `masked` named the colour 'red' when this file was first committed. No page knows that word, so it could not be drawn, by main either: it got a number
# after the first run had said so, and before the page was ever seen. The place of its 'edge' was typed without the round ends of a line,
# a quarter of a millimetre at each: put right after Pillow had found it, by main's own way of drawing a line.
SIX = {                                             # the page's own arguments, what lies on it, the pane that is moved, the layers of its file
    'plate': ({'page': (120, 110)}, plate, 'title', [
        ('beetle', [30, 6, 60, 90]), ('mirror', None), ('pit', None), ('species', None), ('title', None), ('bar', None), ('sources', None)]),
    'drawing': ({'page': (120, 110)}, drawing, 'triangle', [('triangle', [10, 10, 40, 50]), ('strokes', None)]),
    'masked': ({'page': (120, 110)}, masked, 'edge', [('beetle', [20, 5, 66, 99]), ('mask', None), ('map', None), ('edge', [1.75, 1.75, .5, 106.5])]),
    'two': ({'page': (120, 110)}, two, 'upper', [('lower', [5, 5, 60, 90]), ('upper', [45, 15, 60, 90])]),
    'detail': ({'page': (120, 110)}, detail, 'eye', [('beetle', [5, 5, 60, 90]), ('eye', [75, 5, 40, 40])]),
    'pale': ({'page': (120, 110), 'colour': '#e8e2d0'}, pale, 'long', [('beetle', [5, 5, 60, 90]), ('long', None)])}
GROUPS = {'plate': {'mirror': 'names', 'pit': 'names', 'species': 'names', 'bar': 'below', 'sources': 'below'}, 'drawing': {},
          'masked': {'mask': 'places', 'map': 'places'}, 'two': {}, 'detail': {}, 'pale': {}}


# ---- line H: three dots, three views ------------------------------------------------------------------------
# A page of 100 x 80 mm, three sheets 50 mm apart, a dot on each: red at 20, 15 on the lowest, green at 80, 60, blue at 50, 40 on the highest.
# With c, s of the turn and q, t of the tilt, X = x c + z s and Y = y q - x s t + z c t. Where green and blue lie from red, in mm, worked out on paper:
DOTS = (('red', (20, 15)), ('green', (80, 60)), ('blue', (50, 40)))
SUMS = {(52, 8): ((76.340, 42.266), (97.271, 30.035)),
        (-30, 20): ((26.962, 67.357), (-24.019, 58.242)),
        (0, 35): ((60.000, 65.541), (30.000, 77.836))}


def begun(name, by=0, groups={}):
    """One of the six pages."""
    from bench import compose, stack
    named, lay, _, _ = SIX[name]
    S = stack('made')
    c = compose(S, name, **named)
    with c:
        lay(c, S, by, groups)
    return c


def drawn(name, folder, by='0'):
    from bench import draw
    folder = pathlib.Path(folder)
    with at(folder / 'store'):
        c = begun(name, float(by))
        np.save(folder / 'picture.npy', c.picture())
        for kind in ('png', 'svg', 'pdf'):
            c.write(folder / f'{name}.{kind}')
        if by == '0':
            marks, k = c._lay()[0], c.dpi / 25.4
            for i, pane in enumerate(dict.fromkeys(m.pane for m in marks)):
                for ground in (0, 1):
                    np.save(folder / f'{i}-{ground}.npy', draw.page([m for m in marks if m.pane == pane], c.size, k, (ground,) * 3, c._setting('faces', None)))
            (folder / 'panes.json').write_text(json.dumps(list(dict.fromkeys(m.pane for m in marks))), 'utf-8')


if __name__ == '__main__' and sys.argv[1] == '--export':
    written(*sys.argv[2:])
elif __name__ == '__main__' and sys.argv[1] == '--page':
    drawn(*sys.argv[2:])
elif __name__ == '__main__':
    for pile, what in count(pathlib.Path(sys.argv[1]).resolve()).items():
        print('COUNTED', pile, what)

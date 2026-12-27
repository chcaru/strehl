"""A page in millimetres: does what a hand did stand, and does the page show what its file says?

Run: python scripts/test-bench-compose.py. No capture, some 60 MB among the temporary files. The live photograph needs
BENCH_PROGRAM, a strehl built from this source; without it those tests are skipped and say so.
"""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import struct
import subprocess
import sys
import tempfile
import unittest

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np                                                              # noqa: E402

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
sys.path.insert(0, str(Path(__file__).resolve().parent))
HOME = tempfile.TemporaryDirectory(prefix='bench-compose-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
unittest.addModuleCleanup(HOME.cleanup)
os.environ['BENCH_STORE'] = HOME.name
os.environ.pop('BENCH_LOCKS', None)
import bench                                                                    # noqa: E402
from bench import draw, faces, laid, scale, small                                     # noqa: E402
from bench.field import Field                                                   # noqa: E402
from bench import compose as compose_call                                       # noqa: E402
M = sys.modules['bench.compose']
LOOK = sys.modules['bench.look']
PROGRAM = os.environ.get('BENCH_PROGRAM')
EDGE = next((p for p in (Path(os.environ.get(v, 'C:/')) / 'Microsoft/Edge/Application/msedge.exe'
                         for v in ('ProgramFiles(x86)', 'ProgramFiles')) if p.is_file()), None)
QUIET = ('--headless=new', '--disable-gpu', '--no-first-run', '--disable-sync', '--disable-background-networking', '--disable-extensions')
CORNER = (-20, -30)                                 # where the finished picture begins in the master
DOTS = {'red': ((150, 200), (1, 0, 0)), 'green': ((420, 610), (0, 1, 0)), 'blue': ((330, 330), (0, 0, 1))}


def quiet(f, *given, **named):
    with contextlib.redirect_stdout(io.StringIO()) as out:
        got = f(*given, **named)
    return got, out.getvalue()


def finished():
    """A finished picture of 640 x 960 whose places are known: grey skin on black, and three dots of 5 x 5 pixels."""
    a = np.zeros((960, 640, 3), np.uint16)
    a[130:830, 110:530] = 14000
    for (x, y), rgb in DOTS.values():
        a[y - CORNER[1] - 2:y - CORNER[1] + 3, x - CORNER[0] - 2:x - CORNER[0] + 3] = np.array(rgb) * 65535
    return a


def photograph():
    home = Path(HOME.name)
    if not (home / 'stacks.json').is_file():
        import cv2
        small.write(home / 'made-here' / 'master.tiff', small.light())
        cv2.imencode('.png', finished()[..., ::-1])[1].tofile(home / 'theirs.png')
        (home / 'stacks.json').write_text(json.dumps({'stacks': {'shell': {
            'renders': [str(home / 'made-here')], 'turn': 1, 'theirs': {'file': str(home / 'theirs.png'), 'corner': CORNER}}}}))
    return quiet(bench.stack, 'shell', author='the code')[0]


def master_of(a, name, turn=1, more=(), **entry):
    """A photograph whose master is this light, upright. `more`, further masters of it, as (name, light)."""
    home = Path(HOME.name)
    photograph()
    a = a if a.ndim == 3 else np.repeat(a[..., None], 3, 2)
    for file, light in (('master', a), *more):
        small.write(home / name / f'{file}.tiff', light.astype(np.float32), turn)
    known = json.loads((home / 'stacks.json').read_text())
    known['stacks'][name] = {'renders': [str(home / name)], 'turn': turn, 'master': 'master'} | entry
    (home / 'stacks.json').write_text(json.dumps(known))
    return quiet(bench.stack, name, author='the code')[0]


def written(S, name, a, frame=None, **more):
    """A file with the note that develop(..., out=) leaves beside it."""
    import cv2
    ph, file = bench.photograph, Path(HOME.name) / f'{name}.png'
    cv2.imwrite(str(file), a)
    ph.write(ph.home() / 'files' / (ph.fingerprint(file) + '.json'), {
        'stack': S.name, 'frame': (frame or ph.Frame(S)).note(), 'size': [a.shape[1], a.shape[0]], 'made_by': 'a test', 'true': False,
        'light': ph.fingerprint(S.master), 'code': False} | more)
    return str(file)


class Page(unittest.TestCase):
    many = 0

    def setUp(self):
        self.S = photograph()
        self.S.scale = None
        Page.many += 1
        self.name = f'page-{Page.many}'

    def page(self, S=None, **more):
        return compose_call(S or self.S, self.name, **{'page': (120, 130)} | more)

    def dot(self, a, rgb, k):
        """The middle, in mm, of what is of one pure colour on a page."""
        a = a.astype(np.float64) / 65535
        rgb = np.array(rgb) > 0
        w = np.clip(a[..., rgb].min(2) - 1.5 * a[..., ~rgb].max(2), 0, None)
        ys, xs = np.nonzero(w > .05)
        w = w[ys, xs]
        return (np.sum(xs * w) / w.sum() + .5) / k, (np.sum(ys * w) / w.sum() + .5) / k


class Hands(Page):
    """A page with three pointers, and what three changes of a hand make of it."""

    def code(self, more=False, tibia=(480, 640)):
        with self.page() as c:
            c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
            if more:
                c.pane('new', 'new', on='beetle', at=(300, 700), source='seen')
            c.pane('shield', 'shield', on='beetle', at=(300, 150), source='seen')
            c.pane('suture', 'suture', on='beetle', at=(300, 500), source='seen')
            c.pane('tibia', 'tibia', on='beetle', at=tibia, source='seen')
        return c

    def told(self, c):
        """What the page shows of the three, read from the marks that every writer gets."""
        marks, _ = c._lay()
        words = {m.pane: m for m in marks if isinstance(m, M.mk.Words) and m.key == 'words'}
        ends = {m.pane for m in marks if m.key == 'end'}
        return words, ends

    def stands(self, c):
        words, ends = self.told(c)
        return (abs(words['shield'].at[0] - 5) < .01 and abs(words['shield'].at[1] - (100 + .72 * 11 * faces.PT)) < .01,
                words['suture'].text == 'Naht', 'tibia' not in words and 'tibia' not in ends)

    def three(self, c):
        c.hand('shield', box=(5, 100), by='its person')
        c.hand('suture', text='Naht', by='its person')
        c.hand('tibia', off=True, by='its person')


class HandAndCode(Hands):
    """The pass line: moved, retyped, taken away; the code runs again; all three stand."""

    def test_all_three_stand_when_the_code_runs_again(self):
        c = self.code()
        self.assertEqual(self.stands(c), (False, False, False))
        before = c.picture(100)
        self.three(c)
        self.assertEqual(self.stands(c), (True, True, True))
        by_hand = c.picture(100)
        again = self.code()
        self.assertEqual(self.stands(again), (True, True, True))
        self.assertTrue(np.array_equal(again.picture(100), by_hand))
        self.assertGreater((before != by_hand).any(2).sum(), 500)
        self.assertEqual(self.told(self.code(more=True))[0]['new'].text, 'new')         # what the code adds comes
        self.assertEqual(self.stands(again), (True, True, True))
        said = again.said
        for word in ("'shield' moved by its person", "retyped 'Naht' for 'suture' by its person", "'tibia' taken away by its person",
                     "Given: 'Naht' (by its person)"):
            self.assertIn(word, said)

    def test_a_page_without_the_hands_part_fails_it(self):
        c = self.code()
        self.three(c)
        d = json.loads(c.file.read_text('utf-8'))
        for p in d['panes'].values():
            p['hand'] = {}
        c.file.write_text(json.dumps(d), 'utf-8')
        self.assertEqual(self.stands(self.code()), (False, False, False))

    def test_the_code_may_say_something_else_and_the_hand_still_stands(self):
        c = self.code()
        c.hand('tibia', at=(200, 610), by='its person')
        c = self.code(tibia=(470, 660))
        ends = {m.pane: m.points.mean(0) for m in c._lay()[0] if m.key == 'end'}
        np.testing.assert_allclose(ends['tibia'], c.at('beetle', 200, 610), atol=1e-6)
        self.assertIn('the code has since said [470.0, 660.0]', c.said)
        c.hand('tibia', at=None, by='its person')                                       # and lets go
        ends = {m.pane: m.points.mean(0) for m in c._lay()[0] if m.key == 'end'}
        np.testing.assert_allclose(ends['tibia'], c.at('beetle', 470, 660), atol=1e-6)

    def test_nothing_else_jumps_when_a_hand_moves_one(self):
        c = self.code()
        before = {n: m.at for n, m in self.told(c)[0].items()}
        c.hand('shield', box=(5, 100), by='its person')
        c.hand('suture', off=True, by='its person')
        self.assertEqual(before['tibia'], self.told(c)[0]['tibia'].at)

    def test_what_the_block_does_not_name_is_switched_off_and_kept(self):
        self.code(more=True)
        c = self.code()
        self.assertNotIn('new', self.told(c)[0])
        self.assertIn("Switched off, and still in the file: 'new'", c.said)
        self.assertIn('new', self.told(self.code(more=True))[0])
        c = self.page()                                                                 # no block: one thing is added, the rest stays
        c.pane('title', 'A shell', box=(4, 4))
        self.assertEqual(set(self.told(c)[0]), {'new', 'shield', 'suture', 'tibia', 'title'})
        c.pane('title', None)
        self.assertNotIn('title', self.told(c)[0])

    def test_words_of_the_hands_own_and_an_open_one_filled(self):
        c = self.code()
        c.hand('note', new=True, text='look here', box=(4, 120), by='its person')
        c.pane('species', 'species', box=(4, 4), source='open')
        amber = lambda: (np.abs(c.picture(300) / 65535 - np.array(M.mk.rgb('amber'))).max(2) < .02).sum()
        self.assertGreater(amber(), 50)
        self.assertIn("Open, until somebody says: 'species'", c.said)
        c.hand('species', text='Made beetle', by='its person')
        self.assertEqual(amber(), 0)
        c = self.code()
        self.assertIn('note', self.told(c)[0])
        c.pane('species', 'species', box=(4, 4), source='open')
        self.assertIn("'Made beetle' (by its person)", c.said)

    def test_a_hand_with_a_text_editor(self):
        c = self.code()
        d = json.loads(c.file.read_text('utf-8'))
        d['panes']['suture']['code']['text'] = 'Naht'                                   # typed into the code's own part
        del d['panes']['tibia']                                                         # and one cut out whole
        c.file.write_text(json.dumps(d), 'utf-8')
        words, _ = self.told(self.code())
        self.assertEqual((words['suture'].text, 'tibia' in words), ('Naht', False))
        self.assertIn('whoever edited the file', c.said)

    def test_a_pens_marks(self):
        def code(first=False, moved=0, wide=.2):
            def f(g):
                if first:
                    g.line([(0, 1), (2, 1)])
                g.line([(10, 10), (20, 10 + moved)], wide)
                g.line([(10, 30), (20, 30)], name='low')
                g.words('here', (10, 50))
            c = self.page()
            c.pane('lines', f)
            return c
        c = code()
        self.assertEqual(list(c.marks('lines')), ['line 1', 'low', 'words 1'])
        c.hand('lines', mark='line 1', points=[(10, 70), (20, 70)], by='its person')
        c.hand('lines', mark='low', off=True, by='its person')
        c.hand('lines', mark='words 1', text='there', by='its person')
        drawn = lambda c: sorted((float(m.points[0][1]), m.width) for m in c._lay()[0] if isinstance(m, M.mk.Line))
        self.assertEqual(drawn(c), [(70, .2)])
        self.assertEqual(drawn(code()), [(70, .2)])
        self.assertEqual(drawn(code(wide=.4)), [(70, .4)])                              # the code's own new width comes
        self.assertEqual(drawn(code(first=True)), [(1, .1), (70, .2)])                  # it is line 2 now, and the hand's goes with it
        c = code(moved=3)                                                               # another line: the change is set aside, aloud
        self.assertEqual(drawn(c), [(10, .2)])
        self.assertIn("Set aside, for the code no longer draws what the hand changed: 'lines', line 1", c.said)
        self.assertEqual(drawn(code()), [(70, .2)])                                     # and was not lost
        self.assertEqual([m.text for m in c._lay()[0] if isinstance(m, M.mk.Words)], ['there'])

    def test_refusals(self):
        c = self.code()
        for f, word in ((lambda: c.hand('suture', text='x', by=' '), 'whose hand'), (lambda: c.hand('sutur', text='x', by='p'), 'no pane'),
                        (lambda: c.hand('beetle', text='x', by='p'), 'cannot change text='), (lambda: c.pane('x', 'x', source='slide 3'), 'source='),
                        (lambda: c.pane('x', 'x', source='record:'), 'which one'), (lambda: c.pane('x', 'x'), 'where do the words'),
                        (lambda: c.pane('x', 'x', on='nobody', at=(1, 1)), 'Pictures: beetle'), (lambda: c.pane('x', 'x', at=(1, 1)), 'say which'),
                        (lambda: c.pane('x', 'theirs', at=(1, 1), box=(1, 1, 9, 9)), 'needs both'),
                        (lambda: c.pane('x', self.S.master, box=(1, 1, 9, 9)), 'is a master'), (lambda: c.pane('gone', None), 'no pane'),
                        (lambda: c.pane('x', 'x', on='beetle', at=(9, 9), size=1500), 'larger than the page'),
                        (lambda: c.hand('suture', size=1500, by='p'), 'larger than the page'),
                        (lambda: c.pane('x', lambda g: g.words('x', (9, 9), size=1500)), 'larger than the page'),
                        (lambda: compose_call('shell', 'x'), 'takes a photograph'), (lambda: c.bar(on='beetle', length=2), 'no record says of which master')):
            with self.assertRaises((ValueError, TypeError, LookupError)) as why:
                f()
            self.assertIn(word, str(why.exception))


class Beside(Page):
    def test_the_history_is_looked_for_where_strehl_keeps_it(self):
        for edits, want in (('a.b.strehl-edits.json', 'a.b.strehl-history.jsonl'), ('own.json', 'own.history'), ('a.b.json', 'a.b.history')):
            self.assertEqual(laid.history_of(Path(HOME.name) / edits).name, want)
        source = Path(bench.__file__).parents[2] / 'crates/strehl-edit/src/history.rs'
        if source.is_file():                        # the two names come from there
            said = source.read_text('utf-8')
            self.assertIn('format!("{stem}.strehl-history.jsonl")', said)
            self.assertIn('edits.with_extension("history")', said)


class Kinds(Page):
    """What a pane is follows from what is laid on it, and never from which other arguments happen to be there."""

    def test_a_picture_is_never_taken_for_words(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
        file = str(Path(HOME.name) / 'theirs.png')
        places = dict(on='beetle', at=(300, 300), size=300, box=(1, 1, 9, 9))
        for what in (file, 'theirs', Path(file)):
            for given in (places, dict(on='beetle', at=(300, 300)), dict(on='beetle', at=(300, 300), size=12)):
                with self.assertRaises((TypeError, ValueError)) as why:
                    c.pane('detail', what, **given)
                self.assertIn('without on=', str(why.exception))
        for given, word in ((dict(box=(4, 4)), 'width'), (dict(box=(4, 4, 20, 20), source='seen'), 'text='), (dict(box=(4, 4, 20), face='serif'), 'text=')):
            with self.assertRaisesRegex((TypeError, ValueError), word):
                c.pane('detail', 'theirs', **given)
        with self.assertRaisesRegex(LookupError, 'no such file'):
            c.pane('detail', file.replace('theirs', 'thiers'), on='beetle', at=(300, 300), size=300)
        self.assertEqual(list(c._read()['panes']), ['beetle'])                          # a refusal leaves nothing behind
        c.pane('detail', file, at=(300, 300), size=300, box=(92, 10, 24, 24))
        self.assertEqual([m.pane for m in c._lay()[0]], ['beetle', 'detail'])

    def test_words_that_are_also_a_name(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
        c.pane('whose', text='theirs', on='beetle', at=(300, 300), source='seen')
        self.assertEqual([m.text for m in c._lay()[0] if isinstance(m, M.mk.Words)], ['theirs'])
        for given in (dict(what='a', text='b'), dict(text=4)):
            with self.assertRaises(TypeError):
                c.pane('x', given.pop('what', None), box=(1, 1), **given)


class Undo(Hands):
    """Each hand takes back its own, and nobody else's."""

    def test_two_hands_on_one_mark_in_every_order(self):
        """After any order of undoing and bringing back, the mark is what the changes that stand make of it, and the code can draw on."""
        import itertools
        line = lambda g: g.line([(10, 10), (50, 10)], name=self.called)
        for self.called in ('a', None):
            mark = self.called or 'line 1'
            for n, order in enumerate(itertools.product((1, 2), repeat=4)):
                c = compose_call(self.S, f'{self.name}-{mark}-{n}'.replace(' ', '-'), page=(120, 130))
                c.pane('pen', line)
                c.hand('pen', mark=mark, points=[(10, 12), (50, 12)], by='A')
                c.hand('pen', mark=mark, colour='blue', by='B')
                stands = {1: True, 2: True}
                for step in order:
                    quiet(c.undo, by='AB'[step - 1], step=step)
                    stands[step] = not stands[step]
                    c.pane('pen', line)                                                 # the code runs again
                    m, change = c.marks('pen')[mark], c._read()['panes']['pen']['hand'].get('marks', {}).get(mark, {})
                    self.assertEqual((m['points'][0][1], m.get('colour')), (12 if stands[1] else 10, 'blue' if stands[2] else 'amber'), order)
                    self.assertEqual('over' in change, any(stands.values()), order)
                    said = '; '.join(w for w, k in (('its points moved by A', 1), ('its colour changed by B', 2)) if stands[k])
                    self.assertEqual([w for w in ('its points moved by A', 'its colour changed by B') if w in c.said], said.split('; ') if said else [])
                c.pane('pen', lambda g: g.line([(10, 30), (50, 30)], name='z'))
                self.assertEqual(list(c.marks('pen')), ['z'])

    def test_each_hand_takes_back_its_own(self):
        c = self.code()
        c.hand('shield', box=(5, 100), by='its person')
        c.hand('suture', text='Naht', by='an agent')
        c.hand('tibia', off=True, by='its person')
        file = c.picture(100)
        _, said = quiet(c.undo, by='its person')
        self.assertEqual((self.stands(c), said), ((True, True, False), "Taken back: 3, 'tibia' taken away.\n"))
        quiet(c.undo, by='its person')
        self.assertEqual(self.stands(c), (False, True, False))
        with self.assertRaisesRegex(LookupError, 'stand are by: an agent'):
            c.undo(by='its person')
        self.assertEqual(self.stands(self.code()), (False, True, False))                # the code runs again
        self.assertEqual([s.endswith('(taken back)') for s in c.steps], [True, False, True])
        quiet(c.undo, by='its person', step=1)
        quiet(c.undo, by='its person', step=3)
        self.assertTrue(np.array_equal(c.picture(100), file))                           # brought back

    def test_what_another_hand_changed_since_stays(self):
        c = self.code()
        c.hand('suture', text='Naht', by='an agent')
        c.hand('suture', text='sutura', by='its person')
        text = lambda: self.told(c)[0]['suture'].text
        _, said = quiet(c.undo, by='an agent')
        self.assertEqual(text(), 'sutura')
        self.assertIn("It stays as it is: 'suture', changed since by its person", said)
        quiet(c.undo, by='its person')
        self.assertEqual(text(), 'suture')                                              # and not 'Naht', which was taken back

    def test_a_source_belongs_to_the_words_it_was_said_of(self):
        c = self.page()
        src = lambda: next(iter(laid.worded(c._stand(c._read()))))[1:3]
        c.pane('w', 'suture', box=(5, 5))
        c.hand('w', source='record: a book', by='p')
        self.assertEqual(src(), ('suture', 'record: a book'))
        c.pane('w', 'elytron', box=(5, 5))                                              # the code has another word now
        self.assertEqual(src(), ('elytron', None))
        self.assertIn("was said of 'suture' and is not said of these words", c.said)
        c.hand('w', text='wing case', by='p')
        self.assertEqual(src(), ('wing case', 'given: p'))
        c.hand('w', text='sheath', source='record: another', by='p')
        self.assertEqual(src(), ('sheath', 'record: another'))
        c.hand('w', text=None, by='p')
        self.assertEqual(src(), ('elytron', None))
        c.pane('w', lambda g: g.words('spur', (5, 5), source='record: a label'))
        c.hand('w', mark='words 1', text='horn', by='p')
        self.assertEqual(src(), ('horn', 'given: p'))
        with self.assertRaises(ValueError):
            c.hand('w', mark='words 1', text='x', by=None)

    def test_one_reading_is_one_step(self):
        c = self.code()
        c.pane('lines', lambda g: g.line([(4, 4), (20, 4)]))
        before = c.picture(100)
        quiet(c.read, f'strehl page 1 "{self.name}"\n"shield" box 5 100\n"tibia" off\n"mine" new 5 5 "a word"\n"lines" mark "line 1" points 4 9 20 9\nend 4')
        self.assertFalse(np.array_equal(c.picture(100), before))
        self.assertEqual(len(c.steps), 1)
        quiet(c.undo, by='its person')
        self.assertTrue(np.array_equal(c.picture(100), before))
        self.assertNotIn('mine', c._read()['panes'])
        quiet(c.undo, by='its person', step=1)
        self.assertEqual(self.told(c)[0]['mine'].text, 'a word')

    def test_the_calls_for_a_picture_take_a_page(self):
        c, folder = self.code(), Path(HOME.name)
        sheet = quiet(bench.look, c)[0]
        self.assertTrue(sheet.files[0].is_file())
        file = quiet(bench.develop, c, out=folder / f'{self.name}.svg')[0]
        self.assertIn('<svg', file.read_text('utf-8')[:300])
        with self.assertRaisesRegex(TypeError, 'develop.c, out=.'):
            bench.develop(c)

    def test_a_drawing_that_is_no_plate(self):
        """The pen alone: no picture, no pointer. A hand takes a line, recolours a ring and writes a word; the code runs again."""
        def code():
            with self.page() as c:
                c.pane('sky', lambda g: [g.area([(10 * i, 20), (10 * i + 4, 20), (10 * i + 2, 25)], 'blue', 1, name=f'star {i}') for i in range(1, 6)])
                c.pane('lines', lambda g: [g.line([(10 * i, 30), (10 * i + 8, 60)], name=f'line {i}') for i in range(1, 6)])
            return c
        c = code()
        first = c.picture(100)
        c.hand('lines', mark='line 3', off=True, by='its person')
        c.hand('sky', mark='star 2', colour='amber', by='its person')
        c.hand('swan', new=True, text='The Swan', box=(50, 80), by='its person')
        hers = c.picture(100)
        self.assertFalse(np.array_equal(first, hers))
        self.assertTrue(np.array_equal(code().picture(100), hers))
        for _ in range(3):
            quiet(c.undo, by='its person')
        self.assertTrue(np.array_equal(c.picture(100), first))

    def test_words_under_a_picture_are_said(self):
        c = self.page()
        c.pane('w', 'suture', box=(20, 20))
        self.assertNotIn('hides', c.said)
        c.pane('it', 'theirs', box=(5, 5, 60, 90))
        self.assertIn("'w' lies under 'it', which hides it", c.said)
        c.pane('it', 'theirs', box=(5, 5, 60, 90), z=-1)
        self.assertNotIn('hides', c.said)

    def test_what_the_frame_cuts_is_said(self):
        whole = np.zeros((900, 600, 3), np.uint16)
        whole[200:700, 100:500] = 20000
        c = self.page()
        c.pane('it', whole, box=(5, 5, 60, 90))
        self.assertNotIn('runs out of its frame', c.said)
        c.pane('it', np.ascontiguousarray(whole[:, 200:]), box=(5, 5, 60, 90))
        self.assertIn("'it' shows runs out of its frame on the left. What lies beyond no picture says", c.said)
        c.pane('it', np.ascontiguousarray(whole[300:, 200:]), box=(5, 5, 60, 90))
        self.assertIn('on the left and above', c.said)
        c.pane('it', np.full((90, 60, 3), 30000, np.uint16), box=(5, 5, 60, 90))        # pale paper: nothing tells
        self.assertNotIn('runs out of its frame', c.said)


class Programs(Page):
    def test_two_programs_lose_nothing(self):
        self.page()
        script = ("import sys; sys.path.insert(0, sys.argv[1]); from bench import *; S = stack('shell'); c = compose(S, sys.argv[2])\n"
                  "for i in range(12):\n"
                  "    c.pane(f'{sys.argv[3]}{i}', 'x', box=(1, i + 1))\n"
                  "    c.hand(f'{sys.argv[3]}{i}', box=(5, i + 1), by=sys.argv[3])\n")
        runs = [subprocess.Popen([sys.executable, '-c', script, str(Path(__file__).parent), self.name, who], stdout=subprocess.DEVNULL,
                                 stderr=subprocess.PIPE) for who in 'abc']
        self.assertEqual([(r.communicate()[1][-300:], r.returncode) for r in runs], [(b'', 0)] * 3)
        d = json.loads(self.page().file.read_text('utf-8'))
        self.assertEqual(set(d['panes']), {f'{w}{i}' for w in 'abc' for i in range(12)})
        self.assertTrue(all(p['hand']['box']['is'][0] == 5 for p in d['panes'].values()))

    def test_the_lock_of_a_program_that_is_gone(self):
        c = self.page()
        done = subprocess.Popen([sys.executable, '-c', ''])
        done.wait()
        (c.folder / 'page.lock').write_text(str(done.pid))
        c.pane('title', 'x', box=(1, 1))
        self.assertFalse((c.folder / 'page.lock').exists())


class Places(Page):
    """What lies where."""

    def test_a_place_of_the_master_is_where_the_page_says(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        c.pane('detail', 'theirs', at=(330, 330), size=60, box=(95, 20, 20, 20))
        k = c.dpi / 25.4
        a = c.picture()
        left, right = np.array(a), np.array(a)
        left[:, round(94 * k):] = 0                                                     # not in the detail
        right[:, :round(94 * k)] = 0
        for name, ((x, y), rgb) in DOTS.items():
            mm = c.at('beetle', x, y)
            np.testing.assert_allclose(self.dot(left, rgb, k), mm, atol=1.0 / k, err_msg=name)
            self.assertEqual(c.where(*mm), ('beetle', x, y))
        np.testing.assert_allclose(self.dot(right, (0, 0, 1), k), c.at('detail', 330, 330), atol=1.0 / k)
        np.testing.assert_allclose(c.at('detail', 330, 330), (105, 30), atol=.2)
        self.assertIsNone(c.where(1, 1))
        wrong = np.hypot(*(np.array(c.at('beetle', 150 + 20, 200 + 30)) - self.dot(left, (1, 0, 0), k)))
        self.assertGreater(wrong, 3.0 / k)                                              # an address of the file would miss

    def test_a_pen_draws_in_the_masters_places(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        (x, y), _ = DOTS['green']
        k = c.dpi / 25.4
        c.pane('ring', lambda g: g.area([(x - 9, y - 9), (x + 9, y - 9), (x + 9, y + 9), (x - 9, y + 9)], '#ff00ff', 1), on='beetle')
        np.testing.assert_allclose(self.dot(c.picture(), (1, 0, 1), k), c.at('beetle', x, y), atol=1.0 / k)
        mask = np.zeros((900, 600))
        mask[y - 9:y + 10, x - 9:x + 10] = 1
        c.pane('ring', lambda g: g.area(mask, '#ff00ff', 1), on='beetle')
        np.testing.assert_allclose(self.dot(c.picture(), (1, 0, 1), k), c.at('beetle', x, y), atol=1.0 / k)

    def test_the_light_behind_a_pane(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        before = c.picture()
        c.pane('dim', lambda g: g.behind([(200, 400), (300, 400), (300, 500), (200, 500)], gain=.25), on='beetle')
        after, k = c.picture(), c.dpi / 25.4
        at = lambda x, y: tuple(int(v * k) for v in c.at('beetle', x, y))[::-1]
        np.testing.assert_allclose(LOOK._light(after[at(250, 450)]), LOOK._light(before[at(250, 450)]) * .25, rtol=.01)
        np.testing.assert_array_equal(after[at(350, 450)], before[at(350, 450)])

    def test_what_it_warns_of(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
        c.pane('air', 'air', on='beetle', at=(20, 20))
        c.pane('skin', 'skin', on='beetle', at=(300, 450), source='seen')
        c.pane('one', 'over each other', box=(4, 120))
        c.pane('two', 'over each other', box=(6, 121))
        c.pane('tiny', 'tiny', box=(60, 120), size=4)
        c.pane('far', 'far over the edge of it', box=(100, 120))
        c.pane('large', 'theirs', at=(300, 450), size=40, box=(92, 10, 24, 24))
        said = repr(c)
        for word in ("pointer of 'air' ends where the picture is black", "'one' and 'two' lie on each other", "'tiny' is set in 4 points",
                     "'far' runs over the edge", "'large' is drawn", "they say no source: 'air'"):
            self.assertIn(word, said)
        self.assertNotIn("pointer of 'skin'", said)


class Bars(Page):
    def slide(self, um):
        """A drawn slide: a ruling every 100 micrometres, `um` micrometres a pixel, each line where it should be to a part of a
        pixel. The first ruling lies on the edge of the first pixel and is left out."""
        x = np.arange(600) + .5
        a = np.full(600, .8, np.float32)
        for n in range(1, int(600 * um / 100)):
            a *= 1 - .9 * np.clip(2 - np.abs(x - n * 100 / um), 0, 1).astype(np.float32)
        return np.broadcast_to(a[None, :, None], (900, 600, 3)).astype(np.float32)

    def bar(self, c):
        line = next(m for m in c._lay()[0] if m.pane == 'bar' and isinstance(m, M.mk.Line))
        text = next(m.text for m in c._lay()[0] if m.pane == 'bar' and m.key == 'length')
        return float(line.points[1][0] - line.points[0][0]), text

    def test_a_bar_is_as_long_as_what_it_measures(self):
        for n, (um, box) in enumerate(((4.17, (5, 5, 60, 90)), (2.31, (5, 5, 97, 80)), (12.6, (5, 5, 33, 90)))):
            S = master_of(self.slide(um), f'ruler-{n}')
            c = self.page(S)
            c.pane('slide', bench.field(S, 'master'), box=box)
            S.scale = dict(um_per_px=um, slide='a drawn slide')
            c.bar(on='slide', box=(5, 110))
            long, text = self.bar(c)
            number, unit = text.split()
            said = float(number) * {'mm': 1000, 'µm': 1}[unit]
            k = 600 / 25.4                                                              # and now with a ruler on the page itself
            a, (left, top, w, h) = c.picture(600), c.box('slide')
            row = LOOK._light(a[round((top + h / 2) * k), round(left * k) + 3:round((left + w) * k) - 3, 1])
            dark = np.clip(.75 * row.max() - row, 0, None)
            runs = np.split(np.arange(len(dark)), np.flatnonzero(np.diff((dark > 0).astype(int))) + 1)
            middles = [np.average(r, weights=dark[r]) for r in runs if dark[r[0]] > 0]
            ruling = (middles[-1] - middles[0]) / (len(middles) - 1) / k                # mm of the page for 100 micrometres
            self.assertEqual(len(middles), int(600 * um / 100) - 1)
            self.assertLess(abs(long / (said / 100 * ruling) - 1), .01, (um, text))
            S.scale = um * 1.03                                                         # a scale that is 3 in 100 wrong fails it
            self.assertGreater(abs(self.bar(c)[0] / (said / 100 * ruling) - 1), .01)

    def drawn(self, um, tilt=0.0, dark=True, noise=.01, bend=0.0, gone=None):
        """A photograph of a drawn slide: rulings every 100 micrometres, every fifth one longer, turned by `tilt` degrees; uneven light
        and noise. [y, x], linear light."""
        y, x = np.mgrid[:700, :1100].astype(np.float64) + .5
        t = np.radians(tilt)
        s = (x - 550) * np.cos(t) + (y - 350) * np.sin(t)
        s = s + bend * (s / 550) ** 3
        n = np.round(s * um / 100)
        ruling = np.clip(3.2 - np.abs(s - n * 100 / um), 0, 1) * (np.abs((y - 350) * np.cos(t) - (x - 550) * np.sin(t)) < np.where(n % 5 == 0, 260, 180))
        if gone is not None:
            ruling *= n != gone
        a = (.5 + .2 * x / 1100) * (1 - .8 * ruling) if dark else .02 + .7 * ruling
        return (a + np.random.default_rng(4).normal(0, noise, a.shape)).astype(np.float32)

    def test_a_scale_is_measured_on_a_slide(self):
        S = self.S
        for um in (1.31, 4.17, 9.3):
            for tilt, dark in ((0, True), (0, False), (4, True), (-7, True), (13, False)):
                a, tell = self.drawn(um, tilt, dark), (um, tilt, dark)
                S.scale = dict(slide='a drawn slide', of=a, line=((120, 352), (1000, 340)), every=100)
                self.assertLess(abs(S.scale.um / um - 1), .003, tell)
                self.assertLess(abs(S.scale.um / um - 1), S.scale.error + .001, tell)
                self.assertRegex(S.scale.how, '^given by the code, who names a drawn slide')         # an array says not of what it is
        self.assertGreater(abs(1 / np.cos(np.radians(7)) - 1), .005)                    # what the turn alone would have cost
        T = master_of(self.drawn(4.17, 4), 'a-slide', turn=0)
        for of in (T, bench.field(T, 'master')):
            T.scale = dict(slide='a drawn slide', of=of, line=((120, 352), (1000, 340)), every=100)
            self.assertLess(abs(T.scale.um / 4.17 - 1), .003)
            self.assertRegex(T.scale.how, r'^measured on a drawn slide, over \d+ rulings 100 µm apart, good to')
        T.scale = dict(slide='a drawn slide', of=Field.of(T.light[::2, ::2], T, 2), line=((60, 176), (500, 170)), every=100)
        self.assertTrue(T.scale.how.startswith('given'))
        self.assertLess(abs(T.scale.um / 4.17 - 1), .005)                               # its step is counted all the same
        S.scale = dict(slide='a drawn slide', between=((100, 350), (100 + 5000 / 4.17, 350)), um=5000)
        self.assertAlmostEqual(S.scale.um, 4.17, places=6)
        self.assertAlmostEqual(S.scale.error, 2 / (5000 / 4.17), places=6)

    def test_a_slide_that_cannot_be_read_gives_no_scale(self):
        S, line = self.S, ((60, 350), (1040, 350))
        for given, word in ((dict(of=self.drawn(4.17, gone=3), line=line, every=100), 'even distances'),
                            (dict(of=self.drawn(4.17, bend=25), line=line, every=100), 'even distances'),
                            (dict(of=self.drawn(60.), line=((500, 350), (600, 350)), every=2500), 'even|fainter|rulings were found'),
                            (dict(of=np.full((700, 1100), .5, np.float32), line=line, every=100), 'rulings were found'),
                            (dict(of=self.drawn(4.17, 20), line=line, every=100), 'not square'),
                            (dict(of=self.drawn(4.17), line=((-5, 350), (900, 350)), every=100), 'leaves the picture'),
                            (dict(of=self.drawn(4.17), line=line), 'every='), (dict(between=((1, 1), (9, 9)), um=100), 'no measurement'),
                            (dict(between=((1, 1), (900, 9))), 'um=')):
            with self.assertRaisesRegex((ValueError, TypeError), word, msg=word):
                S.scale = dict(slide='a drawn slide', **given)
        self.assertIsNone(S.scale)

    def test_a_bar_from_the_slide_to_the_page(self):
        """The whole way: a photograph of a slide, its scale, and a bar over that slide on a page, within 1 in 100 of the rulings there."""
        S = master_of(self.slide(4.17), 'the-slide')
        S.scale = dict(slide='a drawn slide', of=S, line=((8, 450), (592, 450)), every=100)
        c = self.page(S)
        c.pane('slide', bench.field(S, 'master'), box=(5, 5, 70, 105))
        c.bar(on='slide', box=(5, 115), length=1)
        long, text = self.bar(c)
        self.assertEqual(text, '1 mm')
        self.assertLess(abs(long / (10 * 100 / 4.17 * c.box('slide')[2] / 600) - 1), .01)
        self.assertIn('measured on a drawn slide', c.said)
        self.S.scale = dict(slide='a drawn slide', of=S, line=((8, 450), (592, 450)), every=100)       # for an animal of the same size
        self.assertTrue(self.S.scale.how.startswith('measured on a drawn slide'))

    def test_a_bar_counts_what_lies_under_it(self):
        """Whatever is on the pane, a bar says no length that its own pixels do not have: `um` is how large one of them is, or None where
        nobody can prove it."""
        a = self.slide(4)
        S = master_of(a, 'under-a-bar', more=[('half', a[::2, ::2].copy())], theirs=str(Path(HOME.name) / 'as-large.png'))
        S.scale = 4
        codes, Frame = np.zeros((900, 600, 3), np.uint8), bench.photograph.Frame
        codes[100:800, 50:500] = 90
        bench.draw.png(Path(HOME.name) / 'as-large.png', codes.astype(np.uint16) * 257, 10)
        whole = bench.field(S, 'master')
        relabelled = whole[100:550, 50:350].repeat(2, 0).repeat(2, 1).view(Field)
        relabelled.S, relabelled.step, relabelled.at = S, 1, (0, 0)                     # a cut made larger, that calls itself the master
        for tell, what, um in (
                ('the master', whole, 4), ('its half', Field.of(a[::2, ::2], S, 2), None), ('no label', a[::2, ::2], None),
                ('a half that keeps its label', whole[::2, ::2], None), ('a cut', whole[100:400, 50:250], None), ('a cut as large', relabelled, None),
                ('theirs', 'theirs', None), ('a file as large', str(Path(HOME.name) / 'as-large.png'), None),
                ('a file from here', written(S, 'here', codes + 1), 4), ('made smaller here', written(S, 'smaller', codes[::2, ::2] + 2), 8),
                ('a crop from here', written(S, 'crop', codes[100:400, 50:250] + 3, Frame(S, crop=(50, 100, 200, 300))), 4),
                ('from the half master', written(S, 'half', codes[::2, ::2] + 4, Frame(S, crop=(0, 0, 300, 450)),
                                                 light=bench.photograph.fingerprint(S._find('half'))), None),
                ('of another photograph', written(S, 'other', codes + 5, stack='shell'), None),
                ('by code of somebody', written(S, 'code', codes + 6, code=True), None),
                ('of an older bench', written(S, 'old', codes + 7, light=None), None)):
            with self.subTest(tell):
                c = self.page(S)
                c.pane('it', what, box=(5, 5, 60, 90))
                c.bar(on='it')
                long, text = self.bar(c)
                said = text.split()[1]
                self.assertEqual(said == 'px', um is None, text)
                pixels = long / (c.box('it')[2] / c._source(c._stand(c._read())['it']['of']).wide)
                number = float(text.split()[0]) * {'mm': 1000, 'µm': 1, 'px': 1}[said]
                if um or tell != 'from the half master':                                # there it counts the half master's own
                    self.assertAlmostEqual(pixels * (um or 1) / number, 1, delta=.005)
                if um is None:
                    self.assertIn('counts pixels of', c.said)
                    with self.assertRaisesRegex(ValueError, 'no record says of which master|said of another master'):
                        c.bar(on='it', length=.1)

    def test_a_scale_is_said_of_one_master(self):
        a = self.slide(4)
        S = master_of(a, 'two-masters', more=[('half', a[::2, ::2].copy())])
        S.scale = 4
        before = S.scale
        S.master = 'half'
        self.assertIsNone(S.scale)
        c = self.page(S)
        c.pane('it', bench.field(S, 'master'), box=(5, 5, 60, 90))
        c.bar(on='it')
        self.assertTrue(self.bar(c)[1].endswith('px'))
        self.assertIn('was said of another master of 900 x 600 pixels', c.said)
        with self.assertRaisesRegex(ValueError, 'a pixel of the two is not the same'):
            S.scale = before
        with self.assertRaisesRegex(ValueError, 'a pixel of the two is not the same'):  # a slide merged at another size
            S.scale = dict(slide='a drawn slide', of=self.S, line=((8, 450), (592, 450)), every=100)
        S.master = 'master'
        self.assertEqual(S.scale.um, 4)
        self.S.scale = before                                                           # as large, and another photograph
        self.assertTrue(self.S.scale.how.startswith('given by the code'))
        S.scale = None
        for named, um in ((None, None), ('half', None), ('nobody', None), ('master', 4)):
            S.entry['scale'] = {'um_per_px': 4, 'source': {'kind': 'measured', 'slide': 'a drawn slide'}} | ({'master': named} if named else {})
            self.assertEqual(S.scale and S.scale.um, um, named)
            self.assertIn({None: 'does not say of which master', 'half': 'is of another master', 'nobody': 'does not say of which',
                           'master': ''}[named], scale.why(S))

    def test_fainter_rulings_between_are_not_passed_over(self):
        fine = 1 - self.drawn(4.17 * 2, noise=0) / self.drawn(4.17 * 2, noise=0).max(0)     # a ruling every 50 micrometres
        coarse = self.drawn(4.17)
        for deep in (.2, .5):                                                           # not counted as rulings, and counted as such
            with self.assertRaisesRegex(ValueError, 'fainter'):
                self.S.scale = dict(slide='a drawn slide', of=coarse * (1 - deep * fine), line=((60, 350), (1040, 350)), every=100)
    def test_a_bar_follows_a_picture_that_a_hand_makes_larger(self):
        S = master_of(self.slide(5), 'larger')
        c = self.page(S)
        c.pane('beetle', bench.field(S, 'master'), box=(5, 5, 40, 60))
        S.scale = 5
        c.bar(on='beetle', length=1)
        one = self.bar(c)
        c.hand('beetle', box=(5, 5, 80, 120), by='its person')
        two = self.bar(c)
        self.assertEqual((one[1], two[1]), ('1 mm', '1 mm'))
        self.assertAlmostEqual(two[0] / one[0], 2, delta=.01)

    def test_without_a_scale_it_counts_pixels(self):
        S = master_of(self.slide(5), 'no-scale')
        c = self.page(S)
        c.pane('beetle', bench.field(S, 'master'), box=(5, 5, 60, 90))
        c.bar(on='beetle')
        long, text = self.bar(c)
        self.assertEqual(text, '100 px')
        self.assertAlmostEqual(long, c.at('beetle', 200, 0)[0] - c.at('beetle', 100, 0)[0], places=6)
        self.assertIn('nobody knows how large one is', c.said)
        with self.assertRaisesRegex(ValueError, 'nobody knows how large one is'):
            c.bar(on='beetle', length=2)

    def test_one_scale_and_what_it_says_of_itself(self):
        S = self.S
        self.assertIsNone(S.scale)
        S.scale = 4.1
        self.assertEqual(S.scale.how, 'given by the code, and nobody said how it is known')
        S.scale = dict(magnification=2, pitch_um=3.76)
        self.assertEqual((S.scale.um, 'entered, not measured: 2 times' in S.scale.how), (1.88, True))
        S.entry['scale'] = {'um_per_px': 1.88, 'source': {'kind': 'measured', 'slide': 'stage micrometre'},         # as Strehl writes it,
                            'master': S.master.stem}                                    # and the master that it was read for
        self.addCleanup(S.entry.pop, 'scale')
        self.assertIsNone(S.scale.also)
        S.scale = 2.0
        self.assertIn('The subject in Strehl says 1.88 µm, measured on stage micrometre, as Strehl keeps it: they differ by 6 in 100', S.scale.said)
        S.scale = None
        self.assertEqual(S.scale.how, 'measured on stage micrometre, as Strehl keeps it')
        S.scale = dict(um_per_px=4, slide='stage micrometre')
        self.assertEqual(S.scale.how, 'given by the code, who names stage micrometre')
        with self.assertRaisesRegex(TypeError, "no 'found'"):
            S.scale = dict(um_per_px=4, slide='stage micrometre', found='over 9 rulings')
        S.scale = None
        for wrong in (0, -1, float('nan'), {'um_per_px': 2, 'source': {'kind': 'guessed'}}, {'um': 3},
                      {'um_per_px': 2, 'source': {'kind': 'entered', 'magnification': 2, 'pitch_um': 3.76}}):
            with self.assertRaises((ValueError, TypeError)):
                S.scale = wrong

    def test_the_rule_for_a_round_length_is_strehls(self):
        source = Path(bench.__file__).parents[2] / 'crates/strehl-edit/src/recipe-finishing.rs'
        if source.is_file():
            self.assertIn('let step = [1.0, 2.0, 5.0, 10.0]', source.read_text('utf-8'))
        for v, want in ((1.4, 1), (1.6, 2), (3.4, 2), (3.6, 5), (7.4, 5), (8, 10), (130, 100), (.26, .2)):
            self.assertAlmostEqual(scale.round_length(v), want)
        self.assertEqual([scale.label(v) for v in (500, 1500, 1000, .5)], ['500 µm', '1.5 mm', '1 mm', '0.5 µm'])


class Pixels(Page):
    """The marks as pixels: how much of the page each covers."""

    def drawn(self, mark, size=(60, 40), k=12):
        return draw.page([mark], size, k, (0, 0, 0))[..., 0].sum(dtype=np.float64) / 65535 / k ** 2

    def test_a_picture_over_the_edge_has_the_same_dots(self):
        """What hangs over the edge is not made, and what lies on the page is the same as on a page that has room for all of it."""
        a = (np.random.default_rng(1).random((180, 120, 3)) * 65535).astype(np.uint16)
        a[60:100, 20:90], dot = 9000, 25.4 / 300
        for size, tell in (((40, 60), 'made larger'), ((9, 13.5), 'made smaller')):
            at = [], []
            for page, corner, out in (((120, 130), (200 * dot, 200 * dot), at[0]), (tuple(.6 * v for v in size), (-40 * dot, -30 * dot), at[1])):
                c = self.page(page=page)
                c.pane('it', a, box=(*corner, *size))
                c.pane('lit', lambda g: g.behind([(100, 200), (400, 250), (300, 700)], gain=3), on='it')
                c.pane('area', lambda g: g.area([(50, 50), (500, 80), (90, 800)], 'amber', .5), on='it')
                out.append((c.picture(300), [round(v * 300 / 25.4) for v in c.box('it')]))
            (big, (x, y, w, h)), (small, (u, v, *_)) = at[0][0], at[1][0]
            n, m = min(h + v, small.shape[0]), min(w + u, small.shape[1])
            self.assertLess(u, 0)
            np.testing.assert_allclose(small[:n, :m].astype(int), big[y - v:y - v + n, x - u:x - u + m].astype(int), atol=2, err_msg=tell)

    def test_a_box_in_pixels_is_refused_in_words(self):
        c = self.page()
        with self.assertRaisesRegex(ValueError, r'millimetres of the page, and the page is 120 x 130 mm'):
            c.pane('it', 'theirs', box=(0, 0, 3000, 4000))
        c.pane('it', 'theirs', box=(0, 0, 60, 90))
        with self.assertRaisesRegex(ValueError, 'millimetres'):
            c.hand('it', box=(0, 0, 3000, 4000), by='p')
        with self.assertRaisesRegex(ValueError, 'millimetres'):
            c.pane('pen', lambda g: g.picture('theirs', (0, 0, 3000, 4000)))
        quiet(c.hand, 'it', box=(20, 20), by='p')
        self.assertEqual([round(v) for v in c.box('it')], [20, 20, 60, 90])
        c.hand('it', box=(500, 500), by='p')
        self.assertIn("'it' lies outside the page", c.said)

    def test_lines_and_areas_cover_what_they_should(self):
        L = lambda p, w, dash=None: M.mk.Line(np.array(p, float), w, (1, 1, 1), 1, dash, 'p', 'k')
        for wide in (.03, .1, .5, 2.0):
            for p in ([(5, 5), (45, 5)], [(5, 5), (45, 35)], [(5, 5.013), (45, 5.013)]):
                area = np.hypot(*np.subtract(p[1], p[0])) * wide
                self.assertAlmostEqual(self.drawn(L(p, wide)), area, delta=.02 * area + wide ** 2 + .01 * wide)
        self.assertAlmostEqual(self.drawn(L([(5, 5), (45, 5), (5, 5)], .5)), self.drawn(L([(5, 5), (45, 5)], .5)), delta=.01)      # there and back once
        self.assertAlmostEqual(self.drawn(L([(5, 5), (45, 5)], .2, (1, 1))), 4, delta=.8)
        A = lambda p: M.mk.Area(np.array(p, float), (1, 1, 1), 1, 'p', 'k')
        self.assertAlmostEqual(self.drawn(A([(5, 5), (35, 5), (5, 35)])), 450, delta=1.5)
        self.assertAlmostEqual(self.drawn(A([(5.01, 5.02), (5.31, 5.02), (5.31, 5.32), (5.01, 5.32)])), .09, delta=.006)
        self.assertAlmostEqual(self.drawn(A([(-20, -20), (20, -20), (20, 20), (-20, 20)])), 400, delta=1.5)        # over the edge

    def test_a_place_far_outside_is_refused_and_a_long_line_ends(self):
        c = self.page()
        c.pane('it', 'theirs', box=(5, 5, 60, 90))
        for far in (1e12, 1e7, float('inf'), float('nan')):
            for f in (lambda: c.pane('w', 'w', on='it', at=(far, 3), source='seen'), lambda: c.pane('w', 'w', box=(far, 3)),
                      lambda: c.pane('pen', lambda g: g.line([(1, 1), (far, 5)]), on='it'), lambda: c.pane('z', 'z', box=(1, 1), z=far),
                      lambda: c.pane('pen', lambda g: g.words('w', (3, far)))):
                with self.assertRaises(ValueError, msg=str(far)):
                    f()
        c.pane('w', 'w', on='it', at=(100, 100), source='seen')
        with self.assertRaises(ValueError):
            c.hand('w', at=(1e12, 100), by='p')
        self.assertEqual(set(c._stand(c._read())), {'it', 'w'})
        near = self.drawn(M.mk.Line(np.array([(5., 20.), (60., 20.)]), .5, (1, 1, 1), 1, None, 'p', 'k'))
        far = self.drawn(M.mk.Line(np.array([(5., 20.), (1e12, 20.)]), .5, (1, 1, 1), 1, None, 'p', 'k'))      # one that got in all the same
        self.assertAlmostEqual(near, far, delta=.01)

    def test_type_stands_where_it_was_set(self):
        f = faces.face('serif')
        line, wide = faces.run('HHHH', 40, f)
        for turn in (0, 90):
            w = M.mk.Words((20, 20), 'HHHH', line, wide, 40, 'serif', (1, 1, 1), 1, turn, 'p', 'k')
            a = draw.page([w], (80, 80), 12, (0, 0, 0))[..., 0] > 32767
            ys, xs = np.nonzero(a)
            x0, x1, y0, y1 = (v / 12 for v in (xs.min(), xs.max() + 1, ys.min(), ys.max() + 1))
            along, across = ((x0, x1), (y0, y1)) if not turn else ((y0, y1), (40 - x1, 40 - x0))
            self.assertTrue(20 <= along[0] < 21.5 and 20 + wide - 1.5 < along[1] <= 20 + wide + .2, (turn, along, wide))
            self.assertAlmostEqual(across[1], 20, delta=.15)                            # they stand on the line
            self.assertAlmostEqual(20 - across[0], .7 * 40 * faces.PT, delta=1)

    def test_a_pointer_never_runs_through_its_own_words(self):
        c = self.page()
        c.pane('it', 'theirs', box=(5, 5, 60, 90))
        x, y = c.at('it', 300, 450)
        for n, (dx, dy) in enumerate((a, b) for a in (-30, -12, -6, -1, 4, 20) for b in (-25, -9, 6, 25)):
            for source in ('seen', 'open'):
                c.pane('w', 'femur and so on', on='it', at=(300, 450), box=(x + dx, y + dy), source=source)
                marks = [m for m in c._lay()[0] if m.pane == 'w']
                x0, y0, x1, y1 = laid.box_round(next(m for m in marks if isinstance(m, M.mk.Words)))
                line = next(m.points for m in marks if m.key == 'line')
                for p, q in zip(line[:-1], line[1:]):
                    on = p + np.linspace(0, 1, 200)[:, None] * (q - p)
                    self.assertFalse(((on > (x0, y0)) & (on < (x1, y1))).all(1).any(), (dx, dy, source))

    def test_strips_leave_no_seam(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
        c.pane('large', 'Seam', box=(5, 5), size=150, face='serif', turn=20, strength=.5)
        c.pane('small', 'a line of type that stands where two strips meet', box=(5, 43), size=30)
        c.pane('lines', lambda g: [g.line([(3, 3), (110, 125)], 3, 'blue', dash=(9, 5)), g.area([(5, 60), (110, 20), (60, 120)], strength=.4)])
        kept = draw.STRIP
        try:
            draw.STRIP = 5000
            whole = c.picture()
            for draw.STRIP in (1024, 333):
                self.assertLessEqual(np.abs(c.picture().astype(int) - whole).max(), 16)       # of 65535
        finally:
            draw.STRIP = kept

    def most(self, work, dpi=300):
        """Bytes of private memory for each dot of a page of 330 x 330 mm that a program of its own draws, at its highest, read from
        outside; what the program holds before it draws is taken off."""
        import psutil
        import time
        head = ("import sys; sys.path.insert(0, sys.argv[1]); from bench import *; import numpy as np\n"
                "S = stack('shell'); c = compose(S, sys.argv[2], page=(330, 330)); a = np.full((900, 600), .5, np.float32)\n")
        high = []
        for i, script in enumerate((head, head + work)):
            file = Path(HOME.name) / f'{self.name}-{len(list(Path(HOME.name).glob(self.name + "-*")))}.png'
            run = subprocess.Popen([sys.executable, '-c', script, str(Path(__file__).parent), self.name, str(file)], stdout=subprocess.DEVNULL,
                                   stderr=subprocess.PIPE)
            its, most = psutil.Process(run.pid), 0
            while run.poll() is None:
                with contextlib.suppress(psutil.Error):
                    # In an environment of its own python.exe only starts the real Python: that one draws.
                    all_ = [p.memory_info() for p in (its, *its.children(recursive=True))]
                    most = max(most, sum(getattr(m, 'peak_pagefile', m.rss) for m in all_))
                time.sleep(.01)
            self.assertEqual(run.communicate()[1][-400:], b'')
            self.assertEqual(file.is_file(), bool(i))
            high.append(most)
        out = (high[1] - high[0]) / round(330 / 25.4 * dpi) ** 2
        self.assertGreater(out, 6)                  # it was drawn, and it was measured
        return out

    BOUND = 40                                      # bytes for each dot, as the page of compose says

    def test_the_memory_of_a_plate(self):
        self.assertLess(self.most(
            "c.pane('a', 'theirs', box=(1, 1, 215, 320)); c.pane('b', 'theirs', at=(300, 400), size=300, box=(220, 1, 100, 150))\n"
            "for i in range(10): c.pane(f'pointer {i}', 'a part', on='a', at=(300, 200 + 50 * i), source='seen')\n"
            "c.pane('title', 'A title of one line', box=(5, 5), size=48)\n"
            "c.write(sys.argv[3])\n"), self.BOUND)

    def test_the_memory_of_large_type(self):
        """A line of type is no dearer for its size: it is drawn letter by letter, and only where the page is."""
        for size, turn in ((144, 0), (900, 0), (900, 30)):
            self.assertLess(self.most(f"c.pane('large', 'The largest type there is', box=(5, 100), size={size}, turn={turn}); c.write(sys.argv[3])\n"),
                            self.BOUND, (size, turn))

    def test_the_memory_of_many_masks(self):
        self.assertLess(self.most(
            "c.pane('a', 'theirs', box=(1, 1, 215, 320)); part = np.zeros((900, 600), np.float32); part[300:340, 200:260] = 1\n"
            "for i in range(12): c.pane(f'mask {i}', lambda g: g.area(part, strength=.1), on='a')\n"
            "c.pane('all', lambda g: g.area(a, values=a), on='a'); c.write(sys.argv[3])\n"), self.BOUND)

    def test_a_page_too_large_for_this_pc(self):
        with self.assertRaisesRegex(MemoryError, 'fewer dots'):
            self.page(page=(4000, 4000), dpi=2400).picture()

    def test_a_smaller_picture_keeps_its_light(self):
        r = np.random.default_rng(1)
        a = r.integers(0, 65536, (377, 251, 3)).astype(np.uint16)
        light = lambda v: float(LOOK._light(v).mean(dtype=np.float64))
        self.assertAlmostEqual(light(draw.shrunk(a, (0., 0., 251., 377.), 70, 97)), light(a), places=4)
        self.assertGreater(abs(light(np.full((1, 1, 3), round(a.mean()), np.uint16)) - light(a)), .02)      # an average of codes fails it
        flat = draw.shrunk(np.full((90, 80, 3), 9000, np.uint16), (3.3, 4.1, 61.7, 70.2), 20, 23)
        self.assertLess(np.abs(flat - 9000.).max(), 7)
        np.testing.assert_allclose(draw.shrunk(a, (10., 20., 50., 60.), 50, 60).astype(int), a[20:80, 10:60], atol=7)
        over = draw.shrunk(np.full((50, 50, 3), 65535, np.uint16), (-50., 0., 100., 50.), 20, 10)
        self.assertEqual((int(over[:, :10].max()), int(over[:, 10:].min())), (0, 65535))

    def test_the_file(self):
        c = self.page(dpi=100)
        c.pane('beetle', 'theirs', box=(10, 20, 80, 90))
        out = Path(HOME.name) / f'{self.name}.png'
        quiet(c.write, out)
        import cv2
        a = cv2.imdecode(np.fromfile(out, np.uint8), cv2.IMREAD_UNCHANGED)
        self.assertEqual((a.dtype, a.shape), (np.uint16, (round(130 / .254), round(120 / .254), 3)))
        self.assertTrue(np.array_equal(a[..., ::-1], c.picture()))
        data = out.read_bytes()
        at = data.index(b'pHYs')
        self.assertEqual(struct.unpack('>IIB', data[at + 4:at + 13]), (3937, 3937, 1))
        for word in (b'tEXt', b'iTXt', b'eXIf', b'tIME', b'shell'):
            self.assertNotIn(word, data)
        with self.assertRaises(FileExistsError):
            c.write(out)
        with self.assertRaisesRegex(ValueError, 'beside a master'):
            c.write(self.S.master.parent / 'plate.png')
        self.assertFalse((self.S.master.parent / 'plate.png').exists())


class Writers(Page):
    """The same page as SVG and as PDF, read back by programs that have nothing to do with this one."""

    def full(self, shift=0.0):
        c = self.page(page=(127, 127))              # 1500 dots each way, whole
        c.pane('beetle', 'theirs', box=(20, 10, 60, 90))
        c.pane('eye', 'Käfer & <eye>', on='beetle', at=(300, 200), source='seen')
        c.pane('open', 'species', box=(90, 90), size=9, face='narrow', source='open')
        c.pane('title', 'Shell', box=(90 + shift, 100), size=24)
        c.pane('bold', 'NUMBER 1', box=(90, 115), size=10, face='narrow bold', strength=.6)

        def draws(g):
            g.line([(300, 500), (450, 640), (300, 780)], .8, 'blue', dash=(3, 2), strength=.8)
            g.line([(100, 500), (200, 640)], .3, ends='arrow')
            g.area([(200, 300), (420, 300), (200, 420), (420, 420)], 'amber', .5)              # it lies over itself
            g.words('turned', (500, 700), size=14, face='italic', turn=-90)
            g.behind([(120, 600), (250, 600), (250, 760), (120, 760)], gain=.3)
        c.pane('drawing', draws, on='beetle')
        return c

    def out(self, c, kind, **more):
        return quiet(c.write, Path(HOME.name) / f'{self.name}-{len(list(Path(HOME.name).glob(self.name + "-*")))}.{kind}', **more)[0]

    def off(self, a, b):
        """How much of the page two programs draw otherwise: the edges of letters and lines differ by a part of a dot."""
        import cv2
        a, b = (cv2.GaussianBlur(v.astype(np.float32), (0, 0), 1.5) for v in (a, b))
        return float((np.abs(a - b).max(2) > 24).mean())

    def pdf_page(self, file):
        import pypdfium2
        d = pypdfium2.PdfDocument(file)
        self.addCleanup(d.close)
        self.assertEqual(len(d), 1)
        return d[0]

    def test_a_pdf_is_the_page(self):
        c = self.full()
        page = self.pdf_page(self.out(c, 'pdf'))
        np.testing.assert_allclose(page.get_size(), [360, 360], atol=.01)
        drawn = page.render(scale=300 / 72).to_numpy()[..., 2::-1]
        ours = c.picture(300) / 257.
        self.assertEqual(drawn.shape, ours.shape)
        self.assertLess(self.off(ours, drawn), .0005)
        self.assertGreater(self.off(self.full(shift=.5).picture(300) / 257., drawn), .001)      # half a millimetre fails it
        text = page.get_textpage().get_text_range()
        for word in ('Käfer & <eye>', 'species', 'Shell', 'NUMBER 1', 'turned'):
            self.assertIn(word, text)
        found = page.get_textpage().search('Shell').get_next()
        self.assertEqual(found[1], 5)
        kinds = [o.type for o in page.get_objects()]
        self.assertEqual((kinds.count(3), kinds.count(1)), (1, 5))                      # one picture, five lines of type
        self.assertGreater(kinds.count(2), 6)                                           # and lines that are lines

    def test_an_svg_is_the_page(self):
        import xml.etree.ElementTree as ET
        c = self.full()
        file = self.out(c, 'svg')
        root = ET.parse(file).getroot()
        s = '{http://www.w3.org/2000/svg}'
        self.assertEqual((root.get('width'), root.get('viewBox')), ('127mm', '0 0 127 127'))
        self.assertEqual({e.text for e in root.iter(s + 'text')}, {'Käfer & <eye>', 'species', 'Shell', 'NUMBER 1', 'turned'})
        self.assertEqual((len(list(root.iter(s + 'image'))), {g.get('data-pane') for g in root.iter(s + 'g')}),
                         (1, {'beetle', 'eye', 'open', 'title', 'bold', 'drawing'}))
        self.assertGreater(len(list(root.iter(s + 'path'))), 6)
        text = file.read_text('utf-8')
        self.assertEqual(text.count('http'), 1)                                         # nothing is fetched from anywhere
        if EDGE is None:
            self.skipTest('no Edge here: the SVG was read, and not looked at')
        import cv2
        shot = Path(HOME.name) / f'{self.name}-shot.png'
        subprocess.run([EDGE, *QUIET, '--hide-scrollbars', '--force-color-profile=srgb', '--disable-lcd-text',
                        f'--user-data-dir={HOME.name}/edge', '--force-device-scale-factor=3.125', '--window-size=480,480',
                        f'--screenshot={shot}', file.as_uri()], capture_output=True, timeout=120)
        drawn = cv2.imdecode(np.fromfile(shot, np.uint8), cv2.IMREAD_COLOR)[..., ::-1]
        ours = c.picture(300) / 257.
        self.assertEqual(drawn.shape, ours.shape)
        self.assertLess(self.off(ours, drawn), .0015)                                   # Edge draws its letters a little stronger
        self.assertGreater(self.off(self.full(shift=.5).picture(300) / 257., drawn), .003)

    def test_the_picture_in_them_has_lost_nothing(self):
        c = self.page(page=(127, 127))
        c.pane('beetle', 'theirs', box=(20, 10, 60, 90))
        ours = np.round(c.picture() / 257.).astype(np.uint8)
        page = self.pdf_page(self.out(c, 'pdf'))
        image = next(o for o in page.get_objects() if o.type == 3)
        inside = image.get_bitmap(render=False).to_numpy()[..., ::-1]
        x, y, w, h = (round(v * 300 / 25.4) for v in c.box('beetle'))
        self.assertTrue(np.array_equal(inside, ours[y:y + h, x:x + w]))

    def test_words_as_shapes(self):
        c = self.full()
        ours = c.picture(300) / 257.
        for outlines, may in ((True, True), (False, False)):
            fonts = [faces.face(w) for w in faces.FACES]
            kept = [f.may for f in fonts]
            try:
                for f in fonts:
                    f.may = may
                file, said = quiet(c.write, Path(HOME.name) / f'{self.name}-{outlines}.pdf', outlines=outlines)
                page = self.pdf_page(file)
                self.assertIn('are shapes, ' + ('as asked' if outlines else 'for their makers do not let'), said)
                self.assertNotIn('can be searched', said)
                self.assertNotIn('FontFile2', file.read_bytes().decode('latin-1'))
                self.assertEqual(page.get_textpage().get_text_range(), '')
                self.assertLess(self.off(ours, page.render(scale=300 / 72).to_numpy()[..., 2::-1]), .0005)
                svg = self.out(c, 'svg', outlines=outlines).read_text('utf-8')
                self.assertEqual(('<text' in svg, '@font-face' in svg, 'aria-label="Shell"' in svg), (False, False, True))
            finally:
                for f, v in zip(fonts, kept):
                    f.may = v

    def test_what_a_file_does_not_tell(self):
        c = self.full()
        for kind in ('svg', 'pdf'):
            one, two = self.out(c, kind), self.out(c, kind)
            self.assertEqual(one.read_bytes(), two.read_bytes())                        # no clock in it
            for word in (Path(HOME.name).name, 'theirs.png', 'CreationDate', 'Users'):
                self.assertNotIn(word.encode(), one.read_bytes())
            with self.assertRaises(FileExistsError):
                c.write(one)
        for file, more, word in (('x.docx', {}, 'png, .svg or .pdf'), ('x.png', {'outlines': True}, 'holds dots')):
            with self.assertRaisesRegex(ValueError, word):
                c.write(Path(HOME.name) / file, **more)


class Browser:
    """Edge without a window and with a profile of its own, and a mouse and keys that the page cannot tell from a hand's."""

    def __init__(self, file):
        import time
        import urllib.request
        import websocket
        self.home = tempfile.mkdtemp(prefix='edge-', dir=HOME.name)
        self.run = subprocess.Popen([EDGE, *QUIET, '--remote-debugging-port=0', '--remote-allow-origins=*', '--window-size=1500,950',
                                     f'--user-data-dir={self.home}', file.as_uri()], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        port, end, self.many = Path(self.home) / 'DevToolsActivePort', time.time() + 40, 0
        while True:
            with contextlib.suppress(OSError, ValueError, StopIteration):
                number = port.read_text().split()[0]
                pages = json.load(urllib.request.urlopen(f'http://127.0.0.1:{number}/json', timeout=5))
                where = next(p['webSocketDebuggerUrl'] for p in pages if p['type'] == 'page' and p['url'].startswith('file:'))
                break
            if time.time() > end:
                self.close()
                raise TimeoutError('Edge did not answer')
            time.sleep(.1)
        self.line = websocket.create_connection(where, timeout=30)
        while self.js("document.readyState + (typeof things)") != 'completeobject':
            time.sleep(.05)
        self.js('document.fonts.ready.then(() => 1)')

    def say(self, method, **given):
        self.many += 1
        self.line.send(json.dumps({'id': self.many, 'method': method, 'params': given}))
        while True:
            got = json.loads(self.line.recv())
            if got.get('id') == self.many:
                return got['result']

    def js(self, what):
        got = self.say('Runtime.evaluate', expression=what, returnByValue=True, awaitPromise=True)
        if 'exceptionDetails' in got:
            raise RuntimeError(got['exceptionDetails'])
        return got['result'].get('value')

    def mouse(self, kind, x, y, **more):
        self.say('Input.dispatchMouseEvent', type=kind, x=x, y=y, **{'button': 'left', 'clickCount': 1} | more)

    def seen(self, x, y):
        """Where a place of the page, in mm, is in the window."""
        return self.js(f"(() => {{ const r = desk.getBoundingClientRect(); return [r.left + left + {x} * scale, r.top + top_ + {y} * scale]; }})()")

    def drag(self, a, b):
        (x0, y0), (x1, y1) = self.seen(*a), self.seen(*b)
        self.mouse('mousePressed', x0, y0)
        for i in range(1, 6):
            self.mouse('mouseMoved', x0 + (x1 - x0) * i / 5, y0 + (y1 - y0) * i / 5)
        self.mouse('mouseReleased', x1, y1)

    def click(self, a, window=False):
        x, y = a if window else self.seen(*a)
        self.mouse('mousePressed', x, y)
        self.mouse('mouseReleased', x, y)
        self.js('new Promise(f => setTimeout(f, 30))')

    def press(self, what):
        """A button, by what stands on it."""
        self.click(self.button(what)[:2], window=True)

    def key(self, key, held=0):
        for kind in ('keyDown', 'keyUp'):
            self.say('Input.dispatchKeyEvent', type=kind, key=key, code=key, modifiers=held,
                     windowsVirtualKeyCode={'Delete': 46, 'Escape': 27, 'ArrowRight': 39, 'z': 90}[key])

    def telephone(self, wide=390, high=844):
        """From now on the window is a telephone's, and what touches it is a finger."""
        import time
        self.say('Emulation.setDeviceMetricsOverride', width=wide, height=high, deviceScaleFactor=3, mobile=True)
        self.say('Emulation.setTouchEmulationEnabled', enabled=True, maxTouchPoints=5)
        self.say('Page.reload')
        time.sleep(.5)
        while self.js("document.readyState + (typeof things)") != 'completeobject':
            time.sleep(.05)

    def fingers(self, *paths, steps=6):
        """Each path is where one finger begins and ends, in the window. One that stays is a tap."""
        a = np.array(paths, float)
        many = steps if (a[:, 0] != a[:, 1]).any() else 0
        for i in range(many + 1):
            now = a[:, 0] + (a[:, 1] - a[:, 0]) * i / max(many, 1)
            self.say('Input.dispatchTouchEvent', type='touchMove' if i else 'touchStart',
                     touchPoints=[{'x': float(x), 'y': float(y), 'id': n} for n, (x, y) in enumerate(now)])
        self.say('Input.dispatchTouchEvent', type='touchEnd', touchPoints=[])
        self.js('new Promise(f => setTimeout(f, 30))')

    def tap(self, *at):
        self.fingers((at, at))

    def button(self, what):
        """Where a button is and how large: middle x, y, width, height."""
        return self.js(f"(() => {{ const r = [...document.querySelectorAll('button')].find(b => b.textContent === {json.dumps(what)}).getBoundingClientRect();"
                       " return [r.left + r.width / 2, r.top + r.height / 2, r.width, r.height]; })()")

    def close(self):
        with contextlib.suppress(Exception):
            self.say('Browser.close')
        with contextlib.suppress(Exception):
            self.line.close()
        try:
            self.run.wait(20)
        except subprocess.TimeoutExpired:
            self.run.kill()


class ByHand(Hands):
    """The same with a mouse, on the page that a person opens; and what its button copies."""

    def opened(self, c):
        if EDGE is None:
            self.skipTest('no Edge here: the page by hand was not tried')
        if not importlib.util.find_spec('websocket'):
            self.skipTest('websocket-client is not here: the page by hand was not tried')
        file, _ = quiet(c.by_hand, Path(HOME.name) / f'{self.name}-{len(list(Path(HOME.name).glob(self.name + "-*")))}.html')
        b = Browser(file)
        self.addCleanup(b.close)
        return b

    def middle(self, c, name):
        w = self.told(c)[0][name]
        x0, y0, x1, y1 = M.laid.box_round(w)
        return (x0 + x1) / 2, (y0 + y1) / 2

    def ends(self, c):
        return {m.pane: m.points.mean(0) for m in c._lay()[0] if m.key == 'end'}

    def test_a_mouse_moves_retypes_and_removes_and_all_three_stand(self):
        c = self.code()
        b = self.opened(c)
        self.assertEqual(b.js("$('text').value"), '')
        ends, words = self.ends(c), {n: m.at for n, m in self.told(c)[0].items()}
        b.drag(self.middle(c, 'shield'), np.add(self.middle(c, 'shield'), (-6, 12)))
        b.drag(ends['shield'], c.at('beetle', 420, 200))                                # and its other end
        b.click(self.middle(c, 'suture'))
        b.say('Input.insertText', text='Naht "quer" & <schräg>')                        # the words are marked, so typing goes over them
        b.click(self.middle(c, 'tibia'))
        b.press('Take away')
        text = b.js("$('text').value")
        self.assertEqual(text.count('\n'), 5)
        b.press('Copy my changes')
        self.assertIn('C', b.js("$('after').textContent"))
        quiet(c.read, text)
        now, told = self.ends(c), self.told(c)[0]
        np.testing.assert_allclose(np.subtract(told['shield'].at, words['shield']), (-6, 12), atol=.08)
        np.testing.assert_allclose(now['shield'], c.at('beetle', 420, 200), atol=.08)
        self.assertEqual((told['suture'].text, 'tibia' in told), ('Naht "quer" & <schräg>', False))
        by_hand = c.picture(100)
        self.assertTrue(np.array_equal(self.code().picture(100), by_hand))              # the code runs again
        self.assertIn("'Naht \"quer\" & <schräg>' (by its person)", c.said)
        quiet(c.read, text)                                                             # the same text twice does no harm
        self.assertTrue(np.array_equal(c.picture(100), by_hand))
        again = self.opened(c)                                                          # the next page begins where this one ended
        self.assertEqual(again.js("things.filter(x => x.t.kind === 'words').map(x => x.now.text)"), ['shield', 'Naht "quer" & <schräg>'])

    def test_what_the_window_shows_is_what_the_page_becomes(self):
        import base64
        import cv2
        c = self.code()
        c.pane('open', 'who is it?', box=(4, 4), source='open')
        c.pane('folded', 'words that are folded because the box that they stand in is narrow', box=(4, 20, 20), size=9)
        b = self.opened(c)
        b.drag(self.middle(c, 'shield'), np.add(self.middle(c, 'shield'), (3, 9)))
        b.drag(self.ends(c)['suture'], c.at('beetle', 220, 600))
        b.drag((8, 6), (12, 10))
        b.drag((10, 22), (10, 60))
        b.drag(self.middle(c, 'tibia'), np.add(c.at('beetle', 480, 640), (0, 14)))      # its line now comes from right above it
        b.js("choose(null); hits.style.display = 'none'")
        r = b.js("(() => { const r = desk.getBoundingClientRect(); return [r.left + left, r.top + top_, scale]; })()")
        shot = b.say('Page.captureScreenshot', format='png', clip=dict(x=r[0], y=r[1], width=120 * r[2], height=130 * r[2], scale=300 / 25.4 / r[2]))
        seen = cv2.imdecode(np.frombuffer(base64.b64decode(shot['data']), np.uint8), 1)[..., ::-1]
        quiet(c.read, b.js("$('text').value"))
        self.assertLess(max(self.apart(c, seen).values()), .02)
        for tell, wrong in (('a short name 1 mm off', lambda: c.hand('open', box=(9, 8), by='p')),
                            ('the end of a pointer 20 pixels off', lambda: c.hand('suture', at=(240, 600), by='p'))):
            wrong()
            self.assertGreater(max(self.apart(c, seen).values()), .05, tell)
            quiet(c.undo, by='p')
        self.assertLess(max(self.apart(c, seen).values()), .02)

    def apart(self, c, seen):
        """For each thing that a hand can move: how much of a small box round it another program shows otherwise. The two pictures are laid on
        each other first, by the whole page, for the window may begin a part of a dot beside the file."""
        import cv2
        k = seen.shape[1] / c.size[0]
        ours = cv2.resize((c.picture(300) / 257.).astype(np.float32), seen.shape[1::-1], interpolation=cv2.INTER_AREA)
        soft = [cv2.GaussianBlur(np.asarray(v, np.float32), (0, 0), 1) for v in (ours, seen)]
        (x, y), _ = cv2.phaseCorrelate(*(v.mean(2) for v in soft))
        self.assertLess(np.hypot(x, y), 1.5)                                            # more than that is no part of a dot
        soft[0] = cv2.warpAffine(soft[0], np.float32([[1, 0, x], [0, 1, y]]), seen.shape[1::-1], borderMode=cv2.BORDER_REPLICATE)
        differs, out = np.abs(soft[0] - soft[1]).max(2) > 64, {}
        for m in c._lay()[0]:
            if m.key == 'end':
                box = (*(m.points.min(0) - 1), *(m.points.max(0) + 1))
            elif isinstance(m, M.mk.Words):
                box = np.add(M.laid.box_round(m), (-.5, -.5, .5, .5))
            else:
                continue
            x0, y0, x1, y1 = (max(0, round(float(v) * k)) for v in box)
            out[m.pane, m.key] = float(differs[y0:y1, x0:x1].mean())
        return out

    def test_a_drawing_by_hand(self):
        c = self.page()
        c.pane('beetle', 'theirs', box=(30, 10, 60, 100))
        c.pane('ring', lambda g: g.line([(200, 300), (300, 300), (300, 450)], .4, name='edge'), on='beetle')
        c.pane('free', lambda g: [g.area([(100, 20), (112, 20), (112, 40)], strength=1), g.words('a word', (100, 60)), g.line([(100, 80), (112, 80)])])
        b = self.opened(c)
        b.drag(c.at('beetle', 250, 300), np.add(c.at('beetle', 250, 300), (0, 5)))      # the whole line
        b.drag(np.add(c.at('beetle', 300, 450), (0, 5)), np.add(c.at('beetle', 300, 450), (7, 5)))      # and then its last point
        b.drag((109, 24), (109, 30))
        b.drag((103, 59), (103, 69))
        b.click((106, 80))
        b.key('Delete')
        quiet(c.read, b.js("$('text').value"))
        now = c.marks('ring')['edge']['points']
        down = 5 / laid_pixel(c, 'beetle')
        np.testing.assert_allclose(now, [(200, 300 + down), (300, 300 + down), (300 + down * 7 / 5, 450 + down)], atol=1)
        free = c.marks('free')
        np.testing.assert_allclose(free['area 1']['points'], [(100, 26), (112, 26), (112, 46)], atol=.08)
        np.testing.assert_allclose(free['words 1']['at'], (100, 70), atol=.08)
        self.assertTrue(free['line 1']['off'])

    def test_undo_new_words_and_a_page_opened_again(self):
        c = self.code()
        c.bar(on='beetle')
        b = self.opened(c)
        b.drag(self.middle(c, 'shield'), np.add(self.middle(c, 'shield'), (0, 12)))
        b.key('z', 2)
        self.assertEqual(b.js("$('text').value"), '')
        b.press('New words')
        b.say('Input.insertText', text='from above')
        b.js('desk.focus()')
        b.key('ArrowRight')
        x, y = c.box('beetle')[0] + 2, c.box('beetle')[1] + c.box('beetle')[3] + 6
        b.drag((x, y), (x - 10, y + 2))                                                 # the size bar
        text = b.js("$('text').value")
        self.assertEqual(text.count('\n'), 3)
        b.say('Page.reload')
        b.js('new Promise(f => setTimeout(f, 600))')
        self.assertEqual(b.js("$('text').value"), text)                                 # what was not copied yet is not lost
        quiet(c.read, text)
        self.assertEqual(self.told(c)[0]['words 1'].text, 'from above')
        bar = next(m for m in c._lay()[0] if m.pane == 'bar' and isinstance(m, M.mk.Line))
        np.testing.assert_allclose(bar.points[0], (x - 12, y + 2), atol=.08)

    def test_a_telephone(self):
        """The same three changes with fingers on 390 x 844 points; none of them needs a mouse, a hover or a permission."""
        c = self.code()
        b = self.opened(c)
        b.telephone(844, 390)                                                           # on its side: nothing lies on anything else
        b.tap(*b.seen(*self.ends(c)['suture']))
        parts = b.js("['how', 'one', 'more', 'list', 'send'].map(n => { const r = $(n).getBoundingClientRect(); return [r.top, r.bottom, $(n).scrollHeight - $(n).clientHeight]; })")
        self.assertTrue(all(q[0] >= p[1] - .5 for p, q in zip(parts, parts[1:])) and parts[2][1] < 390 and not any(p[2] for p in parts), parts)
        b.telephone()
        self.assertEqual(b.js('[finger, innerWidth]'), [True, 390])
        self.assertIn('Tap a word on the page.', b.js("$('how').textContent"))
        self.assertTrue(b.js("(() => { const r = $('how').getBoundingClientRect(); return r.top >= 0 && r.bottom < 140 && document.documentElement.scrollHeight <= innerHeight; })()"))
        words, ends = {n: m.at for n, m in self.told(c)[0].items()}, self.ends(c)

        def middle(name):
            return b.js(f"(() => {{ const r = rim(things.find(x => x.t.pane === {json.dumps(name)})); return [(r[0] + r[2]) / 2, (r[1] + r[3]) / 2]; }})()")
        x, y = b.seen(*middle('shield'))
        b.fingers(((x, y), (x - 40, y + 40)))                                           # not chosen yet: a finger moves the page only
        self.assertEqual(b.js("$('text').value"), '')
        b.tap(*b.button('Whole page')[:2])
        b.tap(*(np.add(b.seen(*middle('shield')), (3, 9))))                             # a finger is not exact
        self.assertEqual(b.js('chosen.t.pane'), 'shield')
        self.assertGreater(b.js("chosen.t.size * PT * scale"), 11)                      # and now the words can be read
        self.assertGreaterEqual(b.js("2 * document.querySelector('.ring').getAttribute('r') * scale"), 40)
        k, at = b.js('scale'), b.seen(*b.js('ring(chosen, 0)'))
        self.assertGreater(np.hypot(*np.subtract(at, b.seen(*ends['shield']))), 40)     # beside the end, which no finger hides
        b.fingers((at, np.add(at, (30, 40))))
        at = b.seen(*middle('shield'))
        b.fingers((at, np.add(at, (-10, 50))))
        b.tap(*b.seen(*middle('suture')))
        self.assertEqual(b.js('chosen.t.pane'), 'suture')
        b.js("$('words').focus(); $('words').select()")
        b.say('Emulation.setDeviceMetricsOverride', width=390, height=480, deviceScaleFactor=3, mobile=True)       # its keys come up
        b.js('new Promise(f => setTimeout(f, 500))')
        self.assertTrue(b.js("(() => { const r = $('words').getBoundingClientRect(), q = document.querySelector('.chosen').getBoundingClientRect(), d = desk.getBoundingClientRect();"
                             " return r.bottom <= innerHeight && q.top >= d.top && q.bottom <= d.bottom; })()"))
        b.say('Input.insertText', text='Naht')
        b.say('Emulation.setDeviceMetricsOverride', width=390, height=844, deviceScaleFactor=3, mobile=True)
        b.js("document.activeElement.blur(); new Promise(f => setTimeout(f, 100))")
        b.tap(*b.button('Whole page')[:2])
        b.tap(*b.seen(*ends['tibia']))                                                  # by the end of its line
        self.assertEqual(b.js('chosen.t.pane'), 'tibia')
        for name in ('Take away', 'Whole page', 'New words', 'Undo', 'Copy my changes'):
            self.assertGreaterEqual(min(b.button(name)[2:]), 44, name)
        b.tap(*b.button('Take away')[:2])
        before = b.js('scale')
        b.fingers(((150, 300), (100, 300)), ((250, 300), (300, 300)))                   # two fingers
        self.assertAlmostEqual(b.js('scale') / before, 2, delta=.05)
        b.js("document.execCommand = () => false")                                      # a browser that refuses to copy
        b.tap(*b.button('Copy my changes')[:2])
        self.assertIn('Hold a finger on the text above', b.js("$('after').textContent"))
        self.assertTrue(b.js("(() => { const t = $('text'), r = t.getBoundingClientRect(); return r.height > 60 && r.bottom < innerHeight && t.selectionEnd === t.value.length"
                             " && getComputedStyle(t).userSelect === 'text'; })()"))
        quiet(c.read, b.js("$('text').value"))
        now, told = self.ends(c), self.told(c)[0]
        np.testing.assert_allclose(now['shield'], ends['shield'] + np.divide((30, 40), k), atol=.1)
        np.testing.assert_allclose(np.subtract(told['shield'].at, words['shield']), np.divide((-10, 50), k), atol=.1)
        self.assertEqual((told['suture'].text, 'tibia' in told), ('Naht', False))
        by_hand = c.picture(100)
        self.assertTrue(np.array_equal(self.code().picture(100), by_hand))

    def test_a_text_that_was_changed_on_the_way(self):
        c = self.code()
        good = f'strehl page 1 "{self.name}"\n"shield" box 5 100\n"suture" text "Naht"\n"tibia" off\nend 3'
        as_it_was = c.file.read_text('utf-8')
        for bad, word in ((good.replace('\nend 3', ''), 'cut off'), (good.replace('"tibia" off\n', ''), 'says 3 changes and holds 2'),
                          (good.replace('box 5 100', 'box 5'), 'changed on the way'), (good.replace('"tibia"', '"tibla"'), 'no pane is called'),
                          (good.replace(self.name, 'another'), 'belong to the page'), ('move the shield, please', 'not the lines'),
                          (good + '\n' + good, 'two texts'), (good.replace('page 1', 'page 2'), 'first form'),
                          (good.replace('"tibia" off', '"tibia" size 90'), 'changed on the way'),
                          (good.replace('"tibia" off', '"beetle" text "x"'), 'cannot change')):
            with self.assertRaises((ValueError, LookupError, TypeError)) as why:
                quiet(c.read, bad)
            self.assertIn(word, str(why.exception))
            self.assertEqual(c.file.read_text('utf-8'), as_it_was, bad)                 # all of it, or nothing
        chat = 'Here you are:\n> ' + good.replace('"', '”').replace('\n', '\r\n> \r\n>  ') + '\nThanks!'
        quiet(c.read, chat)                                                             # as a chat quotes it, with round quotes
        self.assertEqual(self.stands(c), (True, True, True))

    def test_the_file_reaches_nowhere(self):
        c = self.code()
        file, _ = quiet(c.by_hand, Path(HOME.name) / f'{self.name}.html')
        text = file.read_text('utf-8')
        self.assertIn("default-src 'none'", text)
        self.assertEqual(set(re.findall(r'https?://[^"\']*', text)), {'http://www.w3.org/2000/svg'})
        for word in (Path(HOME.name).name, 'theirs.png', 'Users'):
            self.assertNotIn(word, text)
        with self.assertRaisesRegex(ValueError, '.html'):
            c.by_hand('plate.htm')


class Reviewed(unittest.TestCase):
    """What the readers of this step found, each as its own test and in its reader's words."""

    def test_the_readers_tests(self):
        folder = Path(__file__).parents[1] / 'experiments/agent-toolbox-build/p5/reviews'
        env = os.environ | {'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4'}
        for file in sorted(folder.glob('*-tests.py')):
            with self.subTest(file.name):
                got = subprocess.run([sys.executable, str(file)], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env)
                self.assertEqual(got.returncode, 0, got.stderr[-3000:])


@unittest.skipUnless(PROGRAM, 'BENCH_PROGRAM names no strehl: the live photograph is not looked at')
class Live(Page):
    def test_a_live_pane_follows_the_photograph_and_a_pinned_one_stays(self):
        home, S = Path(HOME.name), self.S
        quiet(bench.develop, S, name='kept')
        c = self.page()
        c.pane('live', S, box=(5, 5, 50, 80))
        c.pane('pinned', 'kept', box=(60, 5, 50, 80))
        k = c.dpi / 25.4
        part = lambda a, n: (lambda b: a[round(b[1] * k):round((b[1] + b[3]) * k), round(b[0] * k):round((b[0] + b[2]) * k)])(c.box(n))
        before = quiet(c.picture)[0]
        self.assertTrue(np.array_equal(part(before, 'live'), part(before, 'pinned')))
        (home / 'edits.json').write_text(json.dumps({'version': 1, 'global': {'exposure': -1.0}}))
        S.entry['settings'] = 'edits.json'                                              # a step of the photograph
        self.addCleanup(S.entry.pop, 'settings', None)
        after = quiet(c.picture)[0]
        self.assertFalse(np.array_equal(part(after, 'live'), part(before, 'live')))
        self.assertTrue(np.array_equal(part(after, 'pinned'), part(before, 'pinned')))
        (home / 'edits.json').write_text(json.dumps({'version': 1}))                    # and its undo
        self.assertTrue(np.array_equal(part(quiet(c.picture)[0], 'live'), part(before, 'live')))

    def test_an_undo_in_the_history_reaches_the_page(self):
        """The real thing: a step and its undo by the program that keeps the photograph's history."""
        from bench import history
        try:
            history._program()
        except FileNotFoundError:
            self.skipTest('BENCH_HISTORY names no strehl-history')
        home, S = Path(HOME.name), self.S
        (home / 'own.json').write_text(json.dumps({'version': 1}))
        S.entry['settings'] = 'own.json'
        self.addCleanup(S.entry.pop, 'settings', None)
        c = self.page()
        c.pane('live', S, box=(5, 5, 50, 80))
        before = quiet(c.picture)[0]
        quiet(history.record, S, {'exposure': -1.0}, name='deeper')
        after = quiet(c.picture)[0]
        self.assertGreater(LOOK._light(before).mean(), 1.5 * LOOK._light(after).mean())
        self.assertIn('as it stands now, by its history', c.said)
        quiet(history.undo, S, step='deeper')
        self.assertTrue(np.array_equal(quiet(c.picture)[0], before))

    def test_a_place_under_a_frame_that_is_turned(self):
        S = self.S
        S.frame = dict(turn=90, crop=(40, 60, 500, 780), margin=10)
        self.addCleanup(setattr, S, 'frame', None)
        c = self.page()
        c.pane('live', S, box=(5, 5, 100, 80))
        x, y = small.PLACES['glint']
        a, k = quiet(c.picture)[0], c.dpi / 25.4

        def middle(a, r):                           # of the light that stands above what is round it
            w = LOOK._light(a).sum(2) if a.dtype == np.uint16 else a.sum(2)
            w = np.clip(w - .5 * w.max(), 0, None)
            ys, xs = np.indices(w.shape)
            return np.array([(xs * w).sum(), (ys * w).sum()]) / w.sum() - r
        true = np.array([x, y]) + middle(small.light()[y - 6:y + 7, x - 6:x + 7], 6)
        mx, my = c.at('live', *true)
        px, py = int(mx * k), int(my * k)
        seen = middle(a[py - 15:py + 16, px - 15:px + 16], 15) + (px + .5, py + .5)
        self.assertLess(np.hypot(*(seen - np.multiply((mx, my), k))), .6 * k * laid_pixel(c, 'live'))   # a pixel of the master off fails it
        self.assertEqual(c.where(*c.at('live', x, y)), ('live', x, y))
        print('off by', seen - np.multiply((mx, my), k), 'dots; a pixel of the master is', k * laid_pixel(c, 'live'))


def laid_pixel(c, name):
    return c._place(c._picture(name, name)).a_pixel


if __name__ == '__main__':
    unittest.main(verbosity=1)

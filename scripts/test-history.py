"""Checks of the history from outside Rust: python scripts/test-history.py, with BENCH_HISTORY naming a built
strehl-history. Every photograph is a made one in a scratch folder. `python scripts/test-history.py hand <folder>
<name> <slider> <n>` is one of the two programs of check 10, `made <folder>` writes the history of check 13, and `read <folder>` prints `S.history()` of
it."""
import concurrent.futures
import contextlib
import hashlib
import inspect
import io
import itertools
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import types
import unittest
import unittest.mock
import warnings

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bench import history as h                                                              # noqa: E402

PLAIN = {'version': 1, 'global': {k: 0.0 for k in h.SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}
SHELL = {'id': 'shell', 'name': 'shell', 'note': '', 'feather': 0.2, 'enabled': True,
         'shape': {'kind': 'ellipse', 'center': [0.5, 0.5], 'radius': [0.2, 0.2]}, 'adjustments': {}}


def missing():
    """What the checks lack, in one line; '' where the program that keeps the history is there."""
    try:
        h._program()
    except FileNotFoundError as why:
        return f'NOT RUN: {why}. The checks that need none run'
    return ''


NOT_THERE = missing()


def _skips():
    raise unittest.SkipTest('NOT RUN: BENCH_HISTORY names no strehl-history')


if NOT_THERE:
    h._program = _skips             # whatever asks the program ends its test there, in plain words


class Case(unittest.TestCase):
    """Without the program a test ends where it first asks it, and not one of its parts after the other."""

    def subTest(self, *a, **k):
        return contextlib.nullcontext() if NOT_THERE else super().subTest(*a, **k)


class Photograph(h.Kept):
    """What the bench's stack has, and no more: 600 x 900 upright, its file lying on its side."""

    size, turn = (600, 900), 1

    def __init__(self, folder, author=None, settings=True):
        self.folder, self.author = pathlib.Path(folder), author
        self.settings_file = self.folder / 'made.strehl-edits.json' if settings else None
        if settings and not self.settings_file.exists():
            self.settings_file.write_text(json.dumps(PLAIN | {'regions': [SHELL]}), 'utf-8')

    @property
    def file(self):
        return self.folder / 'made.strehl-history.jsonl'


def person(S, what, **ask):
    """The person's hand, as the desktop will have it."""
    ask = {'call': what, 'edits': h._edits(S)} | ask
    run = subprocess.run([str(h._program()), '--person'], input=json.dumps(ask), capture_output=True, text=True,
                         encoding='utf-8')
    got = json.loads(run.stdout)
    if 'refused' in got:
        raise h.Refused(got['refused'])
    return got


def slide(S, **sliders):
    now = person(S, 'begin')['settings']
    now['global'] |= sliders
    return person(S, 'step', settings=now)


def hand(folder, name, slider, n):
    S = Photograph(folder, name)
    for i in range(1, int(n) + 1):
        h._ask(S, 'begin')
        h.record(S, {slider: i / 2})


def made(folder):
    """A history to read: two nights' work on one made photograph, by two agents and a person."""
    S, T = Photograph(folder, 'evening agent'), Photograph(folder, 'night agent')
    h.record(S, {'exposure': -0.25}, name='calmer', why='the shell sat too near white')
    try_ = h.tried(S, {'clarity': 'own code, radius 40 px'}, name='local contrast', kind='layer', marks=['toned'],
                   why='the ridges look flat beside the seller picture')
    h.undo(S, step=try_.lines[0], why='a light rim stood round every hair')
    slide(S, contrast=8.0)
    h.record(S, {'saturation': 9}, name='greener')
    h.keep(S, 'evening', why='good enough to sleep on')
    a = h.tried(T, {'haze': 'relative-contrast'}, name='haze rule', kind='engine switch',
                why='a film lies over the dark legs')
    h.record(T, kind='engine switch', name='haze rule', what={'haze': 'relative-contrast', 'price': 'not cleared'},
             marks=['captured'], took=a.lines[0])
    b = h.tried(T, {'lens': 'cutoff 0.62'}, name='sharper lens', kind='rule', why='the pits could hold more')
    h.undo(T, step=b.lines[0], why='grain doubled in the ground behind the left antenna')
    c = h.tried(T, {'shadows': 35}, name='open pits', kind='settings', marks=['toned'],
                why='the person asked for light in the pits')
    h.undo(T, step=c.lines[0], why='the black ground turned grey')
    h.undo(S, step='greener', why='it looked painted')
    person(S, 'hold', place=h._place(S, (200, 300, 200, 200)), name='the pits', why='leave these')
    try:
        h.record(T, {'temperature': -12}, name='cooler', why='the green leans to yellow')
    except h.Refused:
        pass
    return S


class Checks(Case):
    def setUp(self):
        self.room = tempfile.TemporaryDirectory()
        self.addCleanup(self.room.cleanup)

    def photograph(self, *a, **k):
        return Photograph(self.room.name, *a, **k)

    def test_01_a_persons_undo_from_under_seventy(self):
        S = self.photograph('agent one')
        slide(S, exposure=-1.25)
        h._ask(S, 'begin')
        for i in range(70):
            h.record(S, {('contrast', 'shadows', 'tint')[i % 3]: i + 1})
        got = person(S, 'undo')
        self.assertEqual(got['done']['took'], [1])
        want = dict.fromkeys(h.SLIDERS, 0.0) | {'contrast': 70, 'shadows': 68, 'tint': 69}
        self.assertEqual(got['settings']['global'], want)
        self.assertEqual([r.n for r in S.steps()], list(range(2, 72)))

    def test_02_an_agent_never_reaches_a_person(self):
        S = self.photograph()
        slide(S, exposure=-1.25)
        h._ask(S, 'begin')
        h.record(S, {'contrast': 5})
        h.undo(S)
        for ask in ({}, {'step': 1}, {'author': 'person'}, {'since': 0, 'author': 'person'}):
            with self.assertRaises(h.Refused):
                h.undo(S, **ask)
        self.assertEqual(person(S, 'begin')['settings']['global']['exposure'], -1.25)
        # The bench cannot sign as a person, whatever it says.
        for name in ('the person', 'Person', 'Strehl'):
            S.author = name
            with self.assertRaisesRegex(h.Refused, 'a name of your own'):
                h.record(S, {'tint': 2})
        with self.assertRaisesRegex(h.Refused, '--person'):
            h._ask(S, 'undo', by={'kind': 'person', 'name': 'the person'})

    def test_03_an_undo_is_taken_back(self):
        S = self.photograph()
        h.record(S, {'exposure': -0.4}, name='deeper')
        before = h.record(S, {'contrast': 0.1}).settings
        gone = h.undo(S, step='deeper', why='too dark')
        self.assertEqual((gone.settings['global']['exposure'], gone.settings['global']['contrast']), (0, 0.1))
        self.assertEqual(h.undo(S, step=gone.lines[0]).settings, before)

    def test_05_after_a_restart(self):
        S = self.photograph()
        h.record(S, {'exposure': -0.4}, name='deeper')
        h.keep(S, 'deep')
        row = [r.all for r in S.history()]
        self.assertEqual(row, [r.all for r in self.photograph().history()])
        self.assertEqual(h._ask(self.photograph(), 'version', name='deep')['settings']['global']['exposure'], -0.4)
        # Fails: nothing written.
        S.file.unlink()
        self.assertEqual(len(self.photograph().history()), 0)
        self.assertFalse(S.file.exists(), 'a look begins nothing')

    def test_06_a_held_place(self):
        S = self.photograph()
        rect = (60, 90, 120, 90)
        mask = np.zeros((900, 600), bool)
        mask[90:180, 60:180] = True
        person(S, 'hold', place=h._place(S, mask))
        now = person(S, 'begin')['settings']
        # The same place as a rectangle lies in the mask's cells and nowhere else.
        inside, outside = ({**SHELL, 'id': n, 'shape': h._place(S, r)['shape'], 'adjustments': {'exposure': 1.0}}
                           for n, r in (('in', rect), ('out', (60, 190, 120, 90))))
        before = h._ask(S, 'begin')['settings']
        for region in (inside, {**inside, 'shape': h._place(S, (178, 178, 40, 40))['shape']}):
            with self.assertRaisesRegex(h.Refused, 'the person holds'):
                h.record(S, {'regions': now['regions'] + [region]})
        with self.assertRaisesRegex(h.Refused, r'whole picture.*It lies at \(\d+, \d+, \d+, \d+\)'):
            h.record(S, {'exposure': 1})
        self.assertEqual(h._ask(S, 'begin')['settings'], before)
        self.assertEqual([r.state for r in S.history()][-3:], ['refused'] * 3)
        h.record(S, {'regions': now['regions'] + [outside]})
        with self.assertRaises(h.Refused):
            h.keep(S, hold=None)
        person(S, 'let go')
        h.record(S, {'exposure': 1})

    def test_06_a_place_turns_with_the_file(self):
        rng = np.random.default_rng(1)
        for turn in range(4):
            S = self.photograph()
            S.turn, S.size = turn, (600, 900)
            for _ in range(20):
                x, y, w, high = (int(v) for v in rng.integers([0, 0, 5, 5], [500, 800, 100, 100]))
                mask = np.zeros((900, 600), bool)
                mask[y:y + high, x:x + w] = True
                box = h._place(S, (x, y, w, high))['shape']
                cells = np.zeros((h.GRID, h.GRID), bool)
                for row, a, b in h._place(S, mask)['cells']:
                    cells[row, a:b] = True
                ys, xs = np.nonzero(cells)
                lo, hi = np.array(box['min']) * h.GRID, np.array(box['max']) * h.GRID
                np.testing.assert_array_equal([xs.min(), ys.min()], np.floor(lo + 1e-9))
                np.testing.assert_array_equal([xs.max() + 1, ys.max() + 1], np.ceil(hi - 1e-9))
                self.assertEqual(h._box(S, [*box['min'], *box['max']]), str((x, y, w, high)))

    def test_07_a_held_step(self):
        S = self.photograph()
        n = h.record(S, {'exposure': -0.8}).lines[0]
        person(S, 'hold', steps=[n])
        for f in (lambda: h.undo(S), lambda: h.record(S, {'exposure': 0})):
            with self.assertRaisesRegex(h.Refused, f'Step {n} is held'):
                f()
        h.record(S, {'contrast': 3})

    def test_08_a_limit(self):
        S = self.photograph()
        h.record(S, {'contrast': 3})
        layer = h.record(S, kind='rule', what={'own': 'code'})
        self.assertEqual(h.offered(S)[1], [])
        line = h.keep(S, only='toned').lines[0]
        self.assertEqual(h.offered(S)[1], layer.lines)
        clear = {'backdrop': {'threshold': 0.05, 'softness': 0.5, 'key': 'dark'}}
        h.record(S, clear)
        self.assertIn('backdrop', h.offered(S)[0], 'the ground stays black')
        self.assertEqual(h.offered(S)[1], layer.lines)
        with self.assertRaisesRegex(h.Refused, 'Only a person'):
            h.undo(S, step=line)
        person(S, 'undo', number=line)
        self.assertEqual(h.offered(S)[1], [])

    def test_10_two_programs_at_once(self):
        S = self.photograph('one')
        h._ask(S, 'begin')
        self.assertEqual(self.two_hands(100), (200, None))
        now = person(S, 'begin')['settings']['global']
        self.assertEqual((now['shadows'], now['contrast']), (50, 50))

    def two_hands(self, n):
        run = [sys.executable, __file__, 'hand', self.room.name]
        with concurrent.futures.ThreadPoolExecutor() as pool:
            hands = [pool.submit(subprocess.run, [*run, *who, str(n)], check=True)
                     for who in (('one', 'shadows'), ('two', 'contrast'))]
            [f.result() for f in hands]
        got = Photograph(self.room.name).history(everything=True)
        return got[-1].n, got.read_only

    def test_10_a_step_on_what_the_person_changed_waits(self):
        S = self.photograph()
        h.record(S, {'contrast': 1})
        slide(S, exposure=-2)
        late = h.record(S, {'exposure': 0.75})
        self.assertIn('the person changed the same thing', late.aside)
        self.assertEqual(late.settings['global']['exposure'], -2)
        self.assertIsNone(h.record(S, {'exposure': 0.75}).aside)
        self.assertEqual(h._ask(S, 'begin')['settings']['global']['exposure'], 0.75)

    def test_10_seen_is_what_was_read(self):
        """The person moves a slider. An agent that does something else in between was told of it only if it read
        the answer; the settings that it was handed are another thing."""
        between = {'nothing': lambda S: None, 'a version': lambda S: h.keep(S, 'so far'),
                   'a try': lambda S: h.tried(S, {'x': 1}, name='x'), 'an undo': lambda S: h.undo(S),
                   'a step': lambda S: h.record(S, {'tint': 1}), 'the settings': h.offered, 'the steps': lambda S: S.steps()}
        for what, does in between.items():
            for read in (False, True):
                with tempfile.TemporaryDirectory() as room, self.subTest(what=what, read=read):
                    S = Photograph(room)
                    h.record(S, {'contrast': 1})
                    slide(S, exposure=-2)
                    done = does(S)
                    if read and isinstance(done, h.Done):
                        self.assertIn('Meanwhile: line 2, the person: exposure -2.0 (was 0.0)', repr(done))
                    elif read:
                        repr(S.history())
                    late = h.record(S, {'exposure': 0.75})
                    self.assertEqual(late.aside is None, read)
                    self.assertEqual(late.settings['global']['exposure'], 0.75 if read else -2)

    def test_10_the_persons_undo_is_a_word_too(self):
        S = self.photograph()
        n = h.record(S, {'exposure': 0.8}).lines[0]
        person(S, 'undo', number=n)
        self.assertIn('took the same thing back at line 2', h.record(S, {'exposure': 0.9}).aside)

    def test_11_a_damaged_file(self):
        S = self.photograph()
        for i in range(1, 6):
            h.record(S, {'contrast': i})
        whole = S.file.read_text('utf-8')
        lines = whole.splitlines()
        torn = [*lines[:3], lines[3][:50], *lines[4:]]
        S.file.write_text('\n'.join(torn) + '\n', 'utf-8')
        T = self.photograph()
        for f in (lambda: h.offered(T), lambda: h.record(T, {'tint': 1}), lambda: h.keep(T, 'x')):
            with self.assertRaisesRegex(h.Refused, 'line 3 is damaged'):
                f()
        said = repr(T.history())
        self.assertIn('What stands, as far as this can be read: contrast 5.0', said)
        self.assertIn('nothing is offered from it', said)
        # One value changed by hand, in the last line: said once, and used.
        S.file.write_text(whole.replace('"now":5.0', '"now":7.0'), 'utf-8')
        T = self.photograph()
        with self.assertWarnsRegex(UserWarning, 'line 5: changed by hand'):
            self.assertEqual(h.offered(T)[0]['global']['contrast'], 7)
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            h.record(T, {'tint': 1})
        self.assertIn('Not as it was written: line 5', repr(T.history()))

    def test_11_the_first_line_spoilt(self):
        S = self.photograph()
        h.record(S, {'contrast': 5})
        S.file.write_text('{"n":0\n', 'utf-8')
        T = self.photograph()
        for f in (lambda: h.offered(S), lambda: h.offered(T), lambda: (S.history(), h.record(S, {'tint': 1})), lambda: h.keep(S, 'x')):
            with self.assertRaisesRegex(h.Refused, 'line 0 is damaged'):
                f()

    def test_11_a_number_without_its_check(self):
        """The bench gives both, for a step of either kind and on a fresh S. Whoever leaves one out is told."""
        S = self.photograph()
        h.record(S, kind='rule', what={'x': 1}, marks=['drawn'], reaches=(1, 1, 9, 9))
        now = h.record(S, {'contrast': 1})
        for half in ({'seen': 2}, {'seen': 0}, {'seen_check': now._got['check']}, {}):
            ask = {'call': 'step', 'edits': h._edits(S), 'settings': now.settings, 'by': {'kind': 'agent', 'name': 'a'}} | half
            run = subprocess.run([str(h._program())], input=json.dumps(ask), capture_output=True, text=True, encoding='utf-8')
            self.assertIn('the last line you saw and its check, both', json.loads(run.stdout)['refused'])

    def test_11_the_newest_line_spoilt(self):
        S = self.photograph()
        h.record(S, {'contrast': 5})
        person(S, 'hold', place={'shape': {'kind': 'rectangle', 'min': [0.1, 0.1], 'max': [0.9, 0.9]}})
        lines = S.file.read_text('utf-8').splitlines()
        lines[2] = lines[2].replace('"by"', '"by')
        S.file.write_text('\n'.join(lines) + '\n', 'utf-8')
        with self.assertRaisesRegex(h.Refused, 'line 2 is damaged'):
            h.record(self.photograph(), {'contrast': 9})

    def test_11_the_end_gone_under_an_agent(self):
        """Its numbers come again. The agent types none of them: the session knows which line it saw."""
        for looks in (False, True):
            with tempfile.TemporaryDirectory() as room, self.subTest(looks=looks):
                S = Photograph(room)
                for i in (1, 2, 3):
                    h.record(S, {'tint': i})
                lines = S.file.read_text('utf-8').splitlines()
                S.file.write_text('\n'.join(lines[:2]) + '\n', 'utf-8')
                slide(S, exposure=0.5)
                slide(S, whites=4)
                if not looks:
                    for f in (lambda: h.record(S, {'contrast': 7}), lambda: h.keep(S, 'x'), lambda: h.undo(S),
                              lambda: h.offered(S), lambda: h.record(S, {'contrast': 7})):
                        with self.assertRaisesRegex(h.Refused, r'line 3, the last you knew, is another.*S\.history\(\) shows it'):
                            f()
                S.history()
                now = h.record(S, {'contrast': 7}).settings['global']
                self.assertEqual([now[k] for k in ('exposure', 'whites', 'tint', 'contrast')], [0.5, 4, 1, 7])

    def test_11_an_end_that_is_gone_comes_back_from_the_second_copy(self):
        """With the setting on. Whoever reads is told, and the next line puts the file right. Off, no copy is begun."""
        for on, way in itertools.product((True, False), ('cut', 'emptied', 'taken away')):
            word = {'STREHL_EDIT_HISTORY': 'on'} if on else {}
            with tempfile.TemporaryDirectory() as room, self.subTest(way, on=on), unittest.mock.patch.dict(os.environ, word):
                S = Photograph(room)
                h.record(S, {'tint': 1})
                rect = {'kind': 'rectangle', 'min': [0.1, 0.1], 'max': [0.9, 0.9]}
                person(S, 'hold', place={'shape': rect})
                whole = S.file.read_text('utf-8')
                spare = S.file.with_name('made.strehl-history.spare.jsonl')
                self.assertEqual(spare.exists(), on)
                if way == 'taken away':
                    S.file.unlink()
                else:
                    S.file.write_text(''.join(whole.splitlines(True)[:-1]) if way == 'cut' else '', 'utf-8', newline='\n')
                T = Photograph(room)
                if not on:
                    self.assertFalse(T.history().noticed)
                    continue
                self.assertIn('the end of this history\'s file was gone', repr(T.history()))
                self.assertRaisesRegex(h.Refused, 'holds', h.record, T, {'contrast': 5})
                person(T, 'step', settings=person(T, 'begin')['settings'] | {'relief': 0.2})
                self.assertTrue(S.file.read_text('utf-8').startswith(whole))

    def test_11_the_steps_say_it_too(self):
        S = self.photograph()
        for i in range(1, 6):
            h.record(S, {'contrast': i})
        whole = S.file.read_text('utf-8')
        S.file.write_text(whole.replace('"now":3.0', '"now":33.0'), 'utf-8')
        T = self.photograph()
        with self.assertWarnsRegex(UserWarning, 'line 3: changed by hand'):
            self.assertEqual([r.n for r in T.steps()], [1, 2, 3, 4, 5])
        with self.assertWarnsRegex(UserWarning, 'line 3: changed by hand'):
            h.offered(T)                            # it still says so itself
        S.file.write_text(whole.replace('"n":3,', '"n":3'), 'utf-8')
        with self.assertWarnsRegex(UserWarning, 'line 3 is damaged'):
            self.assertEqual([r.n for r in self.photograph().steps()], [1, 2, 4, 5])
        S.file.write_text(whole, 'utf-8')
        with warnings.catch_warnings():
            warnings.simplefilter('error')
            self.assertEqual(len(self.photograph().steps()), 5)

    def test_11_the_history_of_another_photograph(self):
        S = self.photograph()
        (S.folder / 'made.tiff').write_bytes(b'one beetle')
        h.record(S, {'contrast': 3})
        (S.folder / 'made.tiff').write_bytes(b'two beetle')
        for f in (lambda: h.offered(S), lambda: h.record(S, {'tint': 1})):
            with self.assertRaisesRegex(h.Refused, 'made.tiff is not the file that this history was written for'):
                f()
        with self.assertRaisesRegex(h.Refused, 'only a person'):
            h._ask(S, 'belongs')
        person(S, 'belongs', why='merged again')
        self.assertEqual(h.offered(S)[0]['global']['contrast'], 3)

    def test_12_an_older_strehl(self):
        S = self.photograph()
        h.record(S, {'contrast': 3})
        file = S.file.read_bytes()
        S.settings_file.write_text(json.dumps(json.loads(S.settings_file.read_text('utf-8')) | {'glints': 0.5}), 'utf-8')
        self.assertEqual(S.file.read_bytes(), file)
        got = h.record(S, {'tint': 1})
        self.assertEqual(got.found, 2)
        self.assertEqual((got.settings['glints'], got.settings['global']['contrast']), (0.5, 3))
        S.history(), S.history()
        self.assertEqual([r.by for r in S.history()], ['Strehl', 'agent 1', 'Strehl', 'agent 1'])

    def test_13_the_last_three_tries(self):
        got = made(self.room.name).history()
        self.assertEqual([(r.name, r.state) for r in got.tries[-3:]],
                         [('sharper lens', 'dropped'), ('open pits', 'dropped'), ('cooler', 'refused')])
        for words in ('grain doubled in the ground', 'the black ground turned grey', 'a place that the person holds'):
            self.assertIn(words, repr(got))
        self.assertEqual(got.versions, ['evening'])
        # What the fresh agent asked for.
        text = repr(got)
        for words in ('The place is (200, 300, 200, 200)', 'holds a place "the pits" at (200, 300, 200, 200)',
                      'steps 1, 4, 5; step 5 is off now', 'Now on: steps 1, 4, 8.', 'What stands: contrast 8.0; exposure -0.25',
                      '[taken back by evening agent at line 13', '[refused before anything was drawn'):
            self.assertIn(words, text)
        self.assertEqual(text.count('Not cleared: this switch has a check still open'), 1)
        old = h.Row(got[1].all | {'at': 1e9})
        self.assertRegex(repr(old), r'^   1  2001-09-0\d \d\d:46:40, \d+ days ago')
        self.assertIn('at no known time', repr(h.Row(got[1].all | {'at': 2 ** 63})))

    def test_a_step_of_several(self):
        S = self.photograph()
        h.record(S, {'tint': 4})
        with h.step('legs', why='they were dim'):
            h.record(S, {'exposure': 0.5})
            h.record(S, {'contrast': 5})
        last = h.record(S, {'saturation': 2}).lines[0]
        self.assertEqual([r.name for r in S.steps()], ['', 'legs', 'legs', ''])
        h.undo(S)
        got = h.undo(S)                                     # its last step: both of the legs'
        self.assertEqual((got.took, last), ([2, 3], 4))
        self.assertEqual(h.undo(S, step=got.lines[0]).settings['global']['contrast'], 5)
        self.assertEqual(h.undo(S, step='legs').took, [2, 3])

    def test_a_version_to_begin_from(self):
        S = self.photograph()
        h.record(S, {'exposure': -0.4})
        h.keep(S, 'deep')
        T = self.photograph('other')
        h.begin_from(T, 'deep')
        self.assertEqual(h.record(T, {'tint': 9}).settings['global']['tint'], 9)
        self.assertEqual(h.record(S, {'contrast': 2}).settings['global']['tint'], 0)

    def test_two_agents_without_a_name_have_two(self):
        S, T = self.photograph(), self.photograph('agent')
        h.record(S, {'tint': 1})
        h.record(T, {'contrast': 1})
        self.assertEqual((S.author, T.author), ('agent 1', 'agent 2'))
        self.assertEqual(h.undo(S).took, [1])

    def test_a_photograph_without_settings(self):
        S = self.photograph(settings=False)
        h.record(S, {'tint': 1})
        self.assertEqual([p.name for p in S.folder.iterdir()], ['photograph.strehl-history.jsonl'])

    def test_a_file_is_kept_as_a_copy(self):
        S = self.photograph()
        file = S.folder / 'mask.npy'
        file.write_bytes(b'one')
        h.record(S, kind='rule', what={'mask': 'mask.npy'}, files=[file], marks=['drawn'])
        file.write_bytes(b'two')
        kept = S.history()[-1].all['files'][0]
        self.assertEqual((S.folder / 'made.strehl-history' / kept['sha256']).read_bytes(), b'one')

    def test_the_pages(self):
        """Every page has its parts, its arguments are the call's, and its example runs."""
        import inspect
        import re
        import textwrap
        for f in (h.undo, h.keep):
            text = inspect.getdoc(f)
            cut = re.split(r'^(When|Changes|Group|Asked as|Arguments|Example|Gives|Costs|Cannot|Not yet|Near):[ \t]*', text,
                           flags=re.M)
            parts = dict(zip(cut[1::2], cut[2::2]))
            self.assertLessEqual({'When', 'Changes', 'Group', 'Asked as', 'Arguments', 'Example', 'Gives', 'Costs',
                                  'Cannot', 'Near'}, set(parts))
            said = re.findall(r'^    ([\w, ]+?) \(', parts['Arguments'], flags=re.M)
            self.assertEqual({a for s in said for a in s.split(', ')}, set(inspect.signature(f).parameters))
            with tempfile.TemporaryDirectory() as room:
                names = {'stack': lambda name: Photograph(room), 'keep': h.keep, 'undo': h.undo}
                exec(textwrap.dedent(parts['Example']), names)


def a_master(S, level, name='made.tiff', recipe=None):
    """A made master, and with `recipe` the record that a render by a recipe leaves beside its picture."""
    file = S.folder / name
    file.write_bytes(bytes([level]) * 200_000)
    for ending in ('.made.toml', '.recipe.toml'):
        file.with_name(name + ending).unlink(missing_ok=True)
    if recipe is not None:
        sha = [hashlib.sha256(data).hexdigest() for data in (file.read_bytes(), recipe.encode())]
        file.with_name(name + '.recipe.toml').write_text(recipe, 'utf-8', newline='')
        file.with_name(name + '.made.toml').write_text(
            f'format = 1\npicture = "{name}"\npicture_sha256 = "{sha[0]}"\nrecipe_sha256 = "{sha[1]}"\n'
            'marks = ["EXPERIMENT", "NOT TIMED"]\n\n[[switch]]\nmarks = ["other"]\n', 'utf-8')
    return file


class MergedAgain(Case):
    """Part g: a photograph that is merged again in its own place keeps its history."""

    def setUp(self):
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        self.S = Photograph(room.name, 'agent 1')
        a_master(self.S, 1, recipe='first = 1')
        h.record(self.S, {'exposure': -0.5}, why='too light')

    def test_the_new_master_is_a_step(self):
        S = self.S
        old = S.folder / 'made-before.tiff'
        old.write_bytes((S.folder / 'made.tiff').read_bytes())
        a_master(S, 2, recipe='second = 2')
        with self.assertRaisesRegex(h.Refused, 'has changed since, as by a new render'):
            h.record(S, {'tint': 3.0})
        with self.assertRaisesRegex(h.Refused, r'merged_again\(S\) says so'):
            h.record(S, {'tint': 3.0})
        done = h.merged_again(S, why='the legs were soft')
        self.assertEqual((done.lines, done.settings['global']['exposure']), ([2], -0.5))
        last = S.history()[-1]
        self.assertEqual((last.n, last.act, last.state, last.why), (2, 'step', 'on', 'the legs were soft'))
        self.assertEqual(last.says, f'merged again: a new master, made by the recipe {hashlib.sha256(b"second = 2").hexdigest()[:8]}')
        self.assertEqual(last.all['what']['recipe_sha256'], hashlib.sha256(b'second = 2').hexdigest())
        self.assertEqual(last.all['marks'], ['EXPERIMENT', 'NOT TIMED'])
        self.assertEqual({f['name'] for f in last.all['files']}, {'made.tiff.made.toml', 'made.tiff.recipe.toml'})
        h.record(S, {'tint': 3.0})
        # Taken back: the old master, while it is there under any name, and else it is said.
        done = h.undo(S, step=2, why='the first was better')
        self.assertIn('The picture is the master of an earlier merge, made-before.tiff', repr(done))
        self.assertEqual((done.settings['global']['exposure'], done.settings['global']['tint']), (-0.5, 3.0))
        old.unlink()
        self.assertIn('is not in the folder any more', repr(S.history()))
        self.assertIsNone(h.undo(S, step=done.lines[0])._got['picture'])

    def test_a_render_by_hand_is_known_too(self):
        """The second review's M9: its record lay beside `master.tiff` alone."""
        from bench import render
        S = self.S
        a_master(S, 2)
        render._made_by_hand(S.folder / 'made.tiff', {'program': 'p' * 64, 'stack': 's' * 64},
                             [('STREHL_X', '1', ['NOT TIMED'], ['timings'])])
        done = h.merged_again(S)
        last = S.history()[-1]
        self.assertEqual((last.n, last.all['what']['marks']), (done.lines[0], ['NOT TIMED']))
        self.assertIn('no recipe', last.says)

    def test_no_general_call_writes_that_step(self):
        """The second review's M1 and M2: `record` took the kind with any words in it."""
        S = self.S
        text = S.file.read_bytes()
        for call in (h.record, lambda S, **ask: h.tried(S, ask['what'], kind=ask['kind'])):
            with self.assertRaisesRegex(h.Refused, 'a call of its own'):
                call(S, kind='merge', what={'tried': 'a merge at another place'})
        self.assertEqual(S.file.read_bytes(), text)

    def test_without_its_record_only_the_person_says_so(self):
        S = self.S
        for recipe, spoil in ((None, False), ('second = 2', True)):
            file = a_master(S, 2, recipe=recipe)
            if spoil:
                file.write_bytes(b'x' * 200_000)         # the record is another picture's
            with self.assertRaisesRegex(h.Refused, 'only a person says that it is the same photograph'):
                h.merged_again(S)
        self.assertEqual(person(S, 'merged again')['done']['lines'], [2])
        with self.assertRaisesRegex(h.Refused, 'is for already'):
            person(S, 'merged again')
        self.assertEqual(len(S.history()), 3)


class Layers(Case):
    """Part c: an array of one's own as a step."""

    def setUp(self):
        from bench import small
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        on = unittest.mock.patch.dict(os.environ, STREHL_EDIT_HISTORY='on')
        on.start()
        self.addCleanup(on.stop)
        self.S = Photograph(room.name, 'agent 1')
        # As the file lies: 900 across, 600 down.
        self.master = self.S.folder / 'made.tiff'
        self.lying = np.linspace(0, 1, 900 * 600 * 3, dtype=np.float32).reshape(600, 900, 3)
        self.light = np.rot90(self.lying, 1)
        small.write(self.master, self.light)
        # What the person's click leaves in a library: Develop, Versions, Allow layers.
        self.word = self.S.folder / 'strehl-keeps.json'
        self.word.write_text('{"format": 2, "settings_number": 3, "said_by": "a person"}', 'utf-8')

    def kept(self, n):
        """The file of a step's layer, read by other lines than those that wrote it: light and mask, upright."""
        line = next(r for r in self.S.history() if r.n == n)
        data = (self.S.folder / 'made.strehl-history' / line.all['files'][0]['sha256']).read_bytes()
        first, head, body = data.split(b'\n', 2)
        self.assertEqual(first, b'STREHL-LAYER 1')
        head = json.loads(head)
        W, H = head['size']
        light, mask = np.zeros((H, W, 3)), np.zeros((H, W))
        for x, y, low, top, masked in head['tiles']:
            w, h_ = min(256, W - 256 * x), min(256, H - 256 * y)
            at = np.s_[256 * y:256 * y + h_, 256 * x:256 * x + w]
            q = np.frombuffer(body[:6 * w * h_], '<u2').reshape(h_, w, 3) / 65535
            body = body[6 * w * h_:]
            light[at] = low + (top - low) * q ** 2 if head['curve'] == 'before' else q
            mask[at] = 1
            if masked:
                mask[at] = np.frombuffer(body[:2 * w * h_], '<u2').reshape(h_, w) / 65535
                body = body[2 * w * h_:]
        self.assertEqual(body, b'')
        return np.rot90(light, 1), np.rot90(mask, 1), head

    def test_both_files_gone_is_said_where_a_layer_lies_there_still(self):
        S = self.S
        h.layer(S, np.ones((40, 40, 3), np.float32) / 2, at=(50, 50), marks=['toned'])
        for ending in ('', '.spare'):
            S.file.with_name(f'made.strehl-history{ending}.jsonl').unlink()
        gone = 'The history of this photograph is gone: its two files are away or empty, though made.strehl-history lies there.'
        self.assertIn(gone, repr(Photograph(S.folder).history()))
        with unittest.mock.patch.dict(os.environ, STREHL_EDIT_HISTORY='off'):
            self.assertIn('No history yet', repr(Photograph(S.folder).history()))
        self.assertFalse(S.file.exists())           # a look begins none
        T = Photograph(S.folder, 'agent 2')
        with self.assertWarnsRegex(UserWarning, gone):
            h.record(T, {'tint': 1})
        self.assertIn(gone, repr(Photograph(S.folder).history()))

    def test_the_light_lies_where_it_was_put(self):
        S, (x, y) = self.S, (130, 300)
        inside = np.zeros((280, 300), np.float32)
        inside[40:240, 30:260] = 0.5
        inside[60:200, 60:200] = 1
        for turn in range(4):
            S.turn, S.size = turn, (600, 900) if turn % 2 else (900, 600)
            whole = np.rot90(self.lying, turn) * 3 - 0.2           # under 0 and over 1
            with self.subTest(turn=turn):
                piece = whole[y:y + 280, x:x + 300]
                done = h.layer(S, piece, at=(x, y), inside=inside, marks=['toned'], why='too light')
                light, mask, _ = self.kept(done.lines[0]) if turn == 1 else self.turned(done.lines[0], turn)
                want = np.zeros(mask.shape)
                want[y:y + 280, x:x + 300] = inside
                np.testing.assert_allclose(mask, want, atol=1e-4)
                np.testing.assert_allclose(light[want > 0], whole[want > 0], atol=2e-4)

    def turned(self, n, turn):
        light, mask, head = self.kept(n)
        return np.rot90(light, turn - 1), np.rot90(mask, turn - 1), head

    def test_the_library_is_asked_before_a_layer_is_laid(self):
        S = self.S
        h.record(S, {'exposure': -0.5})
        before = S.file.read_bytes(), S.settings_file.read_bytes()
        store = unittest.mock.patch.dict(os.environ)
        store.start()
        self.addCleanup(store.stop)
        # The third is what a desktop of the fourth round wrote by starting; the last three have a store above the library.
        texts = (None, '{"format": 2, "settings_number": 1}', '{"format": 1, "settings_number": 2}', '{"form')
        for text, above in [*((t, False) for t in texts), *((t, True) for t in texts[:3])]:
            os.environ.pop('BENCH_STORE', None)
            if above:
                os.environ['BENCH_STORE'] = str(S.folder.parent)
            self.word.unlink(missing_ok=True)
            if text:
                self.word.write_text(text, 'utf-8')
            with self.assertRaisesRegex(h.Refused, 'No person has said.*older one that is installed.*Ask the person.*Allow layers'):
                h.layer(S, self.light, marks=['toned'])
            self.assertEqual((S.file.read_bytes(), S.settings_file.read_bytes()), before)
            h.record(S, {'exposure': -0.5})                         # every other step goes on
        self.word.unlink(missing_ok=True)
        os.environ['BENCH_STORE'] = str(S.folder.parent)            # no desktop opens what the bench drew there
        sign = S.folder / 'made-by-the-bench.json'
        sign.write_text('{}', 'utf-8')
        done = h.layer(S, self.light, marks=['toned'])
        h.undo(S, step=done.lines[0])
        del os.environ['BENCH_STORE']
        with self.assertRaises(h.Refused):                          # the sign alone, outside the store, is nothing
            h.layer(S, self.light, marks=['toned'])
        sign.unlink()
        self.word.write_text('{"format": 2, "settings_number": 3}', 'utf-8')
        h.layer(S, self.light, marks=['toned'])
        # And the settings file has it already, with its number.
        now = json.loads(S.settings_file.read_text('utf-8'))
        self.assertEqual((now['version'], [q['marks'] for q in now['layers']]), (2, [['toned']]))

    def test_it_is_a_step_with_its_marks(self):
        S = self.S
        done = h.layer(S, self.light * 0.5, after='curve', marks=['drawn'], name='a leg', strength=0.5)
        self.assertEqual((done.settings['version'], [q['marks'] for q in done.settings['layers']]), (2, [['drawn']]))
        self.assertIn('a layer, drawn, after the curve', S.history()[-1].says)
        h.record(S, {'exposure': -0.5})
        h.keep(S, only='toned')
        settings, beyond = h.offered(S)
        self.assertEqual((beyond, 'layers' in settings, settings['version']), (done.lines, False, 1))
        h.undo(S, step=done.lines[0])
        self.assertNotIn('layers', h._stands(S))
        self.assertEqual(h._stands(S)['global']['exposure'], -0.5)

    def test_what_is_refused(self):
        S, text = self.S, None
        h.record(S, {'exposure': -0.5})
        text = S.file.read_bytes()
        hole = self.light.copy()
        hole[5, 5] = np.nan
        for error, words, call in (
                (h.Refused, 'For any other hand over an array', lambda: h.layer(S, np.sqrt)),
                (TypeError, 'lays something', lambda: h.layer(S)),
                (TypeError, 'red green blue', lambda: h.layer(S, self.light[..., 0])),
                (ValueError, 'not inside the picture', lambda: h.layer(S, self.light, at=(1, 0))),
                (ValueError, 'a hole', lambda: h.layer(S, hole)),
                (ValueError, 'from 0 to 1', lambda: h.layer(S, self.light, inside=np.full((900, 600), 2.0))),
                (TypeError, "after='curve'", lambda: h.layer(S, self.light, after='sharpening')),
                (h.Refused, 'mask is empty', lambda: h.layer(S, self.light, inside=np.zeros((900, 600)))),
                (h.Refused, 'no mark of a layer', lambda: h.layer(S, self.light, marks=['pretty']))):
            with self.assertRaisesRegex(error, words):
                call()
        with unittest.mock.patch.dict(os.environ, STREHL_EDIT_HISTORY=''):
            with self.assertRaisesRegex(h.Refused, 'behind a setting'):
                h.layer(S, self.light)
        with self.assertRaisesRegex(h.Refused, 'a call of its own'):
            h.record(S, kind='layer', what={'x': 1})
        self.assertEqual(S.file.read_bytes(), text)
        hole[5, 5] = np.nan
        out = np.ones((900, 600))
        out[5, 5] = 0
        h.layer(S, hole, inside=out)                                # a hole outside the mask is nobody's
        self.assertEqual(S.history()[-1].all['marks'], ['not declared'])

    def test_the_older_scripts_refuse_a_picture_with_a_layer(self):
        """They read a file's pixels: a layer in its settings, or its mark, would be lost without a word."""
        S, scripts = self.S, pathlib.Path(__file__).resolve().parent
        def run(name, *args):
            return subprocess.run([sys.executable, str(scripts / name), *map(str, args)], capture_output=True, text=True)
        import layered
        linear = S.folder / 'arm' / 'subject'
        linear.mkdir(parents=True)
        pictures = [linear / 'linear.tif', linear / 'linear.tiff']  # each script has its own name for it
        for picture in pictures:
            shutil.copyfile(self.master, picture)
        settings = linear / 'linear.strehl-edits.json'
        ways = (('deliver.py', linear, S.folder / 'out'), ('crop_set.py', 'full', '--renders', linear.parent, '--out', S.folder / 'out2'),
                ('crops.py', linear, '--subject', 'linear', '--out', S.folder / 'out3'))
        layered.refuse(pictures[0])
        for text, record in ((json.dumps({'version': 2, 'layers': [{'id': '4', 'name': 'a leg'}]}), None),
                             (json.dumps({'version': 1}), 'layers = ["drawn"]\n')):
            settings.write_text(text, 'utf-8')
            for picture in pictures:
                if record:
                    picture.with_name(picture.name + '.made.toml').write_text(record, 'utf-8')
            for name, *args in ways:
                with self.subTest(name, record=record):
                    got = run(name, *args)
                    self.assertNotEqual(got.returncode, 0)
                    self.assertRegex(got.stderr, 'would not say so' if record else 'layers \\(a leg\\)')

    def test_a_master_beside_settings_of_another_name_is_refused(self):
        """The fourth review's O5: Develop opens master.tiff for result.tiff, whose settings have the layer."""
        import layered
        folder = self.S.folder / 'run'
        folder.mkdir()
        for name in ('master.tiff', 'result.tiff', 'other.tiff'):
            shutil.copyfile(self.master, folder / name)
        settings = folder / 'result.strehl-edits.json'
        settings.write_text(json.dumps({'version': 1}), 'utf-8')
        layered.refuse(folder / 'master.tiff')
        settings.write_text(json.dumps({'version': 2, 'layers': [{'id': '4', 'name': 'a leg'}]}), 'utf-8')
        for name in ('master.tiff', 'result.tiff'):
            with self.subTest(name), self.assertRaisesRegex(SystemExit, 'result.strehl-edits.json, have layers .a leg.'):
                layered.refuse(folder / name)
        layered.refuse(folder / 'other.tiff')
        run = subprocess.run([sys.executable, str(pathlib.Path(__file__).with_name('crops.py')), str(folder), '--subject', 'master',
                              '--out', str(folder / 'out')], capture_output=True, text=True)
        self.assertNotEqual(run.returncode, 0)
        self.assertFalse((folder / 'out').exists() and any((folder / 'out').iterdir()))

    @unittest.skipUnless(os.environ.get('BENCH_HISTORY_BEFORE'), 'BENCH_HISTORY_BEFORE names no older program')
    def test_an_older_program_refuses_by_name_and_changes_nothing(self):
        S = self.S
        h.record(S, {'exposure': -0.5})
        old = os.environ['BENCH_HISTORY_BEFORE'].split(os.pathsep)
        for laid in (False, True):
            if laid:
                h.layer(S, self.light, marks=['toned'])
            for i, program in enumerate(old):
                step = {'global': {'exposure': 0.5 + i}, 'version': 1}
                before = S.file.read_bytes(), S.settings_file.read_bytes()
                last, check = S._seen
                end = {'seen': last, 'seen_check': check, 'from': last, 'from_check': check}
                got = [json.loads(subprocess.run([program], text=True, encoding='utf-8', capture_output=True, input=json.dumps(
                    {'call': call, 'edits': h._edits(S), 'by': {'kind': 'agent', 'name': 'old'}, 'settings': step, **end})).stdout)
                    for call in ('begin', 'settings', 'step')]
                with self.subTest(program=program, laid=laid):
                    if laid:
                        self.assertEqual((S.file.read_bytes(), S.settings_file.read_bytes()), before)
                        for answer in got:
                            # By the settings file, which names the layer, or else by the history's own line.
                            self.assertRegex(json.dumps(answer), 'unknown field `layers`|a newer Strehl wrote line 4')
                    else:                                           # the control: without a layer it adds a step
                        self.assertNotEqual(S.file.read_bytes(), before[0])
                        S.history()

    def test_a_program_older_than_the_bench_is_named_with_the_way_to_a_new_one(self):
        """An agent lost a run to the engine's bare "unexpected argument '--layers'". Made programs that lack it say what clap says."""
        import bench
        from bench import pace
        def made(name, says, code):
            script = self.S.folder / (name + '.py')
            script.write_text(f'import sys\nprint({says!r})\nsys.exit({code})\n', 'utf-8')
            program = self.S.folder / (name + ('.cmd' if os.name == 'nt' else ''))
            program.write_text(f'@"{sys.executable}" "{script}"\n' if os.name == 'nt' else f'#!/bin/sh\nexec "{sys.executable}" "{script}"\n')
            program.chmod(0o755)
            return program
        lacks = "error: unexpected argument '--layers' found\n\nUsage: strehl develop <MASTER>"
        old, broken = made('strehl-old', lacks, 2), made('strehl-broken', 'error: the master is no TIFF', 1)
        log = self.S.folder / 'log.txt'
        for run in (pace.run, bench._run):
            with self.assertRaises(RuntimeError) as why:
                run([old, 'develop', 'x', '--layers', 'y'], dict(os.environ), log)
            for word in (str(old), 'is older than this bench', "does not know --layers", '--release -p strehl-cli --bin strehl', 'BENCH_PROGRAM', 'NASM'):
                self.assertIn(word, str(why.exception), run)
            with self.assertRaises(RuntimeError) as why:            # every other failure keeps its own words
                run([broken, 'develop', 'x'], dict(os.environ), log)
            self.assertNotIn('older', str(why.exception))
            self.assertIn('no TIFF', str(why.exception))
        said = json.dumps({'refused': 'the question: unknown field `reads`, expected one of `call`, `edits`'})
        with unittest.mock.patch.dict(os.environ, BENCH_HISTORY=str(made('strehl-history-old', said, 0))):
            with self.assertRaisesRegex(h.Refused, 'strehl-history-old.* is older than this bench.*know reads.*-p strehl-edit --bin strehl-history.*BENCH_HISTORY'):
                h.record(self.S, {'exposure': -0.5})

    @unittest.skipUnless(os.environ.get('BENCH_PROGRAM'), 'BENCH_PROGRAM names no strehl')
    def test_a_file_of_the_bench_says_the_marks(self):
        """Every way that `develop` writes a file: plain, turned and cut, small, in HDR, and with code over it."""
        import bench
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        home = pathlib.Path(room.name)
        (home / 'stacks.json').write_text(json.dumps({'stacks': {'p': {
            'renders': [str(self.S.folder)], 'turn': 1, 'settings': str(self.S.settings_file)}}}), 'utf-8')
        with unittest.mock.patch.dict(os.environ, BENCH_STORE=str(home)):
            S = bench.stack('p', author='agent 1')
            plain = bench.develop(S, out=home / 'plain.tiff')
            red = np.zeros((200, 200, 3), np.float32) + (0.8, 0.1, 0.1)
            h.layer(S, red, at=(100, 100), after='curve', marks=['drawn'], name='a leg')
            h.layer(S, red[..., ::-1], at=(300, 500), marks=['added'])
            own = lambda p: p.picture * 0.5
            ways = {'a.tiff': {}, 'a.png': {'size': 300}, 'a.jpg': {'frame': (50, 50, 300, 300)}, 'a.avif': {'hdr': True},
                    'code.png': {}}
            for name, ask in ways.items():
                with self.subTest(name):
                    of = own if name.startswith('code') else S
                    more = {'after': 'curve'} if of is own else {}
                    file = pathlib.Path(bench.develop(of, like=S, out=home / name, **more, **ask).file)
                    # HDR has no place for one after the curve: it is named, and its mark is not that file's.
                    marks = ['added'] if ask.get('hdr') else ['drawn', 'added']
                    self.assertIn(f'Marked by Strehl: {", ".join(marks)}'.encode(), file.read_bytes())
                    beside = file.with_name(file.name + '.made.toml').read_text('utf-8')
                    self.assertIn(f'layers = {json.dumps(marks)}', beside)
                    self.assertEqual(bool(re.search('^layers_left_out = .*a leg', beside, re.M)), bool(ask.get('hdr')))
            a, b = (tifffile_read(home / name) for name in ('plain.tiff', 'a.tiff'))
            np.testing.assert_allclose(b[200, 200] / 65535, (0.8, 0.1, 0.1), atol=2e-3)
            self.assertFalse(np.array_equal(a[600, 400], b[600, 400]))
            np.testing.assert_array_equal(a[800:, :], b[800:, :])
            bench.develop(S, layers=False, out=home / 'without.tiff')
            np.testing.assert_array_equal(tifffile_read(home / 'without.tiff'), a)
            self.assertFalse((home / 'without.tiff.made.toml').exists())
            self.assertFalse(plain.said.count('layer'))
            # What is put before the person says it too: on the page, and in a finished file drawn anew.
            asked = {'ask': 'Which one?', 'size': 200}
            row = bench.offer(S, [bench.develop(S, name='mine'), ('a file', home / 'a.tiff')], plain=('a file', home / 'a.tiff'),
                              out=home / 'page.html', **asked)
            page = (home / 'page.html').read_text('utf-8')
            self.assertIn('mine: drawn, added', page)
            self.assertIn('a file: drawn, added', page)
            for file in row.files:
                self.assertIn('drawn', _beside(file))
            bench.offer(S, ['plain', bench.develop(S, layers=False, name='bare')], blind=True, out=home / 'blind.html', **asked)
            page = (home / 'blind.html').read_text('utf-8')
            self.assertEqual((page.count('Not all of these is captured light: drawn, added.') > 0, 'bare' in page), (True, False))
            quick = bench.look(lambda p: p.light * 0.5, 'whole', quick=True)
            self.assertIn('without the layers', repr(quick) + str(getattr(quick, 'said', '')))

    @unittest.skipUnless(os.environ.get('BENCH_PROGRAM'), 'BENCH_PROGRAM names no strehl')
    def test_the_page_runs_as_written_and_the_ground_is_measured(self):
        """The example of the page, word for word; then light on the black ground in both places."""
        import bench
        room = tempfile.TemporaryDirectory()
        self.addCleanup(room.cleanup)
        page = inspect.getdoc(h.layer)
        example = textwrap.dedent(page[page.index('Example:') + len('Example:'):page.index('Gives:')])

        def said(call):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                got = call()
            return got, out.getvalue()

        with unittest.mock.patch.dict(os.environ, BENCH_STORE=room.name):
            names = {}
            exec('from bench import *', names)                      # as AGENTS.md begins every script
            _, words = said(lambda: exec(example, names))
            self.assertEqual([r.state for r in h.Kept.history(names['S']) if r.act == 'step'], ['on', 'off', 'on'])
            self.assertNotIn('it lights', words)                    # its mix lets the ground alone
            self.assertIn('stay black', words)
            S = bench.stack('made with settings', author='agent 1')
            ground = bench.develop(S).whole().max(2) == 0
            self.assertTrue(ground[840:864, 20:44].all())
            lit = {}
            for where in ('before', 'after'):
                for light, strength in ((0.02, 1), (0.3, 0.5), (1e-6, 1)):
                    done, words = said(lambda: h.layer(S, np.full((24, 24, 3), light, np.float32), at=(20, 840), marks=['drawn'],
                                                       strength=strength, **{where: 'curve'}))
                    # The whole finished picture says the same: before the curve it lights a rim round itself too.
                    now = bench.develop(S).whole().max(2)[ground]
                    count = int((now > 0.5 / 255 * 65535).sum())
                    lit[where, light] = now.max() / 257
                    with self.subTest(where=where, light=light):
                        if count:
                            self.assertRegex(words, rf'lights {count} pixels of ground that was pure black, up to {now.max() / 257:.0f} of 255')
                        else:
                            self.assertRegex(words, r'measured: the \d+ pixels of pure black there stay black')
                    h.undo(S, step=done.lines[0])
            self.assertGreater(lit['before', 0.02], lit['after', 0.02])
            self.assertGreater(lit['after', 0.02], 4)
            # Where it cannot be measured, that is said, and why.
            small = Photograph(S.settings_file.parent, 'agent 2')
            small.settings_file, small.size = S.settings_file, S.size
            _, words = said(lambda: h.layer(small, np.full((24, 24, 3), 0.3, np.float32), at=(20, 840), marks=['drawn']))
            self.assertIn('was not measured: only a photograph that stack(name) opened', words)


def _said(call):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = call()
    return got, out.getvalue()


@unittest.skipUnless(os.environ.get('BENCH_PROGRAM'), 'BENCH_PROGRAM names no strehl')
class Reckoned(Case):
    """Parts d and e: a layer that a function makes, and one of two captures in one."""

    @classmethod
    def setUpClass(cls):
        import bench
        cls.bench, cls.kept = bench, tempfile.TemporaryDirectory()     # drawn once, copied for each test
        cls.addClassCleanup(cls.kept.cleanup)
        with unittest.mock.patch.dict(os.environ, BENCH_STORE=cls.kept.name):
            _said(lambda: (bench.stack('made with settings'), bench.stack('made crossed')))

    def setUp(self):
        room = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(room.cleanup)
        self.home = pathlib.Path(room.name) / 'store'
        shutil.copytree(self.kept.name, self.home)
        on = unittest.mock.patch.dict(os.environ, STREHL_EDIT_HISTORY='on', BENCH_STORE=str(self.home))
        on.start()
        self.addCleanup(on.stop)
        self.S = self.open('made with settings')
        self.settings = self.S.settings_file

    def open(self, *which, **more):
        return _said(lambda: self.bench.stack(*which, author='agent 1', **more))[0]

    def two(self):
        return self.open(['made with settings', 'made crossed'], name='two lights')

    def stands(self):
        """All that lies beside the photograph, but for the lock that the model leaves."""
        return {p.name: p.read_bytes() for p in self.settings.parent.rglob('*') if p.is_file() and not p.name.endswith('.lock')}

    def file(self):
        return json.loads(self.settings.read_text('utf-8'))

    def owes(self, folder):
        """A record beside a master, as a render with an untimed switch leaves it."""
        master = self.home / folder / 'master.tiff'
        sha = hashlib.sha256(master.read_bytes()).hexdigest()
        master.with_name('master.tiff.made.toml').write_text(
            f'picture_sha256 = "{sha}"\nmarks = ["NOT TIMED"]\nowed = ["X = 1: NOT TIMED: no timing of it"]\n', 'utf-8')

    # ---- d: a function ----

    def test_with_a_step_beneath_taken_out_it_is_as_if_that_had_never_been(self):
        """The pass line of P2. The control is what a saved pile does: without again= the dust stays away."""
        S, box = self.S, (100, 380, 160, 100)                       # round the pit at 180, 430

        def dust(p):
            return np.full_like(p.light, 0.02)

        def deeper(p, k=0.5):
            return p.light * k
        never, _ = _said(lambda: h.layer(S, deeper, inside=box, marks=['toned']))
        want = self.bench.develop(S).crop((60, 340, 240, 180))
        h.undo(S, step=never.lines[0])
        plain = self.bench.develop(S).crop((60, 340, 240, 180))
        first, _ = _said(lambda: h.layer(S, dust, inside=(150, 400, 60, 60), marks=['drawn'], name='dust'))
        over, _ = _said(lambda: h.layer(S, deeper, inside=box, marks=['toned'], name='deeper'))
        n, m = first.lines[0], over.lines[0]
        self.assertEqual(self.file()['layers'][1]['marks'], ['toned', 'drawn'])      # drawn light is in it
        _, words = _said(lambda: h.undo(S, step=n))
        self.assertRegex(words, rf'step {m} still shows what was there before step {n} changed.*again={m}')
        self.assertIn(f'again={m}', repr(h.Kept.history(S)))
        pile = self.bench.develop(S).crop((60, 340, 240, 180))
        self.assertFalse(np.array_equal(pile, want))
        self.assertLess(np.ptp(pile[70:110, 100:140].astype(int)), 3000)             # flat: no pit
        done, words = _said(lambda: h.layer(S, again=m))
        self.assertIn(f'stands in place of step {m}', words)
        np.testing.assert_array_equal(self.bench.develop(S).crop((60, 340, 240, 180)), want)
        self.assertFalse(np.array_equal(plain, want))
        self.assertEqual([(q['name'], q['marks']) for q in self.file()['layers']], [('deeper', ['toned'])])
        self.assertNotIn('still shows', repr(h.Kept.history(S)))
        # And with the dust on again it is told again.
        _, words = _said(lambda: h.undo(S, step=h.Kept.history(S)[-1].n))
        self.assertTrue(done.lines)

    def test_layers_over_one_another_are_run_again_in_their_order(self):
        S = self.S
        add = lambda k: lambda p: p.light + np.float32(k)
        a, b, c = (_said(lambda: h.layer(S, f, inside=(150, 400, 60, 60), marks=['toned'], name=w))[0].lines[0]
                   for w, f in (('a', add(.01)), ('b', lambda p: p.light * 2), ('c', add(.005))))
        h.undo(S, step=a)
        _said(lambda: h.layer(S, again=b))
        self.assertEqual([q['name'] for q in self.file()['layers']], ['b', 'c'])
        from bench import overlay
        x, y = 180, 430
        got = overlay.Beneath(S, h._stands(S))((x, y, 1, 1))
        np.testing.assert_allclose(got, S.light[y:y + 1, x:x + 1] * 2 + .005, atol=3e-5)
        # One that cannot be run again lies over it: nothing is touched, and the way is said.
        top = _said(lambda: h.layer(S, np.zeros((60, 60, 3)), at=(150, 400), marks=['drawn']))[0].lines[0]
        before = self.stands()
        ids = [int(q['id']) for q in self.file()['layers']]
        with self.assertRaisesRegex(h.Refused, rf'step {top} lies over step {ids[0]}.*it is an array.*undo\(S, step={top}\)'):
            h.layer(S, again=ids[0])
        self.assertEqual(self.stands(), before)

    def in_a_library(self, S, says=3):
        """The photograph as a render leaves it in a library: result.tiff with its tone, master.tiff with the linear light, the settings
        of result.tiff, and above them a person's word. Opened by the master, as the bench opens it."""
        run = self.home.parent / 'library' / 'run'
        run.mkdir(parents=True)
        shutil.copyfile(S.master, run / 'master.tiff')
        import tifffile
        tifffile.imwrite(run / 'result.tiff', np.full((*S.lying[::-1], 3), 20000, np.uint16), photometric='rgb')
        self.settings = run / 'result.strehl-edits.json'
        shutil.copyfile(S.settings_file, self.settings)
        self.word = run.parent / 'strehl-keeps.json'
        self.say(says)
        return {'renders': [str(run / 'master.tiff')], 'turn': S.turn, 'settings': str(self.settings)}

    def say(self, number):
        self.word.write_text(json.dumps({'format': 2, 'settings_number': number, 'said_by': 'a person'}), 'utf-8')

    def named(self, **stacks):
        file = self.home / 'stacks.json'
        known = json.loads(file.read_text('utf-8')) if file.is_file() else {}
        file.write_text(json.dumps(known | {'stacks': known.get('stacks', {}) | stacks}), 'utf-8')

    def on(self, S):
        return [r.n for r in h.Kept.history(S, everything=True) if r.state == 'on']

    def test_again_asks_the_library_before_it_takes_anything_off(self):
        """The fifth review's R1: the word was taken back, the old layer went off, and neither the new one nor the old one came back."""
        self.named(shell=self.in_a_library(self.S))
        S, box = self.open('shell'), (150, 400, 60, 60)
        n = _said(lambda: h.layer(S, lambda p: p.light * .5, inside=box, marks=['toned'], name='function'))[0].lines[0]
        over = _said(lambda: h.layer(S, lambda p: p.light * .9, inside=box, marks=['toned'], name='over'))[0].lines[0]
        before, on = self.stands(), self.on(S)
        self.say(1)
        with self.assertRaisesRegex(h.Refused, 'No person has said.*Allow layers'):
            h.layer(S, again=n)
        self.assertEqual((self.stands(), self.on(S)), (before, on))
        self.assertEqual([q['name'] for q in self.file()['layers']], ['function', 'over'])
        # And where the way back is refused all the same, the error says what is off, and how it comes back.
        self.say(3)

        def breaks(*_):
            self.say(1)
            raise ZeroDivisionError('half way')
        with unittest.mock.patch.object(h, '_lay', breaks), self.assertRaises(h.Refused) as why:
            h.layer(S, again=over)
        self.assertEqual([q['name'] for q in self.file()['layers']], ['function'])
        self.assertRegex(str(why.exception), rf'half way.*step {over} is off now.*undo\(S, step=(\d+)\).*No person has said')
        self.assertNotIn('Nothing was changed', str(why.exception))
        self.say(3)
        h.undo(S, step=int(re.search(r'undo\(S, step=(\d+)\)', str(why.exception))[1]))
        self.assertEqual([q['name'] for q in self.file()['layers']], ['function', 'over'])

    def test_a_word_for_layers_alone_does_not_take_one_with_debts_again(self):
        S = self.two()
        self.named(shell=self.in_a_library(S, says=2))
        S = self.open(['shell', 'made crossed'], name='two in a library')
        where = {'after': 'curve', 'inside': (150, 400, 60, 60)}
        n = _said(lambda: h.layer(S, self.bench.develop(S.passes[1]), **where, name='mix'))[0].lines[0]
        self.owes('made-crossed')
        before = self.stands()
        with self.assertRaisesRegex(h.Refused, 'No person has said.*says 2'):
            h.layer(S, again=n)
        self.assertEqual(self.stands(), before)

    def test_a_function_and_a_mix_are_laid_as_a_library_holds_a_photograph(self):
        """R2: the picture that Develop opens is master.tiff, and it was compared with result.tiff."""
        self.named(shell=self.in_a_library(self.S))
        S = self.open(['shell', 'made crossed'], name='two in a library')
        where = {'inside': (150, 400, 60, 60)}
        plain = self.bench.develop(S).crop((150, 400, 60, 60)).astype(float)
        _said(lambda: h.layer(S, lambda p: p.picture * .5, after='curve', marks=['toned'], name='function', **where))
        np.testing.assert_allclose(self.bench.develop(S).crop((150, 400, 60, 60)), plain / 2, atol=2)
        _said(lambda: h.layer(S, self.bench.develop(S.passes[1]), after='curve', name='mix', **where))
        self.assertEqual([(q['name'], q['marks']) for q in self.file()['layers']], [('function', ['toned']), ('mix', ['mixed'])])
        # The light of any other picture beside those settings is refused still.
        (self.settings.parent / 'other').mkdir()
        other = self.settings.parent / 'other' / 'master.tiff'
        shutil.copyfile(self.home / 'made-crossed' / 'master.tiff', other)
        self.named(wrong={'renders': [str(other)], 'turn': S.turn, 'settings': str(self.settings)})
        with self.assertRaisesRegex(h.Refused, 'belongs to master.tiff beside it'):
            h.layer(self.open('wrong'), lambda p: p.light, marks=['toned'], **where)

    def test_the_other_capture_has_its_history_while_it_is_a_pass(self):
        """R3: two things had one name, and every question to its history ended in a TypeError."""
        S = self.open(['made crossed', 'made with settings'], name='turned round')
        other = S.passes[1]
        done = h.record(other, {'exposure': -.3}, name='deeper')
        self.assertEqual([r.name for r in other.history() if r.act == 'step'], ['deeper'])
        self.assertEqual(list(h.marks_of(other)), ['toned'])            # its slider
        self.assertEqual(h.undo(other).took, done.lines)
        self.assertLess(other.fit.left, .1)
        other.master = other.master.parent.name             # it is a pass still, with its fit
        self.assertLess(other.fit.left, .1)

    def test_a_mix_that_is_run_again_follows_the_other_captures_settings(self):
        """R5: it laid the picture of then once more, and said nothing."""
        S, box = self.two(), (170, 400, 40, 40)
        where = {'after': 'curve', 'inside': (150, 380, 80, 80)}
        edits = self.home / 'made-crossed' / 'master.strehl-edits.json'
        self.assertFalse(edits.is_file())
        S.passes[1].entry['settings'] = str(edits)
        text = {k: v for k, v in self.file().items() if k != 'layers'} | {'version': 1}

        def its(exposure):
            edits.write_text(json.dumps(text | {'global': text['global'] | {'exposure': exposure}}), 'utf-8')
            return self.bench.develop(S.passes[1])
        level = lambda p: p.crop(box).astype(float).mean()
        first = its(0.0)
        n = _said(lambda: h.layer(S, first, **where, name='mix'))[0].lines[0]
        was = level(self.bench.develop(S))
        now = level(its(-1.5))
        self.assertLess(now, .8 * was)
        n = _said(lambda: h.layer(S, again=n))[0].lines[0]
        self.assertAlmostEqual(level(self.bench.develop(S)) / now, 1, delta=.02)
        # A picture that was kept under a name is that one for good.
        _said(lambda: self.bench.develop(S.passes[1], name='dark'))
        n = _said(lambda: h.layer(S, self.bench.develop(S.passes[1], version='dark'), again=n))[0].lines[0]
        its(0.0)
        _said(lambda: h.layer(S, again=n))
        self.assertAlmostEqual(level(self.bench.develop(S)) / now, 1, delta=.02)

    def test_light_of_another_capture_that_an_object_holds_is_marked(self):
        """R6, as far as it is followed: what a namespace, a class of one's own or a list in one holds."""
        S = self.two()
        self.owes('made-crossed')

        class Holds:
            def __init__(self, other):
                self.others = [other]

            def __call__(self, p):
                (x, y), (h_, w) = p.at, p.light.shape[:2]
                return self.others[0].light[y:y + h_, x:x + w] * 1.0
        inner = types.SimpleNamespace(f=Holds(S.passes[1]))
        plain = types.SimpleNamespace(k=.5, room=pathlib.Path('.'))
        for f, marks in ((inner.f, {'mixed', 'toned', 'NOT TIMED'}), (lambda p: inner.f(p), {'mixed', 'toned', 'NOT TIMED'}),
                         (lambda p: p.light * plain.k, {'toned'})):
            _said(lambda: h.layer(S, f, inside=(150, 400, 60, 60), marks=['toned']))
            last = self.file()['layers'][-1]
            self.assertEqual(set(last['marks'] + last.get('owed', [])[:1]), marks)
            h.undo(S)

    def test_what_is_held_out_of_sight_is_found(self):
        """R6: slots, a class, a module, six objects one in the other, and a capture that the function opens itself."""
        S = self.two()
        self.owes('made-crossed')
        other, Space = S.passes[1], types.SimpleNamespace
        take = lambda o, p: o.light[p.at[1]:p.at[1] + p.light.shape[0], p.at[0]:p.at[0] + p.light.shape[1]] * 1.0

        class Slots:
            __slots__ = ('o',)

        class OnTheClass:
            o = other

            @staticmethod
            def of(p):
                return take(other, p)
        slots, module = Slots(), types.ModuleType('somebodys_own')
        slots.o = module.o = other
        module.unused = 3

        def nested(n):
            top = Space(o=other)
            for _ in range(n - 1):
                top = Space(o=top)
            return top

        def inside(p):                              # two of them, by a name that only the function has
            from bench import stack as opens
            light = take(opens('made crossed'), p)
            opens('made with settings')
            return light
        within = lambda box: lambda p: p.light * (1 if box else 0)
        for name, f, found in (
                ('slots', lambda p: take(slots.o, p), True), ('the class', lambda p: take(OnTheClass.o, p), True),
                ('an object of the class', within(OnTheClass()), True), ('a module', lambda p: take(module.o, p), True),
                ('six deep', within(nested(6)), True), ('opened inside', inside, True),
                ('seven deep', within(nested(7)), False), ('nothing of the kind', lambda p: p.light * module.unused / 3, False)):
            with self.subTest(name):
                _said(lambda: h.layer(S, f, inside=(150, 400, 20, 20), marks=['toned']))
                last = self.file()['layers'][-1]
                self.assertEqual((last['marks'], last.get('owed', [])[:1]), (['toned', 'mixed'], ['NOT TIMED']) if found else (['toned'], []))
                h.undo(S)

    def test_a_class_that_an_object_holds_and_a_capture_that_is_gone(self):
        """A class is looked into where an object holds it. A capture that a function has by it, and whose master is not there any
        more, gave no light: the layer is laid, and is not called a mix."""
        S = self.two()
        gone = self.open('made crossed')

        class Only:
            o = S.passes[1]
        within = lambda box: lambda p: p.light * (1 if box else 0)
        _said(lambda: h.layer(S, within(types.SimpleNamespace(k=Only)), inside=(150, 400, 20, 20), marks=['toned']))
        self.assertEqual(self.file()['layers'][-1]['marks'], ['toned', 'mixed'])
        h.undo(S)
        S = self.open('made with settings')
        _said(lambda: h.layer(S, within(gone), inside=(150, 400, 20, 20), marks=['toned']))
        self.assertEqual(self.file()['layers'][-1]['marks'], ['toned', 'mixed'])            # the control: it is there
        h.undo(S)
        gone.master.rename(gone.master.with_name('elsewhere.tiff'))
        _said(lambda: h.layer(S, within(gone), inside=(150, 400, 20, 20), marks=['toned']))
        self.assertEqual(self.file()['layers'][-1]['marks'], ['toned'])

    def test_a_kept_picture_owes_what_its_own_render_owed(self):
        """Kept from code on one render, written out when the photograph stands on another: the record is of the first."""
        self.owes('made-crossed')
        renders = [str(self.home / folder / 'master.tiff') for folder in ('made-with-settings', 'made-crossed')]
        (self.home / 'stacks.json').write_text(json.dumps({'stacks': {'two renders': {'renders': renders, 'turn': 1}}}), 'utf-8')
        S = self.open('two renders')
        for made_on, other, owes in (('made-with-settings', 'made-crossed', False), ('made-crossed', 'made-with-settings', True)):
            with self.subTest(made_on):
                S.master = made_on
                _said(lambda: self.bench.develop(lambda p: p.picture * .9, after='curve', name=made_on))
                S.master = other
                out = self.home / f'{made_on}.tiff'
                _said(lambda: self.bench.develop(self.bench.develop(S, version=made_on), out=out))
                self.assertEqual('NOT TIMED' in h.marks_of(out), owes)

    def test_a_merge_by_a_rule_is_owed_by_whatever_reads_it(self):
        """Conditions 13: S1, S2 and S3 of round 5b. A small box of a large picture, seen before or not; and a function that reads one."""
        from bench import overlay
        from bench.develop import Finished
        S, rule = self.S, ['a merge by a rule, bounds c0ffee', 'not timed', 'not cleared']
        owes, where = ['NOT TIMED', 'NOT CLEARED', rule[0]], {'after': 'curve', 'inside': (150, 400, 60, 60)}
        ran = []
        ticks = ran.append                                          # a list would be a part of what the function is

        def ruled(k):
            def f(p):                                               # it says so only while it runs
                ticks(k)
                p._code.marks += [m for m in rule if m not in p._code.marks]
                return p.light * k
            return f
        last = lambda: (lambda q: (q['marks'], q.get('owed', [])))(self.file()['layers'][-1])
        with unittest.mock.patch.object(overlay, 'LARGE', 100000):
            _said(lambda: h.layer(S, self.bench.develop(ruled(.8)), marks=['toned'], **where))
            self.assertEqual(last(), (['toned', 'not declared'], owes))
            h.undo(S)
            f = ruled(.7)
            _said(lambda: self.bench.develop(f).crop((150, 400, 60, 60)))
            S, count = self.open('made with settings'), len(ran)
            seen = self.bench.develop(f)
            _said(lambda: seen.crop((150, 400, 60, 60)))
            self.assertEqual((len(ran), seen.code.marks), (count, rule))
            _said(lambda: h.layer(S, self.bench.develop(f), marks=['toned'], **where))
            self.assertEqual(last(), (['toned', 'not declared'], owes))
            h.undo(S)
        # A function that takes its light from such a picture; and from one with a layer in it that owes.
        at = lambda p: (*p.at, p.picture.shape[1], p.picture.shape[0])
        by = self.bench.develop(ruled(.6))
        _said(lambda: h.layer(S, lambda p: by.crop(at(p)) / np.float32(65535), marks=['toned'], **where))
        self.assertEqual(last(), (['toned', 'not declared'], owes))
        both = self.bench.develop(S)
        h.undo(S)
        _said(lambda: h.layer(S, lambda p: both.crop(at(p)) / np.float32(65535), marks=['toned'], **where))
        self.assertEqual(last(), (['toned', 'not declared'], owes))
        _said(lambda: self.bench.develop(S, out=self.home / 'read.tiff'))
        h.undo(S)
        file = Finished(self.home / 'read.tiff', S)
        _said(lambda: h.layer(S, lambda p: file.crop(at(p)) / np.float32(65535), marks=['toned'], **where))
        self.assertEqual((last()[0], set(owes) <= {w.partition('read: ')[2] or w for w in last()[1]}), (['toned', 'not declared'], True), last())

    def test_a_picture_of_the_photograph_itself_is_run_again_without_the_layer(self):
        """Condition 14: S4 of round 5b. The layer's own light went into it once more at each run."""
        for strength in (1.0, .5):
            with self.subTest(strength):
                self.setUp()
                S, box = self.S, (160, 410, 30, 30)
                its = lambda: self.bench.develop(S, {'contrast': .5})
                where = {'after': 'curve', 'inside': (150, 400, 60, 60), 'strength': strength}
                level = lambda: self.bench.develop(S).crop(box).astype(float).mean()
                pixels = lambda: self.file()['layers'][-1]['sha256']
                n = _said(lambda: h.layer(S, its(), **where))[0].lines[0]
                over = _said(lambda: h.layer(S, its(), marks=['toned'], **where))[0].lines[0]
                h.undo(S, step=over)
                first = level()
                h.record(S, {'exposure': .6})
                self.settings.write_text(json.dumps(h._stands(S)), 'utf-8')     # as a window saves it
                again = _said(lambda: h.layer(S, again=n))[0].lines[0]
                got, laid = level(), pixels()
                self.assertGreater(got, 1.1 * first)
                again = _said(lambda: h.layer(S, again=again))[0].lines[0]
                self.assertEqual((level(), pixels()), (got, laid))              # nothing changed, so nothing comes in once more
                h.undo(S, step=again)
                _said(lambda: h.layer(S, its(), **where))
                self.assertEqual((level(), pixels()), (got, laid))              # and it is what is laid afresh
                # One that lies over it is run again after it, and its own light is not in it either.
                _said(lambda: h.layer(S, its(), marks=['toned'], **where))
                two = [q['sha256'] for q in self.file()['layers']]
                _said(lambda: h.layer(S, again=int(self.file()['layers'][0]['id'])))
                self.assertEqual([q['sha256'] for q in self.file()['layers']], two)

    def test_what_the_render_owes_is_said_beside_a_picture_from_code_after_the_curve(self):
        """S5 of round 5b: the file went out without a record, or with one that named the layers alone."""
        bench = self.bench
        S, after = self.S, lambda p: p.picture * .9
        _said(lambda: bench.develop(lambda p: p.picture * .8, after='curve', out=self.home / 'clean.tiff'))
        self.assertFalse((self.home / 'clean.tiff.made.toml').exists())         # a render that owes nothing: as it was
        self.owes('made-with-settings')
        for layers in (False, True):
            with self.subTest(layers=layers):
                S = self.open('made with settings')
                want = {'NOT TIMED', *(['toned'] if layers else [])}
                if layers:
                    _said(lambda: h.layer(S, lambda p: p.light * .9, inside=(150, 400, 60, 60), marks=['toned']))
                frames = {'whole': None, 'cut': bench.photograph.Frame(S, crop=(100, 100, 300, 400))}
                for name, frame in frames.items():
                    S.frame = frame and {'crop': frame.rect}
                    for by, code in (('after', dict(after='curve')), ('before', {})):
                        f = after if code else (lambda p: p.light * .9)
                        out = self.home / f'{name}-{by}-{layers}'
                        _said(lambda: bench.develop(f, name=out.name, out=out.with_suffix('.tiff'), **code))
                        kept = bench.develop(self.open('made with settings'), version=out.name)
                        _said(lambda: bench.develop(kept, out=self.home / f'{out.name}-kept.tiff'))
                        shown = bench.develop(S, version=out.name).finished()[0]
                        for file in (out.with_suffix('.tiff'), self.home / f'{out.name}-kept.tiff', shown):
                            said = h.marks_of(file)
                            self.assertLessEqual(want, set(said), file)
                            self.assertRegex(' '.join(said.owed), 'X = 1: .*no timing of it', file)

    def test_relief_set_here_is_not_moved_by_a_cover_far_away(self):
        """Step P2, part f: with Relief on, one covered crumb moves only the pixels round it. The control is Relief as it was."""
        develop = sys.modules['bench.develop']
        S, sided = self.S, self.settings.with_name(self.settings.name.replace('.strehl-edits.json', '.strehl-relief.json'))
        crumb = {'center': [.3, .3], 'radius': [.05, .05], 'source_offset': [.1, .1], 'enabled': True}
        all_of_it = (0, 0, *S.size)
        looks = lambda relief, heals: self.bench.develop(S, {'relief': relief, 'heals': heals})

        def moves(S_relief):
            a, b = looks(S_relief, []), looks(S_relief, [crumb])
            return (a.crop(all_of_it) != b.crop(all_of_it)).any(-1).mean(), a.settings.get('relief_bare')
        moved, bare = moves(.8)
        self.assertTrue(0 < moved < 1.3 * np.pi * .05 ** 2, moved)              # the crumb's own share of the picture
        self.assertIs(bare, True)
        with unittest.mock.patch.dict(os.environ, STREHL_EDIT_HISTORY=''):
            moved, bare = moves(.8)
            self.assertTrue(moved > .1 and bare is None, moved)     # with the setting off it is as it was
            self.assertNotIn('relief_bare', h.record(S, {'relief': .4}, name='as it was').settings)
        self.assertEqual(develop._mixed(S, {'contrast': 5}).get('relief_bare'), None)
        # What stands is what a step gives and what a picture shows; the word lies in Relief's own file.
        h.undo(S)
        done = h.record(S, {'relief': .8}, name='relief')
        self.assertIs(done.settings['relief_bare'], True)
        sided.write_text(json.dumps({'format': 1, 'relief': .8, 'bare': True}), 'utf-8')
        S = self.open('made with settings')
        self.assertIs(develop.persons(S)['relief_bare'], True)
        self.assertNotIn('relief_bare', develop._mixed(S, {'relief': 0}))
        self.assertIs(develop._mixed(S, {'relief': .5})['relief_bare'], True)
        np.testing.assert_array_equal(self.bench.develop(S).crop(all_of_it), looks(.8, []).crop(all_of_it))

    def test_the_page_says_what_a_layer_changes_beside_itself(self):
        """With Relief a layer before the curve is light of the subject, and Relief measures all of that. The page said "nothing"."""
        page = ' '.join(inspect.getdoc(h.layer).split())
        self.assertNotRegex(page, '(?i)nothing (else )?(outside|beside|around|elsewhere)|changes nothing')
        for promise in ('after the curve a layer changes no pixel there', 'Before the curve it changes none either, unless Relief is on',
                        'the whole subject changes a little', 'Pure black ground stays black', 'leaves all beside it as it is, with Relief too'):
            self.assertIn(promise, page)
        S, whole = self.S, lambda relief=0: self.bench.develop(self.S, {'relief': relief}).whole().astype(int)
        shown = whole().max(2) > 0
        y, x, side = 390, int(np.argmax(shown[420])) - 30, 60               # half on the animal's edge, half on the ground
        self.assertTrue(0 <= x and shown[420, x + side - 1])
        beside = np.ones(shown.shape, bool)
        beside[y:y + side, x:x + side] = False
        light = np.full((side, side, 3), .5, np.float32)
        for relief in (0, .8):
            was = whole(relief)
            self.assertEqual(bool((was.max(2)[shown] != whole().max(2)[shown]).any()), bool(relief), 'Relief is on')
            for where in ('before', 'after'):
                done, _ = _said(lambda: h.layer(S, light, at=(x, y), marks=['drawn'], **{where: 'curve'}))
                moved = np.abs(whole(relief) - was).max(2)
                h.undo(S, step=done.lines[0])
                with self.subTest(relief=relief, where=where):
                    self.assertGreater(moved[~beside].max(), 2570)          # it is there, by more than 10 of 255
                    count = int((moved[beside] > 0).sum())
                    if relief and where == 'before':
                        self.assertGreater(count, .1 * (beside & shown).sum())
                        self.assertEqual(moved[beside & (was.max(2) == 0)].max(), 0)
                    else:
                        self.assertEqual(count, 0)

    def test_a_damaged_line_says_who_shuts_it_out(self):
        S = self.S
        for v in (1.0, 2.0, 3.0):
            h.record(S, {'tint': v}, name=f'tint {v}')
        file = next(self.settings.parent.glob('*.strehl-history.jsonl'))
        lines = file.read_bytes().splitlines(keepends=True)
        file.write_bytes(b''.join([*lines[:2], lines[2][:50] + b'\n', *lines[3:]]))
        S = self.open('made with settings')
        with self.assertRaisesRegex(h.Refused, 'line 2 is damaged.*Ask the person.*shuts out the damaged line'):
            h.record(S, {'tint': 4.0})
        self.assertIn('Ask the person', repr(h.Kept.history(S)))
        ask = {'call': 'shut out', 'edits': str(self.settings)}
        shut = lambda: json.loads(subprocess.run([str(h._program()), '--person'], input=json.dumps(ask), capture_output=True, text=True,
                                                 encoding='utf-8').stdout)['shut_out']
        done = shut()                               # the second copy has it whole
        self.assertEqual((done['lines'], done['put_back'], file.read_bytes().splitlines(keepends=True)[2]), ([], [2], lines[2]))
        for one in (file, file.with_suffix('.spare.jsonl')):
            one.write_bytes(b''.join([*lines[:2], lines[2][:50] + b'\n', *lines[3:]]))
        self.assertEqual(shut()['lines'], [2])
        S = self.open('made with settings')
        self.assertEqual([r.name for r in h.Kept.steps(S)][:2], ['tint 1.0', 'tint 3.0'])
        h.record(S, {'tint': 4.0})

    def test_a_run_again_that_is_stopped_by_hand_leaves_what_stood(self):
        """Ctrl-C between a line and its number: the file is asked what is off, and not a list in this program."""
        S = self.S
        n = _said(lambda: h.layer(S, lambda p: p.light * .5, inside=(150, 400, 60, 60), marks=['toned'], name='low'))[0].lines[0]
        _said(lambda: h.layer(S, lambda p: p.light * .9, inside=(150, 400, 60, 60), marks=['toned'], name='high'))
        stood = [(q['name'], q['sha256']) for q in self.file()['layers']]
        for what in ('undo', '_lay'):
            for when in (1, 2):
                real, count = getattr(h, what), [0]

                def stopped(*a, **k):
                    got = real(*a, **k)
                    count[0] += 1
                    if count[0] == when:
                        raise KeyboardInterrupt('by hand')
                    return got
                with self.subTest(what, when=when), unittest.mock.patch.object(h, what, stopped):
                    with self.assertRaises(KeyboardInterrupt):
                        _said(lambda: h.layer(S, again=n))
                self.assertEqual([(q['name'], q['sha256']) for q in self.file()['layers']], stood)
                self.assertEqual([int(q['id']) for q in self.file()['layers']], [1, 2])

    def test_a_long_handle_is_named_in_the_history_and_not_written_there(self):
        """R9, and what hung on it: another session would have run the function with the description in place of the numbers."""
        S, where = self.S, {'inside': (150, 400, 60, 60), 'marks': ['toned']}
        f = lambda p, k, much: p.light * k[0] * much
        n = _said(lambda: h.layer(S, f, handles={'k': [.5] * 100000, 'much': .9}, **where))[0].lines[0]
        what = next(r for r in h.Kept.history(S) if r.n == n).all['what']
        self.assertEqual((what['handles'], what['not_kept']), ({'k': 'list of 100000', 'much': .9}, ['k']))
        S = self.open('made with settings')
        with self.assertRaisesRegex(h.Refused, "handles= too: k was too long to keep"):
            h.layer(S, f, again=n)
        done = _said(lambda: h.layer(S, f, again=n, handles={'k': [.5]}))[0]                   # the other as it was
        self.assertEqual(next(r for r in h.Kept.history(S) if r.n == done.lines[0]).all['what']['handles'], {'k': [.5], 'much': .9})

    def test_a_merge_by_a_rule_stays_a_debt_through_a_layer_and_a_kept_name(self):
        """What finish(w, light=fold(w, rule=...)) says of itself, as step S3 has it: a layer of it owes that, and every file says it."""
        S, where = self.S, {'inside': (150, 400, 60, 60), 'marks': ['toned']}
        rule = ['a merge by a rule, bounds c0ffee', 'not timed', 'not cleared']
        owes = ['NOT TIMED', 'NOT CLEARED', rule[0]]

        def ruled(p):
            return p.light * .8
        ruled.marks = rule
        by_way = lambda p: (p._code.marks.extend(m for m in rule if m not in p._code.marks), p.light * .8)[1]     # as Finish says it
        for f in (ruled, by_way):
            n = _said(lambda: h.layer(S, f, **where))[0].lines[0]
            last = self.file()['layers'][-1]
            self.assertEqual((last['marks'], last['owed'], self.file()['version']), (['toned'], owes, 3))
            self.assertEqual(set(h.marks_of(S)), {'toned', 'NOT TIMED', 'NOT CLEARED'})
            h.undo(S, step=n)
        # Kept under a name, over a drawn layer: the next session, the offer and the file say both.
        _said(lambda: h.layer(S, np.full((40, 40, 3), .1), at=(200, 600), marks=['drawn']))
        _said(lambda: self.bench.develop(ruled, name='ruled'))
        S = self.open('made with settings')
        kept = self.bench.develop(S, version='ruled')
        self.assertEqual(set(h.marks_of(kept)), {'drawn', 'not declared', *rule})
        _said(lambda: self.bench.develop(kept, out=self.home / 'kept.png'))
        row, _ = _said(lambda: self.bench.offer(S, ['plain', kept, self.home / 'kept.png'], 'Which one?'))
        for file in (self.home / 'kept.png', *(f for f in row.files if 'ruled' in str(f) or 'kept' in str(f))):
            self.assertEqual(set(h.marks_of(file)), {'drawn', *rule}, file)
        self.assertEqual(len(row.files), 3)
        _said(lambda: h.layer(S, kept, after='curve', **where))
        last = self.file()['layers'][-1]
        self.assertEqual((set(last['marks']), last['owed']), ({'toned', 'drawn', 'not declared'}, owes))

    def test_complex_numbers_are_no_light(self):
        for light, more in ((lambda p: p.light * 1j, {'inside': (150, 400, 60, 60)}), (np.ones((9, 9, 3)) * 1j, {})):
            with self.assertRaisesRegex(ValueError, 'complex numbers'):
                h.layer(self.S, light, marks=['toned'], **more)

    def test_another_session_hands_the_function_over_once_more(self):
        S = self.S
        twice = lambda p, k=2.0: p.light * k
        n = _said(lambda: h.layer(S, twice, inside=(150, 400, 60, 60), handles={'k': 3.0}, marks=['toned'], name='k'))[0].lines[0]
        S = self.open('made with settings')
        with self.assertRaisesRegex(h.Refused, 'did not lay step.*its text stands in the line'):
            h.layer(S, again=n)
        done, _ = _said(lambda: h.layer(S, twice, again=n))
        first, last = (next(r for r in h.Kept.history(S) if r.n == k).all for k in (n, done.lines[0]))
        self.assertEqual([first['files'][0]['sha256'], first['what']['handles']], [last['files'][0]['sha256'], {'k': 3.0}])
        self.assertIn('p.light * k', first['what']['text'])

    def test_a_function_that_does_not_end_leaves_nothing_and_says_the_way(self):
        S, bench = self.S, self.bench
        shelf = pathlib.Path(self.home) / 'shelf' / 'strange'
        shelf.mkdir(parents=True)
        (shelf / 'tool.py').write_text('def strange(p):\n    raise SystemExit("it ran")\n', 'utf-8')

        class Unread:                                               # what use() gives of a tool that nobody has read
            runs, __name__ = False, 'strange'
            entry = types.SimpleNamespace(name='strange', ours=False)

            def __call__(self, p):
                raise SystemExit('it ran')

        def breaks(p):
            raise ZeroDivisionError('half way')
        far = lambda p: p.light * p.light.mean()
        h.record(S, {'exposure': -0.25})
        before = self.stands()
        import bench.shelf as shelf_
        with unittest.mock.patch.object(sys.modules['bench.shelf'], '_unread', lambda e: "read it with use('strange').text"):
            for f, more, error, words in (
                    (breaks, {}, ZeroDivisionError, 'half way'),
                    (lambda p: p.light[2:], {}, ValueError, 'must give the shape'),
                    (lambda p: p.light / 0, {}, ValueError, 'gave no number at x'),
                    (far, {}, h.Refused, 'reaches further than its margin of 128 px.*margin=, or.*p.once'),
                    (Unread(), {}, sys.modules['bench.shelf'].Refused, 'read it with'),
                    (np.sqrt, {'inside': np.zeros((9, 9))}, ValueError, 'whole photograph'),
                    (np.sqrt, {'inside': np.zeros((900, 600))}, ValueError, 'would change nothing'),
                    (np.sqrt, {'at': (3, 4)}, TypeError, 'say where with inside='),
                    (np.sqrt, {'detail': 'finer'}, TypeError, 'go with a picture'),
                    (np.sqrt, {'strength': 2}, ValueError, 'from 0 to 1'),
                    ('sepia', {}, TypeError, 'an array, a function or a picture')):
                with self.subTest(words), np.errstate(all='ignore'):
                    with self.assertRaisesRegex(error, words) as caught:
                        _said(lambda: h.layer(S, f, **({'inside': (150, 400, 60, 60)} | more)))
                    self.assertEqual(self.stands(), before)
                    if error in (ZeroDivisionError,):
                        self.assertIn('Nothing was laid', ' '.join(caught.exception.__notes__))
        with self.assertRaisesRegex(h.Refused, 'S.history\\(\\) lists them'):
            h.layer(S, again=99)
        # A run again that fails puts back what stood.
        n = _said(lambda: h.layer(S, lambda p: p.light * 2, inside=(150, 400, 60, 60)))[0].lines[0]
        now = self.file()
        with self.assertRaises(ZeroDivisionError):
            _said(lambda: h.layer(S, breaks, again=n))
        self.assertEqual(self.file(), now)

    def test_the_settings_file_names_it_at_every_step_and_the_library_is_asked(self):
        S = self.S
        f = lambda p: p.picture * 0.5
        done, words = _said(lambda: h.layer(S, f, after='curve', inside=(150, 400, 60, 60), marks=['toned'], name='half'))
        names = lambda: [q['name'] for q in self.file().get('layers', [])]
        self.assertEqual((names(), self.file()['version']), (['half'], 2))
        back = h.undo(S, step=done.lines[0])
        self.assertEqual((names(), self.file()['version']), ([], 1))
        h.undo(S, step=back.lines[0])
        self.assertEqual((names(), self.file()['version']), (['half'], 2))
        # Its light is what the function gave: half of what is shown.
        with_it = self.bench.develop(S).crop((160, 410, 30, 30)).astype(float)
        without = self.bench.develop(S, layers=False).crop((160, 410, 30, 30)).astype(float)
        np.testing.assert_allclose(with_it, without / 2, atol=2)
        del os.environ['BENCH_STORE']
        try:
            before = self.stands()
            with self.assertRaisesRegex(h.Refused, 'Ask the person'):
                _said(lambda: h.layer(S, np.zeros((9, 9, 3)), marks=['drawn']))
            self.assertEqual(self.stands(), before)
        finally:
            os.environ['BENCH_STORE'] = str(self.home)

    def test_what_a_function_read_marks_it(self):
        S = self.two()
        self.owes('made-crossed')
        where = {'inside': (150, 400, 60, 60)}
        layer_ = lambda f, **more: (_said(lambda: h.layer(S, f, **where, **more)), self.file()['layers'][-1])[1]
        self.assertEqual(layer_(lambda p: p.light)['marks'], ['mixed', 'not declared'][1:])
        crossed = self.bench.develop(S.passes[1])

        def other(p):
            x, y = p.at
            return crossed.crop((x, y, *p.picture.shape[1::-1])) / np.float32(65535)
        got = layer_(other, after='curve', marks=['toned'])
        self.assertEqual((got['marks'][0], sorted(got['marks']), got['owed'][0]), ('toned', ['mixed', 'not declared', 'toned'], 'NOT TIMED'))
        self.assertEqual(self.file()['version'], 3)
        self.assertIn('the pass made crossed: X = 1', got['owed'][1])
        # The next one reads the picture that this is in, so it says so too.
        got = layer_(lambda p: p.picture ** 1.1, after='curve', marks=['toned'])
        self.assertEqual((sorted(got['marks']), got['owed'][0]), (['mixed', 'not declared', 'toned'], 'NOT TIMED'))

    def test_one_call_says_the_marks_of_a_photograph_a_picture_and_a_file(self):
        from bench.develop import Finished
        S = self.two()
        self.assertEqual((h.marks_of(S), h.marks_of(S).layers), ([], []))
        self.owes('made-crossed')
        crossed = self.bench.develop(S.passes[1])
        self.assertEqual(h.marks_of(crossed), ['NOT TIMED'])
        done, _ = _said(lambda: h.layer(S, crossed, after='curve', inside=(150, 400, 60, 60), name='the other light'))
        h.record(S, kind='rule', what={'a': 1}, marks=['moved'], name='a leg')
        said = h.marks_of(S)
        self.assertEqual(set(said), {'mixed', 'moved', 'NOT TIMED'})
        self.assertEqual((said.layers[0][0], said.not_in_hdr), ('the other light', ['the other light']))
        self.assertIn('no timing of it', said.owed[0])
        self.assertEqual(set(h.marks_of(self.bench.develop(S))), {'mixed', 'NOT TIMED'})
        self.assertEqual(h.marks_of(self.bench.develop(S, layers=False)), [])
        out = self.home / 'out.tiff'
        _said(lambda: self.bench.develop(S, out=out))
        for what in (out, str(out), Finished(out)):
            got = h.marks_of(what)
            self.assertEqual((set(got), got.unknown), ({'mixed', 'NOT TIMED'}, []), what)
        # A picture that code made says so, in a later session too, and hands on what lies beneath it.
        _said(lambda: self.bench.develop(lambda p: p.picture * .9, after='curve', name='mine', out=self.home / 'mine.jpg'))
        self.assertEqual(set(h.marks_of(self.home / 'mine.jpg')), {'mixed', 'NOT TIMED'})
        again = self.two()
        kept = self.bench.develop(again, version='mine')
        self.assertEqual(set(h.marks_of(kept)), {'mixed', 'not declared', 'NOT TIMED'})
        with self.assertRaisesRegex(ValueError, 'the layers are in the pixels of mine'):
            self.bench.develop(again, version='mine', layers=False)
        _said(lambda: self.bench.develop(kept, out=self.home / 'kept.tiff'))
        row, _ = _said(lambda: self.bench.offer(again, ['plain', 'mine'], 'Which one?', size=200))
        for file in (self.home / 'kept.tiff', next(f for f in row.files if 'mine' in str(f))):
            self.assertEqual(set(h.marks_of(file)), {'mixed', 'NOT TIMED'}, file)
            self.assertIn('X = 1', pathlib.Path(f'{file}.made.toml').read_text('utf-8'))        # the debt in its own words
        h.undo(S, step=done.lines[0])
        _said(lambda: h.layer(S, kept, after='curve', inside=(300, 400, 60, 60), marks=['toned'], name='mine'))
        layer_ = self.file()['layers'][-1]
        self.assertEqual((set(layer_['marks']), layer_['owed'][0]), ({'toned', 'mixed', 'not declared'}, 'NOT TIMED'))
        # What nobody says is not "no mark".
        changed, note = self.home / 'changed.tiff', self.home / 'changed.tiff.made.toml'
        changed.write_bytes(out.read_bytes() + b'0')
        shutil.copyfile(out.with_name('out.tiff.made.toml'), note)
        self.assertEqual((list(h.marks_of(changed)), len(h.marks_of(changed).unknown)), (['NOT CLEARED'], 1))
        note.unlink()
        self.assertEqual((list(h.marks_of(changed)), len(h.marks_of(changed).unknown)), ([], 1))
        self.assertIn('nobody says', repr(h.marks_of(changed)))
        with self.assertRaises(FileNotFoundError):
            h.marks_of(self.home / 'not there.tiff')

    def test_a_heal_under_a_function_stays(self):
        S = self.S
        x, y = 180, 430
        lx, ly, _, _ = S.lies((x, y, 1, 1))
        W, H = S.lying
        h.record(S, {'heals': [{'center': [(lx + .5) / W, (ly + .5) / H], 'radius': [20 / W, 20 / H],
                                'source_offset': [60 / W, 0.0]}]})
        healed = self.bench.develop(S, h._stands(S) | {}).crop((x - 5, y - 5, 10, 10))
        _, words = _said(lambda: h.layer(S, lambda p: p.light * 1.0, inside=(100, 380, 160, 100), marks=['toned']))
        self.assertIn('a heal stays as it is', words)
        self.assertEqual(self.bench.develop(S, h._stands(S)).crop((x - 5, y - 5, 10, 10)).tolist(), healed.tolist())

    # ---- e: two captures ----

    def test_the_other_capture_is_laid_where_it_belongs(self):
        from bench import passes, small
        S = self.two()
        fit = S.passes[1].fit
        (s, t), turn = small.CROSSED_BY
        c, q = np.cos(np.radians(turn)), np.sin(np.radians(turn))
        for x, y in ((40, 40), (560, 40), (40, 860), (560, 860), (300, 450)):
            dx, dy = x - 300, y - 450
            np.testing.assert_allclose(fit.to(x, y), (300 + s + c * dx - q * dy, 450 + t + q * dx + c * dy), atol=0.1)
        self.assertLess(fit.left, 0.1)
        for wrong in (np.ascontiguousarray(small.crossed()[:, ::-1]),
                      np.abs(np.random.default_rng(1).normal(size=(900, 600, 3))).astype(np.float32) * .02):
            with self.assertRaisesRegex(passes.NoFit, 'with structure agree.*lay them yourself'):
                passes._measured(small.light(), wrong)
        with self.assertRaisesRegex(ValueError, 'two or more'):
            self.bench.stack(['made'], name='one')
        with self.assertRaisesRegex(ValueError, 'Give the pair another'):
            self.bench.stack(['made', 'made crossed'], name='made')

    def test_the_hairs_that_the_mask_misses_are_in_it(self):
        """The pass line of P2 for the mix. The mask gives the mirror to the crossed light and nothing else. By the mask alone
        the hairs are missed, which only the crossed light shows; with 'finer' they are there, and no pit of the harsh one went."""
        from bench import small
        S = self.two()
        crossed = self.bench.develop(S.passes[1])
        y, x = np.mgrid[:900, :600]
        mirror = (np.hypot((x - 380) / 64, (y - 420) / 134) < 1).astype(np.float32)
        everywhere = np.zeros_like(mirror)
        everywhere[270:720, 180:460] = 0.004
        share = np.maximum(mirror, everywhere)
        level = lambda a: a.astype(np.float64).mean(2)

        def depth(picture):                                         # how much darker the pit is than the skin beside it
            x, y = small.FILLED
            a = level(picture.crop((x - 40, y - 40, 80, 80)))
            r = np.hypot(*np.mgrid[-39.5:40, -39.5:40])
            return a[(r > 22) & (r < 30)].mean() - a[r < 4].mean()

        def line(picture):                                          # how much brighter the hairs are than beside them
            a = level(picture.crop((280, 600, 100, 80)))
            y = np.arange(80)
            at = lambda off: np.mean([a[y, np.round(hx - .2 * (600 + y - 640) - 280 + off).astype(int).clip(0, 99)].mean()
                                      for hx in small.HAIRS])
            return at(0) - (at(-5) + at(5)) / 2

        def tell(picture):
            return depth(picture), line(picture), level(picture.crop((360, 400, 40, 40))).mean()
        got = {'harsh': tell(self.bench.develop(S))}
        for name, detail, inside in (('full', 'mask', np.maximum(mirror, everywhere > 0).astype(np.float32)), ('mask', 'mask', share),
                                     ('finer', 'finer', share), ('below', 'below', share)):
            done, words = _said(lambda: h.layer(S, crossed, after='curve', inside=inside, detail=detail, name=name))
            got[name] = tell(self.bench.develop(S))
            self.assertEqual(self.file()['layers'][0]['marks'], ['mixed'])
            what = next(r for r in h.Kept.history(S) if r.n == done.lines[0]).all['what']
            self.assertEqual([q['name'] for q in what['mixed_from']], ['made with settings', 'made crossed'])
            self.assertLess(what['fit']['left'], 0.1)
            h.undo(S, step=done.lines[0])
        pit, _, shine = got['harsh']
        hair, calm = got['full'][1:]
        self.assertGreater(min(pit, hair), 1000, got)
        self.assertLess(calm, .9 * shine, got)
        self.assertLess(got['full'][0], .3 * pit, got)               # the crossed light alone has no such pit
        for name in ('mask', 'finer', 'below'):
            self.assertAlmostEqual(got[name][2] / calm, 1, delta=.05, msg=got)       # the mirror is the crossed one's in all
            self.assertGreater(got[name][0], .8 * pit, got)
        self.assertLess(got['mask'][1], .1 * hair, got)              # missed
        self.assertLess(got['below'][1], .1 * hair, got)
        self.assertGreater(got['finer'][1], .7 * hair, got)          # and there

    def test_a_mix_says_both_halves(self):
        self.owes('made-crossed')
        S = self.two()
        S2 = S.passes[1]
        where = {'inside': (150, 380, 120, 100)}
        _said(lambda: h.layer(S, np.full((60, 60, 3), .3), at=(170, 400), after='curve', marks=['moved']))
        done, _ = _said(lambda: h.layer(S, self.bench.develop(S2), after='curve', detail='finer', name='crossed light', **where))
        mine = self.file()['layers'][-1]
        self.assertEqual((mine['marks'], mine['owed'][0], self.file()['version']), (['mixed', 'moved'], 'NOT TIMED', 3))
        self.assertIn('mixed and moved, NOT TIMED', next(r for r in h.Kept.history(S) if r.n == done.lines[0]).says)
        words = lambda f: (f.read_bytes(), f.with_name(f.name + '.made.toml').read_text('utf-8') if
                           f.with_name(f.name + '.made.toml').is_file() else '')
        out = self.home / 'out'
        for name, more in (('a.tiff', {}), ('a.jpg', {'size': 300}), ('a.avif', {'hdr': True})):
            made, said = _said(lambda: self.bench.develop(S, out=out / name, **more))
            data, beside = words(pathlib.Path(made.file))
            hdr = 'hdr' in more
            with self.subTest(name):
                self.assertEqual(b'mixed, NOT TIMED' in data, not hdr)
                self.assertEqual('X = 1' in beside and 'marks = ["NOT TIMED"]' in beside, not hdr, beside)
                self.assertEqual('left out' in said, hdr)
                self.assertEqual('layers_left_out' in beside, hdr)
        # Before the curve it takes the other's master, and HDR has it.
        h.undo(S, step=done.lines[0])
        done, _ = _said(lambda: h.layer(S, S2, before='curve', name='master', **where))
        made, _ = _said(lambda: self.bench.develop(S, out=out / 'b.avif', hdr=True))
        self.assertIn('X = 1', words(pathlib.Path(made.file))[1])
        from bench import overlay, passes
        x, y = 200, 420
        got = overlay.Pixels(self.settings.with_name('master.strehl-history') / self.file()['layers'][-1]['sha256'], S).at((x, y, 20, 20))[0]
        want = passes.laid(lambda r: S2.light[r[1]:r[1] + r[3], r[0]:r[0] + r[2]], S2.size, S2.fit, (x, y, 20, 20))
        np.testing.assert_allclose(got, want, atol=2e-4)

    def test_a_cover_holds_through_a_mix(self):
        S = self.two()
        crossed = self.bench.develop(S.passes[1])
        look = lambda: self.bench.develop(S).crop((205, 425, 10, 10)) / 65535
        bare = _said(lambda: h.layer(S, crossed, after='curve', inside=(150, 380, 120, 100)))[0]
        under = look()
        h.undo(S, step=bare.lines[0])
        self.assertGreater(abs(under - .5).max(), .1)
        _said(lambda: h.layer(S, np.full((20, 20, 3), .5), at=(200, 420), after='curve', marks=['drawn']))
        for detail in ('mask', 'finer'):
            done, words = _said(lambda: h.layer(S, crossed, after='curve', detail=detail, inside=(150, 380, 120, 100)))
            self.assertRegex(words, 'a cover holds: 400 pixels.*covers=False')
            np.testing.assert_allclose(look(), .5, atol=1e-3)
            h.undo(S, step=done.lines[0])
        _said(lambda: h.layer(S, crossed, after='curve', covers=False, inside=(150, 380, 120, 100)))
        np.testing.assert_array_equal(look(), under)

    def test_what_a_mix_refuses_says_the_way(self):
        S = self.two()
        alone = self.open('made with settings')
        crossed = self.bench.develop(S.passes[1])
        h.record(S, {'exposure': -0.25})
        file = self.home / 'out' / 'c.tiff'
        _said(lambda: self.bench.develop(S.passes[1], out=file))
        from bench.develop import Finished
        before = self.stands()
        for on, light, more, words in (
                (alone, crossed, {}, r"S = stack\(\['this', 'the other'\]"),
                (S, crossed, {'detail': 'coarse'}, "'mask', 'finer' or 'below'"),
                (S, crossed, {'margin': 3}, 'go with a function'),
                (S, Finished(file), {}, 'is not a picture of this photograph'),
                (S, Finished(file, S.passes[1]), {'after': None}, 'hand over S.passes'),
                (S, np.zeros((9, 9, 3)), {'detail': 'finer'}, 'An array lies as it is')):
            with self.subTest(words):
                with self.assertRaisesRegex(Exception, words):
                    _said(lambda: h.layer(on, light, **({'after': 'curve'} | more)))
                self.assertEqual(self.stands(), before)

    def test_the_ground_is_measured_in_both_places(self):
        S = self.two()
        ground = lambda: self.bench.develop(S).whole().max(2)
        black = ground() == 0
        far = (4, 830, 60, 50)
        for light, more in ((lambda p: p.light + np.float32(.02), {'before': 'curve'}), (lambda p: p.picture + np.float32(.05), {'after': 'curve'}),
                            (S.passes[1], {'before': 'curve'}), (self.bench.develop(S.passes[1]), {'after': 'curve'})):
            done, words = _said(lambda: h.layer(S, light, inside=far, marks=['toned'], **more))
            lit = int(((ground() > 128) & black).sum())
            with self.subTest(str(more), lit=lit):
                self.assertRegex(words, f'it lights {lit} pixels of ground' if lit else 'pixels of pure black there stay black')
            h.undo(S, step=done.lines[0])


class Alone(unittest.TestCase):
    """This set where nobody has built the program."""

    @unittest.skipIf('HISTORY_ALONE' in os.environ, 'it is this very run')
    def test_without_the_program_it_says_so_and_skips(self):
        """51 errors met whoever had not built it. Fails: a check that asks the program and is not skipped."""
        bare = {k: v for k, v in os.environ.items() if k not in ('BENCH_HISTORY', 'BENCH_PROGRAM')} | {'HISTORY_ALONE': '1'}
        run = subprocess.run([sys.executable, '-B', __file__], capture_output=True, text=True, encoding='utf-8', errors='replace', env=bare)
        self.assertEqual(run.returncode, 0, run.stderr[-3000:])
        first = run.stderr.splitlines()[0]
        self.assertRegex(first, '^NOT RUN: .*strehl-history.*cargo build.*name it in BENCH_HISTORY')
        self.assertRegex(run.stderr, r"test_01\w* .*skipped 'NOT RUN: BENCH_HISTORY names no strehl-history'")
        self.assertRegex(run.stderr, r'test_06_a_place_turns_with_the_file .*\.\.\. ok')


def _beside(path):
    path = pathlib.Path(path)
    return path.with_name(path.name + '.made.toml').read_text('utf-8')


def tifffile_read(path):
    import tifffile
    return tifffile.imread(path)


if __name__ == '__main__':
    if sys.argv[1:2] == ['hand']:
        hand(*sys.argv[2:])
    elif sys.argv[1:2] == ['made']:
        os.makedirs(sys.argv[2], exist_ok=True)
        made(sys.argv[2])
    elif sys.argv[1:2] == ['read']:
        print(Photograph(sys.argv[2]).history())
    else:
        if NOT_THERE:
            print(NOT_THERE, file=sys.stderr)
        unittest.main(verbosity=2)

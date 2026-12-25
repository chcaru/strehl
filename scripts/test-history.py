"""Checks of the history from outside Rust: python scripts/test-history.py, with BENCH_HISTORY naming a built
strehl-history. Every photograph is a made one in a scratch folder. `python scripts/test-history.py hand <folder>
<name> <slider> <n>` is one of the two programs of check 10, `made <folder>` writes the history of check 13, and `read <folder>` prints `S.history()` of
it."""
import concurrent.futures
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest
import warnings

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from bench import history as h                                                              # noqa: E402

PLAIN = {'version': 1, 'global': {k: 0.0 for k in h.SLIDERS}, 'regions': [],
         'hdr': {'reference_white_nits': 203.0, 'peak_nits': 1000.0, 'quality': 90, 'speed': 6}}
SHELL = {'id': 'shell', 'name': 'shell', 'note': '', 'feather': 0.2, 'enabled': True,
         'shape': {'kind': 'ellipse', 'center': [0.5, 0.5], 'radius': [0.2, 0.2]}, 'adjustments': {}}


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


class Checks(unittest.TestCase):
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
        layer = h.record(S, kind='layer', what={'own': 'code'})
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
        h.record(S, kind='layer', what={'x': 1}, marks=['drawn'], reaches=(1, 1, 9, 9))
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
        h.record(S, kind='layer', what={'mask': 'mask.npy'}, files=[file], marks=['drawn'])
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


class MergedAgain(unittest.TestCase):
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


if __name__ == '__main__':
    if sys.argv[1:2] == ['hand']:
        hand(*sys.argv[2:])
    elif sys.argv[1:2] == ['made']:
        os.makedirs(sys.argv[2], exist_ok=True)
        made(sys.argv[2])
    elif sys.argv[1:2] == ['read']:
        print(Photograph(sys.argv[2]).history())
    else:
        unittest.main(verbosity=2)

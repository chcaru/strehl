"""`first_look`, `lies_on`, `mix` and `pieces`: work on whole renders. On made pictures, with truth known and faults put in on purpose.
Run: python scripts/test-bench-masters.py

No engine is needed. How the four behave on real renders stands in experiments/agent-toolbox-build/masters.
"""
import contextlib
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2                                                         # noqa: E402
import numpy as np                                                 # noqa: E402
import tifffile                                                    # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                                       # noqa: E402
from bench import first_look, lies_on, mix, photograph as ph, pieces                    # noqa: E402
from bench.small import laid, write                                # noqa: E402

F, L, M, P = (sys.modules[f'bench.{n}'] for n in ('first_look', 'lies_on', 'mix', 'pieces'))
HAZE, PITS, RING, KEEP, HITS = ('STREHL_PYRAMID_COARSE_EVIDENCE', 'STREHL_PYRAMID_PITS', 'STREHL_GLINT_LAYER_RING', 'STREHL_GLINT_LAYER_CONSERVE', 'STREHL_SITE_HITS')
SET = {HAZE: 'relative-contrast'}
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
WIDE, HIGH = 1100, 900                              # upright
quiet = lambda: contextlib.redirect_stdout(io.StringIO())
LOG = """gpu fold        : ON, a card (5121 MB device memory); bit-identical to the CPU fold
optical restore : ON -- target Gaussian sigma 0.53 px, Wiener
                  R: cutoff 0.685 cycles/px (fitted 0.864); blend transfer at 0.2/0.3/0.4 {0}/1.08/1.08; system
                  G: cutoff 0.768 cycles/px (fitted 0.900); blend transfer at 0.2/0.3/0.4 1.11/1.11/1.11; system
"""


def skin(seed=3, wide=WIDE, high=HIGH):
    """Skin with drawing of two sizes, three colours, and glints; upright, linear."""
    r = np.random.default_rng(seed)
    grain = lambda s: (lambda g: g / g.std())(blur(r.standard_normal((high, wide)).astype(np.float32), s))
    a = .06 * np.exp(.35 * grain(1.3) + .25 * grain(7))[..., None] * np.array([1.2, 1, .7], np.float32)
    for y in range(70, high, 170):                  # the right half has none, for the places that are asked beside a mask
        for x in range(60, wide // 2, 170):
            a[y - 2:y + 3, x - 2:x + 3] = .95
    return a.astype(np.float32)


GOOD = skin()
DRAWN = GOOD * (1 + .08 * (lambda g: g / g.std())(blur(np.random.default_rng(8).standard_normal((HIGH, WIDE)).astype(np.float32), 2.5)))[..., None]
VEIL = GOOD + .03 * blur(GOOD, 9)                  # the merge without the haze switch
UNDER = GOOD + .01 * blur(GOOD, 9)                  # the first master of a mix
OTHER = DRAWN.astype(np.float32)                    # the merge without another one
sharper = lambda a: a + .03 * (a - blur(a, 1.1))    # another restoration of the same merge


class Place:
    """A window's place in memory; `turn` quarter turns to the left stand the file upright."""

    def __init__(self, rect=None, place=None, turn=1, recipe=None):
        self.turn, self._size = turn, (HIGH, WIDE) if turn % 2 else (WIDE, HIGH)
        self._rect = rect or [0, 0, *self._size]
        self._place = place or [40, 60, 760, 800]
        x, y, w, h = self._place
        self.shape = (w, h) if turn % 2 else (h, w)
        self.recipe, self.build, self.store = recipe or {}, 'made', None

    def where(self, i, j):
        x, y, w, h = self._place
        return [(x + j, y + i), (y + j, self._size[0] - 1 - (x + w - 1 - i))][self.turn] if self.turn < 2 else None

    def cut(self, a):
        """The upright picture's part that is this place."""
        x, y = self.where(0, 0)
        return a[y:y + self.shape[0], x:x + self.shape[1]].copy()


class Case(unittest.TestCase):
    def setUp(self):
        room = tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
        self.addCleanup(room.cleanup)
        self.room = Path(room.name)
        self.enterContext(mock.patch.dict(os.environ, BENCH_STORE=room.name))

    def master(self, name, light, turn=1, record='new', switches=SET, log=None, **run):
        """A render as render.fold leaves it: 'new', two records; 'old', a run.json with a set; None, nothing."""
        from bench import render
        file = write(self.room / name / 'master.tiff', np.asarray(light, np.float32), turn)
        for old in ('run.json', 'master.tiff.made.toml', 'render.log'):
            file.with_name(old).unlink(missing_ok=True)
        sha = ph.fingerprint(file)
        all_ = {**render.DESKTOP, **render.MACHINE, 'STREHL_WARPMAP': 'C:\\somewhere\\map.txt', **switches}
        key = {'program': 'a' * 64, 'stack': 'b' * 64, 'map': 'c' * 64, **run.pop('key', {})}
        if record == 'new':
            note = {'switches': all_, 'exit': 0, 'stopped': '', 'capture_unchanged': True, 'master': sha, 'key': key, 'label': 'a-secret-name', **run}
            render._made_by_hand(file, key, render.marks({k: v for k, v in all_.items() if k.startswith('STREHL_')}))
            file.with_name('run.json').write_text(json.dumps(note), 'utf-8')
        elif record == 'old':
            file.with_name('run.json').write_text(json.dumps({'set': switches, 'exit': 0, 'exe_sha256': 'a' * 64, 'master_sha256': sha, **run}), 'utf-8')
        ph.Stack(*ph._named(str(file))).turn = turn
        if log:
            file.with_name('render.log').write_text(log, 'utf-8')
        return file


class FirstLooks(Case):
    def test_a_sound_render_is_told_as_it_is(self):
        a = first_look(self.master('a', GOOD, log=LOG.format('1.08')), asked=SET)
        self.assertEqual((a.wrong, a.sound, a.unknown, a.switches, a.no_number, a.card, a.size), ([], True, [], SET, 0, True, (WIDE, HIGH)))
        self.assertEqual((a.program, a.shots, a.placing), ('a' * 64, 'b' * 64, 'c' * 64))
        self.assertEqual(a.kernels, {'sigma': '0.53', 'R': '0.685, blend 1.08/1.08/1.08', 'G': '0.768, blend 1.11/1.11/1.11'})
        self.assertIn('NOTHING IN ITS RECORDS SPEAKS AGAINST IT, and its light was not asked', repr(a))
        self.assertNotIn('secret', repr(a))
        self.assertNotIn('somewhere', repr(a))

    def wrong(self, word, **more):
        asked = more.pop('asked', None)
        a = first_look(self.master('w', GOOD[:128, :128], **more), asked=asked)
        self.assertEqual(len(a.wrong), 1, a.wrong)
        self.assertRegex(a.wrong[0], word)
        self.assertFalse(a.sound)
        self.assertIn('ONE THING SPEAKS AGAINST IT', repr(a))

    def test_each_way_a_run_can_have_gone_wrong_is_named(self):
        self.wrong('ended with 3', exit=3)
        self.wrong('was stopped', stopped='no memory')
        self.wrong('shots changed', capture_unchanged=False)
        self.wrong('no record lies beside it', record=None)
        self.wrong('run.json is of another file', master='d' * 64)
        self.wrong('run.json is of another file', record='old', master_sha256='d' * 64)

    def test_the_switches_are_held_against_what_was_asked(self):
        self.wrong(f'{HAZE} was asked as relative-contrast, and it is not set', switches={}, asked=SET)
        self.wrong(f'{RING} was asked as nothing, and it is layer', switches=SET | {RING: 'layer'}, asked=SET)
        self.assertEqual(first_look(self.master('d', GOOD[:128, :128]), asked=SET | {'STREHL_PIXEL_SHIFT': 'remosaic'}).wrong, [])     # what every render sets
        self.assertEqual(first_look(self.master('s', GOOD[:128, :128], switches=SET | {KEEP: '2'}), asked=SET).switches, SET)      # its default
        file = self.master('u', GOOD[:128, :128], record='old')
        note = json.loads(file.with_name('run.json').read_text('utf-8'))
        del note['set']
        file.with_name('run.json').write_text(json.dumps(note), 'utf-8')
        self.assertIn('nobody says under which switches', first_look(file, asked=SET).wrong[0])

    def test_the_two_records_must_say_the_same(self):
        file = self.master('a', GOOD[:128, :128], switches=SET | {KEEP: '3'})
        run = file.with_name('run.json')
        note = json.loads(run.read_text('utf-8'))
        run.write_text(json.dumps(note | {'switches': note['switches'] | {KEEP: '4'}}), 'utf-8')
        self.assertRegex(' '.join(first_look(file).wrong), f'two records part: {KEEP} is 3 in the note and 4 in run.json')
        del note['switches'][KEEP]
        run.write_text(json.dumps(note), 'utf-8')
        self.assertRegex(' '.join(first_look(file).wrong), f'two records part: {KEEP} is 3 in the note and not set')
        run.write_text(json.dumps(note | {'switches': note['switches'] | {KEEP: '3', RING: 'layer'}}), 'utf-8')
        self.assertRegex(' '.join(first_look(file).wrong), f'two records part: {RING} is not named in the note and layer in run.json')
        toml = file.with_name('master.tiff.made.toml')
        toml.write_text(toml.read_text('utf-8').replace(ph.fingerprint(file), 'd' * 64), 'utf-8')
        self.assertIn('the note beside it is of another file', first_look(file).wrong)
        toml.write_text('no = toml = at all', 'utf-8')
        self.assertIn('the note beside it cannot be read', first_look(file).wrong)
        run.write_text('{', 'utf-8')
        self.assertIn('its run.json cannot be read', first_look(file).wrong)

    def test_px_that_are_no_number_are_counted_and_the_first_is_named_upright(self):
        for turn in range(4):
            a = GOOD[:700, :600].copy()
            a[620, 40, 1], a[30, 580] = np.nan, np.inf
            q = first_look(self.stood(self.master(f'n{turn}', a, turn), turn))
            self.assertEqual(q.no_number, 2)
            self.assertIn(q.wrong[0].rpartition('at ')[2], ('40, 620', '580, 30'))
            self.assertEqual(q.size, (600, 700))
        a = GOOD[:700, :600].copy()
        a[620, 40, 1] = np.nan                                      # beyond the first strip of the file
        self.assertIn('the first at 40, 620', first_look(self.master('late', a, 0)).wrong[0])

    def test_a_value_is_held_letter_by_letter(self):
        self.wrong(f'{RING} was asked as Layer, and it is layer', switches={RING: 'layer'}, asked={RING: 'Layer'})

    def test_a_record_that_names_no_file_is_not_called_another_one_s(self):
        file = self.master('a', GOOD[:128, :128])
        run, toml = file.with_name('run.json'), file.with_name('master.tiff.made.toml')
        note = json.loads(run.read_text('utf-8'))
        del note['master']
        run.write_text(json.dumps(note), 'utf-8')
        toml.write_text(''.join(v for v in toml.read_text('utf-8').splitlines(True) if 'picture_sha256' not in v), 'utf-8')
        self.assertEqual(first_look(file).wrong, ['its run.json does not say of which file it is', 'the note beside it does not say of which file it is'])

    def test_what_it_prints_word_for_word(self):
        a = self.master('a', GOOD[:128, :256], switches={KEEP: '3'}, log=LOG.format('1.08'))
        lines = repr(first_look(a)).splitlines()
        marks = first_look(a).marks
        self.assertEqual(lines, [f'A whole render of 256 x 128 px, {ph.fingerprint(a)[:12]}. NOTHING IN ITS RECORDS SPEAKS AGAINST IT, and its light was not asked: lies_on does.',
                                 f'  Switches: {KEEP}=3.', f'  Program {"a" * 12}, merged by the card.',
                                 '  Restoration: sigma 0.53; R 0.685, blend 1.08/1.08/1.08; G 0.768, blend 1.11/1.11/1.11.',
                                 f'  Marks: {", ".join(marks)}. Lines of what it owes: {len(first_look(a).owed)}.'])
        b = self.master('b', GOOD[:128, :256] * .5, switches={}, log='gpu fold : OFF\n')
        lines = repr(first_look(b, b)).splitlines()
        self.assertEqual(lines[1:], ['  Switches: none beyond what every render sets.', f'  Program {"a" * 12}, merged by the processor.', '  Against the other:', '    they are one file: the same hash.'])
        c = self.master('c', GOOD[:128, :256] * .7, switches={}, log='gpu fold : OFF\n')
        self.assertEqual(repr(first_look(b, c)).splitlines()[-1], '    nothing that their records tell parts them.')
        self.assertIn(f'  Program {"a" * 12}.', repr(first_look(self.master('d', GOOD[:128, :256] * .6))).splitlines())      # no log
        e = first_look(self.master('e', GOOD[:128, :256] * .3, record=None))
        self.assertEqual(repr(e).splitlines(), [f'A whole render of 256 x 128 px, {e.sha[:12]}. ONE THING SPEAKS AGAINST IT:', '  no record lies beside it: nobody says how it was made.',
                                                '  Nobody says which fold it was, and its restoration: there is no render.log.'])
        self.assertIn('2 THINGS SPEAK AGAINST IT:', repr(first_look(self.master('f', GOOD[:128, :256], exit=3, stopped='x'))))

    def test_a_mix_is_told_as_one(self):
        file = self.master('m', GOOD[:128, :128], record=None)
        toml = file.with_name('master.tiff.made.toml')
        words = f'picture_sha256 = "{ph.fingerprint(file)}"\n'
        toml.write_text(words + f'of = {{ under = "{"1" * 64}", over = "{"2" * 64}" }}\n', 'utf-8')
        a = first_look(file)
        self.assertEqual((a.of, a.switches, a.unknown[0]), ({'under': '1' * 64, 'over': '2' * 64}, None, 'how its run ended'))
        self.assertIn('A mix of 2 masters of', repr(a))
        self.assertIn(f'Mixed of under {"1" * 12}, over {"2" * 12}.', repr(a))
        self.assertNotIn('Switches', repr(a))
        toml.write_text(words + f'of = "something"\n[[switch]]\nname = "{KEEP}"\nvalue = "3"\nmarks = []\n[[switch]]\nname = "a-word"\nvalue = "3"\nmarks = []\n', 'utf-8')
        a = first_look(file)
        self.assertEqual((a.of, a.switches), ({}, {KEEP: '3'}))             # the note alone says its switches

    def test_nobody_knows_is_said_of_the_right_one(self):
        known, bare = self.master('a', GOOD[:128, :128]), self.master('b', GOOD[:128, 1:129], record=None)
        other = self.master('c', GOOD[:128, 2:130], record=None)
        for a, b, who in ((known, bare, 'the second'), (bare, known, 'the first'), (bare, other, 'either')):
            parts = first_look(a, b).parts
            self.assertIn(f'the shots: nobody says it of {who}', parts)
            self.assertIn(f'the switches: nobody says them of {who}', parts)
        self.assertEqual(first_look(bare).unknown, ['which fold it was, and its restoration: there is no render.log'])
        self.assertIn('which fold it was: its log says nothing of it', first_look(self.master('d', GOOD[:128, :128], log='no word\n')).unknown)
        known.with_name('run.json').write_text('[]', 'utf-8')
        self.assertIn('its run.json cannot be read', first_look(known).wrong)

    def test_a_photograph_says_itself_how_it_stands(self):
        file = self.master('a', GOOD[:300, :200])                   # its folder of notes says 1
        self.assertEqual(first_look(types.SimpleNamespace(master=file, turn=2)).size, (300, 200))
        self.assertEqual(first_look(file).size, (200, 300))

    def stood(self, file, turn):
        """The photograph of a file, told how it stands."""
        S = ph.Stack(*ph._named(str(file)))
        S.turn = turn
        return S

    def test_an_older_record_says_what_its_switches_owe_today(self):
        old, new = (first_look(self.master(k, GOOD[:128, :128], record=k, switches={KEEP: '3'})) for k in ('old', 'new'))
        self.assertEqual((old.marks, old.owed), (new.marks, new.owed))
        self.assertTrue(old.owed)
        self.assertIsNone(old.shots)
        no_end = self.master('e', GOOD[:128, :128], record='old')
        note = json.loads(no_end.with_name('run.json').read_text('utf-8'))
        del note['exit']
        no_end.with_name('run.json').write_text(json.dumps(note), 'utf-8')
        a = first_look(no_end)
        self.assertEqual(a.wrong, [])
        self.assertIn('how its run ended', a.unknown)

    def test_two_renders_are_held_against_each_other(self):
        a = self.master('a', GOOD[:128, :128], log=LOG.format('1.08'))
        b = self.master('b', GOOD[:128, 1:129], switches=SET | {RING: 'layer'}, log=LOG.format('1.10'), key={'map': 'd' * 64})
        parts = first_look(a, b).parts
        self.assertEqual(parts, [f'the placement map: {"c" * 12} and {"d" * 12}', f'{RING}: not set and layer',
                                 'the restoration, R: 0.685, blend 1.08/1.08/1.08 and 0.685, blend 1.10/1.08/1.08'])
        c = self.master('c', GOOD[:128, :256], record='old')
        parts = first_look(a, c).parts
        self.assertIn('the size: (128, 128) and (256, 128)', parts)
        self.assertIn('the shots: nobody says it of the second', parts)
        self.assertIsNone(first_look(a).parts)
        self.assertEqual(first_look(a, a).parts, ['they are one file: the same hash'])

    def test_which_fold_it_was_comes_from_its_log(self):
        self.assertFalse(first_look(self.master('a', GOOD[:128, :128], log='gpu fold : OFF\n')).card)
        both = first_look(self.master('b', GOOD[:128, :128], log='gpu fold : OFF\ngpu fold : ON\n'))
        self.assertIsNone(both.card)
        self.assertIn('which fold it was: its log says both', both.unknown)
        self.assertTrue([u for u in first_look(self.master('c', GOOD[:128, :128])).unknown if 'no render.log' in u])

    def test_what_is_no_master_is_refused(self):
        with self.assertRaisesRegex(FileNotFoundError, 'no master there'):
            first_look(self.room / 'nothing')
        tifffile.imwrite(self.room / 'x.tif', np.zeros((9, 9, 3), np.float32), photometric='rgb')
        with self.assertRaisesRegex(ValueError, 'no linear master'):
            first_look(self.room / 'x.tif')
        self.assertTrue(first_look(self.master('f', GOOD[:128, :128]).parent).sound)          # its folder does too


class LiesOns(Case):
    @classmethod
    def setUpClass(cls):
        cls.w = Place()
        cls.folds = {'with all': cls.w.cut(GOOD), 'without the haze switch': cls.w.cut(VEIL), 'without the other': cls.w.cut(OTHER)}

    def ask(self, light, w=None, folds=None):
        w = w or self.w
        return lies_on(self.master('m', light, w.turn), w, folds=folds or self.folds)

    def test_the_right_render_holds_and_says_which_way(self):
        a = self.ask(GOOD)
        self.assertEqual((a.kind, a.holds), ('the same', True))
        b = self.ask(sharper(GOOD))
        self.assertEqual((b.kind, b.holds), ('restored another way', True))
        self.assertGreater(b.figures['filter'], .5)
        for q in (a, b):
            self.assertEqual(list(q.way), ['without the haze switch', 'without the other'])
            self.assertTrue(all(abs(t - 1) < .06 for t, _ in q.way.values()), q.way)
            self.assertEqual(set(q.controls), {'moved by 0.1 px', 'against the fold without the haze switch', 'against the fold without the other'})
            self.assertFalse(set(q.controls.values()) & set(L.GOOD))
            self.assertIn('IT IS THE FIRST FOLD', repr(q))            # these were given: nobody looked at a record

    def no(self, kind, light, **more):
        a = self.ask(light, **more)
        self.assertEqual((a.kind, a.holds), (kind, False), a)
        return a

    def test_each_wrong_render_is_called_by_its_name(self):
        self.no('moved', L.moved(GOOD))
        self.no('moved', np.rot90(L.moved(np.rot90(GOOD)), -1))
        self.no('brighter', GOOD * 1.01)
        self.no('darker', sharper(GOOD) * .996)
        self.assertIn('Which one: ', repr(self.no('another merge', skin(seed=4))))
        q = self.no('a switch is not in it', VEIL)
        self.assertLess(q.way['without the haze switch'][0], .1)
        self.assertEqual(q.instead, 'without the haze switch')
        q = self.no('a switch is not in it', sharper(OTHER))         # as another merge by its size, and yet one of the folds
        self.assertEqual((q.instead, L.kind(self.w.cut(sharper(OTHER)), self.folds['with all'])[0]), ('without the other', 'another merge'))
        self.assertIn('IT IS THE FOLD without the other.', repr(q))
        self.assertNotIn('PASSES', repr(q))

    def test_what_it_prints_word_for_word(self):
        q = L.Lies(None, {}, None)
        q.kind, q.at = 'restored another way', (3, 4)
        q.figures = {'shift': .01, 'light': 1, 'red': 1.001, 'blue': .999, 'away': 3e-4, 'near': 2e-3, 'cells': 0., 'filter': .4}
        q.way, q.controls = {'without a': (1., .98), 'without b': None}, {'moved by 0.1 px': 'moved', 'against the fold without a': 'the same'}
        first = '  Off the fold by 0.0100 px; its light in green 1.0000 of the fold\'s, red 1.0010, blue 0.9990. 99 % of the px within 0.000300 of white away from glints, 0.002000 beside them.'
        self.assertEqual(repr(q).splitlines(), [f'{L.GIVEN[q.kind]}.', first, '  0.0% of the cells of 40 px part by over 0.2 of their drawing; the most at 3, 4.',
                                                '  One small filter carries 40% of the difference; 20% and more is taken for another restoration.',
                                                '  On the way from the fold without a to the first one: 1.000; its block of 120 px that is least far: 0.98.',
                                                '  Must not hold: moved by 0.1 px: moved; against the fold without a: the same (IT PASSES).'])
        q.kind, q.record, q.instead, q.blind_to, q.unseen, q.figures['filter'] = 'another merge', 'a record', 'without a', ['b'], ['c', 'd'], None
        self.assertEqual(repr(q).splitlines(), [f'{L.SAYS[q.kind]}. IT IS THE FOLD without a.', first, '  0.0% of the cells of 40 px part by over 0.2 of their drawing; the most at 3, 4.',
                                                '  On the way from the fold without a to the first one: 1.000; its block of 120 px that is least far: 0.98.',
                                                '  Which one: fold what you suspect, arms(w, {...}, finished=True), and ask again with folds=.',
                                                '  Nothing is said of b: at this place the fold is the same without it. Ask at another one.', '  No kept window shows c, d: of that nothing is said.',
                                                '  Must not hold: moved by 0.1 px: moved; against the fold without a: the same.'])

    def test_each_colour_is_asked_and_not_green_alone(self):
        two = {k: v for k, v in self.folds.items() if 'haze' not in k}       # with the third a tint is taken for a haze
        for c, name in ((0, 'red'), (2, 'blue')):
            for gain in (1.02, .98):
                tint = np.ones(3, np.float32)
                tint[c] = gain
                q = self.no('another colour', sharper(GOOD) * tint, folds=two)
                self.assertAlmostEqual(q.figures[name], gain, delta=.002)
                self.assertIn(f'{name} {q.figures[name]:.4f}', repr(q))
        self.no('another colour', sharper(GOOD) * np.float32([1.03, 1.01, 1.01]), folds=two)      # and all of it lighter

    def test_a_wrong_part_is_found_and_where_it_is(self):
        a = GOOD.copy()
        a[500:620, 300:420] = skin(seed=4)[500:620, 300:420]
        q = self.no('another merge in a part', a)
        self.assertTrue(300 <= q.at[0] < 420 and 500 <= q.at[1] < 620, q.at)

    def test_a_part_that_lacks_a_switch_is_found_where_all_else_is_right(self):
        a = sharper(GOOD)
        i = np.s_[400:660, 300:560]
        a[i] = (GOOD + .2 * (VEIL - GOOD))[i] * .2 + VEIL[i] * .8
        q = self.ask(a)
        self.assertEqual((q.kind, q.holds), ('a switch is not in it', False), q)
        self.assertGreater(q.way['without the haze switch'][0], .5)
        self.assertLess(q.way['without the haze switch'][1], .5)

    def test_a_switch_that_is_missing_is_named_though_something_else_is_wrong_too(self):
        self.assertEqual(self.no('a switch is not in it', sharper(VEIL) * 1.004).instead, None)          # brighter as well
        faint = GOOD + .15 * (OTHER - GOOD)
        a = faint.copy()
        a[500:620, 300:420] = skin(seed=4)[500:620, 300:420]                                            # and a part of another merge
        self.assertEqual(L.kind(self.w.cut(a), self.folds['with all'])[0], 'another merge in a part')
        q = self.no('a switch is not in it', a, folds={'with all': self.folds['with all'], 'without the faint one': self.w.cut(faint)})
        self.assertIsNone(q.instead)

    def test_what_no_filter_explains_is_not_called_a_restoration(self):
        noise = np.random.default_rng(1).standard_normal(GOOD.shape).astype(np.float32)
        self.no('not explained', GOOD + .0006 * noise)

    def test_the_filter_moves_light_and_makes_none_and_is_asked_where_it_was_not_fitted(self):
        d, far = sharper(GOOD) - GOOD, ~L._glints(GOOD, GOOD)
        self.assertGreater(L._filtered(d, GOOD, far), .9)
        self.assertLess(L._filtered(.02 * GOOD, GOOD, far), .5)            # a gain is no filter of this kind
        self.assertEqual(L._filtered(d, GOOD, far & (np.indices(far.shape)[1] < 6)), 0)          # too little to fit
        i, j = np.indices(far.shape) // L.CELL
        self.assertLess(L._filtered(np.where(((i + j) % 2 == 0)[..., None], d, -d), GOOD, far), -1)      # the other cells say the contrary

    def test_a_glint_does_not_say_how_far_the_rest_lies(self):
        a = GOOD.copy()
        a[GOOD.max(2) > L.GLINT] = .1
        self.assertAlmostEqual(L.way(a, VEIL, GOOD)[0], 1, delta=.001)

    def test_a_place_that_cannot_tell_says_so(self):
        a = self.ask(GOOD, folds={'with all': self.folds['with all'], 'without x': self.folds['with all']})
        self.assertEqual((a.kind, a.holds, a.blind_to), ('cannot say', None, ['x']))
        self.assertIn('Nothing is said of x', repr(a))
        a = self.ask(GOOD, folds={**self.folds, 'without x': self.folds['with all']})
        self.assertEqual((a.kind, a.holds, a.blind_to), ('the same', True, ['x']))          # the others tell
        with mock.patch.object(L, 'moved', lambda v, by=0: v):              # a control that passes
            a = self.ask(GOOD)
        self.assertEqual((a.kind, a.holds), ('cannot say', None))
        self.assertIn('IT PASSES', repr(a))

    def test_only_what_is_true_of_a_place_is_asked(self):
        """The window was cut open at its left and its lower side in the file: 320 px from there on are not asked."""
        w = Place(rect=[0, 60, 900, 1040], place=[40, 100, 760, 900])
        folds = {k: w.cut(v) for k, v in (('with all', GOOD), ('without the haze switch', VEIL))}
        i = L._inside(w)
        self.assertEqual((i[0].start, i[0].stop, i[1].start, i[1].stop), (0, 760, 280, 900))
        a = GOOD.copy()
        x, y = w.where(0, 0)
        a[y:y + 760, x:x + 270] = 0
        self.assertTrue(lies_on(self.master('m', a), w, folds=folds).holds)
        folds['with all'][200:300, 280:380] = 0
        q = lies_on(self.master('m', a), w, folds=folds)
        self.assertFalse(q.holds)
        self.assertTrue(x + 280 <= q.at[0] < x + 380 and y + 200 <= q.at[1] < y + 300, (x, y, q.at))
        with self.assertRaisesRegex(ValueError, 'open it larger'):
            L._inside(Place(rect=[0, 60, 900, 1000], place=[40, 100, 760, 500]))
        i = L._inside(Place(rect=[10, 0, 890, 1100]))
        self.assertEqual((i[0].start, i[0].stop, i[1].start, i[1].stop), (0, 760 - 290, 0, 800))
        i = L._inside(Place(rect=[0, 0, 880, 1050]))                # cut at its right and its lower side in the file
        self.assertEqual((i[0].start, i[0].stop, i[1].start, i[1].stop), (240, 760, 0, 800 - 130))

    def test_every_turn_of_the_file_is_read_upright(self):
        for turn in (0, 1):
            w = Place(turn=turn)
            folds = {k: w.cut(v) for k, v in (('a', GOOD), ('b', VEIL))}
            self.assertTrue(self.ask(GOOD, w, folds).holds, turn)

    def test_what_cannot_be_asked_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'two and more'):
            self.ask(GOOD, folds={'with all': self.folds['with all']})
        with self.assertRaisesRegex(ValueError, 'the place is'):
            self.ask(GOOD, folds={'with all': self.folds['with all'], 'b': self.folds['with all'][:-1]})
        with self.assertRaisesRegex(ValueError, 'not of one stack'):
            self.ask(GOOD[:-10])
        a = GOOD.copy()
        a[300, 300] = np.nan
        with self.assertRaisesRegex(ValueError, '1 px of the render hold a value that is no number'):
            self.ask(a)
        with self.assertRaisesRegex(ValueError, 'nothing is drawn there'):
            self.ask(np.full_like(GOOD, .1), folds={k: np.full_like(v, .1) for k, v in self.folds.items()})
        with self.assertRaisesRegex(ValueError, 'nobody says under which switches'):
            lies_on(self.master('n', GOOD, record=None), self.w)
        file = self.master('n', GOOD, record=None)
        with self.assertRaisesRegex(ValueError, 'was made. Give the folds yourself'):
            lies_on(file, self.w)
        file.with_name('master.tiff.made.toml').write_text(f'picture_sha256 = "{ph.fingerprint(file)}"\nof = {{ under = "1", over = "2" }}\n', 'utf-8')
        with self.assertRaisesRegex(ValueError, 'for it is a mix: ask its parts. Give the folds'):
            lies_on(file, self.w)

    def arms(self, w, record, **more):
        """What lies_on asks of arms, for a render with this record."""
        asked = {}

        def made(w, sets, **how):
            asked.update(sets=sets, how=how)
            print('a word about the window', file=sys.stderr)
            print('a word about the window', file=sys.stderr)
            return {name: w.cut(GOOD if name == 'with all' else VEIL) for name in sets}
        said = io.StringIO()
        with mock.patch.object(sys.modules['bench.arms'], 'arms', made), contextlib.redirect_stderr(said):
            q = lies_on(self.master('r', GOOD, switches=record), w, **more)
        self.assertEqual(said.getvalue(), 'a word about the window\n')       # once, and not for every fold
        return q, asked

    def test_without_folds_it_asks_for_those_of_the_record(self):
        fine = {HAZE + '_FINEST': '1'}
        q, asked = self.arms(Place(), SET | fine | {PITS: 'two-reads', KEEP: '3', HITS: 'reject'}, measured='f', camera='c', filled_by='b')
        full = SET | fine | {PITS: 'two-reads', KEEP: '3'}
        self.assertEqual(asked['sets'], {'with all': full, f'without {HAZE}': full | {HAZE: None, PITS: None, HAZE + '_FINEST': None},      # which stand on it
                                         f'without {HAZE}_FINEST': full | {HAZE + '_FINEST': None}, f'without {PITS}': full | {PITS: None}, f'without {KEEP}': full | {KEEP: None}})
        self.assertEqual(asked['how'], {'finished': True, 'measured': 'f', 'camera': 'c', 'filled_by': 'b'})
        self.assertEqual((q.holds, q.unseen, q.record.switches[KEEP]), (True, [HITS], '3'))
        self.assertIn(f'No kept window shows {HITS}', repr(q))
        self.assertIn('IT IS THE MERGE THAT ITS RECORD NAMES', repr(q))
        told = Place()
        told.about = {'noise': 'its own'}
        self.assertIsNone(self.arms(told, SET, camera='c')[1]['how']['camera'])

    def test_a_switch_of_the_window_that_the_render_has_not_is_taken_out(self):
        w = Place(recipe={**SET, HITS: 'reject'})
        q, asked = self.arms(w, {RING: 'layer'})
        self.assertEqual(asked['sets']['with all'], {HAZE: None, RING: 'layer'})
        self.assertEqual(q.unseen, [HITS])

    def test_a_render_without_a_switch_is_held_against_the_haze_switch(self):
        _, asked = self.arms(Place(), {})
        self.assertEqual(asked['sets'], {'with all': {}, 'with the haze switch': SET})


class Lines(unittest.TestCase):
    """Each line of lies_on, just under it and just over."""

    def setUp(self):
        self.f = GOOD[:760, :800].copy()

    def said(self, m, f=None, shift=0.):
        with mock.patch.object(L, 'shift', lambda a, b: np.array([shift, 0])):
            return L.kind(np.asarray(m, np.float32), self.f if f is None else f)

    def test_the_shift(self):
        self.assertEqual([self.said(self.f, shift=v)[0] for v in (.029, .031)], ['the same', 'moved'])

    def test_the_control_is_moved_by_a_tenth_of_a_px(self):
        x = np.arange(400)
        wave = lambda off: np.repeat(np.sin(2 * np.pi * 9 * (x - off) / 400)[None, :, None], 3, 2).repeat(4, 0).astype(np.float32)
        np.testing.assert_allclose(L.moved(wave(0)), wave(.1), atol=1e-5)

    def test_the_light_and_the_colour(self):
        self.assertNotIn(self.said(self.f * 1.0019)[0], ('brighter', 'darker'))
        self.assertEqual([self.said(self.f * v)[0] for v in (1.0021, .9979)], ['brighter', 'darker'])
        for c in (0, 2):
            tint = np.ones(3, np.float32)
            kinds = []
            for v in (1.0055, 1.0065, .9945, .9935):
                tint[c] = v
                kinds.append(self.said(self.f * tint)[0] == 'another colour')
            self.assertEqual(kinds, [False, True, False, True], c)
        gain = np.where(np.indices(self.f.shape[:2])[1] % 2, 1.03, .97)[..., None] * np.float32([1, 0, 0]) + np.float32([0, 1, 1])
        flat = np.full_like(self.f, .05)                                    # so little drawing that a tint alone says another merge
        self.assertEqual(self.said(flat * np.float32([1.02, 1, 1]), flat)[0], 'another colour')
        self.assertNotEqual(self.said(flat * gain, flat)[0], 'another colour')      # red up here and down there, and right in the middle

    def test_a_tint_with_something_else_too_faint_for_a_name(self):
        noise = np.random.default_rng(1).standard_normal(self.f.shape).astype(np.float32) * .0006
        self.assertEqual(self.said(self.f + noise)[0], 'not explained')
        self.assertEqual(self.said(self.f * np.float32([1.008, 1, 1]) + noise)[0], 'another colour')
        self.assertEqual(self.said((self.f * np.float32([1.02, 1, 1])) * 1.01)[0], 'another colour')

    def test_light_is_asked_where_there_is_some_and_enough_of_it(self):
        f = self.f * 0 + .03
        for dark, reads in ((.019, 1), (.021, 1.1)):                        # green under .02 is not asked
            g = f.copy()
            g[:, :600] = dark
            m = g.copy()
            m[:, :600] *= 1.1
            self.assertAlmostEqual(self.said(m, g)[1]['light'], reads, places=4)
        for dark, reads in ((.0049, 1), (.0051, 1.1)):                      # and a colour under .005 neither
            g = f.copy()
            g[:, :600, 0] = dark
            m = g.copy()
            m[:, :600, 0] *= 1.1
            self.assertAlmostEqual(self.said(m, g)[1]['red'], reads, places=4)
        for n, reads in ((1000, 1), (1001, 1.1)):
            g = f * .1
            g.reshape(-1, 3)[:n] = .03
            self.assertAlmostEqual(self.said(g * 1.1, g)[1]['light'], reads, places=4)
            g = f.copy()
            g[..., 2] = .001
            g.reshape(-1, 3)[:n, 2] = .03
            self.assertAlmostEqual(self.said(g * np.float32([1, 1, 1.1]), g)[1]['blue'], reads, places=4)

    def test_a_faint_difference_is_the_same(self):
        self.assertEqual(self.said(self.f + .000095)[0], 'the same')
        self.assertNotEqual(self.said(self.f + .000105)[0], 'the same')
        for share, same in ((.008, True), (.012, False)):                   # of the px
            m = self.f.copy()
            m.reshape(-1, 3)[np.random.default_rng(2).permutation(m.shape[0] * m.shape[1])[:int(share * m.shape[0] * m.shape[1])]] += .0004
            self.assertEqual(self.said(m)[0] == 'the same', same, share)

    def off(self, cells, by, share=1.):
        """The fold with a share of the px of some cells off by so much of the drawing that the cell has."""
        m, drawn = self.f.copy(), self.f - blur(self.f, 3)
        for k in range(cells):
            i, j = divmod(k + 25, 20)
            at = np.s_[40 * i:40 * i + 40, 40 * j:40 * j + 40]
            d = by * (np.sqrt((drawn[at] ** 2).mean()) + 3e-4)
            q = m[at].reshape(-1, 3).copy()
            q[:int(round(share * 1600))] += d
            m[at] = q.reshape(40, 40, 3)
        return m

    def test_a_cell_parts_from_a_fifth_of_its_drawing_on(self):
        part = [self.said(self.off(1, v)) for v in (.19, .21)]
        self.assertEqual([n['cells'] > 0 for _, n in part], [False, True])
        self.assertEqual((part[1][0], part[1][1]['worst']), ('another merge in a part', (60, 220)))
        self.assertEqual([self.said(self.off(1, 5, v))[1]['cells'] > 0 for v in (.09, .11)], [False, True])      # a tenth of its px

    def test_a_twentieth_of_the_cells_makes_it_another_merge(self):
        self.assertEqual([self.said(self.off(n, .4))[0] for n in (19, 20)], ['another merge in a part', 'another merge'])

    def test_the_share_that_a_filter_carries(self):
        for share, says in ((.19, 'not explained'), (.21, 'restored another way')):
            with mock.patch.object(L, '_filtered', lambda *a: share):
                self.assertEqual(self.said(sharper(self.f))[0], says)

    def test_how_far_on_the_way(self):
        w = Place()
        folds = {'with all': w.cut(GOOD), 'without x': w.cut(VEIL)}
        for way, good in (((1.095, 1), True), ((1.105, 1), False), ((.905, 1), True), ((.895, 1), False), ((1, .51), True), ((1, .49), False)):
            with mock.patch.object(L, 'cut', lambda f, w: w.cut(GOOD)), mock.patch.object(L, 'file_of', lambda m: m), mock.patch.object(L, 'way', lambda *a: way):
                self.assertEqual(lies_on('m', w, folds=folds).holds, good, way)

    def test_the_block_that_lies_least_far(self):
        a = np.full((720, 720, 3), .1, np.float32)
        b = a + .01
        m = b.copy()
        m[120:240, 240:360] = a[120:240, 240:360]                           # one block of 120 px, and nothing beside it
        whole, least = L.way(m, a, b)
        self.assertAlmostEqual(whole, 35 / 36, places=3)
        self.assertAlmostEqual(least, 0, places=4)
        b[120:240, 240:360] = a[120:240, 240:360] + .001                    # where the two hardly part it is not asked
        self.assertAlmostEqual(L.way(m, a, b)[1], 1, places=3)

    def test_two_folds_that_are_alike_have_no_way(self):
        a = np.full((720, 720, 3), .1, np.float32)
        self.assertIsNone(L.way(a, a, a + np.float32(.000095)))
        self.assertIsNotNone(L.way(a, a, a + np.float32(.000105)))
        self.assertIsNone(L.way(a, a + .9, a + .8))                         # all of it glints
        for px, told in ((4200, False), (6200, True)):                      # .8 and 1.2 % of them part
            b = a.copy()
            b.reshape(-1, 3)[::720 * 720 // px] += .001
            self.assertEqual(L.way(a, a, b) is not None, told)

    def test_what_is_drawn_enough_to_tell_a_shift(self):
        for much, told in ((980, True), (1020, False)):                     # how much steeper it is along x than along y
            x, y = np.meshgrid(np.arange(200), np.arange(200))
            p = np.where(x < 100, .3 + 1e-3 * (x - 100), .3 + 1e-3 / much * (y - 100))
            v = np.repeat((p ** 2).astype(np.float32)[..., None], 3, 2)
            if told:
                self.assertTrue(np.isfinite(L.shift(v, v)).all())
            else:
                self.assertRaisesRegex(ValueError, 'nothing is drawn', L.shift, v, v)

    def test_how_far_the_filter_reaches(self):
        r = np.random.default_rng(5).standard_normal((400, 800, 3)).astype(np.float32) * .01 + .1
        far = np.ones(r.shape[:2], bool)
        pair = lambda n: (np.roll(r, n, 1) + np.roll(r, -n, 1)) / 2 - r
        self.assertGreater(L._filtered(pair(5), r, far), .9)
        self.assertLess(L._filtered(pair(6), r, far), .8)

    def test_the_filter_is_asked_so_far_from_a_glint(self):
        f = np.minimum(self.f, .5)
        f[300, 300] = .7
        got = []
        with mock.patch.object(L, '_filtered', lambda d, f, far: got.append(far) or 1):
            self.said(sharper(f), f)
        self.assertEqual((int((~got[0][300]).sum()), int((~got[0][:, 300]).sum())), (25, 25))        # 8 px about it, and 4 more that the filter would touch

    def test_how_much_a_filter_is_fitted_on(self):
        d, f = (v[:400, :400] for v in (sharper(GOOD) - GOOD, GOOD))
        i, j = np.indices(f.shape[:2]) // 40
        for n in (3990, 4010):
            far = np.zeros(f.shape[:2], bool)
            for s in ((i + j) % 2 == 0, (i + j) % 2 == 1):
                far.ravel()[np.flatnonzero(s.ravel())[:n]] = True
            self.assertEqual(L._filtered(d, f, far) != 0, n > 4000)

    def test_how_far_about_a_glint(self):
        a = np.full((60, 60, 3), .1, np.float32)
        a[30, 30, 2] = .59
        self.assertFalse(L._glints(a).any())
        a[30, 30, 2] = .61
        on = L._glints(a, a * 0)
        self.assertEqual((int(on[30].sum()), int(on[:, 30].sum())), (17, 17))
        self.assertFalse(on[37, 37])

    def test_how_much_of_a_place_must_be_left(self):
        for side, good in ((240, True), (239, False)):
            for rect in ([0, 60, 1000, side + 320], [0, 60, side + 320, 1000]):
                w = Place(rect=rect, place=[0, 60, rect[2], rect[3]], turn=0)
                w._size = (3000, 3000)
                w._rect = [0, 0, rect[2], rect[3]]
                w._place = [0, 0, rect[2], rect[3]]
                w.shape = (rect[3], rect[2])
                if good:
                    self.assertEqual(sum(v.stop - v.start == side for v in L._inside(w)), 1)
                else:
                    self.assertRaisesRegex(ValueError, 'open it larger', L._inside, w)


class Mixes(Case):
    def setUp(self):
        super().setUp()
        self.under, self.over = self.master('under', UNDER, switches={}), self.master('over', GOOD)
        (self.under.parent / 'result.depth.tif').write_bytes(b'the depth')

    out = property(lambda self: self.room / 'mix')
    glints = staticmethod(lambda over, under: np.clip((blur(over.max(2), 2) - .2) * 4, 0, 1))
    upright = staticmethod(lambda file: np.rot90(tifffile.imread(file), 1))

    def refused(self, word, *given, kind=ValueError, **more):
        with self.assertRaisesRegex(kind, word):
            mix(*(given or (self.under, self.over, self.glints)), self.out, **more)
        self.assertFalse(self.out.exists())

    def test_the_mix_is_each_px_by_the_mask_and_the_rest_bit_for_bit(self):
        with mock.patch.object(M, 'ROWS', 256):         # several strips
            k = mix(self.under, self.over, self.glints, self.out)
        m = self.glints(GOOD, UNDER)[..., None]
        got = self.upright(k.file)
        np.testing.assert_allclose(got, UNDER + (GOOD - UNDER) * m, atol=2e-6)
        same = m[..., 0] == 0
        self.assertTrue(same.any() and (got[same] == UNDER[same]).all())
        np.testing.assert_array_equal(k.mask, np.ceil(m[..., 0] * 255))
        self.assertEqual((k.touched, k.covered, k.trial), (int((m > 0).sum()), int((np.ceil(m * 255) == 255).sum()), []))
        self.assertEqual(self.upright(self.under)[same].tobytes(), got[same].tobytes())
        np.testing.assert_array_equal(np.load(k.folder / 'mask.npy'), k.mask)
        self.assertEqual((k.folder / 'result.depth.tif').read_bytes(), b'the depth')
        self.assertGreaterEqual(len(k.shifts), 8)
        self.assertEqual(list(self.room.glob('**/.part-*')), [])

    def test_a_strip_shows_and_its_neighbours_no_seam(self):
        """A rule that looks 40 px about it gives the same mask in one strip and in many."""
        wide = lambda over, under: np.clip(blur(over.max(2), 13) * 3, 0, 1)
        whole = mix(self.under, self.over, wide, self.room / 'a', trial='no place is left beside it').mask
        with mock.patch.object(M, 'ROWS', 100):
            parts = mix(self.under, self.over, wide, self.room / 'b', trial='nor here').mask
        self.assertLessEqual(int(np.abs(whole.astype(int) - parts).max()), 1)

    def test_the_record_says_of_what_and_why(self):
        import tomllib
        k = mix(self.under, self.over, self.glints, self.out, held=[(230, 240, 9, .3, 'a red rim')])
        note = tomllib.loads((k.folder / 'master.tiff.made.toml').read_text('utf-8'))
        a, b = first_look(self.under), first_look(self.over)
        self.assertEqual(note['of'], {'under': a.sha, 'over': b.sha})
        self.assertEqual((note['picture_sha256'], note['files']), (k.sha, 'b' * 64))
        self.assertEqual(note['held_by_hand'], ['230,240, 9 px, share 0.3: a red rim'])
        self.assertTrue({'MIXED', 'NOT CLEARED'} <= set(note['marks']))
        self.assertNotIn('TRIAL', note['marks'])
        self.assertNotIn('trial', note)
        self.assertEqual(note['mask'], {'px_touched': k.touched, 'px_covered': k.covered})
        self.assertLess(k.covered, int((k.mask > 225).sum()))
        self.assertGreater(k.covered, 0)
        self.assertEqual(note['owed'], [*b.owed, M.READER])
        self.assertTrue(b.owed)
        self.assertNotIn('unknown', note)
        look = first_look(k.file)
        self.assertEqual((look.wrong, look.of), ([], note['of']))
        self.assertIn('mix of 2 masters', repr(look))
        with quiet():
            self.assertEqual(bench.stack(str(k.file)).size, (WIDE, HIGH))

    def test_places_are_held_back_with_a_soft_edge(self):
        full = np.ones((HIGH, WIDE), np.float32)
        full[:, 700:] = 0
        k = mix(self.under, self.over, full, self.out, held=[(300, 400, 20, .25, 'why')])
        self.assertEqual([k.mask[400, 300], k.mask[415, 300], k.mask[400, 330]], [64, 64, 255])
        self.assertTrue(64 < k.mask[400, 320] < 255)

    def test_an_array_of_eight_bits_and_pieces_that_go_back(self):
        full = np.zeros((HIGH, WIDE), np.uint8)
        full[100:200, 100:200], full[300:350, 300:350] = 255, 128
        k = mix(self.under, self.over, full, self.out)
        np.testing.assert_array_equal(k.mask, full)
        p = pieces(k)
        again = mix(self.under, self.over, k, self.room / 'again', back=p.back({2: 'it is wrong'}))
        self.assertEqual((again.mask[320, 320], again.mask[150, 150]), (0, 255))
        self.assertIn('px: it is wrong"', (again.folder / 'master.tiff.made.toml').read_text('utf-8'))

    def test_two_that_do_not_lie_on_each_other_are_refused_and_with_a_reason_are_a_trial(self):
        self.over = self.master('over', L.moved(GOOD, .05))
        self.refused('px off the first, and 0.03 is the line')
        k = mix(self.under, self.over, self.glints, self.out, trial='for one look')
        self.assertEqual(len(k.trial), 1)
        text = (k.folder / 'master.tiff.made.toml').read_text('utf-8')
        self.assertIn('trial = "for one look: at ', text)
        self.assertIn('"TRIAL"', text)
        self.assertIn('A TRIAL', repr(k))

    def test_other_light_other_shots_and_another_map_are_refused(self):
        self.over = self.master('over', GOOD * 1.05)
        self.refused('the light of the second is 1.039')
        self.over = self.master('over', GOOD, key={'stack': 'e' * 64})
        self.refused('they are of two stacks')
        k = mix(self.under, self.over, self.glints, self.room / 'two', trial='to see')
        self.assertNotIn('files = ', (k.folder / 'master.tiff.made.toml').read_text('utf-8'))
        self.over = self.master('over', GOOD, key={'map': 'e' * 64})
        self.refused('placed by two maps')

    def test_too_few_places_to_tell_are_refused(self):
        full = np.ones((HIGH, WIDE), np.float32)
        full[:200, :200] = 0
        self.refused('only 0 places', self.under, self.over, full)

    def test_the_places_are_drawn_where_the_light_can_tell(self):
        root = np.sqrt(np.maximum(GOOD[..., 1], 0))
        root[:, :550] = .02 + .02 * (root[:, :550] - root[:, :550].mean())      # black ground
        root[700:, 550:] = .95                                                  # and white
        root[:300, 550:] = blur(root[:300, 550:], 9)                            # hardly drawn
        off = np.zeros(root.shape, bool)
        off[660:700, 1000:] = True
        at = M._places(root.astype(np.float16), off)
        self.assertTrue(at)
        for x, y in at:
            self.assertTrue(x >= 550 - 64 and 300 - 64 <= y <= 700 - 64, (x, y))
            self.assertFalse(x + 128 > 1000 - 32 and y + 128 > 660 - 32, (x, y))
        at = M._places(np.sqrt(np.maximum(GOOD[..., 1], 0)).astype(np.float16), off & False)
        self.assertGreaterEqual(len(at), 8)
        self.assertTrue(all(max(abs(a - c), abs(b - d)) >= 128 for i, (a, b) in enumerate(at) for c, d in at[:i]))

    def test_two_flat_masters_say_nothing_of_a_shift(self):
        flat = np.full_like(GOOD, .1)
        self.under, self.over = self.master('under', flat), self.master('over', flat + .001)
        m = np.zeros((HIGH, WIDE), np.float32)
        m[:40, :40] = 1
        self.refused('only 0 places', self.under, self.over, m)
        P, Q = (ph.opened(f) for f in (self.under, self.over))
        self.assertEqual(M._lie(P, Q, np.sqrt(flat[..., 1]), m > 0, 1), ({}, 1.))

    def test_a_place_whose_control_does_not_read_is_dropped(self):
        with mock.patch.object(M, 'moved', lambda v, by=0: v):
            self.refused('only 0 places')

    def test_what_is_not_sound_is_refused_whatever_the_reason(self):
        bad = GOOD.copy()
        bad[5, 5] = np.nan
        self.over = self.master('over', bad)
        self.refused('the second master is not sound: 1 px hold a value that is no number', trial='all the same')
        self.under = self.master('under', UNDER, exit=1)
        self.refused('the first master is not sound: its run ended with 1', trial='all the same')

    def test_what_cannot_be_mixed_is_refused_and_nothing_is_left(self):
        rule = self.glints
        self.refused('one file', self.under, self.under, rule)
        self.refused('stands .* px and the second', self.under, self.master('s', GOOD[:-100]), rule)
        self.refused('one number for each px', self.under, self.over, lambda o, u: np.zeros((3, 3)))
        self.refused('no number, or not between', self.under, self.over, lambda o, u: o.max(2) * np.nan)
        self.refused('no number, or not between', self.under, self.over, lambda o, u: o.max(2) * 0 + 1.5)
        self.refused('no number, or not between', self.under, self.over, lambda o, u: o.max(2) * 0 - .1)
        self.refused('0 everywhere', self.under, self.over, lambda o, u: o.max(2) * 0)
        self.refused('each px of the upright picture', self.under, self.over, np.zeros((WIDE, HIGH), np.float32))
        self.refused('no place held back', held=[(3, 4, 5)])
        self.refused('no place held back', held=[(3, 4, 5, 0, ' ')])
        for share in (3, 30, -.1, 1.01, np.nan, 'half', None):
            self.refused('the share that stays goes from 0 to 1', held=[(230, 240, 9, share, 'a rim')])
        self.refused('x, y and the px about it are numbers', held=[(230, np.inf, 9, .3, 'a rim')])
        self.refused('x, y and the px about it are numbers', held=[(230, 240, -9, .3, 'a rim')])
        self.refused('1 of 255', self.under, self.over, np.ones((HIGH, WIDE), np.uint8))
        self.refused('a reason in words', trial=' ')
        self.refused('of another picture', back=np.zeros((3, 3), bool))

    def test_it_never_writes_over_anything_and_a_block_that_ends_badly_leaves_nothing(self):
        self.out.mkdir()
        (self.out / 'mine.txt').write_text('mine')
        with self.assertRaisesRegex(FileExistsError, 'take a new name'):
            mix(self.under, self.over, self.glints, self.out)
        self.assertEqual([p.name for p in self.out.iterdir()], ['mine.txt'])
        (self.out / 'mine.txt').unlink()
        with mock.patch.object(M, '_record', side_effect=MemoryError), self.assertRaises(MemoryError):
            mix(self.under, self.over, self.glints, self.out)
        self.assertEqual(list(self.out.iterdir()), [])          # the folder was there before, and it stays
        self.assertRaises(M.closed.Closed, mix, self.under, self.over, self.glints, self.among_shots())

    def among_shots(self):
        shots = self.room / 'shots'
        shots.mkdir()
        (shots / 'one.ARW').write_bytes(b'')
        return shots / 'mine'

    def test_every_turn_is_mixed_upright(self):
        for turn in (0, 1, 2, 3):
            a, b = (self.master(f'{n}{turn}', v, turn) for n, v in (('u', UNDER), ('o', GOOD)))
            stood = [FirstLooks.stood(self, f, turn) for f in (a, b)]
            m = np.zeros((HIGH, WIDE), np.float32)
            m[100:300, 200:260] = 1
            with mock.patch.object(M, 'ROWS', 256):
                k = mix(*stood, m, self.room / f'mix{turn}')
            got = np.rot90(tifffile.imread(k.file), turn)
            np.testing.assert_allclose(got[100:300, 200:260], GOOD[100:300, 200:260], atol=1e-6)
            np.testing.assert_array_equal(got[:100], UNDER[:100])
        with self.assertRaisesRegex(ValueError, 'another side'):
            mix(FirstLooks.stood(self, self.under, 1), FirstLooks.stood(self, self.over, 3), m, self.out)

    def test_a_master_that_is_packed_is_refused(self):
        said = tifffile.TiffFile(self.under)
        with said:
            words = said.pages[0].tags['ImageDescription'].value
        tifffile.imwrite(self.under, np.rot90(UNDER, -1), photometric='rgb', metadata=None, description=words, compression='zlib')
        self.under.with_name('run.json').write_text(json.dumps({'set': {}, 'exit': 0, 'master_sha256': ph.fingerprint(self.under)}), 'utf-8')
        self.under.with_name('master.tiff.made.toml').unlink()
        self.refused('packed or in pieces')

    def test_what_nobody_wrote_down_is_said(self):
        self.over = self.master('over', GOOD, record='old')
        k = mix(self.under, self.over, self.glints, self.out)
        self.assertIn('unknown = ["the shots: nobody says it of both", "the placement map', (k.folder / 'master.tiff.made.toml').read_text('utf-8'))

    def test_a_small_picture_needs_fewer_places(self):
        a, b = first_look(self.under), first_look(self.over)
        three = {(k, 0): (0, .1) for k in range(3)}
        self.assertEqual(M._speaks(a, b, three, 1), [])
        self.assertIn('2 places', M._speaks(a, b, dict(list(three.items())[:2]), 1)[0])
        a.size = (2000, 1000)
        self.assertIn('and 8 are asked', M._speaks(a, b, three, 1)[0])


    def test_a_rule_sees_so_far_and_no_farther(self):
        seen = []
        with mock.patch.object(M, 'ROWS', 200):
            mix(self.under, self.over, lambda o, u: (seen.append(o.shape[1]), self.glints(o, u))[1], self.out)
        self.assertEqual(seen, [248, 296, 296, 296, 296, 148])              # the file lies on its side: 1100 rows, 48 px more to each side

    def test_the_lines_that_two_masters_are_held_to(self):
        a, b = first_look(self.under), first_look(self.over)
        far = lambda v: {(k, 0): (v, .1) for k in range(12)}
        self.assertEqual([len(M._speaks(a, b, far(v), 1)) for v in (.029, .031)], [0, 1])
        self.assertEqual([len(M._speaks(a, b, far(0), v)) for v in (1.019, 1.021, .981, .979)], [0, 1, 0, 1])
        few = lambda n: {(k, 0): (0, .1) for k in range(n)}
        a.size = (2000, 1000)
        self.assertEqual([len(M._speaks(a, b, few(n), 1)) for n in (7, 8)], [1, 0])
        a.size = (1999, 1000)
        self.assertEqual([len(M._speaks(a, b, few(n), 1)) for n in (2, 3)], [1, 0])

    def test_what_the_control_must_read(self):
        P, Q = (ph.opened(f) for f in (self.under, self.over))
        root = np.sqrt(np.maximum(GOOD[..., 1], 0)).astype(np.float16)
        for by, kept in ((.069, False), (.071, True), (.129, True), (.131, False)):
            asked = iter([v for _ in range(99) for v in ((.01, 0), (.01 + by, 0))])
            with mock.patch.object(M, 'shift', lambda a, b: np.array(next(asked))):
                self.assertEqual(bool(M._lie(P, Q, root, np.zeros(root.shape, bool), 1)[0]), kept, by)

    def test_where_places_are_drawn(self):
        r = np.random.default_rng(4).standard_normal((1000, 2000)).astype(np.float32) * .02
        off = np.zeros(r.shape, bool)
        at = M._places(r + .3, off)
        self.assertEqual(len(at), 12)
        self.assertEqual(set(np.array([(x - 64) % 32 + y % 32 for x, y in at])), {0})
        self.assertTrue(any(x % 128 != at[0][0] % 128 for x, _ in at))      # not on a grid of whole squares
        self.assertEqual([bool(M._places(r[:h] + .3, off[:h])) for h in (127, 128)], [False, True])
        self.assertEqual([bool(M._places(r[:128, :w] + .3, off[:128, :w])) for w in (255, 256)], [False, True])
        for light, drawn in ((.0048, False), (.0052, True), (.59, True), (.61, False)):
            self.assertEqual(bool(M._places(r * .01 + light ** .5, off)), drawn, light)
        one = np.zeros((128, 256), bool)                                    # one square alone, from x = 64 to 191
        for x, drawn in ((191 + 32, False), (191 + 33, True), (64 - 32, False), (64 - 33, True)):
            near = one.copy()
            near[60, x] = True
            self.assertEqual(M._places(r[:128, :256] + .3, near) == [(64, 0)], drawn, x)

    def test_a_place_held_back_has_a_soft_edge_of_four_px(self):
        m = M._held(np.ones((1, 40), np.float32), 100, 50, [(100, 50, 10, .2, 'why')])
        np.testing.assert_allclose(m[0, [0, 8, 9, 10, 11, 12, 20]], [.2, .2, .4, .6, .8, 1, 1], atol=1e-6)

    def test_what_it_prints_word_for_word(self):
        k = M.Mixed(sha='a' * 64, mask=np.zeros((10, 10), np.uint8), touched=5, covered=2, light=1.0001, shifts={(1, 2): (.004, .1), (3, 4): (.011, .1)}, trial=[])
        head = f'A mix of two masters, {"a" * 12}: 5 px hold light of the second (5.00% of the picture), 2 are wholly it.'
        said = "  At 2 places beside the mask the two lie 0.011 px apart at the most, and the light of the second is 1.0001 of the first's, px by px."
        self.assertEqual(repr(k).splitlines(), [head, said])
        k.shifts, k.trial = {}, ['one', 'two']
        self.assertEqual(repr(k).splitlines(), [head, '  Nobody could measure whether the two lie on each other.', '  A TRIAL, and its record says so: one; two.'])

    def test_a_mix_is_marked_whatever_its_masters_are(self):
        import tomllib
        self.over = self.master('over', GOOD, switches={})
        k = mix(self.under, self.over, self.glints, self.out)
        note = tomllib.loads((k.folder / 'master.tiff.made.toml').read_text('utf-8'))
        self.assertEqual(note['marks'], ['MIXED', 'NOT CLEARED'])
        self.assertFalse(first_look(self.under).marks or first_look(self.over).marks)

    def test_what_goes_back_by_an_array_is_in_the_record(self):
        gone = np.zeros((HIGH, WIDE), bool)
        gone[:300] = True
        k = mix(self.under, self.over, self.glints, self.out, back=gone)
        self.assertFalse(k.mask[:300].any())
        self.assertIn(f'given_back = ["{300 * WIDE} px, by an array: nobody said why"]', (k.folder / 'master.tiff.made.toml').read_text('utf-8'))


class PiecesOf(Case):
    def setUp(self):
        super().setUp()
        m = np.zeros((600, 800), np.uint8)
        m[50:150, 100:300] = 255                                    # 20000 px
        m[300:340, 400:440] = 200                                   # 1600
        m[310:330, 410:430] = 0                                     # a ring: 1200
        m[500:510, 700:710] = 255                                   # 100
        m[510, 710] = 255                                           # touches it by a corner
        m[290:350, 390:450][m[290:350, 390:450] == 0] = 40          # soft, about the ring and in it
        m[550:560, 20:30] = 60                                      # soft everywhere
        self.m = m

    def test_every_piece_is_counted_the_largest_first(self):
        p = pieces(self.m)
        self.assertEqual([(r['n'], r['px'], r['wide'], r['high']) for r in p.rows], [(1, 20000, 200, 100), (2, 1200, 40, 40), (3, 101, 11, 11)])
        self.assertEqual((p.count, p.px, p.share, p.faint, p.of_animal, p.files), (3, 21301, 21301 / self.m.size, 1, None, []))
        for r in p.rows:
            self.assertGreaterEqual(self.m[r['y'], r['x']], 128)                # the middle of a ring is not in it
        self.assertEqual(p.at(1), (p.rows[0]['x'], p.rows[0]['y']))
        self.assertEqual(pieces(self.m, line=.1).count, 4)
        self.assertEqual(pieces(self.m, line=1 / 255).px, int((self.m > 0).sum()))
        np.save(self.room / 'm.npy', self.m)
        self.assertEqual(pieces(self.room / 'm.npy').px, 21301)
        self.assertEqual(pieces(self.m / 255).px, 21301)

    def test_the_animal_gives_a_share_and_an_edge(self):
        animal = np.zeros((60, 80))
        animal[:20, :31] = 1                                        # at a tenth of the scale: 200 x 310 px
        p = pieces(self.m, animal=animal)
        self.assertAlmostEqual(p.of_animal, 20000 / 62000, delta=.01)
        self.assertEqual([r['on edge'] for r in p.rows], [False, False, False])
        animal[:20, 30] = 0
        p = pieces(self.m, animal=animal)
        self.assertEqual([r['on edge'] for r in p.rows], [True, False, False])
        self.assertIn('ON THE EDGE', repr(p))

    def test_what_it_prints_word_for_word(self):
        a = np.zeros((600, 800), bool)
        a[:, :300] = True
        lines = repr(pieces(self.m, animal=a)).splitlines()
        self.assertEqual(lines[0], f'3 pieces, 21301 px, {21301 / 480000:.3%} of the picture and {20000 / 180000:.2%} of the animal; 1 more parts lie under the line everywhere and are no pieces.')
        self.assertEqual(lines[1], '  1: 20000 px at 199, 99, 200 x 100, ON THE EDGE OF THE ANIMAL')
        self.assertEqual(len(lines), 4)
        self.assertFalse('EDGE' in lines[2])
        self.assertEqual(repr(pieces(self.m[:200])).splitlines()[0], f'1 pieces, 20000 px, {20000 / 160000:.3%} of the picture.')
        dots = np.zeros((30, 300), np.uint8)
        dots[5, 5:5 + 20 * 12:20] = 255
        self.assertEqual(len(repr(pieces(dots)).splitlines()), 13)
        dots[15, 5] = 255
        self.assertEqual(repr(pieces(dots)).splitlines()[13:], ['  and 1 smaller ones: .rows has them.'])
        p = pieces(self.m)
        p.files, p.shown = [Path('x/pieces-01.png')], 2
        self.assertEqual(repr(p).splitlines()[-1], '  1 sheets, 2 of 3 pieces: pieces-01.png and on.')

    def test_the_animal_is_where_its_mask_is_over_half(self):
        a = np.zeros((600, 800), np.uint8)
        a[:200, :310] = 255
        want = [r['on edge'] for r in pieces(self.m, animal=a).rows], pieces(self.m, animal=a).of_animal
        self.assertEqual(want, ([False, False, False], 20000 / 62000))
        dim = a.copy()
        dim[:200, 310:500], dim[200:300, :310] = 127, 1             # as a drawn outline has it: soft, or not quite black
        for same in (dim, a > 0, a // 255, a / 255):
            p = pieces(self.m, animal=same)
            self.assertEqual(([r['on edge'] for r in p.rows], p.of_animal), want, same.dtype)
        a[:200, 310:320] = 128
        self.assertEqual(pieces(self.m, animal=a).of_animal, 20000 / 64000)
        for bad in (a * 1., a[..., None], np.full((60, 80), np.nan)):
            with self.assertRaisesRegex(ValueError, 'animal='):
                pieces(self.m, animal=bad)

    def test_the_animal_s_share_is_of_the_px_that_count(self):
        a = np.zeros((600, 800), bool)
        a[250:, :600] = True                                                # the ring, its soft part and the soft one
        self.assertEqual(pieces(self.m, animal=a).of_animal, 1200 / (350 * 600))

    def test_four_px_beside_the_outline_are_on_it(self):
        for gap, on in ((3, True), (4, False)):                             # px between the piece and the first that is no animal
            a = np.zeros((600, 800), bool)
            a[:, :300 + gap] = True
            self.assertEqual(pieces(self.m, animal=a).rows[0]['on edge'], on, gap)

    def test_the_line_is_taken_at_its_word(self):
        m = np.array([[127, 0, 128, 0, 255]], np.uint8)
        self.assertEqual([pieces(m, line=v).count for v in (127 / 255, .5, 1)], [3, 2, 1])
        self.assertEqual(pieces(m).line, .5)

    def test_two_places_by_lot_are_ninety_px_apart(self):
        for gap, n in ((89, 1), (90, 2)):
            m = np.zeros((20, 200), np.uint8)
            m[5, 5], m[5, 5 + gap] = 255, 255
            self.assertEqual(len(pieces(m).lot(2, seed=1)), n)
        self.assertEqual(len(pieces(np.ones((900, 900))).lot(seed=1)), 12)

    def test_a_soft_edge_goes_to_the_nearest_piece_as_the_crow_flies(self):
        m = np.full((60, 60), 9, np.uint8)
        m[30, 10], m[50, 50] = 255, 255
        p = pieces(m)
        one = next(r['n'] for r in p.rows if r['x'] == 10)
        i, j = np.indices(m.shape)
        a, b = np.hypot(i - 30, j - 10), np.hypot(i - 50, j - 50)
        on = np.asarray(p.back({one: 'why'}))
        sure = np.abs(a - b) > 1.5
        np.testing.assert_array_equal(on[sure], (a < b)[sure])

    def test_the_room_about_a_piece_and_how_small_it_is_shown(self):
        p = pieces(self.m)
        at = lambda wide, high, n=1: P._tiles({**p.rows[0], 'left': 100, 'top': 50, 'wide': wide, 'high': high}, self.m, p._labels, 128, [(np.rot90(GOOD[:600, :800], -1), 1)] * n)
        self.assertEqual(at(100, 60)[0][0].shape, (108, 148, 3))            # 24 px to each side
        self.assertEqual(at(20, 60)[0][0].shape, (108, 96, 3))
        self.assertEqual(at(352, 60)[0][0].shape[1], 400)
        self.assertIn('(1:2)', at(353, 60)[1])
        self.assertNotIn('(1:2)', at(60, 352)[1])
        self.assertIn('(1:2)', at(60, 353)[1])
        self.assertEqual(at(255, 60, 3)[0][0].shape[1], 303)                # four beside each other: (1240 - 20) / 4 - 2 px
        self.assertIn('(1:2)', at(256, 60, 3)[1])

    def test_a_tile_says_what_lies_on_the_edge_and_draws_the_neighbours_dimmer(self):
        m = np.zeros((600, 800), np.uint8)
        m[300:320, 300:320], m[300:320, 330:340], m[280:290, 300:310] = 255, 255, 100
        a = np.zeros(m.shape, bool)
        a[:, 310:] = True
        p = pieces(m, animal=a)
        (_, edge), said = P._tiles(p.rows[0], m, p._labels, 128, [(np.rot90(GOOD[:600, :800], -1), 1)])
        self.assertTrue(said.endswith(' EDGE'), said)
        x, y = 310 - 48, 310 - 48
        amber, dim = ((edge == c).all(2) for c in (P.AMBER, P.DIM))
        self.assertTrue(amber[300 - y, 300 - x:320 - x].all() and not amber[:, 325 - x:].any())
        self.assertTrue(dim[300 - y, 330 - x:340 - x].all() and not dim[:, :325 - x].any())          # and what lies under the line is no neighbour
        self.assertFalse(P._tiles(p.rows[1], m, p._labels, 128, [(np.rot90(GOOD[:600, :800], -1), 1)])[1].endswith('EDGE'))

    def test_black_ground_is_not_shown_as_if_it_were_lit(self):
        p = pieces(self.m)
        tile = P._tiles(p.rows[2], self.m, p._labels, 128, [(np.full((800, 600, 3), .002, np.float32), 1)])[0][0]
        self.assertEqual(int(tile.max()), int(P._curve(np.float32(.1))))    # .02 is the least white

    def test_places_by_lot_lie_in_the_mask_and_apart(self):
        p = pieces(self.m)
        at = [q for _, q in p.lot(6, seed=3)]
        self.assertEqual(at, [q for _, q in p.lot(6, seed=3)])
        self.assertNotEqual(at, [q for _, q in p.lot(6, seed=4)])
        self.assertTrue(all(self.m[y, x] >= 128 for x, y in at))
        self.assertTrue(all(np.hypot(a - c, b - d) >= 90 for i, (a, b) in enumerate(at) for c, d in at[:i]))
        self.assertLess(len(p.lot(50, seed=1)), 50)                 # no more fit
        self.assertIn('seed 3', p.lot(1, seed=3)[0][0])
        self.assertEqual(len(p.lot(1)), 1)

    def test_a_piece_goes_back_with_its_soft_edge_and_no_other(self):
        b = pieces(self.m).back({2: 'wrong'})
        on = np.asarray(b)
        self.assertTrue((on[290:350, 390:450] == (self.m[290:350, 390:450] > 0)).all())
        self.assertEqual(int(on.sum()), 3600)                       # the soft part elsewhere lies nearer to another
        self.assertEqual(len(b.words), 1)
        self.assertEqual((on.dtype, b.__array__(np.float32).dtype), (np.dtype(bool), np.dtype(np.float32)))
        self.assertEqual(repr(b), f'1 pieces go back, 3600 px:\n  {b.words[0]}')
        self.assertRegex(b.words[0], r'^\d+,\d+, 1200 px: wrong$')
        for bad in ({}, {4: 'x'}, {0: 'x'}, {1: ' '}):
            with self.assertRaises(ValueError):
                pieces(self.m).back(bad)

    def test_the_sheets_show_each_piece_in_each_picture(self):
        a, b = self.master('a', GOOD[:600, :800]), self.master('b', GOOD[:600, :800] * .5)
        out = self.room / 'sheets'
        p = pieces(self.m, {'one': a, 'two': b}, out)
        self.assertEqual((len(p.files), p.shown, sorted(f.name for f in out.iterdir())), (1, 3, ['pieces-01.png']))
        sheet = cv2.imread(str(p.files[0]))[..., ::-1]
        amber = (sheet == P.AMBER).all(2)
        self.assertGreater(int(amber.sum()), 2 * (200 + 100) + 100)
        with quiet() as said:
            q = pieces(self.m, {'one': a}, self.room / 'few', most=1)
        self.assertEqual((q.shown, q.count), (1, 3))
        self.assertIn('1 largest of 3', said.getvalue())
        p.files[0].rename(out / 'of-somebody-else.png')
        with self.assertRaisesRegex(FileExistsError, 'take a new name'):
            pieces(self.m, {'one': a}, out)
        self.assertRaises(M.closed.Closed, pieces, self.m, {'one': a}, Mixes.among_shots(self))

    def test_a_tile_is_the_true_px_in_one_light_with_its_edge(self):
        g = GOOD[:600, :800]
        p = pieces(self.m)
        opened = [(np.rot90(v, -1), 1) for v in (g, g * .5)]
        tiles, said = P._tiles(p.rows[2], self.m, p._labels, 128, opened)
        self.assertEqual(tiles[0].shape, (96, 96, 3))
        x, y = 705 - 48, 505 - 48
        white = np.quantile(g[y:y + 96, x:x + 96].max(2), .98)
        np.testing.assert_array_equal(tiles[0], P._curve(g[y:y + 96, x:x + 96] / white))
        self.assertLess(tiles[1].mean(), .8 * tiles[0].mean())       # half the light, and one white for both
        self.assertEqual(said, f'3: 101 px, {p.rows[2]["x"]},{p.rows[2]["y"]}')
        big = {**p.rows[0], 'left': 0, 'top': 0, 'wide': 780, 'high': 590}
        tiles, said = P._tiles(big, self.m, p._labels, 128, opened)
        self.assertLessEqual(max(tiles[0].shape), P.BIG)
        self.assertIn('(1:2)', said)
        for n in (1, 3, 6):                                          # whatever stands beside each other lies on the sheet
            wide = sum(t.shape[1] + 2 for t in P._tiles(big, self.m, p._labels, 128, opened[:1] * n)[0])
            self.assertLessEqual(wide, P.SHEET - 2 * P.GAP, n)

    def test_small_pieces_stand_side_by_side_and_pictures_may_lie_on_any_side(self):
        m = np.zeros((600, 800), np.uint8)
        m[100, 100:500:200] = 255
        for turn in range(4):
            a = FirstLooks.stood(self, self.master(f't{turn}', GOOD[:600, :800], turn), turn)
            with quiet() as said:
                p = pieces(m, {'one': a}, self.room / f'side{turn}')
            self.assertEqual((len(p.files), cv2.imread(str(p.files[0])).shape[0]), (1, 44 + 24 + 96))      # one row of them
            self.assertEqual(said.getvalue(), '')
        with quiet():
            self.assertEqual(pieces(m, {'one': a}, self.room / 'none', most=0).files, [])

    def test_many_pieces_go_on_to_more_sheets_and_none_is_lost(self):
        m = np.zeros((600, 800), np.uint8)
        m[10:590:20, 10:790:20] = 255
        a = self.master('a', GOOD[:600, :800])
        with mock.patch.object(P, 'TALL', 900):
            p = pieces(m, {'one': a}, self.room / 'many', most=10000)
        self.assertEqual(p.count, 29 * 39)
        amber = sum(int((cv2.imread(str(f))[..., ::-1] == P.AMBER).all(2).sum()) for f in p.files)
        self.assertGreater(len(p.files), 5)
        self.assertGreaterEqual(amber, p.count)                     # each piece of one px has its own edge

    def test_what_is_no_mask_is_refused(self):
        for bad, word in ((np.zeros((9, 9)), 'comes up to'), (np.full((9, 9), 2.), '0 to 1'), (np.full((9, 9), -1.), '0 to 1'), (np.full((9, 9), np.nan), '0 to 1'), (np.ones((9, 9, 3)), r'\[y, x\]')):
            with self.assertRaisesRegex(ValueError, word):
                pieces(bad)
        for line in (0, 1.1):
            with self.assertRaisesRegex(ValueError, 'line='):
                pieces(self.m, line=line)
        a = self.master('a', GOOD[:600, :700])
        with self.assertRaisesRegex(ValueError, 'sheets need both'):
            pieces(self.m, {'one': a})
        with self.assertRaisesRegex(ValueError, 'sheets need both'):
            pieces(self.m, None, self.room / 'x')
        with self.assertRaisesRegex(ValueError, 'pictures= is'):
            pieces(self.m, [a], self.room / 'x')
        with self.assertRaisesRegex(ValueError, 'stands 700 x 600'):
            pieces(self.m, {'one': a}, self.room / 'x')
        self.assertFalse((self.room / 'x').exists())


class Told(unittest.TestCase):
    def test_a_person_without_a_store_is_told_once_where_the_files_go(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as room:
            env = {k: v for k, v in os.environ.items() if k != 'BENCH_STORE'} | {'TEMP': room, 'TMP': room, 'TMPDIR': room}
            code = ("import sys; sys.path.insert(0, sys.argv[1]); import bench; from bench import photograph as ph, made; "
                    "bench.help('mix'); print('--', file=sys.stderr, flush=True); print(ph.home()); made.home(); ph.home()")
            run = lambda **more: subprocess.run([sys.executable, '-B', '-c', code, str(Path(__file__).resolve().parent)], capture_output=True, text=True, encoding='utf-8', env=env | more, check=True)
            q = run()
            read, wrote = q.stderr.split('--\n')
            self.assertEqual(read, '')                              # who only reads a page is told nothing
            self.assertEqual(q.stdout.splitlines()[-1], str(Path(room) / 'strehl-bench'))
            self.assertEqual(wrote.count('BENCH_STORE is not set'), 1, wrote)
            self.assertIn(str(Path(room) / 'strehl-bench'), wrote)
            self.assertEqual(run(BENCH_STORE=str(Path(room) / 'mine')).stderr, '--\n')

    def test_the_page_of_lies_on_says_what_it_cannot_see(self):
        cannot = bench.help.__globals__['parts']('lies_on')['Cannot']
        for words in ('sharpened', 'blurred', 'black ground', 'one animal', '1 %'):
            self.assertIn(words, cannot)


# Twenty questions of an independent reader, who had not read the pages' words. The words were mended knowing them: this holds what is
# there, and says nothing of the next question. The record has more on that.
ASKED = {
    'a new render came back, can I trust it': 'first_look', 'someone handed me a master, what was it made with': 'first_look renders',
    'did the render really use the flag I set': 'first_look lies_on', 'two masters look almost alike, why do they differ': 'first_look lies_on',
    'prove that this file is what its label says': 'lies_on first_look', 'put the highlights of render B onto render A': 'mix',
    'use the glints of the second render in the first': 'mix', 'which areas did my mask touch': 'pieces',
    'pick random spots inside the masked area': 'pieces', 'is the master shifted against the window': 'lies_on',
    'is this render finished or did it break halfway': 'first_look', 'are there broken pixels in the big file': 'first_look',
    'which program made this master': 'first_look', 'I have a tiff from last week and no notes': 'first_look renders',
    'is the whole picture the same as my small trial': 'lies_on', 'the full render does not match what fold gave me': 'lies_on',
    'take the eyes from one render and leave the rest': 'mix', 'replace a bad area in a master with another render': 'mix',
    'how many separate spots did I change': 'pieces', 'show me everything I altered, one by one': 'pieces'}


class Found(unittest.TestCase):
    def test_the_readers_twenty_questions_lead_to_a_right_call(self):
        search, missed = bench.help.__globals__['search'], []
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as room, mock.patch.dict(os.environ, BENCH_STORE=room):
            for asked, right in ASKED.items():
                names = re.findall(r'^  (\w+) \((?:a call|a page|not built yet|for a photograph with a history)\): ', search(asked), re.M)
                if not set(names) & set(right.split()):
                    missed.append(f'{asked} -> {names}')
        self.assertEqual((len(ASKED), missed), (20, []))


class Laid(Case):
    def test_a_made_master_holds_the_place_and_names_its_switches(self):
        w = Place()
        file = laid(self.room / 'laid', w, types.SimpleNamespace(light=w.cut(GOOD)), SET)
        x, y = w.where(0, 0)
        np.testing.assert_array_equal(np.rot90(tifffile.imread(file), 1)[y:y + 760, x:x + 800], w.cut(GOOD))
        self.assertEqual((first_look(file).wrong, first_look(file).switches), ([], SET))


if __name__ == '__main__':
    unittest.main()

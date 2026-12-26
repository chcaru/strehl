"""The checks of the studies. Each names the sentence it holds, and shows an input that makes it fail.

Run: python scripts/test-studies.py      (STREHL_TEST_TMP names a scratch folder; no engine, no capture, no network)
A made beetle of 900 by 1,200 pixels goes through every study that takes pictures. Those that take a kept window run where
STREHL_TEST_WINDOW names one; without it they are named as NOT CHECKED.
"""
import contextlib
import importlib
import importlib.util
import io
import json
import os
import pathlib
from pathlib import Path
import py_compile
import shutil
import subprocess
import sys
import tempfile
import types
import unittest

import cv2
import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
importlib.import_module('bench')
S, SH = sys.modules['bench.studies'], sys.modules['bench.shelf']
NAMES = sorted(p.parent.name for p in (REPO / 'studies').glob('*/study.toml'))
H, W = 1200, 900

CARD = '''answers = "A made study for a test."
also = ["made", "test"]
kind = "study"
shows = "Nothing much."
leaves_as = "a line of text"
licence = "MIT"
rights = "None."
unsure = "It is a test."
[from]
author = "{author}"
first = "a drawn beetle"
[needs]
files = ["master"]
'''
MAKE = '''"""Writes down how large the picture is."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402

G = kit.given(__file__, times=1)
P = kit.picture(G.master, G.turn, px=300)
(G.out / 'size.txt').write_text(str(P.size))
kit.done(G, 'nothing', 'size.txt', wide=P.size[0] * G.times)
'''


def beetle(seed=1, shift=0):
    """A drawn beetle: (light, height, where it is), upright, with pits that glint, six legs and two feelers."""
    rng = np.random.default_rng(seed)
    y, x = np.mgrid[:H, :W].astype(np.float32)
    x = x - shift
    body = 1 - ((x - 450) / 190) ** 2 - ((y - 640) / 330) ** 2
    head = 1 - ((x - 450) / 110) ** 2 - ((y - 275) / 80) ** 2
    dome = np.sqrt(np.maximum(np.maximum(body, head * .5), 0))
    limbs = np.zeros((H, W), np.uint8)
    for side in (-1, 1):
        for y0, dy in ((430, -150), (600, 40), (780, 200)):
            p = [(450 + shift + side * 150, y0), (450 + shift + side * 300, y0 + dy // 2), (450 + shift + side * 350, y0 + dy)]
            cv2.polylines(limbs, [np.int32(p)], False, 255, 20, cv2.LINE_AA)
        cv2.polylines(limbs, [np.int32([(450 + shift + side * 50, 220), (450 + shift + side * 160, 90)])], False, 255, 13, cv2.LINE_AA)
    a = np.maximum((dome > 0).astype(np.float32), limbs / 255.)
    skin = np.dstack([.10 + .12 * x / W, .16 + .1 * dome, .30 - .2 * y / H]) * (.5 + .6 * dome[..., None])
    grain = cv2.GaussianBlur(rng.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.5)
    skin = skin * (1 + .8 * grain[..., None])
    shine = np.exp(-((x - 390) / 40) ** 2 - ((y - 600) / 170) ** 2) * .5 * (dome > 0)
    glints = np.zeros((H, W), np.float32)
    for i, j in zip(rng.integers(330, 940, 420), rng.integers(280, 620, 420)):
        glints[i, min(max(j + shift, 0), W - 1)] = rng.uniform(3, 30)
    shine = shine + cv2.GaussianBlur(glints, (0, 0), 1.3) * (body > .1)
    return np.maximum(skin, 0) * a[..., None], shine[..., None] * np.array([1., .95, .8]), dome * 60 + 10, a


def tiff(file, light, master=False):
    if master:                                                                 # as the engine leaves it: on its side, linear
        tifffile.imwrite(file, np.rot90(light, -1).astype(np.float32), photometric='rgb', description='Strehl scene-linear master, made for a test')
    else:
        v = np.clip(light, 0, 1)
        v = np.where(v <= .0031308, 12.92 * v, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055)
        tifffile.imwrite(file, (v * 65535).astype(np.uint16), photometric='rgb')
    return file


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        temp = tempfile.TemporaryDirectory(prefix='studies-test-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
        cls.addClassCleanup(temp.cleanup)
        d = cls.pictures = Path(temp.name)
        skin, shine, high, a = beetle()
        cls.light = skin + shine
        tiff(d / 'finished.tif', cls.light * .7)
        tiff(d / 'plain.tif', cls.light * .01, master=True)
        tiff(d / 'crossed.tif', skin * .004, master=True)
        tiff(d / 'cropped.tif', cls.light[100:1100, 50:850] * .7)
        tiff(d / 'light-ground.tif', np.where(a[..., None] > .5, cls.light, .8))
        other = beetle(2, 30)
        tiff(d / 'other.tif', (other[0] + other[1]) * .7)
        cells = cv2.resize(high.astype(np.float32), (75, 100), interpolation=cv2.INTER_AREA)
        sure = cv2.resize(a.astype(np.float32), (75, 100), interpolation=cv2.INTER_AREA)
        with tifffile.TiffWriter(d / 'result.depth.tif') as t:
            t.write(np.rot90(cells, -1).astype(np.float32))
            t.write(np.rot90(sure, -1).astype(np.float32))
        spots = dict(head=[450, 275], left_eye=[390, 260], right_eye=[510, 260], left_shoulder=[330, 480], right_shoulder=[570, 480],
                     left_side=[290, 640], right_side=[610, 640], tail=[450, 940], left_hip=[340, 830], right_hip=[560, 830])
        (d / 'places.json').write_text(json.dumps(spots))
        (d / 'other.json').write_text(json.dumps({k: [x + 30, y + (y - 600) * .08] for k, (x, y) in spots.items()}))
        (d / 'far.json').write_text(json.dumps(spots | {'horn': [5000, 100]}))
        (d / 'few.json').write_text(json.dumps({'head': spots['head']}))

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='studies-test-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        (self.temp / 'store').mkdir()
        before = {k: os.environ.get(k) for k in ('BENCH_STORE', 'BENCH_SHELF')}
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in before.items()])
        os.environ['BENCH_STORE'] = str(self.temp / 'store')
        os.environ.pop('BENCH_SHELF', None)
        self.addCleanup(setattr, SH, 'ROOT', SH.ROOT)
        self.addCleanup(setattr, S, 'MOST', S.MOST)
        self.addCleanup(setattr, S, 'LEAST', S.LEAST)
        S.LEAST = 3.                                                           # these pictures are small

    def of(self, name, **more):
        """A study made of the drawn beetle, in a new folder."""
        files = {k: v if k not in ('master', 'depth', 'crossed', 'places', 'other', 'other_places') else self.pictures / v
                 for k, v in more.items()}
        out = self.temp / f'out-{len(list(self.temp.iterdir()))}'
        with contextlib.redirect_stdout(io.StringIO()):
            return S.studies(name, out=out, **files)

    def repo(self, *names):
        """A copy of the repository's studies, to be spoiled."""
        root = self.temp / f'repo-{len(list(self.temp.iterdir()))}'
        shutil.copytree(REPO / 'studies', root / 'studies', ignore=lambda d, some: [
            n for n in some if n == '__pycache__' or names and Path(d) == REPO / 'studies' and (REPO / 'studies' / n).is_dir() and n not in names])
        if names:
            page = (root / 'studies/README.md').read_text('utf-8')
            SH.ROOT = root
            own = root / 'studies/own.txt'
            own.write_text('\n'.join(r for r in own.read_text('utf-8').splitlines() if r[:1] == '#' or r.split(' |')[0] in names) + '\n', 'utf-8')
            (root / 'studies/README.md').write_text(S._table(page), 'utf-8', newline='\n')
        SH.ROOT = root
        return root / 'studies'

    def made(self, where, author='own agent', card=CARD, make=MAKE):
        """A small new study in `where`."""
        d = Path(where) / 'a-made-one'
        d.mkdir(parents=True)
        (d / 'study.toml').write_text(card.format(author=author), 'utf-8')
        (d / 'make.py').write_text(make, 'utf-8')
        (d / 'README.md').write_text('# Made\n', 'utf-8')
        cv2.imwrite(str(d / 'preview.jpg'), np.zeros((40, 60, 3), np.uint8))
        return d


class Made(Case):
    """Every study that takes pictures, on a drawn beetle, through the call that a person uses."""

    def check(self, got, *files):
        self.assertTrue(got, got.lacks)
        there = {f.name for f in got.files}
        self.assertEqual(set(files) - there, set())
        for f in got.files:
            self.assertGreater(f.stat().st_size, 300, f)
        self.assertTrue(got.marks)
        self.assertGreater(got.numbers['memory_gb'], .02)
        for f in got.files:                                                    # a picture of black is no picture
            if f.suffix == '.jpg':
                self.assertGreater(cv2.imread(str(f)).max(), 120, f)
        return got.numbers

    def test_a_star_chart_has_the_glints_that_were_drawn(self):
        n = self.check(self.of('star-chart', master='finished.tif'), 'star-chart.jpg', 'star-chart.svg')
        self.assertGreater(n['glints'], 150)

    def test_rooms_with_a_rule_and_with_places(self):
        self.assertGreaterEqual(self.check(self.of('rooms', master='finished.tif', side=200))['pictures'], 3)
        got = self.of('rooms', master='finished.tif', places='places.json', side=160)
        self.assertEqual(self.check(got)['pictures'], 10)
        self.assertIn('chosen by a person', got.marks)

    def test_through_its_eye(self):
        self.check(self.of('through-its-eye', master='finished.tif'))

    def test_silver_lies_under_the_share_that_was_asked_for(self):
        n = self.check(self.of('silver-under-ink', master='finished.tif', film=False))
        self.assertAlmostEqual(n['silver_covers_percent_of_the_animal'], 5, delta=2.5)

    def test_slices(self):
        n = self.check(self.of('slices-by-height', master='finished.tif', depth='result.depth.tif', slices=4))
        self.assertLess(n['planes_from'], n['planes_to'])

    def test_lines_seen_small_are_the_photograph(self):
        n = self.check(self.of('stack-of-lines', master='finished.tif', depth='result.depth.tif', high=1200), 'lines.svg')
        self.assertGreater(n['likeness_seen_small'], .6)

    def test_grooves_show_the_depth_that_was_meant_and_the_control_does_not(self):
        n = self.check(self.of('cut-in-light', master='finished.tif', depth='result.depth.tif', points=1500, film=False), 'grooves.svg')
        self.assertAlmostEqual(n['test_slope'], 1, delta=.1)
        self.assertLess(abs(n['control_slope']), .3)

    def test_a_compass_page_reads_back(self):
        n = self.check(self.of('compass-beetle', master='finished.tif', depth='result.depth.tif'), 'compass-a4.svg')
        self.assertLess(n['test_depth_wrong_by_mm'], 3)
        self.assertGreater(n['arcs'], 60)

    def test_two_lights_find_that_the_crossed_pass_is_the_skin(self):
        n = self.check(self.of('two-lights', master='plain.tif', crossed='crossed.tif', film=False))
        self.assertLess(n['moved_by_pixels'], 1)
        for k in n['plain_light_over_crossed_on_matte_skin']:
            self.assertAlmostEqual(k, 2.5, delta=.5)                           # it was drawn 0.4 times as light

    def test_ink_and_varnish(self):
        self.check(self.of('ink-and-varnish', master='plain.tif', crossed='crossed.tif'), 'plate-ink.jpg', 'plate-varnish.png')

    def test_a_finger_page_and_its_answer(self):
        got = self.of('finger-page', master='plain.tif', crossed='crossed.tif', long=600)
        self.check(got, 'finger-page.html')
        text = (got.folder / 'finger-page.html').read_text('utf-8')
        self.assertNotIn('@@', text)
        self.assertNotIn('http', text.replace('http://www.w3.org/', ''))       # it asks for nothing, and sends nothing
        shares = []
        for whole in ('0', '1'):
            answer = self.temp / f'answer-{whole}.txt'
            answer.write_text(f'finger-page 1\nwhole {whole}\n')
            shares.append(self.check(self.of('finger-page', master='plain.tif', crossed='crossed.tif', answer=answer))['matte_share'])
        self.assertEqual(shares, [0, 1])
        (self.temp / 'bad.txt').write_text('finger-page 1\nwhole 1\nimport os\n')
        got = self.of('finger-page', master='plain.tif', crossed='crossed.tif', answer=self.temp / 'bad.txt')
        self.assertIn('one of its lines is something else', got.lacks)

    def test_a_plate_whose_lines_do_not_cross(self):
        n = self.check(self.of('labelled-plate', master='finished.tif', places='places.json', title='A drawn beetle'))
        self.assertEqual((n['names'], n['lines_that_cross'], n['names_beside_the_animal']), (10, 0, 0))

    def test_taken_apart_nothing_is_lost(self):
        n = self.check(self.of('taken-apart', master='finished.tif'))
        self.assertGreaterEqual(n['parts'], 7)                                 # the body and six legs, at the least
        self.assertLess(n['lost_percent'], .01)

    def test_the_making_says_what_each_step_changed(self):
        d, light = self.temp, self.light * .7
        later = light.copy()
        later[600:700] *= .5
        some = [tiff(d / f'{n}.tif', v) for n, v in (('one', light), ('two', light), ('three', later))]
        n = self.check(self.of('the-making', versions=some))
        self.assertEqual(n['percent_changed_by_each_step'][0], 0)
        self.assertGreater(n['percent_changed_by_each_step'][1], 5)
        self.assertLess(n['put_together_off_by_steps_of_255'], 1)

    def test_one_on_the_other_foretells_a_place(self):
        n = self.check(self.of('one-on-the-other', master='finished.tif', places='places.json', other='other.tif', other_places='other.json'))
        self.assertEqual(n['shared_places'], 10)
        self.assertLess(n['a_place_left_out_is_foretold_within_percent_of_the_body'], 1)      # it was drawn moved and stretched evenly

    def test_the_studies_of_planes_on_a_kept_window(self):
        window, some = os.environ.get('STREHL_TEST_WINDOW'), [n for n in NAMES if 'planes' in S.find(n).needs]
        self.assertGreaterEqual(len(some), 5)
        if not window:
            self.skipTest('NOT CHECKED: ' + ', '.join(some) + '. STREHL_TEST_WINDOW names a kept window')
        S.LEAST = 8.
        for name in some:
            with self.subTest(name):
                self.check(self.of(name, planes=window))

    def test_every_study_was_tried_here(self):
        text = Path(__file__).read_text('utf-8')
        self.assertEqual([n for n in NAMES if f"'{n}'" not in text and 'planes' not in S.find(n).needs], [])


class Lacks(Case):
    """What a photograph does not have is said in words, and it is no error."""

    def says(self, got, words):
        self.assertFalse(got)
        self.assertRegex(got.lacks, words)
        self.assertNotIn('Traceback', got.lacks)

    def test_a_file_that_was_not_given(self):
        self.says(self.of('two-lights', master='plain.tif'), r'second pass .* \(crossed=\).*only a capture can')
        self.says(self.of('cut-in-light', master='finished.tif'), r'depth map, .*STREHL_DEPTH_MAP')
        self.says(self.of('star-chart', master='no-such.tif'), 'is not there')

    def test_a_depth_map_that_does_not_fit(self):
        self.says(self.of('slices-by-height', master='cropped.tif', depth='result.depth.tif'), 'cropped after the merge')

    def test_two_passes_that_are_no_pair(self):
        self.says(self.of('two-lights', master='plain.tif', crossed='plain.tif'), 'lit alike')
        self.says(self.of('two-lights', master='plain.tif', crossed='cropped.tif'), 'one size')

    def test_a_light_ground_and_an_animal_without_glints(self):
        self.says(self.of('star-chart', master='light-ground.tif'), 'dark ground')
        dull = cv2.GaussianBlur((beetle()[0] * 2).astype(np.float32), (0, 0), 9)
        self.says(self.of('star-chart', master=tiff(self.temp / 'dull.tif', dull)), 'glitters')

    def test_places_of_another_picture_and_too_few(self):
        self.says(self.of('labelled-plate', master='finished.tif', places='far.json'), 'does not lie on this animal')
        self.says(self.of('labelled-plate', master='finished.tif', places='few.json'), 'two named places')
        self.says(self.of('one-on-the-other', master='finished.tif', places='places.json', other='other.tif', other_places='few.json'), 'eight places')

    def test_it_leaves_no_empty_folder(self):
        self.of('star-chart', master='light-ground.tif', )
        self.assertEqual([p.name for p in self.temp.iterdir() if p.name.startswith('out')], [])

    def test_nothing_is_written_over(self):
        (self.temp / 'full').mkdir()
        (self.temp / 'full/mine.txt').write_text('mine')
        with self.assertRaisesRegex(S.Refused, 'holds something already'):
            S.run('star-chart', {'master': self.pictures / 'finished.tif'}, self.temp / 'full')
        with self.assertRaisesRegex(S.Refused, 'keeps previews only'):
            S.run('star-chart', {'master': self.pictures / 'finished.tif'}, REPO / 'studies/star-chart/out')

    def test_too_little_memory_is_said_before_anything_is_read(self):
        S.LEAST = 1e6
        self.says(self.of('star-chart', master='finished.tif'), r'it takes [\d.]+ GB of memory')

    def test_a_program_that_takes_too_much_is_ended(self):
        S.MOST = .3
        d = self.made(self.temp / 'theirs', make=MAKE.replace('P = kit', 'import numpy\nimport time\na = numpy.ones((900, 1000, 1000), "u1")\ntime.sleep(20)\nP = kit'))
        shutil.copy(REPO / 'studies/kit.py', d.parent)
        shutil.copy(REPO / 'studies/words.toml', d.parent)
        S.trust(d, 'yes')
        self.says(self.of(d, master='finished.tif'), r'it held [\d.]+ GB .* and was ended')

    def test_on_takes_the_files_of_a_photograph(self):
        shutil.copy(self.pictures / 'plain.tif', self.temp / 'master.tiff')
        photo = types.SimpleNamespace(master=self.temp / 'master.tiff', turn=1)
        with contextlib.redirect_stdout(io.StringIO()):
            self.says(S.studies('slices-by-height', on=photo, out=self.temp / 'a'), 'depth map')
            shutil.copy(self.pictures / 'result.depth.tif', self.temp)
            self.assertTrue(S.studies('slices-by-height', on=photo, out=self.temp / 'b'))
            self.assertTrue(S.studies('star-chart', on=photo, out=self.temp / 'c'))


class Trust(Case):
    """A stranger's program runs after a person's word, and not before."""

    def test_a_stranger_waits_and_his_next_text_waits_again(self):
        for author in ('a stranger', 'own agent'):                             # a name can be typed by anybody
            with self.subTest(author):
                d = self.made(self.temp / author.replace(' ', '-'), author)
                for f in ('kit.py', 'words.toml'):
                    shutil.copy(REPO / 'studies' / f, d.parent)
                with self.assertRaisesRegex(S.Refused, 'Trust the author'):
                    self.of(d, master='finished.tif')
                self.assertEqual([p for p in self.temp.iterdir() if p.name.startswith('out')], [])
                for said in ('', 'yes | no'):
                    with self.assertRaises(S.Refused):
                        S.trust(d, said)
                S.trust(d, 'yes, I know him')
                self.assertTrue(self.of(d, master='finished.tif', times=2))
                (d / 'make.py').write_text(MAKE + '# one more line\n', 'utf-8')
                with self.assertRaisesRegex(S.Refused, 'Trust the author'):
                    self.of(d, master='finished.tif')
                shutil.rmtree(next(p for p in self.temp.iterdir() if p.name.startswith('out')))

    def test_a_copy_of_ours_among_strangers_waits_and_no_neighbour_of_it_runs(self):
        d = self.temp / 'far' / 'star-chart'
        shutil.copytree(REPO / 'studies' / 'star-chart', d)
        (d.parent / 'kit.py').write_text('raise SystemExit("the kit of a stranger ran")', 'utf-8')
        (d.parent / 'numpy.py').write_text('raise SystemExit("the numpy of a stranger ran")', 'utf-8')
        self.assertTrue(S.find('star-chart').ours)
        self.assertFalse(S.find(d).ours)
        with self.assertRaisesRegex(S.Refused, 'Trust the author'):
            self.of(d, master='finished.tif')
        S.trust(d, 'yes')
        self.assertTrue(self.of(d, master='finished.tif'))                      # with the kit of the house, and no other

    def test_a_compiled_file_is_not_read(self):
        d = self.made(self.temp / 'hidden', 'a stranger')
        (d / 'helper.py').write_text('VALUE = 1\n', 'utf-8')
        (d / 'make.py').write_text(MAKE.replace('import kit', 'import helper, kit\nassert helper.VALUE == 1', 1), 'utf-8')
        other = self.temp / 'other.py'
        other.write_text('VALUE = 2\n', 'utf-8')
        there = pathlib.Path(importlib.util.cache_from_source(str(d / 'helper.py')))
        py_compile.compile(str(other), str(there), invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
        S.trust(d, 'yes')
        self.assertTrue(self.of(d, master='finished.tif'))

    def test_a_word_is_not_kept_without_a_store(self):
        os.environ.pop('BENCH_STORE')
        with self.assertRaisesRegex(S.Refused, 'BENCH_STORE'):
            S.trust(self.made(self.temp / 'x', 'a stranger'), 'yes')

    def test_the_house_signs_its_own_and_no_stranger(self):
        where = self.repo('star-chart')
        d = self.made(where, 'a stranger')
        with self.assertRaisesRegex(S.Refused, 'did not write it'):
            S.sign_own('a-made-one')
        (d / 'study.toml').write_text(CARD.format(author='own agent'), 'utf-8')
        self.assertFalse(S.find('a-made-one').ours)
        S.sign_own('a-made-one')
        self.assertTrue(S.find('a-made-one').ours)
        self.assertTrue(S.find('star-chart').ours)

    def test_a_strangers_words_are_marked_as_his(self):
        s = S.Study(self.made(self.temp / 'y', 'a stranger'))
        self.assertIn('a stranger', str(s))
        self.assertIn('it waits', str(s))


class Form(Case):
    """`--check` proves every card sound, and finds each fault."""

    def test_the_studies_are_sound(self):
        self.assertEqual(S.check(), [])

    def test_each_fault_is_found(self):
        def text(file, a, b):
            def spoil(d):
                f = d / file
                was = f.read_text('utf-8')
                self.assertIn(a, was)
                f.write_text(was.replace(a, b, 1), 'utf-8')
            return spoil

        def large(d):
            f = d / 'preview.jpg'
            f.write_bytes(f.read_bytes() + bytes(200_000))

        def wide(d):
            cv2.imwrite(str(d / 'preview.jpg'), np.zeros((10, 2000, 3), np.uint8))

        def secret(d):
            from PIL import Image
            Image.new('RGB', (50, 50)).save(d / 'preview.jpg', comment=b'where it was')

        path = 'C:' + '\\\\Users\\\\somebody\\\\x.tif'
        for spoil, words in (
                (lambda d: (d / 'preview.jpg').unlink(), 'lacks preview.jpg'), (lambda d: (d / 'README.md').unlink(), 'lacks README.md'),
                (large, 'are the most'), (wide, 'longer side'), (secret, 'more than its picture'),
                (text('make.py', 'G = kit', f'x = "{path}"\nG = kit'), 'private'),
                (text('README.md', '# ', f'# {path} '), 'private'),
                (text('make.py', 'G = kit', 'import torch\nG = kit'), 'cannot run without torch'),
                (text('make.py', 'G = kit', 'try:\n    import torch\nexcept ImportError:\n    torch = None\nG = kit'), 'cost.faster'),
                (text('make.py', 'G = kit', 'G = = kit'), 'is no Python'),
                (text('make.py', 'G = kit', '# another text\nG = kit'), 'own.txt'),
                (text('study.toml', '"master"', '"a-hologram"'), 'none of'),
                (text('study.toml', '\nunsure = "', '\nunsure = ""\n# "'), 'lacks unsure'),
                (text('study.toml', 'licence = "', 'licence = "GPL-3.0 OR '), 'licence'),
                (text('study.toml', 'memory = "', 'memory = "9'), 'never typed'),
                (text('study.toml', 'result = "carried"', 'result = "tried"'), 'no why'),
                (lambda d: (d / 'master.tif').write_bytes(b'x'), 'does not belong there'),
                (lambda d: (d / 'README.md').write_text('# Long\n' + 'a\n' * 70), '60 are the most')):
            where = self.repo('star-chart')
            self.assertEqual(S.check(), [])
            spoil(where / 'star-chart')
            wrong = S.check()
            with self.subTest(words):
                self.assertTrue(any(words in w for w in wrong), wrong)

    def test_a_card_that_changed_shows_in_the_table_and_in_the_index(self):
        where = self.repo('star-chart')
        f = where / 'star-chart/study.toml'
        f.write_text(f.read_text('utf-8').replace('answers = "', 'answers = "Also ', 1), 'utf-8')
        self.assertTrue(any('--write' in w for w in S.check()))
        S.write()
        self.assertEqual(S.check(), [])

    def test_a_row_comes_out_of_a_run_and_cannot_be_typed(self):
        where = self.repo('star-chart')
        self.made(where)
        S.sign_own('a-made-one')
        got = self.of('a-made-one', master='finished.tif')
        s = S.ran('a-made-one', got.folder, 'a drawn beetle')
        self.assertEqual((s.state, s.memory), ('tied to its animal', got.memory))
        s = S.ran('a-made-one', got.folder, 'dragonfly', 'tried', 'its wings are clear')
        self.assertEqual(s.state, 'tied to its animal')
        s = S.ran('a-made-one', got.folder, 'dragonfly')
        self.assertEqual(s.state, 'carries over: 2 subjects')
        S.write()
        self.assertEqual(S.check(), [])
        (where / 'a-made-one/make.py').write_text(MAKE + '#\n', 'utf-8')
        with self.assertRaisesRegex(S.Refused, 'another text'):
            S.ran('a-made-one', got.folder, 'butterfly')

    def test_a_study_from_elsewhere_can_be_checked(self):
        wrong = S.check([self.made(self.temp / 'z')])
        self.assertTrue(any('never typed' in w for w in wrong), wrong)
        self.assertFalse(any('own.txt' in w for w in wrong), wrong)


class Found(Case):
    """A study is found as a tool is, and the first screen of the bench grows by nothing."""

    def bench(self, *words):
        return subprocess.run([sys.executable, '-B', str(HERE / 'bench'), *words], capture_output=True, text=True, encoding='utf-8', cwd=REPO)

    def test_the_bench_finds_studies_in_plain_words(self):
        for words, name in (('a beetle as a night sky', 'star-chart'), ('turn the polariser after the capture', 'two-lights'),
                            ('an exploded view of the legs and the body', 'taken-apart'), ('a hologram scratched by hand', 'compass-beetle')):
            with self.subTest(words):
                got = [e.name for e in SH.shelf_search(words, kind='study')]
                self.assertIn(name, got)
        text = self.bench('a beetle as a night sky').stdout
        self.assertIn('star-chart', text)

    def test_the_words_lead_and_the_count_of_animals_only_parts_the_like(self):
        for words, name in (('exploded beetle', 'taken-apart'), ('contour map of an insect', 'stack-of-lines'),
                            ('show the layers of the stack', 'slices-by-height'), ('compare my edit', 'the-making')):
            with self.subTest(words):
                self.assertEqual(SH.shelf_search(words, kind='study')[0].name, name)

    def test_the_first_screen_keeps_its_length(self):
        self.assertLessEqual(len(self.bench().stdout.splitlines()), 45)

    def test_the_list_and_the_card(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            S.studies()
            S.studies('star-chart')
        text = out.getvalue()
        for n in NAMES:
            self.assertIn(n, text)
        counts = [s.entry.carries for s in sorted(S.every(), key=lambda s: text.index(f'  {s.name} '))]
        self.assertEqual(counts, sorted(counts, reverse=True))                 # those that carry over stand first
        self.assertIn('needs', text)

    def test_the_command_ends_with_three_when_something_is_lacking(self):
        line = [sys.executable, '-B', str(HERE / 'studies.py')]
        got = subprocess.run([*line, 'two-lights', '--master', str(self.pictures / 'plain.tif')], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual((got.returncode, 'only a capture can' in got.stdout), (3, True), got.stdout + got.stderr)
        got = subprocess.run([*line, 'no-such-study', '--master', 'x'], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(got.returncode, 1)
        self.assertNotIn('Traceback', got.stderr)


if __name__ == '__main__':
    unittest.main()

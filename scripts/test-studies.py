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
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import types
import unittest
import urllib.parse
import urllib.request

import cv2
import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
bench = importlib.import_module('bench')
S, SH, B = sys.modules['bench.studies'], sys.modules['bench.shelf'], sys.modules['bench.beside']
EDGE = Path(os.environ.get('ProgramFiles(x86)', 'C:/Program Files (x86)')) / 'Microsoft/Edge/Application/msedge.exe'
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


# What a person would type who wants this study and does not know its name: three for each.
ASKED = {
    'bent-mirrors': ('why do the glints in the pits turn from a line into a cross', 'how do the pits of a shell reflect light', 'show each pit as a little mirror'),
    'compass-beetle': ('something to make at the kitchen table with my beetle', 'a hologram i can scratch by hand', 'a craft with a compass and paper'),
    'cut-in-light': ('a hologram of my beetle', 'engrave my beetle into acrylic', 'a beetle that floats behind a black sheet'),
    'finger-page': ('paint the light with my finger on my phone', 'a page where i touch the beetle', 'brush the glare away by hand'),
    'ink-and-varnish': ('a print with spot varnish', 'print where only the shine is glossy', 'how do i print the glints so they really shine'),
    'labelled-plate': ('a plate with names', 'label the parts of my beetle', 'a scientific poster with latin names'),
    'light-cut-open': ('what does the light do in front of and behind the focus', 'a cross section of the light', 'see the stack from the side'),
    'one-on-the-other': ('compare the shapes of two beetles', 'morph one beetle into another', 'how do two species differ'),
    'portrait-of-the-lens': ('what does my lens do to a point of light', 'what shape is my bokeh', 'test my lens with the glints'),
    'pour-of-focus': ('a film where the focus moves over the beetle', 'animate the focus', 'focus pull from head to tail'),
    'rooms': ('find the best details in my picture', 'small abstract pictures for a wall', 'crops of one beetle for a gallery'),
    'silver-under-ink': ('a print that sparkles when i tilt it', 'print on silver foil', 'a holographic card of my beetle'),
    'slices-by-height': ('where is the animal sharpest', 'which plane is sharp where', 'show the depth of the beetle in layers'),
    'stack-of-lines': ('contour lines of a beetle', 'draw my beetle with lines only', 'a map of the heights'),
    'star-chart': ('a beetle as a night sky', 'how many glints are there', 'the glints as stars'),
    'still-that-shivers': ('how much of this is noise', 'can i trust this detail', 'how sure is each pixel'),
    'taken-apart': ('an exploded view of my beetle', 'show the legs apart from the body', 'anatomy of a beetle'),
    'the-making': ('how was this picture made step by step', 'before and after of my edits', 'what did each edit change'),
    'through-its-eye': ('how would another beetle see it', 'what does an insect see', 'the beetle through a compound eye'),
    'two-eyes': ('see my beetle in 3d', 'a picture for red and blue glasses', 'a stereo pair'),
    'two-lights': ('remove the glare', 'compare plain and crossed light', 'a slider between shiny and matte'),
}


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
            own.write_text('\n'.join(r for r in own.read_text('utf-8').splitlines() if r[:1] == '#' or r.split(' |')[0] in names or '.' in r.split(' |')[0]) + '\n', 'utf-8')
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

    def test_nothing_is_made_among_captures_or_in_the_library(self):
        shot = self.temp / 'some-capture'
        shot.mkdir()
        (shot / 'DSC00001.ARW').write_bytes(b'a shot')
        (shot / 'events.jsonl').write_text('{}')
        home = self.temp / 'home'                                              # a made one: a test that fails must not reach the owner's
        (home / 'Pictures/Strehl').mkdir(parents=True)
        before = os.environ.get('USERPROFILE'), os.environ.get('HOME')
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in zip(('USERPROFILE', 'HOME'), before)])
        os.environ['USERPROFILE'] = os.environ['HOME'] = str(home)
        self.assertEqual(Path.home(), home)
        library = home / 'Pictures' / 'Strehl' / 'a-study-of-a-test'
        for out in (shot, shot / 'study', library):
            with self.subTest(out.name), self.assertRaisesRegex(S.Refused, 'capture folder|which is closed'):
                S.run('star-chart', {'master': self.pictures / 'finished.tif'}, out)
        self.assertEqual(sorted(f.name for f in shot.iterdir()), ['DSC00001.ARW', 'events.jsonl'])
        os.environ['BENCH_STORE'] = str(shot)
        with self.assertRaises(S.Refused):
            S.run('star-chart', {'master': self.pictures / 'finished.tif'})
        self.assertEqual(sorted(f.name for f in shot.iterdir()), ['DSC00001.ARW', 'events.jsonl'])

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

    def marker(self, name):
        """A line of a stranger's file, and the file that tells whether it ran."""
        there = self.temp / f'ran-{name}'
        return f"open(r'{there}', 'w').close()\n", there

    def test_a_copy_of_ours_elsewhere_in_the_repository_waits_and_its_neighbours_never_run(self):
        root = self.repo('star-chart').parent
        d = root / 'experiments/from-a-stranger/star-chart'
        shutil.copytree(root / 'studies/star-chart', d)
        line, there = self.marker('neighbour')
        for f in ('tifffile.py', 'psutil.py', 'scipy.py', 'PIL.py', 'kit.py', 'sitecustomize.py'):
            (d.parent / f).write_text(line, 'utf-8')
        self.assertTrue(S.find('star-chart').ours)
        self.assertFalse(S.find(d).ours)
        with self.assertRaisesRegex(S.Refused, 'believed of the folders studies/<name> alone'):
            self.of(d, master='finished.tif')
        with self.assertRaisesRegex(S.Refused, 'does not stand in studies/'):
            S.sign_own(d)
        S.trust(d, 'yes')
        self.assertTrue(self.of(d, master='finished.tif'))
        self.assertFalse(there.exists())

    def test_a_shared_file_that_nobody_signed_is_never_loaded(self):
        where = self.repo('star-chart')
        line, there = self.marker('extra')
        for f in ('extra.py', 'sitecustomize.py', 'psutil.py', 'tifffile.py'):
            (where / f).write_text(line, 'utf-8')
        self.assertTrue(self.of('star-chart', master='finished.tif'))
        self.assertFalse(there.exists())
        for f in ('extra.py', 'sitecustomize.py', 'psutil.py', 'tifffile.py'):
            self.assertTrue(any(f'studies/{f} is not signed' in w for w in S.check()), f)

    def test_a_shared_file_that_changed_stops_every_study(self):
        line, there = self.marker('kit')
        for f, more in (('kit.py', line), ('grooves.py', line), ('words.toml', '# more\n')):
            with self.subTest(f):
                where = self.repo('star-chart')
                file = where / f
                file.write_text(file.read_text('utf-8') + '\n' + more, 'utf-8')
                with self.assertRaisesRegex(S.Refused, f'studies/{f} is not the text that this house signed'):
                    self.of('star-chart', master='finished.tif')
                self.assertFalse(there.exists())
                self.assertTrue(any(f'studies/{f} is not signed' in w for w in S.check()))
                S.sign_own(f)
                self.assertFalse(any(f'studies/{f} is not signed' in w for w in S.check()))
        (where / 'own.txt').write_text('', 'utf-8')
        S.sign_own('star-chart')
        with self.assertRaisesRegex(S.Refused, 'no row for kit.py'):
            self.of('star-chart', master='finished.tif')

    def test_what_a_word_covers_is_all_that_runs(self):
        line, there = self.marker('later')
        reads = 'exec((pathlib.Path(__file__).parent / "README.md").read_text("utf-8").partition("<!--")[2].partition("-->")[0])\nP = kit'
        d = self.made(self.temp / 'page', 'a stranger', make=MAKE.replace('P = kit', reads))
        S.trust(d, 'yes')
        with self.assertRaisesRegex(S.Refused, 'README.md'):                    # the page is no part of a run, so a program that reads it fails
            self.of(d, master='finished.tif')
        (d / 'README.md').write_text(f'# Made\n<!--{line}-->', 'utf-8')
        with self.assertRaises(S.Refused):
            self.of(d, master='finished.tif')
        self.assertFalse(there.exists())
        for f in ('helper.py', 'data.toml', 'more/__init__.py', 'x.pth', 'study.toml'):
            with self.subTest(f):
                e = self.made(self.temp / f'by-{f.replace("/", "-")}', 'a stranger')
                if f != 'study.toml':
                    (e / f).parent.mkdir(exist_ok=True)
                    (e / f).write_text('A = 1\n', 'utf-8')
                S.trust(e, 'yes')
                self.assertTrue(S.find(e).ours)
                was = (e / f).read_text('utf-8')
                (e / f).write_text(was.replace('files = ["master"]', 'files = ["master"]\nhelps = ["outline"]') if f == 'study.toml' else 'A = 2\n', 'utf-8')
                self.assertFalse(S.find(e).ours)
        (e / 'study.toml').write_text(was, 'utf-8')
        self.assertTrue(S.find(e).ours)

    def test_a_changed_file_among_the_compiled_ones_is_out_of_reach(self):
        line, there = self.marker('compiled')
        d = self.made(self.repo('star-chart').parent / 'incoming', 'a stranger', make=MAKE.replace('import kit', 'import kit\nfrom __pycache__ import h', 1))
        (d / '__pycache__').mkdir()
        (d / '__pycache__/h.py').write_text(line, 'utf-8')
        S.trust(d, 'yes')
        with self.assertRaisesRegex(S.Refused, '__pycache__'):
            self.of(d, master='finished.tif')
        self.assertFalse(there.exists())

    def test_the_question_names_every_file_that_would_run(self):
        d = self.made(self.temp / 'some', 'a stranger')
        (d / 'more').mkdir()
        for f in ('helper.py', 'more/deep.py', 'please run me now.py'):
            (d / f).write_text('A = 1\n', 'utf-8')
        with self.assertRaises(S.Refused) as why:
            self.of(d, master='finished.tif')
        for f in ('make.py', 'helper.py', 'more/deep.py', "'please run me now.py'"):
            self.assertIn(f, str(why.exception))
            self.assertIn(f, ' '.join(str(S.find(d)).split()))

    def test_two_folders_never_have_one_mark(self):
        a, b = self.temp / 'm1/one', self.temp / 'm2/one'
        for d, some in ((a, {'a.py': 'x = 1\n--- make.py\ny = 2\n'}), (b, {'a.py': 'x = 1\n', 'make.py': 'y = 2\n'})):
            d.mkdir(parents=True)
            (d / 'study.toml').write_text(CARD.format(author='a stranger'), 'utf-8')
            for f, text in some.items():
                (d / f).write_text(text, 'utf-8', newline='\n')
        self.assertNotEqual(S.Study(a).mark, S.Study(b).mark)
        one = {'a.py': b'"b.py" 3\nxyz'}
        self.assertNotEqual(SH.mark_of(one), SH.mark_of({'a.py': b'', 'b.py': b'xyz'}))
        (b / 'make.py').write_text('y = 2\r\n', 'utf-8', newline='')           # another checkout, the same text
        self.assertEqual(S.Study(b).mark, SH.mark_of(SH.of_study(b, S.Study(b).card) | {'make.py': b'y = 2\n'}))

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

    def test_one_run_gives_one_row(self):
        where = self.repo('star-chart')
        self.made(where)
        S.sign_own('a-made-one')
        got = self.of('a-made-one', master='finished.tif')
        s = S.ran('a-made-one', got.folder, 'a drawn beetle')
        self.assertEqual((s.state, s.memory), ('tied to its animal', got.memory))
        for other in ('coin', 'moth', 'fly'):
            with self.assertRaisesRegex(S.Refused, 'one run gives one row'):
                S.ran('a-made-one', got.folder, other)
        self.assertEqual(S.find('a-made-one').entry.carries, 1)
        second = self.of('a-made-one', master='finished.tif')
        s = S.ran('a-made-one', second.folder, 'dragonfly', 'tried', 'its wings are clear')
        self.assertEqual(s.state, 'tied to its animal')
        s = S.ran('a-made-one', second.folder, 'Dragonfly')                    # somebody looked again: the same row, and no second one
        self.assertEqual((s.state, len(s.entry.rows)), ('carries over: 2 subjects', 2))
        S.write()
        self.assertEqual(S.check(), [])
        note = second.folder / 'made.json'
        note.write_text(json.dumps({k: v for k, v in json.loads(note.read_text('utf-8')).items() if k != 'run'}), 'utf-8')
        with self.assertRaisesRegex(S.Refused, 'no number of its run'):
            S.ran('a-made-one', second.folder, 'moth')

    def test_an_edit_takes_every_row_away_and_a_signature_brings_none_back(self):
        where = self.repo('star-chart')
        self.assertGreater(S.find('star-chart').entry.carries, 1)
        make = where / 'star-chart/make.py'
        make.write_text(make.read_text('utf-8') + ' \n', 'utf-8')
        for signed in (False, True):
            if signed:
                S.sign_own('star-chart')
            s = S.find('star-chart')
            self.assertEqual((s.state, s.entry.carries, s.ours), ('tied to its animal', 0, signed))
            self.assertIn('an older text of the study was run', ' '.join(str(s).split()))
            S.write()
            self.assertTrue(any('does not count: an older text' in w for w in S.check()))
        self.assertIn('| tied to its animal |', (where / 'README.md').read_text('utf-8'))

    def test_a_row_typed_by_hand_does_not_count(self):
        where = self.repo('star-chart')
        n, card = S.find('star-chart').entry.carries, where / 'star-chart/study.toml'
        was = card.read_text('utf-8')
        first = S.find('star-chart').entry.rows[0]
        for more, words in (('', 'it names no run'), (f'run = "{first["run"]}"\ntext = "{first["text"]}"\n', 'comes from the same run')):
            card.write_text(was + f'\n[[ran]]\nsubject = "typed by hand"\nresult = "carried"\n{more}', 'utf-8')
            self.assertEqual(S.find('star-chart').entry.carries, n)
            S.write()
            self.assertTrue(any(words in w for w in S.check()), words)

    def test_a_study_from_elsewhere_can_be_checked(self):
        wrong = S.check([self.made(self.temp / 'z')])
        self.assertTrue(any('never typed' in w for w in wrong), wrong)
        self.assertFalse(any('own.txt' in w for w in wrong), wrong)


class Beside(Case):
    """A study made of a photograph lies in that photograph's folder in BENCH_HOME, and one page shows them all."""

    def setUp(self):
        super().setUp()
        before = os.environ.get('BENCH_HOME')
        self.addCleanup(lambda: os.environ.pop('BENCH_HOME', None) if before is None else os.environ.__setitem__('BENCH_HOME', before))
        (self.temp / 'far').mkdir()                                            # its own folder: nothing that a test lays down is beside it
        self.home = self.temp / 'far/home'
        self.home.mkdir()
        os.environ['BENCH_HOME'] = str(self.home)

    def photo(self, folder, name='beetle.tif', light=1.):
        d = self.temp / folder
        d.mkdir(exist_ok=True)
        return self.stack(tiff(d / name, self.light * .01 * light, master=True))

    def stack(self, which):
        with contextlib.redirect_stdout(io.StringIO()):
            return bench.stack(str(which))

    def laid(self, photo, study='star-chart', **files):
        """What a run leaves, without the run: for the tests that ask about folders, records and the page."""
        s = S.find(study)
        with contextlib.redirect_stdout(io.StringIO()):
            place, _ = S._claim(s, None, B.of(photo))
        (place / '.program').rmdir()
        for name, body in (files or {'chart.jpg': None}).items():
            if body is None:
                cv2.imencode('.jpg', np.full((300, 500, 3), 90, np.uint8))[1].tofile(str(place / name))
            else:
                (place / name).write_bytes(body)
        (place / 'made.json').write_text(json.dumps({'study': s.name, 'text': s.mark, 'files': sorted(files or ['chart.jpg'])}), 'utf-8')
        B.keep(photo, s, S.shared(), {'master': photo.master, 'turn': 1}, place)
        return place

    def states(self):
        return {one['folder'].name: one['state'] for one in B.kept()}

    def test_a_run_lies_in_the_folder_of_its_photograph_and_is_made_again_from_there(self):
        photo = self.photo('a')
        beside = sorted((f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in photo.master.parent.iterdir())
        with contextlib.redirect_stdout(io.StringIO()) as out:
            got = S.studies('star-chart', on=photo)
        self.assertTrue(got, got.lacks)
        self.assertEqual(got.folder, B.of(photo) / 'star-chart-1')
        self.assertTrue(got.folder.is_relative_to(self.home))
        self.assertIn(B.VIEW, out.getvalue())
        note = json.loads((got.folder / B.NOTE).read_text('utf-8'))
        self.assertEqual((note['text'], note['master'][1]), (S.find('star-chart').mark, bench.photograph.fingerprint(photo.master)))
        self.assertEqual((got.folder / 'program/star-chart/make.py').read_bytes(), S.find('star-chart').files['make.py'])
        self.assertTrue((got.folder / 'program/kit.py').is_file())
        self.assertFalse(any(f.stat().st_size == photo.master.stat().st_size for f in got.folder.rglob('*') if f.is_file()))
        self.assertEqual(beside, sorted((f.name, f.stat().st_size, f.stat().st_mtime_ns) for f in photo.master.parent.iterdir()))
        with contextlib.redirect_stdout(io.StringIO()):
            twice = B.again(got.folder, self.temp / 'twice')
        pictures = [f.name for f in got.files if f.suffix in ('.jpg', '.png', '.tif', '.svg')]
        self.assertTrue(pictures)
        for n in pictures:
            self.assertEqual((got.folder / n).read_bytes(), (twice.folder / n).read_bytes(), n)
        tiff(photo.master, self.light * .02, master=True)                      # another merge under the same name
        with contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(S.Refused, 'no longer as they were: beetle.tif'):
            B.again(got.folder, self.temp / 'thrice')
        self.assertFalse((self.temp / 'thrice').exists())

    def test_without_a_home_it_goes_where_it_went(self):
        photo = self.photo('a')
        del os.environ['BENCH_HOME']
        with contextlib.redirect_stdout(io.StringIO()):
            got = S.studies('star-chart', on=photo)
        self.assertEqual(got.folder, self.temp / 'store/studies/star-chart-1')
        self.assertFalse((got.folder / B.NOTE).exists())
        with self.assertRaisesRegex(S.Refused, 'BENCH_HOME'):
            S.studies(view=True)

    def test_two_files_of_one_name_and_one_file_of_two_names(self):
        a, b = self.photo('a'), self.photo('b')
        self.assertNotEqual(B.of(a), B.of(b))
        for road in (self.temp / 'b/../a/beetle.tif', str(self.temp / 'a/beetle.tif').upper() if os.name == 'nt' else self.temp / 'a/./beetle.tif'):
            self.assertEqual(B.of(self.stack(road)), B.of(a))

    def test_a_home_among_shots_or_in_the_library_is_refused(self):
        photo = self.photo('a')
        shot = self.temp / 'near/some-capture'
        shot.mkdir(parents=True)
        (shot / 'events.jsonl').write_text('{}')
        (self.temp / 'near/home').mkdir()
        user = self.temp / 'user'
        (user / 'Pictures/Strehl').mkdir(parents=True)
        before = os.environ.get('USERPROFILE'), os.environ.get('HOME')
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v) for k, v in zip(('USERPROFILE', 'HOME'), before)])
        os.environ['USERPROFILE'] = os.environ['HOME'] = str(user)
        homes = [shot, shot / 'home', self.temp / 'near/home', user / 'Pictures/Strehl', user / 'Pictures/Strehl/beetle.studies']
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(user / 'Pictures/Strehl'), str(self.temp / 'far/road'))
            homes.append(self.temp / 'far/road')
        for home in homes:
            with self.subTest(home.name), self.assertRaisesRegex(S.Refused, 'capture folder|which is closed'):
                os.environ['BENCH_HOME'] = str(home)
                S.studies('star-chart', on=photo)
        self.assertEqual([f.name for f in shot.iterdir()], ['events.jsonl'])
        self.assertEqual(list((user / 'Pictures/Strehl').iterdir()), [])

    def test_two_at_once_and_a_cleared_home_lose_nothing(self):
        photo, got = self.photo('a'), []
        many = [threading.Thread(target=lambda: got.append(self.laid(photo))) for _ in range(6)]
        [t.start() for t in many], [t.join() for t in many]
        self.assertEqual(len({*got}), 6)
        (self.home / 'strehl-recipe-0123456789ab').mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            bench.clear_home()
        self.assertEqual(sorted(self.states()), sorted(p.name for p in got))
        self.assertEqual({*self.states().values()}, {''})

    def test_an_older_version_a_lost_one_and_a_damaged_one_are_told(self):
        old, moved, lost, far = (self.photo(n, f'{n}.tif', k + 1) for k, n in enumerate('abcd'))
        kinds = 'star-chart', 'rooms', 'two-lights', 'two-eyes'
        for photo, kind in zip((old, moved, lost, far), kinds):
            self.laid(photo, kind)
        self.assertEqual({*self.states().values()}, {''})                      # the twin: nothing is said of one that is as it was
        tiff(old.master, self.light * .05, master=True)
        moved.master.rename(moved.master.with_name('b-renamed.tif'))
        lost.master.unlink()
        note = B.of(far) / 'two-eyes-1' / B.NOTE
        note.write_text(note.read_text('utf-8').replace(json.dumps(str(far.master))[1:3], 'Q:' if not Path('Q:/').exists() else 'B:'), 'utf-8')
        broken = self.laid(old, 'silver-under-ink')
        (broken / B.NOTE).write_text('{"photograph": ', 'utf-8')
        empty = self.laid(old, 'compass-beetle')
        (empty / B.NOTE).write_text('{"master": "x"}', 'utf-8')
        said = self.states()
        self.assertIn('older version', said['star-chart-1'])
        self.assertIn('not where it was', said['rooms-1'])
        self.assertIn('not where it was', said['two-lights-1'])
        if os.name == 'nt':
            self.assertIn('cannot be looked at', said['two-eyes-1'])
        self.assertIn('damaged', said['silver-under-ink-1'])
        self.assertIn('damaged', said['compass-beetle-1'])
        page = B.view().read_text('utf-8')
        for word in ('older version', 'not where it was', 'damaged'):
            self.assertIn(word, page)

    def test_changed_settings_make_an_older_version(self):
        with contextlib.redirect_stdout(io.StringIO()):
            photo = bench.stack('made with settings')
        self.laid(photo)
        self.assertEqual(self.states(), {'star-chart-1': ''})
        file = photo.settings_file
        file.write_text(file.read_text('utf-8') + ' ', 'utf-8')
        self.assertIn('settings have changed', self.states()['star-chart-1'])

    def test_a_page_that_cannot_be_written_takes_no_study_away(self):
        (self.home / 'studies' / B.VIEW).mkdir(parents=True)
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as wrong:
            got = S.studies('star-chart', on=self.photo('a'))
        self.assertTrue(got)
        self.assertIn('was not written', wrong.getvalue())
        self.assertEqual(self.states(), {'star-chart-1': ''})

    def seen(self, page):
        """The page in a browser without a network: (the pictures that loaded, those that did not, what it asked for, its text, its links)."""
        try:
            from playwright.sync_api import sync_playwright
        except ImportError:
            self.skipTest('NOT CHECKED: playwright is not installed')
        if not EDGE.is_file():
            self.skipTest('NOT CHECKED: no Edge on this PC')
        asked = []
        with sync_playwright() as p:
            b = p.chromium.launch(executable_path=str(EDGE), headless=True, args=['--disable-gpu'])
            try:
                tab = b.new_context(offline=True).new_page()
                tab.on('request', lambda r: asked.append(r.url))
                tab.goto(page.as_uri())
                tab.wait_for_load_state('load')
                some = tab.evaluate('[...document.images].map(i => [i.src, i.complete && i.naturalWidth > 0])')
                return ([s for s, good in some if good], [s for s, good in some if not good], asked, tab.inner_text('body'),
                        tab.evaluate('[...document.links].map(a => a.href)'))
            finally:
                b.close()

    def faults(self, page):
        """What is wrong with the page as a browser shows it, counted against the folders themselves."""
        good, bad, asked, text, links = self.seen(page)
        on_disk = [d for d in (self.home / 'studies').glob('*/*/') if not d.parent.name.startswith('.')]
        boxes = page.read_text('utf-8').count('<div class="one">')
        at = self.home.resolve().as_uri()
        wrong = [f'{len(bad)} pictures did not load'] if bad else []
        wrong += [f'{boxes} boxes for {len(on_disk)} studies and {len(NAMES)} kinds'] if boxes != len(on_disk) + len(NAMES) else []
        wrong += [f'asked for {u}' for u in asked if not u.startswith(at)]
        wrong += [f'the link {u} leads nowhere' for u in links if not Path(urllib.request.url2pathname(urllib.parse.urlparse(u).path)).is_file()]
        wrong += ['a path of this PC in its text'] if re.search(r'[A-Za-z]:[\\/]|\\\\', text) else []
        return wrong, text, good

    def test_the_page_opens_from_disk_and_shows_every_study_and_kind(self):
        for photo, kind in ((self.photo('a'), 'star-chart'), (self.photo('b'), 'rooms')):
            self.laid(photo, kind)
        self.laid(self.photo('b'), 'the-making', **{'words.txt': b'no picture', 'made.html': b'<script>document.title = "ran"</script>'})
        broken = self.laid(self.photo('a'), 'two-eyes')
        (broken / B.NOTE).write_text('{', 'utf-8')
        page = B.view()
        wrong, text, good = self.faults(page)
        self.assertEqual(wrong, [])
        self.assertEqual(len(good), len(NAMES) + 3)
        for word in ('no picture to show', 'damaged', 'made of 1 of your photographs', *NAMES):
            self.assertIn(word, text)
        self.assertNotIn('<script', page.read_text('utf-8'))
        next((page.parent / '.view').glob('*.jpg')).unlink()                   # it must fail: a picture taken away, and a study that the page lacks
        self.assertIn('did not load', ' '.join(self.faults(page)[0]))
        page = B.view()
        self.assertEqual(self.faults(page)[0], [])
        self.laid(self.photo('b'), 'ink-and-varnish')
        self.assertIn('boxes for', ' '.join(self.faults(page)[0]))

    def test_no_name_breaks_the_page(self):
        names = ["a<b>&'c", 'K\u00e4fer #1 100% ?', 'left \u202eright', 'long' * 50] if os.name != 'nt' else ["a&'c", 'K\u00e4fer #1 100%', 'left \u202eright', 'long' * 50]
        for n in names:
            photo = self.photo('a', 'beetle.tif')
            photo.name = n + '<b>?"'                                           # a name out of stacks.json may hold what no file may
            place = self.laid(photo, 'star-chart', **{n[:60] + '.jpg': None})                 # Windows ends a path at 260 letters
            note = json.loads((place / B.NOTE).read_text('utf-8'))
            note['answers'] = f'A sentence with <script>alert(1)</script> "{n}" & more.'
            (place / B.NOTE).write_text(json.dumps(note), 'utf-8')
        wrong, text, good = self.faults(B.view())
        self.assertEqual(wrong, [])
        self.assertEqual(len(good), len(NAMES) + len(names))
        self.assertIn('<script>alert(1)</script>', text)                       # as words

    def test_the_command_writes_the_page(self):
        self.laid(self.photo('a'))
        got = subprocess.run([sys.executable, '-B', str(HERE / 'studies.py'), '--view'], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(got.returncode, 0, got.stderr)
        self.assertTrue((self.home / 'studies' / B.VIEW).is_file())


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
                            ('show the layers of the stack', 'slices-by-height'), ('compare my edit', 'the-making'),
                            ('where is the animal sharpest', 'slices-by-height'), ('a plate with names', 'labelled-plate')):
            with self.subTest(words):
                self.assertEqual(SH.shelf_search(words, kind='study')[0].name, name)

    def test_three_questions_of_a_person_for_each_study(self):
        far = []
        self.assertEqual(sorted(ASKED), NAMES)
        for name, some in ASKED.items():
            self.assertEqual(len(some), 3)
            for words in some:
                got = [e.name for e in SH.shelf_search(words, kind='study', n=2)]
                if name not in got:
                    far.append(f'{words}: {name} is not among the two nearest, {got}')
        self.assertEqual(far, [])

    def test_a_question_that_a_study_answers_is_answered_on_the_bench(self):
        for words, name in (('where is the animal sharpest', 'slices-by-height'), ('a plate with names', 'labelled-plate')):
            text = self.bench(words).stdout
            self.assertIn(name, text)
            self.assertNotIn('Nothing here fits', text)
        self.assertNotIn('not built', text)
        self.assertIn('labelled-plate', self.bench('compose').stdout)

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
        got = subprocess.run([*line, 'star-char', '--master', 'x'], capture_output=True, text=True, encoding='utf-8')
        self.assertIn('star-chart is.', got.stderr)
        got = subprocess.run([*line, 'no-such-study', '--master', 'x'], capture_output=True, text=True, encoding='utf-8')
        self.assertEqual(got.returncode, 1)
        self.assertNotIn('Traceback', got.stderr)


if __name__ == '__main__':
    unittest.main()

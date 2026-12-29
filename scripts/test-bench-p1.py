"""The calls of step P1 on a small made shell: is what the eye sees what the file holds?

Run: python scripts/test-bench-p1.py, with BENCH_PROGRAM naming a strehl built from this source. No graphics card, no
capture, some 100 MB among the temporary files. The same on real masters: experiments/agent-toolbox-build/p1/checks.py.
"""
import contextlib
import functools
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import threading
import time
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np
import psutil

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
sys.path.insert(0, str(Path(__file__).resolve().parent))
STORE = tempfile.TemporaryDirectory(prefix='bench-p1-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
os.environ['BENCH_STORE'] = STORE.name
os.environ.pop('BENCH_LOCKS', None)
import bench                                  # noqa: E402
from bench import hunt as hunting, pace, small                                # noqa: E402
from bench.photograph import digest                                     # noqa: E402

from bench import render                                                # noqa: E402
# No test here is about the memory of this PC: each that is plants its own figure. A few pictures of a small shell need none of the 10 GB
# below which the bench ends a program.
pace.available = render.available = lambda: 64.
PROGRAM = os.environ.get('BENCH_PROGRAM')
SPOTS = [*small.PLACES.values(), (0, 0), (599, 899), (0, 899), (599, 0), (300, 4)]


def quiet(f, *given, **named):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = f(*given, **named)
    return got, out.getvalue()


def read(path):
    """Not the look's reader."""
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)[..., ::-1]


def bare(master, recipe, name, limit=None):
    """The export by a command that this test types itself. The file lies on its side, as its master does."""
    folder = Path(STORE.name) / 'bare'
    folder.mkdir(exist_ok=True)
    (folder / f'{name}.json').write_text(json.dumps(recipe))
    out = folder / f'{name}.tiff'
    out.unlink(missing_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')} | {'LOCALAPPDATA': str(folder)}
    if limit:
        env['STREHL_COLOUR_LIMIT'] = ','.join(f'{k}={v}' for k, v in limit.items())
    subprocess.run([PROGRAM, 'develop', str(master), '--recipe', str(folder / f'{name}.json'), '--seed-ground-key', '--out',
                    str(out)], env=env, check=True, capture_output=True)
    return np.rot90(read(out), 1)


def patched(master, f, name):
    """A master with a function run once over the whole of it."""
    out = Path(STORE.name) / 'bare' / f'{name}-master.tiff'
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(Path(master).read_bytes())
    import tifffile
    a = tifffile.memmap(out, mode='r+')

    class P:
        light = np.array(np.rot90(a, 1))
    a[:] = np.rot90(f(P), -1)
    a.flush()
    return out


# What the engine writes beside a master, step S2: the first form of a real record of the scarab, and today's of the black
# jewel beetle. Left out are the command and the rows of what every render uses, but one.
FIRST = '''format = 0
picture = "master.tiff"
picture_sha256 = "SHA"
program_sha256 = "02c2276c2ec7636b42601429c16aab480198520b59d69744264a12222cc6ecaf"
recipe = "green-scarab.recipe.toml"
owed = [
  "strikes = reject: NOT TIMED: timings on both folds (rule 51); one whole processor fold",
  "haze = relative-contrast: NOT CLEARED, NOT TIMED: a processor fold of a stack with short exposures; timings (rule 51)",
  "glint_ring = layer: NOT TIMED: timings with peak memory on both folds (rule 51)",
]
[[switch]]
name = "STREHL_ALIGN_TILES"
value = "infocus"
marks = ["default"]
[[switch]]
name = "STREHL_SITE_HITS"
value = "reject"
marks = ["NOT TIMED"]
[[switch]]
name = "STREHL_PYRAMID_COARSE_EVIDENCE"
value = "relative-contrast"
marks = ["NOT CLEARED", "NOT TIMED"]
[[switch]]
name = "STREHL_GLINT_LAYER_RING"
value = "layer"
marks = ["NOT TIMED"]
'''
TODAY = FIRST.replace('owed = [', 'marks = ["NOT CLEARED", "NOT TIMED"]\nowed = [').replace(
    '"strikes = reject: NOT TIMED: timings on both folds (rule 51); one whole processor fold"',
    '"strikes = reject: NOT CLEARED: on a first render whole groups are decoded for the reference tiles"')
HAND = '''format = 0
picture = "master.tiff"
picture_sha256 = "SHA"
program_sha256 = "02c2276c2ec7636b42601429c16aab480198520b59d69744264a12222cc6ecaf"
marks = ["NOT CLEARED", "NOT TIMED"]
owed = ["STREHL_GLINT_LAYER_RING = layer: NOT CLEARED, NOT TIMED: one whole stack on the processor's fold"]
'''


def render(folder, name, light, record=None):
    """A master with a record beside it, whose fingerprint is the master's own."""
    from bench.photograph import fingerprint
    f = small.write(Path(folder) / name / 'master.tiff', light)
    if record:
        f.with_name('master.tiff.made.toml').write_text(record.replace('SHA', fingerprint(f)), 'utf-8')
    return f


def differ(file, look, spots=SPOTS, dx=0):
    """How many of the look's places are not the file's."""
    n = 0
    for (x, y), sides in zip(spots, look.arrays):
        h, w = sides[0].shape[:2]
        x0, y0 = min(max(x - w // 2, 0), 600 - w), min(max(y - h // 2, 0), 900 - h)
        n += not np.array_equal(sides[0], np.roll(file, dx, 1)[y0:y0 + h, x0:x0 + w])
    return n


def darker(p):
    return p.light * np.clip(p.light / .02, .25, 1) ** .5


def warmer(p):
    g = p.light.mean(2, keepdims=True)
    return (g + (p.light - g) * 1.6) * np.array([1.2, 1, .7], np.float32)


def blurred(p):
    return cv2.GaussianBlur(p.light, (0, 0), 6, borderType=cv2.BORDER_REPLICATE)


def level(p):                                       # needs the whole picture and does not say so
    return p.light / p.light.mean() * .03


class Step:
    """A tool as the shelf hands it out: it says how far it must see, and what text it is."""
    __name__ = 'by_the_mirror'

    def __init__(self, reach=400, margin=400, text='one'):
        self.reach, self.hash = reach, digest(text)
        if margin:
            self.margin = margin

    def __call__(self, light):                      # named light, not p: such a tool wants the bare array
        n = 2 * self.reach + 1                      # how much of the mirror lies within reach: whole numbers, so exact
        bright = (light.max(2) > .3).astype(np.uint8)
        count = cv2.boxFilter(bright, cv2.CV_32S, (n, n), normalize=False, borderType=cv2.BORDER_CONSTANT)
        return light * (1 + count[..., None].astype(np.float32) / 2 ** 15)


def hole(p):
    a, (x, y) = p.light.copy(), p.at
    a[max(0, 400 - y):max(0, 448 - y), max(0, 352 - x):max(0, 400 - x)] = 0
    return a


def places(S, what, spots=SPOTS, **more):
    """A look at one place after another, so that no whole picture is made for them."""
    looks = [quiet(bench.look, what, at=p, size=120, **more)[0] for p in spots]
    looks[0].arrays = [k.arrays[0] for k in looks]
    return looks[0]


@unittest.skipUnless(PROGRAM, 'BENCH_PROGRAM names no strehl: the pictures are not checked')
class Pictures(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.S, _ = quiet(bench.stack, 'made')
        pale = small.write(Path(STORE.name) / 'pale' / 'master.tiff', small.light('pale'))
        cls.pale, _ = quiet(bench.stack, pale)

    def setUp(self):
        self.S, _ = quiet(bench.stack, 'made')
        self.S.frame = None

    def test_a_crop_is_the_file(self):
        for S, name, settings in ((self.S, 'black', None), (self.S, 'as-shot', {'ground': 'as shot'}), (self.pale, 'pale', None)):
            quiet(bench.stack, S.name if S is self.S else S.master)
            recipe = {'version': 1} | ({'ground_key_seeded': True} if settings else {})
            file = bare(S.master, recipe, name)
            at = places(S, bench.develop(S, settings))
            self.assertEqual(differ(file, at), 0, name)
            self.assertGreater(differ(file, at, dx=1), 5, name)                     # one pixel aside
            off = places(S, bench.develop(S, (settings or {}) | {'exposure': .1}))
            self.assertGreater(differ(file, off), 5, name)
            whole = bench.develop(S, settings).whole()
            self.assertTrue(np.array_equal(whole, file), name)

    def test_the_ground_is_not_black_where_it_was_not(self):
        look = places(self.pale, self.pale, [(30, 860)])
        self.assertGreater(look.arrays[0][0].min(), 60 * 257)

    def test_own_code_is_the_file(self):
        for f in (darker, warmer, blurred):
            for name, S in (('made', self.S), ('pale', self.pale)):
                quiet(bench.stack, S.name if S is self.S else S.master)
                # the key and the edge of pure colour are those of the untouched master, for a place and for the whole
                at = places(S, f)
                self.assertEqual(at.kinds, ['true'], f.__name__)
                whole = bench.develop(f).whole()
                self.assertEqual(differ(whole, at), 0, (f.__name__, name))
                master, limit = patched(S.master, f, f.__name__), bench.develop(S)._known()['limit']
                file = bare(master, self._settled(S), f'{f.__name__}-{name}', limit)
                self.assertTrue(np.array_equal(whole, file), (f.__name__, name))
        # without that, Strehl measures the edge on the changed picture, and pure colour moves everywhere with it
        quiet(bench.stack, 'made')
        self.assertFalse(np.array_equal(bench.develop(warmer).whole(), bare(patched(self.S.master, warmer, 'warmer'),
                                                                            self._settled(self.S), 'unpinned')))

    def _settled(self, S):
        return {k: v for k, v in bench.develop(S).recipe().items() if k not in ('relief', 'ground_spots', 'key_areas')}

    def test_code_that_reaches_too_far_is_not_called_true(self):
        look, said = quiet(bench.look, level, at=(180, 430), size=120)
        self.assertNotEqual(look.kinds, ['true'])
        self.assertIn('NOT TRUE', said)
        look, said = quiet(bench.look, level, at='whole')
        self.assertIn('NOT TRUE', said)
        look, said = quiet(bench.look, level, at=(180, 430), size=120)              # and now out of the whole
        self.assertIn('NOT TRUE', said)
        look, said = quiet(bench.look, blurred, at=(180, 430), size=120, margin=4)
        self.assertIn('NOT TRUE', said)
        look, said = quiet(bench.look, darker, quick=True)
        self.assertNotIn('true', look.kinds)

    def test_a_step_gets_the_margin_that_it_asks_for(self):
        spots = [(60, 60), (150, 500), (300, 450), (540, 840)]
        step = Step()

        def leans_on_it(p):
            return step(p.light) * 1.1
        for f in (step, leans_on_it):
            at = places(self.S, f, spots)
            self.assertEqual(at.kinds, ['true'])
            self.assertEqual(differ(bench.develop(f).whole(), at, spots), 0)
        near = places(self.S, Step(margin=None), spots)                             # the same part, cut with 128 px
        self.assertGreater(differ(bench.develop(step).whole(), near, spots), 0)
        self.assertNotEqual(near.kinds, ['true'])
        self.assertEqual(bench.develop(step, margin=16).code.margin, 400)           # nobody can ask for less by mistake

    def test_a_signed_tool_of_the_shelf(self):
        from bench.shelf import use
        pure, _ = quiet(use, 'pure')
        spots = [(380, 420), (300, 250), (180, 430), (60, 60)]                      # the mirror first: pure colour is its work
        for f, more in ((pure, dict(handles={'white': .2})), (lambda p: pure(p, white=.2) * 1.05, {})):
            at = places(self.S, f, spots, **more)
            self.assertEqual((at.kinds, bench.develop(f).code.margin), (['true'], pure.margin))
            whole = bench.develop(f, **more).whole()
            self.assertEqual(differ(whole, at, spots), 0)
            self.assertFalse(np.array_equal(whole, bench.develop(self.S).whole()))  # and it does something
        self.assertGreater(pure.margin, 128)
        self.assertEqual(bench.develop(pure).key, bench.develop(quiet(use, 'pure')[0]).key)
        other, _ = quiet(use, 'pure')
        other.hash = 'another text'
        self.assertNotEqual(bench.develop(pure).key, bench.develop(other).key)

    def test_relief_carries_light_from_afar(self):
        soft = {'relief': .8}
        plain, own = bench.develop(self.S, soft), quiet(bench.develop, darker)[0]
        own = type(own)(self.S, soft, own.code)
        self.assertGreater(differ(bench.develop(self.S).whole(), places(self.S, plain)), 5)     # it does something
        for p in (plain, own):
            at = places(self.S, p)
            self.assertEqual(differ(p.whole(), at), 0)
            self.assertEqual(at.kinds, ['true'])

    def test_a_step_is_known_by_its_hash(self):
        key = lambda f: bench.develop(f).key
        one, again, other = Step(), Step(), Step(text='two')
        self.assertEqual(key(one), key(again))                                      # as in another process
        self.assertNotEqual(key(one), key(other))
        self.assertEqual(key(lambda p: one(p.light)), key(lambda p: one(p.light)))
        self.assertNotEqual(key(lambda p: one(p.light)), key(lambda p: other(p.light)))

    def test_what_is_opened_is_the_crop(self):
        look, _ = quiet(bench.look, self.S, at=(300, 250), size=300)
        sheet, a = read(look.files[0]), look.arrays[0][0]
        want = np.round(a / 257).astype(np.uint8)
        self.assertTrue(np.array_equal(sheet[26:326, 26:326], want))
        self.assertFalse(np.array_equal(cv2.add(sheet, np.ones_like(sheet))[26:326, 26:326], want))

    def test_the_frame(self):
        file = bare(self.S.master, {'version': 1}, 'framed')
        whole = np.pad(file, ((50, 50), (50, 50), (0, 0)))
        for k, turn in enumerate((0, 90, 180, -90)):
            self.S.frame = dict(crop=(20, 100, 400, 300), margin=40, turn=turn)     # it reaches past the edge
            out, _ = quiet(bench.develop, self.S, out=Path(STORE.name) / f'frame-{k}.tiff')
            got = read(out.file)
            want = lambda dx=0: np.rot90(whole[110:490, 30 + dx:510 + dx], -k if turn >= 0 else 1)
            self.assertTrue(np.array_equal(got, want()), turn)
            self.assertFalse(np.array_equal(got, want(1)), turn)
            for i, j in ((45, 45), (200, 100), (300, 333)):
                x, y = self.S.where(out.file, i, j)
                self.assertTrue(np.array_equal(got[j, i], file[y, x]), (turn, i, j))
                u, v = self.S.frame.finished(x + .5, y + .5)
                self.assertEqual((int(u), int(v)), (i, j))
        out, _ = quiet(bench.develop, self.S, out=Path(STORE.name) / 'cut.png', frame=(200, 300, 90, 50))
        self.assertTrue(np.array_equal(read(out.file), file[300:350, 200:290]))
        self.S.frame = dict(crop=(100, 100, 400, 600), turn=3)                      # and a small turn goes where it says
        out, _ = quiet(bench.develop, self.S, out=Path(STORE.name) / 'frame-3deg.tiff')
        u, v = (int(n) for n in self.S.frame.finished(300.5, 250.5))                # a glint
        got = read(out.file).astype(int).sum(2)
        j, i = np.unravel_index(np.argmax(cv2.GaussianBlur(got[v - 15:v + 16, u - 15:u + 16].astype(np.float32), (0, 0), 2)), (31, 31))
        self.assertLessEqual(max(abs(i - 15), abs(j - 15)), 1)

    def test_other_files_hold_the_same_picture(self):
        plain = bench.develop(self.S)
        for f, name in ((None, 'plain'), (darker, 'darker'), ('curve', 'curve')):
            p = plain if f is None else bench.develop(darker) if f is darker else \
                bench.develop(lambda p: p.picture ** 1.2, after='curve')
            tiff, png = (read(quiet(p.write, Path(STORE.name) / f'same-{name}{end}')[0]) for end in ('.tiff', '.png'))
            self.assertTrue(np.array_equal(tiff, p.whole()), name)
            self.assertTrue(np.array_equal(png, tiff), name)
        with self.assertRaises(FileExistsError):
            p.write(Path(STORE.name) / 'same-curve.png')
        with self.assertRaises(ValueError):
            p.write(self.S.master.parent / 'new.tiff')

    def test_black_where_there_is_light_is_said(self):
        look, said = quiet(bench.look, self.S)
        self.assertNotIn('BLACK WHERE', said)
        look, said = quiet(bench.look, hole)
        self.assertIn('BLACK WHERE THERE IS LIGHT: 9 blocks', said)                 # 48 x 48 px on the mirror
        settled = self._settled(self.S)
        settled['backdrop']['threshold'] *= 400
        look, said = quiet(bench.look, bench.develop(self.S, {'backdrop': settled['backdrop'], 'ground_key_seeded': True}))
        self.assertIn('BLACK WHERE', said)

    def test_the_masters_are_told_apart(self):
        import shutil
        folder = Path(STORE.name) / 'four'
        shutil.copytree(Path(STORE.name) / 'made', folder)
        shutil.copytree(folder / 'layer-on', folder / 'copy')
        note = json.loads((folder / 'layer-off' / 'run.json').read_text())
        (folder / 'copy' / 'run.json').write_text(json.dumps(note))                 # the note of other pixels
        (folder / 'nobody-knows' / 'run.json').write_text('{"set": ')               # half a note
        S, _ = quiet(bench.stack, folder)
        r, said = quiet(bench.renders, S)
        rows = {q.name: q for q in r.rows}
        self.assertEqual(sorted(rows), ['copy', 'layer-off', 'layer-on', 'nobody-knows'])
        self.assertIsNone(rows['copy'].made_with)
        self.assertIsNone(rows['nobody-knows'].made_with)
        self.assertEqual(said.count('MADE HOW: UNKNOWN'), 2)
        self.assertEqual(rows['layer-on'].made_with, {'STREHL_GLINT_LAYER_RING': 'layer'})
        self.assertEqual({q.name for q in r.rows if q.same_as} | {q.same_as.name for q in r.rows if q.same_as}, {'copy', 'layer-on'})
        self.assertEqual(r.best.name, 'layer-on')
        for x, y in r.places:                                                       # its glints are what tells them apart
            self.assertLess(min(np.hypot(x - u, y - v) for u, v in ((300, 250), (340, 620), (220, 480))), 40)

    def test_renders_reads_the_record_of_the_engine(self):
        folder, light = Path(STORE.name) / 'records', small.light()
        texts = {
            'first': FIRST, 'today': TODAY, 'hand': HAND,
            'debt-only': FIRST.replace('marks = ["NOT CLEARED", "NOT TIMED"]', 'marks = []').replace('marks = ["NOT TIMED"]', 'marks = []'),
            'row-only': FIRST[:FIRST.index('owed')] + 'marks = []\nowed = []\n' + FIRST[FIRST.index('[[switch]]'):],
            'cleared': HAND[:HAND.index('marks')] + 'marks = []\nowed = []\n[[switch]]\nname = "STREHL_SITE_HITS"\n'
                                                    'value = "reject"\nmarks = ["timed and cleared"]\n',
            'nothing-set': HAND[:HAND.index('marks')] + 'marks = []\nowed = []\n'}
        for i, (name, text) in enumerate(texts.items()):
            light[5:9, 5 + 9 * i:9 + 9 * i] = .3                                    # seven different masters
            render(folder, name, light, text)
        r, said = quiet(bench.renders, quiet(bench.stack, folder)[0])
        rows = {q.name: q for q in r.rows}
        three = {'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_GLINT_LAYER_RING': 'layer'}
        for name in ('first', 'today', 'debt-only', 'row-only'):
            self.assertEqual((rows[name].made_with, len(rows[name].cures), rows[name].cleared), (three, 3, False), name)
            self.assertEqual(rows[name].marks, ['NOT CLEARED', 'NOT TIMED'], name)
        self.assertEqual((rows['hand'].made_with, rows['hand'].cleared), ({'STREHL_GLINT_LAYER_RING': 'layer'}, False))
        self.assertEqual((rows['cleared'].made_with, rows['cleared'].cleared), ({'STREHL_SITE_HITS': 'reject'}, True))
        self.assertEqual((rows['nothing-set'].made_with, rows['nothing-set'].cleared), ({}, True))
        self.assertEqual(said.count('Not cleared'), 5)
        self.assertIn('NOT TIMED', said)

    def test_renders_measures_nothing_and_says_so(self):
        folder, good = Path(STORE.name) / 'ties', small.light()
        spoilt = cv2.GaussianBlur(good, (0, 0), 6)
        spoilt[300:500, 200:400] = 0
        dots = good.copy()
        for x, y in ((150, 700), (450, 240), (300, 800)):                           # all that tells the first two apart
            dots[y:y + 4, x:x + 4] = good[y:y + 4, x:x + 4] + np.float32([0, 0, .12])
        render(folder, 'dots', dots, TODAY)
        other = (('STREHL_SITE_HITS', 'STREHL_HOT_SITES'), ('"reject"', '"stack"'), ('strikes = reject', 'hot_sites = stack'))
        render(folder, 'sharp', good, functools.reduce(lambda t, q: t.replace(*q), other, TODAY))
        render(folder, 'spoilt', spoilt, HAND)
        S, _ = quiet(bench.stack, folder)
        r, said = quiet(bench.renders, S, stops=2)
        self.assertNotIn('TAKE', said)
        self.assertRegex(said, r'Begin with (dots|sharp): .*not measured.*; (dots|sharp) ties with it')
        self.assertEqual({r.best.name, r.second.name}, {'dots', 'sharp'})
        for x, y in ((150, 700), (450, 240), (300, 800)):                           # the places where the top two differ
            self.assertLess(min(np.hypot(x - u, y - v) for u, v in r.between), 24)
        self.assertGreaterEqual(len(r.files), 2)
        self.assertTrue(all(str(f) in said and f.is_file() for f in r.files))
        # A dot in the black ground: a weak one is black in both pictures and is no answer, a strong one is seen
        for blue, seen in ((.0009, False), (.5, True)):
            pair, dotted = Path(STORE.name) / f'ground-{seen}', good.copy()
            dotted[40:44, 40:44, 2] = blue
            render(pair, 'a', good, TODAY)
            render(pair, 'b', dotted, TODAY)
            got = quiet(bench.renders, quiet(bench.stack, pair)[0])[0].between
            self.assertEqual(any(np.hypot(42 - u, 42 - v) < 24 for u, v in got), seen, (blue, got))
        dark, _ = quiet(bench.renders, S)
        self.assertGreater(read(r.files[0]).mean(), read(dark.files[0]).mean())     # stops= lightens the sheet
        quiet(setattr, S, 'master', 'spoilt')                                       # and the choice outlives the session
        self.assertIn('chosen before', quiet(bench.stack, folder)[1])
        quiet(setattr, S, 'master', 'sharp')

    def test_true_is_said_of_one_file_only(self):
        said = quiet(bench.look, self.S, at=(300, 300), size=100)[1]
        self.assertIn('full-size sRGB TIFF, no output sharpening', said.splitlines()[0])
        self.assertIn('presets', said.splitlines()[0])
        # the same code at the same place, alone and as one of three: it needs its whole surroundings, in one corner
        corner = quiet(bench.field, self.S, 'corner', [(0, 700), (56, 700), (56, 899), (0, 899)], edge=0)[0]
        lifted = lambda p: p.light + p.light.mean() * .2
        for at in ([(30, 800)], [(30, 800), (300, 100), (300, 500)], [(300, 100), (300, 500), (30, 800)]):
            look, said = quiet(bench.look, lifted, at=at, size=100, inside=corner)
            self.assertIn('NOT TRUE', look.kinds[0], at)
            line = next(v for v in said.splitlines() if v.startswith('  x 30, y 800'))
            self.assertIn('NOT TRUE', line)
        said = quiet(bench.develop, lifted, inside=corner, out=Path(STORE.name) / 'corner.tiff')[1]
        self.assertIn('may have seams', said)
        # a whole that was made smaller, and a file that holds other pixels
        self.assertEqual(quiet(bench.look, self.S, size=300)[0].kinds, ['reduced, for the eye'])
        self.assertEqual(quiet(bench.look, self.S, size=900)[0].kinds, ['true'])
        for k, (end, more) in enumerate((('.tiff', {}), ('.png', {}), ('.jpg', {}), ('.tiff', {'size': 450}))):
            file = quiet(bench.develop, self.S, out=Path(STORE.name) / f'kind-{k}{end}', **more)[0].file
            kinds = quiet(bench.look, file, at=(150, 150), size=100)[0].kinds
            self.assertEqual(kinds == ['true'], k < 2, (end, more, kinds))
        import tifffile
        settled = {'version': 1}
        (Path(STORE.name) / 'p3.json').write_text(json.dumps(settled))
        p3 = Path(STORE.name) / 'p3-lying.tiff'
        subprocess.run([PROGRAM, 'develop', str(self.S.master), '--recipe', str(Path(STORE.name) / 'p3.json'), '--seed-ground-key',
                        '--color-space', 'display-p3', '--out', str(p3)], check=True, capture_output=True)
        up = Path(STORE.name) / 'p3.tiff'
        with tifffile.TiffFile(p3) as t:
            tifffile.imwrite(up, np.rot90(t.asarray(), 1), photometric='rgb', iccprofile=t.pages[0].tags['InterColorProfile'].value)
        for at, most in (((300, 640), 1.5), ((380, 420), 6)):                       # skin; and the violet mirror, whose P3 is cut off
            look, said = quiet(bench.look, [self.S, up], at=at, size=60)
            self.assertIn('Display P3', look.kinds[1])
            u, v = (np.asarray(a, np.float32) / 257 for a in look.arrays[0])
            self.assertLess(float(np.median(np.abs(u - v).max(2))), most)

    def test_a_look_as_a_preset_is_the_file_of_that_preset(self):
        image = lambda **k: {'kind': 'image', 'settings': k}
        presets = Path(STORE.name) / 'presets.json'
        presets.write_text(json.dumps({'version': 1, 'template': '{subject}', 'presets': [
            {'id': '1' * 32, 'name': 'Small', 'enabled': True, 'output': image(
                format='jpeg', color_space='srgb', hdr=False, quality=90, resize={'long_edge': 420, 'filter': 'mitchell'},
                sharpen={'amount': .5, 'radius_px': .8, 'threshold': .0})},
            {'id': '2' * 32, 'name': 'Bright', 'enabled': True, 'output': image(format='avif', color_space='rec2020', hdr=True)}]}))
        S = type(self.S)('made', self.S.entry | {'presets': str(presets)})
        out = Path(STORE.name) / 'typed.jpg'
        (Path(STORE.name) / 'typed.json').write_text('{"version": 1}')
        subprocess.run([PROGRAM, 'develop', str(S.master), '--recipe', str(Path(STORE.name) / 'typed.json'), '--seed-ground-key',
                        '--export-presets', str(presets), '--preset', 'Small', '--out', str(out)], check=True, capture_output=True)
        S.frame = dict(turn=0)                                                      # stands it upright, as the command does not
        typed = read(out)
        S.frame = None
        look, said = quiet(bench.look, S, at='whole', preset='Small')
        got = look.arrays[0][0]
        self.assertEqual(got.shape, (420, 280, 3))
        self.assertEqual(look.kinds, ['the file of the preset Small'])
        S.turn = 0                                                                  # lying, as the file that was typed
        lying = quiet(bench.look, S, at='whole', preset='Small')[0].arrays[0][0]
        S.turn = 1
        self.assertTrue(np.array_equal(lying // 257, typed))
        self.assertFalse(np.array_equal(quiet(bench.look, S, size=420)[0].arrays[0][0][:420, :280] // 257, got // 257))
        changed = json.loads(presets.read_text())                                   # its person changes the preset
        changed['presets'][0]['output']['settings']['quality'] = 40
        presets.write_text(json.dumps(changed))
        S = type(self.S)('made', self.S.entry | {'presets': str(presets)})
        now = quiet(bench.look, S, at='whole', preset='Small')[0].arrays[0][0]
        self.assertFalse(np.array_equal(now, got))
        near, said = quiet(bench.look, [S], at=(300, 250), size=60, preset='Small')   # a place by the master's address: a glint
        a = near.arrays[0][0].astype(int).sum(2)
        j, i = np.unravel_index(np.argmax(cv2.GaussianBlur(a.astype(np.float32), (0, 0), 1)), a.shape)
        self.assertLessEqual(max(abs(i - 30), abs(j - 30)), 1)
        with self.assertRaisesRegex(ValueError, 'bright screen'):
            bench.look(S, preset='Bright')
        with self.assertRaisesRegex(LookupError, 'Small'):
            bench.look(S, preset='Web')
        source = (Path(__file__).resolve().parents[1] / 'crates/strehl-ui/src/export-presets.rs')
        if source.is_file():                                                        # Strehl's own starting ones, as they stand there
            text = source.read_text('utf-8')
            from bench.develop import STARTING
            web = next(p for p in STARTING['presets'] if p['name'] == 'Web')['output']['settings']
            self.assertIn(f'long_edge: {web["resize"]["long_edge"]},', text)
            self.assertIn(f'quality: {web["quality"]},', text)
            self.assertEqual([p['name'] for p in STARTING['presets']], ['Web', 'HDR', 'Print'])

    def test_dim_skin_gone_black_is_said(self):
        for at in ((300, 640), None):
            self.assertNotIn('DIM', quiet(bench.look, self.S, at=at)[1])

        def eaten(p):                                                               # what a key does to a dim wing
            a, (x, y) = p.light.copy(), p.at
            a[max(0, 600 - y):max(0, 700 - y), max(0, 260 - x):max(0, 360 - x)] = 0
            return a
        dim = {'exposure': -4}
        shown = bench.develop(self.S, dim).whole()[600:700, 260:360].max(2) / 257
        self.assertGreater((shown >= 8).mean(), .9)
        self.assertLess(np.median(shown), 32)                                       # no line spoke of that light before
        self.assertNotIn('DIM', quiet(bench.look, bench.develop(self.S, dim))[1])
        eaten = bench.develop(eaten, dim)
        for at in ((300, 640), None):
            said = quiet(bench.look, eaten, at=at)[1]
            self.assertNotIn('BLACK WHERE', said)
            self.assertIn('DIM LIGHT GONE BLACK', said)
            x, y = (int(v) for v in re.search(r'the largest at x (\d+), y (\d+)', said).groups())
            self.assertTrue(240 < x < 380 and 580 < y < 720, (x, y))
        said = quiet(bench.develop, eaten, out=Path(STORE.name) / 'eaten.tiff')[1]
        self.assertIn('DIM LIGHT GONE BLACK', said)
        self.assertNotIn('DIM', quiet(bench.develop, self.S, out=Path(STORE.name) / 'not-eaten.tiff')[1])
        settled = self._settled(self.S)                                             # and the key itself, with no code at all
        settled['backdrop']['threshold'] *= 400
        key = bench.develop(self.S, dim | {'backdrop': settled['backdrop'], 'ground_key_seeded': True})
        self.assertIn('DIM LIGHT GONE BLACK', quiet(bench.look, key)[1])
        # What the count divides by, reckoned here a second time: the animal's lit pixels, and the ground takes no part
        from bench.look import _animal
        quiet(bench.field, self.S, 'subject', [(0, 560), (600, 560), (600, 900), (0, 900)], edge=0)
        self.addCleanup(self.S.remember, masks={})
        animal = np.asarray(_animal(self.S)) > .5
        step = round(900 / animal.shape[0])
        on = np.pad(animal.repeat(step, 0).repeat(step, 1), ((0, 8), (0, 8)), 'edge')[:900, :600]
        bare = bench.develop(self.S, dim | {'ground': 'as shot'}).whole().max(2) >= 8 * 257
        gone = bare & (eaten.whole().max(2) <= 2 * 257 + 128)
        self.assertGreater((bare & ~on).sum(), .2 * (bare & on).sum())
        said = quiet(bench.look, eaten)[1]
        share, frame = (float(v) for v in re.search(
            r"DIM LIGHT GONE BLACK: ([\d.]+) % of the animal's lit pixels, .* the animal is (\d+) % of the frame", said).groups())
        self.assertAlmostEqual(share, 100 * (gone & on).sum() / (bare & on).sum(), delta=.3)
        self.assertAlmostEqual(frame, 100 * on.mean(), delta=1)

    @staticmethod
    def shell():
        """The drawn animal by its geometry, and nothing of the bench's: the shell of small.py and its hair."""
        y, x = np.mgrid[0:900, 0:600]
        return (np.hypot((x - 300) / 215, (y - 450) / 380) < 1) | (np.abs((x - 90) + .3 * (y - 300)) < 1.6) & (np.abs(y - 300) < 90)

    def share(self, said):
        found = re.search(r"DIM LIGHT GONE BLACK: ([\d.]+) % of the animal's lit pixels.*? the animal is (\d+) % of the frame", said)
        return found and tuple(float(v) for v in found.groups())

    def test_black_ground_is_not_counted_as_animal(self):
        """The example of develop's page: the key takes 280,000 lit pixels of ground, and none of the shell."""
        bright = bench.develop(self.S, {'exposure': .7})
        lit = bench.develop(self.S, {'exposure': .7, 'ground': 'as shot'}).whole().max(2) >= 8 * 257
        gone = lit & (bright.whole().max(2) <= 2 * 257 + 128)
        self.assertGreater(gone.sum(), 200000)
        self.assertEqual((gone & self.shell()).sum(), 0)
        said = quiet(bench.look, bright)[1]
        self.assertNotIn('DIM LIGHT', said)
        self.assertIn('Ground that was lit went black', said)

    def test_a_planted_share_is_the_share_that_is_said(self):
        """100 x 100 px of the shell gone black, against the drawn shell; whole, cut by its frame, and without a ground."""
        def eaten(p):
            a, (x, y) = p.light.copy(), p.at
            a[max(0, 600 - y):max(0, 700 - y), max(0, 260 - x):max(0, 360 - x)] = 0
            return a
        cut = small.write(Path(STORE.name) / 'cut' / 'master.tiff', small.light()[:, 200:])
        for S, shell in ((self.S, self.shell()), (quiet(bench.stack, cut)[0], self.shell()[:, 200:])):
            with self.subTest(S.name):
                S.turn = 1
                f = eaten if S is self.S else (lambda p: eaten(type('P', (), dict(light=p.light, at=(p.at[0] + 200, p.at[1])))))
                quiet(bench.stack, 'made' if S is self.S else cut)
                p = bench.develop(f, {'exposure': .7}, like=S)
                lit = bench.develop(S, {'exposure': .7, 'ground': 'as shot'}).whole().max(2) >= 8 * 257
                gone = lit & (p.whole().max(2) <= 2 * 257 + 128)
                truth = 100 * (gone & shell).sum() / (lit & shell).sum()
                self.assertGreater(truth, 3)
                said = quiet(bench.look, p)[1]
                self.assertIsNotNone(self.share(said), said)
                self.assertAlmostEqual(self.share(said)[0], truth, delta=.1)
                self.assertAlmostEqual(self.share(said)[1], 100 * shell.mean(), delta=1)
                self.assertEqual('The frame cuts the animal' in said, S is not self.S, said)

    def test_no_share_where_the_outline_cannot_be_trusted(self):
        quiet(bench.stack, self.pale.master)
        def eaten(p):
            a, (x, y) = p.light.copy(), p.at
            a[max(0, 600 - y):max(0, 700 - y), max(0, 260 - x):max(0, 360 - x)] = 0
            return a
        said = quiet(bench.look, bench.develop(eaten, like=self.pale))[1]
        self.assertIn('DIM LIGHT GONE BLACK: lit pixels', said)
        self.assertIn('Strehl found no ground here', said)
        self.assertNotRegex(said, r"% of the animal's|% of the frame")
        # two ways to draw the outline, two answers: ground in an open gap that went black
        from bench.look import _dark_words, PLACE
        n = PLACE ** 2
        maps = [np.array([[v]]) for v in (n * 9, n // 2, 0, n * 10, n * 2)]
        S = self.S
        half = np.pad(np.ones((8, 8), np.float32), 4)
        said = ' '.join(_dark_words(np.ones((1, 1)), np.ones((1, 1)), maps, (0, 0), bench.develop(S), (half, half, '')))
        self.assertIn('two ways to draw it give two answers', said)
        self.assertNotIn('% of the frame', said)
        maps[4] = np.array([[n // 2 + 9]])
        self.assertIn("% of the animal's lit pixels", ' '.join(
            _dark_words(np.ones((1, 1)), np.ones((1, 1)), maps, (0, 0), bench.develop(S), (half, half, ''))))

    def test_a_place_under_a_slanted_frame_is_not_called_true(self):
        """The file is smoothed by such a turn; a quarter turn only stands it otherwise."""
        quiet(bench.develop, lambda p: p.light, name='kept')
        for turn, true in ((0, True), (90, True), (1.5, False)):
            self.S.frame = dict(turn=turn)
            for what in (self.S, 'kept'):
                look, said = quiet(bench.look, what, at=(300, 450), size=50)
                self.assertEqual(look.kinds == ['true'], true, (turn, what))
                self.assertEqual('NOT TRUE of the file, which the turn of 1.5 degrees smooths' in said, not true)
        file = quiet(bench.develop, self.S, out=Path(STORE.name) / 'slanted.tiff')[0].file      # the file itself is
        self.assertEqual(quiet(bench.look, file, at=(300, 450), size=50)[0].kinds, ['true'])

    def test_the_hunt_refuses_what_it_would_not_do(self):
        for given in (dict(size=300), dict(stops=3), dict(outside=np.ones((900, 600), np.float32)), dict(blind=True),
                      dict(quick=True), dict(as_='height')):
            with self.assertRaisesRegex(TypeError, f'has no {next(iter(given))}='):
                bench.look(self.S, at='all', **given)

    def test_no_file_goes_beside_any_master(self):
        other = small.write(Path(STORE.name) / 'other beetle' / 'final.tiff', small.light())
        before = sorted(other.parent.iterdir())
        for end in ('jpg', 'tiff'):
            with self.assertRaisesRegex(ValueError, 'beside a master'):
                bench.develop(self.S, out=other.parent / f'mine.{end}')
        self.assertEqual(sorted(other.parent.iterdir()), before)
        free = Path(STORE.name) / 'pictures of mine'
        quiet(bench.develop, self.S, out=free / 'a.tiff')                           # a picture there is no master
        quiet(bench.develop, self.S, out=free / 'b.tiff')

    def test_two_masters_of_one_name_share_nothing(self):
        one, two = (small.write(Path(STORE.name) / n / 'same.tiff', small.light() * np.float32(k)) for n, k in (('one', 1), ('two', 1.1)))
        A = quiet(bench.stack, one)[0]
        A.frame = dict(crop=(60, 60, 200, 200))
        quiet(bench.field, A, 'claw', [(150, 400), (210, 400), (210, 460)])
        file = quiet(bench.develop, A, out=Path(STORE.name) / 'of-one.jpg')[0].file
        B = quiet(bench.stack, two)[0]
        self.assertNotEqual(A.folder, B.folder)
        self.assertEqual((B.frame, B.state), (None, {}))
        with self.assertRaises(LookupError):
            B.where(file, 1, 1)
        again = quiet(bench.stack, one.parent / '..' / 'one' / 'same.tiff')[0]                         # the same file by another way
        self.assertEqual((again.folder, again.frame.crop), (A.folder, (60, 60, 200, 200)))

    def test_a_new_master_under_the_old_name_is_a_new_picture(self):
        file = small.write(Path(STORE.name) / 'again' / 'master.tiff', small.light())
        S, _ = quiet(bench.stack, file)
        one = quiet(bench.look, S, at=(300, 250), size=100)[0].arrays[0][0]
        key = bench.develop(S).key
        small.write(file, small.light(soft=True))
        S, _ = quiet(bench.stack, file)
        two = quiet(bench.look, S, at=(300, 250), size=100)[0].arrays[0][0]
        self.assertNotEqual(key, bench.develop(S).key)
        self.assertFalse(np.array_equal(one, two))

    def test_a_place_read_off_a_reduced_file(self):
        self.S.frame = dict(crop=(100, 100, 400, 600), margin=0)
        file = quiet(bench.develop, self.S, out=Path(STORE.name) / 'reduced.png', size=300)[0].file
        a = read(file).astype(np.float32).sum(2)
        self.assertEqual(a.shape, (300, 200))
        part = cv2.GaussianBlur(a, (0, 0), 1)[60:90, 85:115]                        # round the glint at 300, 250
        j, i = np.unravel_index(np.argmax(part), part.shape)
        x, y = self.S.where(file, i + 85, j + 60)
        self.assertLessEqual(max(abs(x - 300), abs(y - 250)), 3)
        self.S.frame = None                                                         # the file keeps its own frame
        self.assertEqual(self.S.where(file, i + 85, j + 60), (x, y))

    def test_the_hunt(self):
        before = quiet(bench.develop, self.S, out=Path(STORE.name) / 'before.tiff')[0].file
        h, _ = quiet(bench.look, self.S, at='all', plant=24)
        after = quiet(bench.develop, self.S, out=Path(STORE.name) / 'after.tiff')[0].file
        self.assertEqual(before.read_bytes(), after.read_bytes())
        s, said = quiet(h.score, [])
        self.assertEqual((s.found, s.planted, len(s.missed)), (0, 24, 24))
        true = [(f['x'], f['y'], 'x') for f in hunting.key_for_checks(h)['faults']]
        again = quiet(bench.stack, 'made')[0].hunts[-1]                             # as another process opens it
        s, said = quiet(again.score, true)
        self.assertEqual(s.found, 24)
        self.assertIn('known', said)
        self.assertEqual(quiet(h.score, [true[0]] * 24)[0].found, 1)                # one fault counts once
        view = read(h.files[0])[26:, 26:]
        lifted = hunting._curve(4 * hunting._light(read(before)) / (1 + 3 * hunting._light(read(before)))) * 255
        for x, y, _ in true:                                                        # and they are in the view
            self.assertGreater(np.abs(view.astype(float) - lifted)[max(0, y - 60):y + 60, max(0, x - 60):x + 60].max(), 2)

    def test_the_hunt_teaches(self):
        h, _ = quiet(bench.look, self.S, at='all', plant=24)
        faults = hunting.key_for_checks(h)['faults']
        for f in faults[:6]:                                                        # beside a fault is not on it
            s, _ = quiet(h.score, [(f['x'] + dx, f['y'] + dy) for dx, dy in ((260, 0), (-260, 0), (0, 260), (0, -260))])
            self.assertNotIn((f['x'], f['y']), [q['at'] for q in s.hits])
        big = hunting.plant(np.array(bench.develop(self.S).whole()), 3, {'wide': lambda a, s, rng: (a * .5, 900)}, 1)
        self.assertLessEqual(max(hunting.reach(f) for f in big), 120)               # nor does a kind that calls itself huge
        true = [(f['x'], f['y'], f'call {i}') for i, f in enumerate(faults)]
        s, said = quiet(h.score, true[:9] + [(x, 40 + y, 'mine') for x in range(20, 600, 40) for y in range(0, 60, 10)])
        self.assertEqual(s.found, len(s.hits))
        self.assertIn('call 3', said)                                               # which calls hit
        self.assertRegex(said.splitlines()[0], r'found \d+ of 24 .*strong ones \d of 8.*at random .* \d')
        drawn = sum(int(n) for n in re.findall(r'(\d+) drawn', said))
        self.assertEqual(drawn, len(s.unexplained))
        self.assertGreater(len(s.unexplained), 48)                                  # more than one sheet holds
        self.assertTrue(all(f.is_file() for f in s.files))
        self.assertIn('thrown, not seen', quiet(h.score, [(x, y) for x in range(0, 600, 30) for y in range(0, 900, 30)])[1])
        # the clean piece beside each miss: the left half is the copy, the right one the file
        s, _ = quiet(h.score, [])
        sheet = read(s.files[0]).astype(int)
        m, at = s.missed[0], hunting.HALF
        a, b = sheet[:2 * at, :2 * at], sheet[:2 * at, 2 * at + 4:4 * at + 4]
        self.assertGreater(np.abs(a - b).max(), 2)
        file = read(quiet(bench.develop, self.S, out=Path(STORE.name) / 'clean.tiff')[0].file)
        x, y = m['at']
        if at <= x < 600 - at and at <= y < 900 - at:
            light = hunting._light(file[y - at:y + at, x - at:x + at])
            self.assertLessEqual(np.abs(np.round(hunting._curve(4 * light / (1 + 3 * light)) * 255) - b).max(), 1)
        near, _ = quiet(h.enlarge, [m['at']], zoom=4)
        big = read(near.files[0])
        self.assertTrue(np.array_equal(big[40:44, 40:44], np.broadcast_to(big[40:41, 40:41], (4, 4, 3))) or
                        np.array_equal(big[26:30, 26:30], np.broadcast_to(big[26:27, 26:27], (4, 4, 3))))
        twice, _ = quiet(bench.look, self.S, at='all', zoom=2)
        view = read(twice.files[0])[26:, 26:]
        self.assertTrue(np.array_equal(view[::2, ::2], view[1::2, 1::2]))
        self.assertTrue(np.array_equal(view[::2, ::2], read(quiet(bench.look, self.S, at='all')[0].files[0])[26:, 26:][:600, :600]))
        for name in hunting.KINDS:                                                  # words that say what to look for
            self.assertGreaterEqual(len(name.split()), 5, name)

    def test_what_an_answer_means(self):
        pictures = [{'letter': 'A', 'name': 'plain'}, {'letter': 'B', 'name': 'bright'}, {'letter': 'C', 'name': 'darker'}]
        meant = lambda t: (sys.modules['bench.offer']._meant(t, pictures, False) or {}).get('letter')
        for text, letter in {'B': 'B', 'b': 'B', 'b.': 'B', 'B!!': 'B', '(B)': 'B', '"B"': 'B', ' a ': 'A', 'bright': 'B',
                             'Darker.': 'C'}.items():
            self.assertEqual(meant(text), letter, text)
        for text in ('B is the one I like least', 'B but honestly none', 'B with regret, no', 'B is better than nothing but no',
                     'I would take B if it were darker', 'B is awful', 'not B', 'B?', 'A or B', 'A B', 'B, no, wait',
                     'A bright picture is what I want', 'I like B', 'B, but not so dark', 'the bright one', 'D', '...', '?'):
            self.assertIsNone(meant(text), text)
        self.assertIsNone(sys.modules['bench.offer']._meant('bright', pictures, True))      # blind: no name may be known
        quiet(bench.develop, self.S, {'exposure': .5}, name='bright')
        row, _ = quiet(bench.offer, self.S, ['plain', 'bright'], ask='Which?')
        _, said = quiet(row.read, 'B is the one I like least')
        self.assertIn('the offer stays open', said)
        self.assertEqual((row.chosen, row.answers[-1]['words']), (None, 'B is the one I like least'))
        quiet(row.read, 'B')
        self.assertEqual(row.chosen, 'bright')

    def test_who_typed_an_answer(self):
        quiet(bench.develop, self.S, {'exposure': .5}, name='bright')
        row, _ = quiet(bench.offer, self.S, ['plain', 'bright'], ask='Which?')
        _, said = quiet(row.read, 'B')
        self.assertIn('typed by the one who asked', said)
        other, _ = quiet(bench.stack, 'made', author='somebody else')
        _, said = quiet(quiet(bench.asks, other)[0][-1].read, 'A')
        self.assertEqual(said.count('typed by the one who asked'), 1)
        self.assertIn('typed by somebody else', said)
        code = textwrap.dedent('''\
            import sys
            sys.path.insert(0, sys.argv[1])
            from bench import *
            row = asks(stack('made'))[-1]
            row.read(chr(0x1F41E) + ' B ' + chr(0x4E2D) + chr(0x0416))
            print(asks(stack('made'))[-1]); print('through')''')
        env = {k: v for k, v in os.environ.items() if k not in ('PYTHONUTF8',)} | {'PYTHONIOENCODING': 'cp1252', 'PYTHONUTF8': '0'}
        run = subprocess.run([sys.executable, '-c', code, str(Path(__file__).parent)], capture_output=True, env=env)
        self.assertEqual((run.returncode, run.stdout.decode('cp1252').split()[-1]), (0, 'through'), run.stderr.decode('utf-8', 'replace')[-400:])
        self.assertTrue(row.answers[-1]['words'].startswith(chr(0x1F41E)))           # on disk it is whole

    def test_the_answer_is_on_disk(self):
        quiet(bench.develop, self.S, {'exposure': .5}, name='bright')
        row, _ = quiet(bench.offer, self.S, ['bright', darker], ask='Which one?')
        self.assertEqual([f.name for f in row.files], ['A-plain.jpg', 'B-bright.jpg', 'C-darker.jpg'])
        words = 'C, "wärmer", but not\nso dark'
        _, said = quiet(row.read, words, by='Ada')                                  # words are kept, and choose nothing
        self.assertIn('stays open', said)
        self.assertIsNone(row.chosen)
        quiet(row.read, 'C', by='Ada')
        code = textwrap.dedent('''
            import json, sys
            sys.path.insert(0, sys.argv[1])
            from bench import *
            row = asks(stack('made'))[-1]
            print(); print(json.dumps([row.question, row.answers, row.chosen]))''')

        def elsewhere():
            p = subprocess.run([sys.executable, '-c', code, str(Path(__file__).parent)], capture_output=True, check=True)
            return json.loads(p.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])
        question, answers, chosen = elsewhere()
        self.assertEqual((question, answers[0]['words'], answers[0]['by'], chosen), ('Which one?', words, 'Ada', 'darker'))
        for text in ('neither of them', 'A or B', 'A bit too dark', 'not B'):
            _, said = quiet(row.read, text)
            self.assertIn('stays open', said)
        question, answers, chosen = elsewhere()
        self.assertEqual((len(answers), answers[0]['words'], answers[1]['words'], chosen), (6, words, 'C', None))

    def test_a_blind_offer_tells_nothing_before_it_is_answered(self):
        row, said = quiet(bench.offer, self.S, [bench.develop(self.S, {'shadows': 40}, name='soft')], ask='Which?', blind=True)
        everything = (row.folder / 'choice.json').read_text() + said + ''.join(f.name for f in row.files)
        self.assertNotIn('soft', everything)
        self.assertNotIn('plain,', everything)
        _, said = quiet(row.read, 'The left one is nice, but darker')               # chooses nothing: still blind
        self.assertIsNone(row.chosen)
        everything = (row.folder / 'choice.json').read_text() + said + quiet(bench.asks, self.S)[1]
        self.assertNotIn('plain, master', repr(row) + said)
        self.assertNotIn('"name"', everything)
        self.assertIn('no name until an answer chooses', said)
        _, said = quiet(row.read, 'B')
        self.assertIn(row.chosen, ('plain', 'soft'))
        self.assertIn('soft', said)

    def test_a_place_that_is_not_there_is_refused(self):
        with self.assertRaisesRegex(LookupError, 'row and a column'):
            bench.look(self.S, at=(800, 300))
        with self.assertRaisesRegex(ValueError, 'shows nothing'):
            self.S.frame = dict(crop=(700, 0, 10, 10))
        with self.assertRaisesRegex(TypeError, 'no setting'):
            bench.develop(self.S, {'brightness': 3})
        with self.assertRaisesRegex(ValueError, 'gave'):
            quiet(bench.look, lambda p: p.light[8:-8], at=(300, 300))

    def test_masks(self):
        a, _ = quiet(bench.field, self.S, 'a', [(100, 100), (300, 100), (300, 300), (100, 300)], edge=0)
        b, _ = quiet(bench.field, self.S, 'b', [(200, 100), (300, 100), (300, 300), (200, 300)], edge=0)
        c = a - b
        self.assertAlmostEqual(float(c.sum()) * c.step ** 2, 20000, delta=600)
        self.assertEqual((float(c[200, 150]), float(c[200, 250])), (1, 0))
        look, _ = quiet(bench.look, lambda p: p.light * 0, at=(200, 200), size=80, inside=c)
        got, plain = look.arrays[0][0], quiet(bench.look, self.S, at=(200, 200), size=80)[0].arrays[0][0]
        self.assertTrue(np.array_equal(got[:, 45:], plain[:, 45:]))
        self.assertEqual(got[:, :35].max(), 0)
        with self.assertRaisesRegex(LookupError, 'window'):
            bench.field(self.S, 'winner')


class Stops(unittest.TestCase):
    """A run that is stopped, or that ends, ends with all that it started: else a program works on without a turn."""

    # It writes its number and its birth: Windows gives the number of a program that has ended to another one, within seconds if many start.
    LAST = "import os, sys, time, psutil; p = psutil.Process(); open(sys.argv[1] + '.part', 'w').write(f'{p.pid} {p.create_time()!r}'); " \
           "os.replace(sys.argv[1] + '.part', sys.argv[1]); time.sleep(3600)"
    # Started by a program that has ended: its parent's number leads nowhere, as with what Git Bash starts.
    LOST = f'import subprocess, sys; subprocess.Popen([sys.executable, "-c", {LAST!r}, sys.argv[1]])'

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix='stops-', dir=STORE.name))
        self.told = self.folder / 'child'
        self.addCleanup(self.end)

    def end(self):
        for p in self.living():
            p.kill()

    def living(self):
        """The child, if it lives and is the one that wrote the file."""
        if not self.told.exists():
            return []
        number, born = self.told.read_text().split()
        try:
            p = psutil.Process(int(number))
            ours = p.create_time() == float(born) and p.is_running()
            return [p] if ours and p.status() != 'terminated' else []
        except psutil.NoSuchProcess:
            return []

    def program(self, first, wait):
        """A program that starts `first`, which leads to the child, and then waits `wait`: for ever, or until it lives."""
        until = 'time.sleep(3600)' if wait == 'for ever' else 'exec("while not os.path.exists(sys.argv[1]): time.sleep(.05)")'
        code = f'import os, subprocess, sys, time; subprocess.Popen([sys.executable, "-c", {first!r}, sys.argv[1]]); {until}'
        return [sys.executable, '-c', code, str(self.told)]

    def runs(self):
        from bench import render
        yield 'pace', pace, lambda c: pace.run(c, dict(os.environ), self.folder / 'log')
        yield 'render', render, lambda c: render.watched(c, dict(os.environ), self.folder / 'log')
        yield 'fold', None, lambda c: bench._run(c, dict(os.environ), self.folder / 'log')

    def each(self, wait):
        for name, module, run in self.runs():
            if not module and wait == 'for ever':
                continue                            # nothing stops the program of a window or a fold for memory
            for how, first in (('its child', self.LAST), ("a dead program's child", self.LOST)):
                with self.subTest(name, how=how):
                    self.told.unlink(missing_ok=True)
                    # Memory runs short in the moment that the child lives.
                    short = lambda: 0. if wait == 'for ever' and self.told.exists() else 99.
                    with mock.patch.object(module or pace, 'available', short):
                        try:
                            said = run(self.program(first, wait))
                            said = said['stopped'] if isinstance(said, dict) else ''
                        except RuntimeError as e:
                            said = str(e)
                    self.assertEqual('stopped' in said, wait == 'for ever', said)
                    self.assertTrue(self.told.exists())
                    # It would live for an hour; Windows may show a program that has ended for a moment more.
                    end = time.time() + 600
                    while self.living() and time.time() < end:
                        time.sleep(.05)
                    self.assertEqual(self.living(), [])

    def test_a_stranger_with_the_number_of_the_child_is_not_the_child(self):
        """A probe that knows the number alone takes any program for the child that was born in time to have it, and ends that one too."""
        theirs = self.folder / 'theirs'
        for at in (self.told, theirs):                                          # two of them, the second born later
            p = subprocess.Popen([sys.executable, '-c', self.LAST, str(at)])
            self.addCleanup(lambda p=p: (p.kill(), p.wait()))
            while not at.exists():
                time.sleep(.02)
            if at == self.told:
                self.assertEqual([q.pid for q in self.living()], [p.pid])       # one that lives is seen
                p.kill()
                p.wait()
                self.assertEqual(self.living(), [])

        class Other(psutil.Process):
            def __init__(self, _=None):
                super().__init__(p.pid)
        with mock.patch.object(psutil, 'Process', Other):                       # and now its number leads to the other one
            self.assertEqual(self.living(), [])
            self.end()
        time.sleep(.1)
        self.assertIsNone(p.poll())

    def test_a_stop_ends_what_the_program_started(self):
        self.each('for ever')

    def test_a_program_that_ends_leaves_nothing_behind(self):
        self.each('until the child lives')


class Clock:
    """The time of a module, planted: a second is over when the module has slept it, and not before, however slow the PC is. `at` holds what
    happens when: {seconds since the start: a call}. After `until` seconds the sleeper is stopped by Ctrl+C."""

    def __init__(self, until=float('inf'), at=()):
        self.began = self.now = time.time()
        self.end, self.at = until, dict(at)

    def __getattr__(self, name):
        return getattr(time, name)

    def time(self):
        return self.now

    monotonic = time

    def gmtime(self, *given):
        return time.gmtime(*given or (self.now,))

    def since(self):
        return self.now - self.began

    def sleep(self, s):
        time.sleep(s if s < 1 else .001)            # a file that Windows keeps back for a moment does come free
        self.now += s
        for when in sorted(self.at):
            if when <= self.since():
                self.at.pop(when)()
        if self.since() > self.end:
            raise KeyboardInterrupt


class Written(unittest.TestCase):
    def test_many_who_write_one_file_at_once(self):
        from bench import photograph as ph
        slow = mock.Mock(wraps=time, sleep=lambda s: time.sleep(10 * s))            # a hundred tries, of a thread that may stand still for long
        with tempfile.TemporaryDirectory(dir=STORE.name) as t, mock.patch.object(pace.closed, 'time', slow):
            file, gate, wrong = Path(t, 'last.json'), threading.Barrier(8), []
            ph.write(file, 0)

            def caller(k):
                gate.wait()
                try:
                    for n in range(40):
                        ph.write(file, 1000 * k + n)
                        ph.read(file)
                except OSError as error:
                    wrong.append(error)
            callers = [threading.Thread(target=caller, args=(k,)) for k in range(8)]
            [c.start() for c in callers]
            [c.join() for c in callers]
            self.assertEqual(wrong, [])
            self.assertEqual((ph.read(file) % 1000, [p.name for p in Path(t).iterdir()]), (39, ['last.json']))

    def test_a_file_that_somebody_holds_for_a_moment(self):
        from bench import photograph as ph
        with tempfile.TemporaryDirectory(dir=STORE.name) as t:
            file = Path(t, 'last.json')
            ph.write(file, 1)
            reads = open(file)
            with mock.patch.object(pace.closed, 'time', Clock(at={1.5: reads.close})):
                ph.write(file, 2)
            self.assertTrue(reads.closed or os.name != 'nt')
            reads.close()
            self.assertEqual(ph.read(file), 2)


class Inside(unittest.TestCase):
    def test_a_function_with_a_function_inside_it_is_read(self):
        from bench import place
        level = 3

        def outer(p):
            def inner():
                return level
            return p * sum(inner() for _ in range(2)) * (lambda k: k * len(np.shape(p)))(1)
        self.assertIn('len', place._names(outer.__code__))
        self.assertEqual(place.identity(outer), place.identity(outer))
        self.assertEqual(place._asked([outer, None]), [])


class KeptPicture(unittest.TestCase):
    def test_why_a_kept_picture_no_longer_fits(self):
        kept = object.__new__(sys.modules['bench.develop'].Kept)
        kept.name, kept.turned, kept.wide, kept.high = 'lacquer', 1, 100, 80
        kept.S = mock.Mock(turn=1, size=(120, 80))
        with self.assertRaisesRegex(ValueError, 'lacquer is 100 x 80 pixels, and the photograph is 120 x 80: it was made of a master'):
            kept._stands()
        kept.S = mock.Mock(turn=0, size=(80, 100))
        with self.assertRaisesRegex(ValueError, 'stood another way up, S.turn = 1, and now it is 0'):
            kept._stands()
        kept.S = mock.Mock(turn=1, size=(100, 80))
        kept._stands()

    def test_the_settings_of_a_picture_that_code_made(self):
        develop, layers = sys.modules['bench.develop'], [{'id': 3, 'marks': ['lifted'], 'curve': 'before'}]
        with tempfile.TemporaryDirectory(dir=STORE.name) as t:
            whole = Path(t, 'pictures', 'k', 'whole.tiff')
            whole.parent.mkdir(parents=True)
            develop._tiff(whole, np.full((30, 40, 3), 900, np.uint16), None)
            for some in ({}, {'layers': layers}):
                S = mock.Mock(folder=Path(t), size=(40, 30), turn=0, spec=['folder', 'size', 'turn', 'state', 'name', 'frame'])
                S.state = {'pictures': {'lacquer': {'code': True, 'key': 'k', 'said': 'own code', 'settings': {'version': 1} | some}}}
                kept = develop.named(S, 'lacquer')
                self.assertEqual(kept.settings, {'version': 1} | some)
                if some:
                    with self.assertRaisesRegex(ValueError, 'the layers are in the pixels of lacquer'):
                        develop.develop(S, version='lacquer', layers=False)
                else:
                    self.assertIsInstance(develop.develop(S, version='lacquer', layers=False), develop.Kept)
                del kept                            # its file is open while it lives


class Turns(unittest.TestCase):
    """The PC's queue: a program that was killed must not stop everybody, and no living one may lose its turn."""

    CHILD = textwrap.dedent('''\
        import sys, time
        sys.path.insert(0, sys.argv[1])
        from bench import pace
        pace.SAY_S = 1
        with pace.held(sys.argv[2], need=0):
            print('held', flush=True)
            time.sleep(3600)''')

    def setUp(self):
        self.locks = Path(tempfile.mkdtemp(prefix='locks-', dir=STORE.name))
        self.queue, self.lock = self.locks / 'queue', self.locks / 'gpu.lock'
        self.queue.mkdir()
        self.kids = []
        self.addCleanup(self.end)

    def end(self):
        for p in self.kids:
            p.kill()
            p.wait()
            for f in (p.stdin, p.stdout):
                if f:
                    f.close()

    def start(self, lane, code=CHILD):
        env = os.environ | {'BENCH_LOCKS': str(self.locks), 'BENCH_LANE': lane, 'BENCH_HOME': str(self.locks)}
        p = subprocess.Popen([sys.executable, '-c', code, str(Path(__file__).parent), 'a test'], env=env,
                             stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        p.said = []
        p.reader = threading.Thread(target=lambda: p.said.extend(iter(p.stdout.readline, '')), daemon=True)
        p.reader.start()
        self.kids.append(p)
        return p

    def until(self, f, seconds=600):            # no rule: what has not come by then never will
        end = time.time() + seconds
        while time.time() < end:
            if f():
                return True
            time.sleep(.05)
        return False

    def names(self, lane=''):
        return sorted(p.name for p in self.queue.glob('*.txt') if lane in p.name)

    def by_hand(self, name, text='a render\n'):
        (self.queue / f'20000101T000000Z-{name}.txt').write_text(text)
        return f'20000101T000000Z-{name}.txt'

    def dead(self):
        child = subprocess.Popen([sys.executable, '-c', ''])
        child.wait()
        return child.pid

    def test_a_living_git_bash_script_is_never_removed(self):
        git = shutil.which('git')
        bash = next((q for p in (Path(git).parents if git else ()) if (q := p / 'bin/bash.exe').is_file()), None)
        if not bash:
            self.skipTest('no Git Bash here')
        scripts = [subprocess.Popen([bash, '-c', 'echo $$; read x'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
                   for _ in range(16)]
        self.kids += scripts
        numbers = [p.stdout.readline().strip() for p in scripts]
        mine = [self.by_hand(f'lane-by-hand-{n}') for n in numbers]
        self.assertEqual(len(set(mine)), 16)
        waits = self.start('waits')
        self.assertTrue(self.until(lambda: 'waiting' in ''.join(waits.said)))
        time.sleep(3)
        self.assertEqual([n for n in mine if n not in self.names()], [])            # 16 of 16
        self.assertEqual([n for n in mine if n not in ''.join(waits.said)], [])     # each is named to the one who waits
        self.assertNotIn('held\n', waits.said)
        for n in mine:
            pace.away(self.queue / n)                                               # their owners take them away
        self.assertTrue(self.until(lambda: 'held\n' in waits.said))

    def test_a_lane_whose_name_ends_in_digits(self):
        mine = [self.by_hand(n) for n in ('qf-review-1224', 'fixes-2028', 'fix-3', f'lane-{self.dead()}')]
        half = self.by_hand('cut', f'x y\nborn {self.dead()} 17')                  # not a whole line: it proves nothing
        waits = self.start('fixes-2028')
        self.assertTrue(self.until(lambda: 'waiting' in ''.join(waits.said)))
        time.sleep(2)
        self.assertEqual([n for n in (*mine, half) if n not in self.names() or n not in ''.join(waits.said)], [])
        for n in (*mine, half):
            pace.away(self.queue / n)
        self.assertTrue(self.until(lambda: 'held\n' in waits.said))

    def test_a_robbed_waiter_comes_back(self):
        holds = self.start('holds')
        self.assertTrue(self.until(lambda: 'held\n' in holds.said))
        waits = self.start('waits')
        self.assertTrue(self.until(lambda: self.names('waits')))
        old = self.names('waits')[0]
        time.sleep(1.1)                                                             # a ticket's name counts in seconds
        pace.away(self.queue / old)
        self.assertTrue(self.until(lambda: self.names('waits')))
        self.assertNotEqual(self.names('waits'), [old])
        self.assertTrue(self.until(lambda: f'{old}, the ticket of this job, was taken away' in ''.join(waits.said)))
        self.assertNotIn('held\n', waits.said)
        holds.kill()
        holds.wait()
        (self.lock / 'owner.txt').unlink()                                          # a dead holder's lock is given back by hand
        self.lock.rmdir()
        self.assertTrue(self.until(lambda: 'held\n' in waits.said))

    def test_a_number_that_was_given_out_again(self):
        import psutil
        from bench import pace
        now = psutil.Process().create_time()
        self.assertRegex(pace.born(), rf'^born {os.getpid()} \d+\.\d+$')
        for text, dead in ((f'x\n{pace.born()}\n', False), (f'x\nborn {os.getpid()} {now - 60!r}\n', True),
                           (f'x\nborn {self.dead()} {now!r}\n', True), ('x\n', False), ('', False),
                           (f'x\nborn {now}\n', False), (f'x\nborn {self.dead()}\n', False)):
            name = self.by_hand(f'lane-{os.getpid()}', text)
            self.assertEqual(pace.gone(self.queue / name), dead, text)
        self.by_hand(f'lane-{os.getpid()}', f'x\nborn {os.getpid()} {now - 60!r}\n')      # another program's, long ended
        waits = self.start('waits')
        self.assertTrue(self.until(lambda: 'held\n' in waits.said))
        self.assertIn('was removed, for its program is gone', ''.join(waits.said))

    def test_a_dead_ticket_is_passed_over(self):
        first = self.start('first')
        self.assertTrue(self.until(lambda: 'held\n' in first.said))
        second = self.start('second')
        self.assertTrue(self.until(lambda: self.names('second')))
        time.sleep(1.1)
        third = self.start('third')
        self.assertTrue(self.until(lambda: self.names('third')))
        dead = self.names('second')[0]
        second.kill()                                                               # by force: it cannot take its ticket along
        second.wait()
        self.assertTrue(self.until(lambda: dead not in self.names()))
        self.assertTrue(self.until(lambda: f'{dead} was removed' in ''.join(third.said)))
        self.assertTrue(self.lock.exists() and self.names('first') and self.names('third'))
        first.kill()
        first.wait()
        self.assertTrue(self.until(lambda: not self.names('first')))
        if os.name == 'nt':                                                         # all that it started ended with it:
            self.assertTrue(self.until(lambda: 'held\n' in third.said))             # the next one takes its lock over
            self.assertIn('gpu.lock was taken over, for its program is gone: first a test', ''.join(third.said))
            return
        time.sleep(2)
        self.assertTrue(self.lock.exists())                                         # elsewhere the lock of a dead holder stands,
        self.assertNotIn('held\n', third.said)
        self.assertTrue(self.until(lambda: 'waiting' in ''.join(third.said)))
        late = self.start('late')                                                   # and is named
        self.assertTrue(self.until(lambda: 'THAT PROGRAM IS GONE AND LEFT THE LOCK' in ''.join(late.said)))

    def test_who_gives_up_leaves_the_lock_of_the_holder(self):
        from bench import pace
        holds = self.start('holds')
        self.assertTrue(self.until(lambda: 'held\n' in holds.said))
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks), BENCH_LANE='leaves'), \
                mock.patch.object(pace.time, 'sleep', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            with pace.held('a job', need=0):
                self.fail('two at once')
        self.assertEqual((self.names('leaves'), (self.lock / 'owner.txt').is_file()), ([], True))

    def test_a_reader_does_not_keep_a_lock_from_being_given_back(self):
        from bench import pace
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks), BENCH_LANE='holds'):
            with pace.held('a job', need=0):
                reads = open(self.lock / 'owner.txt')
                clock = mock.patch.object(pace, 'time', Clock(at={.5: reads.close}))
                clock.start()
                self.addCleanup(clock.stop)
        self.assertTrue(reads.closed or os.name != 'nt')
        reads.close()
        self.assertEqual((self.lock.exists(), self.names()), (False, []))

    def test_a_hold_inside_a_hold_does_not_wait_for_itself(self):
        """`look` and `develop` hold by pace, a person's `with render.held(...)` by render: one program, one lock."""
        code = """
import sys; sys.path.insert(0, sys.argv[1])
from bench import pace, render
for outer, inner in ((render, pace), (pace, render), (render, render)):
    with outer.held('outer', need=0):
        with inner.held('inner', need=0):
            print('both', flush=True)
        print('still', (pace.locks() / 'gpu.lock').exists(), flush=True)
    print('after', (pace.locks() / 'gpu.lock').exists(), flush=True)
"""
        child = self.start('nested', code)
        self.assertTrue(self.until(lambda: child.said.count('after False\n') == 3), child.said)
        self.assertEqual((child.said.count('both\n'), child.said.count('still True\n')), (3, 3))
        self.assertEqual(self.names(), [])

    TWO = textwrap.dedent("""\
        import os, sys, threading, time
        sys.path.insert(0, sys.argv[1])
        from bench import pace, render
        inside = threading.Event()
        def work(name, long):
            if name == 'second':
                inside.wait()                       # the first one holds already
            with MODULE.held(name, need=0):
                inside.set()
                print(name, 'in', flush=True)
                time.sleep(long)
                while name == 'second' and not os.path.exists(GO):
                    time.sleep(.05)
                print(name, 'out', flush=True)
        both = [threading.Thread(target=work, args=a) for a in (('first', 1), ('second', 0))]
        [t.start() for t in both]; [t.join() for t in both]""")

    def test_a_second_thread_waits_its_turn(self):
        """And nobody comes in while either works: a hold belongs to its thread."""
        for module in ('pace', 'render'):
            with self.subTest(module):
                go = self.locks / f'{module}-may-end'                               # the second holds until the other one waits, however late that comes
                two = self.start('two', self.TWO.replace('MODULE', module).replace('GO', repr(str(go))))
                self.assertTrue(self.until(lambda: 'second in\n' in two.said))
                self.assertLess(two.said.index('first out\n'), two.said.index('second in\n'))
                other = self.start('other', self.CHILD.replace('sleep(3600)', 'sleep(0)'))
                self.assertTrue(self.until(lambda: self.names('other')))
                for _ in range(20):
                    self.assertNotIn('held\n', other.said)
                    time.sleep(.05)
                self.assertNotIn('second out\n', two.said)
                go.touch()
                self.assertTrue(self.until(lambda: 'held\n' in other.said))
                self.assertTrue(self.until(lambda: not self.names() and not self.lock.exists()))

    def test_a_lock_that_is_no_longer_ones_own_is_left_alone(self):
        for module in ('pace', 'render'):
            with self.subTest(module):
                go = self.locks / f'{module}-may-end'                               # it ends when told, not by a clock
                code = self.CHILD.replace('time.sleep(3600)', f'while not __import__("os").path.exists({str(go)!r}): time.sleep(.05)')
                first = self.start('first', code.replace('import pace', f'import {module} as pace'))
                self.assertTrue(self.until(lambda: 'held\n' in first.said))
                for name in self.names():
                    (self.queue / name).unlink()
                shutil.rmtree(self.lock)                                                # by hand
                other = self.start('other')
                self.assertTrue(self.until(lambda: 'held\n' in other.said))
                theirs = (self.lock / 'owner.txt').read_text()
                self.assertIsNone(first.poll())
                go.touch()
                self.assertEqual(first.wait(), 0)
                self.assertEqual((self.lock / 'owner.txt').read_text(), theirs)
                other.kill()
                other.wait()
                (self.lock / 'owner.txt').unlink()
                self.lock.rmdir()

    def test_a_child_is_told_that_its_parent_holds(self):
        code, go = textwrap.dedent("""\
            import os, subprocess, sys, threading, time
            sys.path.insert(0, sys.argv[1])
            from bench import pace
            pace.SAY_S = 1
            def inner():
                with pace.held('inner', need=0):
                    print('inner in', flush=True)
            with pace.held('outer', need=0):
                child = subprocess.Popen([sys.executable, '-c', CHILD, sys.argv[1], 'a child'])
                thread = threading.Thread(target=inner)
                thread.start()
                while not os.path.exists(GO):
                    time.sleep(.05)
            thread.join()""").replace('CHILD', repr(self.CHILD.replace('sleep(3600)', 'sleep(0)'))), self.locks / 'go'
        code = code.replace('GO', repr(str(go)))
        parent = self.start('parent', code)
        self.assertTrue(self.until(lambda: 'THAT PROGRAM STARTED THIS ONE' in ''.join(parent.said)))
        self.assertTrue(self.until(lambda: 'ANOTHER THREAD OF THIS PROGRAM' in ''.join(parent.said)))
        self.assertNotIn('held\n', parent.said)
        go.touch()                                                              # it holds until both have said so, however long a Python takes to begin
        self.assertTrue(self.until(lambda: 'held\n' in parent.said and 'inner in\n' in parent.said))

    def test_what_a_waiter_says_of_a_ticket_without_born(self):
        for module in ('pace', 'render'):
            with self.subTest(module):
                name = self.by_hand('lane-by-hand', 'lane-by-hand a render, my number is 1234\n')
                then = time.time() - 3 * 3600 - 60
                os.utime(self.queue / name, (then, then))
                self.lock.mkdir()
                (self.lock / 'owner.txt').write_text('somebody a long render\n')
                waits = self.start('waits', self.CHILD.replace('import pace', f'import {module} as pace'))
                said = lambda: ''.join(waits.said)
                self.assertTrue(self.until(lambda: 'now: somebody' in said()), said())
                self.assertIn(f'{self.queue / name}, 3 hours old, says: lane-by-hand a render, my number is 1234. Nothing tells whether '
                              'its program lives. Ask that lane; if nobody of it works, remove this one file.', said())
                waits.kill()
                waits.wait()
                shutil.rmtree(self.lock)

    def test_the_renderer_keeps_the_same_queue(self):
        code = self.CHILD.replace('from bench import pace', 'from bench import render as pace')
        stands = self.by_hand('lane-2028')
        waits = self.start('renders', code)
        self.assertTrue(self.until(lambda: self.names('renders')))
        ticket = self.queue / self.names('renders')[0]
        self.assertRegex(ticket.read_text(), rf'\nborn {waits.pid} \d+\.\d+\n$')
        twin = self.by_hand(f'lane-{waits.pid}')                                    # a Git Bash script with the same number
        self.assertTrue(self.until(lambda: stands in ''.join(waits.said)))
        time.sleep(2.1)
        ticket.unlink()
        self.assertTrue(self.until(lambda: self.names('renders') not in ([], [ticket.name])))
        for n in (stands, twin):
            (self.queue / n).unlink()
        self.assertTrue(self.until(lambda: 'held\n' in waits.said))
        self.by_hand(f'lane-{waits.pid}')
        waits.kill()
        waits.wait()
        self.assertTrue(self.until(lambda: not self.lock.exists() and not self.names('renders')))   # its watcher gives back
        self.assertEqual(self.names(), [twin])

    def test_without_a_lock_folder_the_renderer_takes_no_lock_and_says_so(self):
        from bench import render
        with mock.patch.dict(os.environ), mock.patch.object(render.held, 'told', False, create=True):
            for name in ('BENCH_LOCKS', 'BENCH_HOME'):
                os.environ.pop(name, None)
            self.assertIsNone(render.locks())                                       # and no folder of anybody's PC
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                for _ in range(2):
                    with render.held('a job', need=10 ** 6):
                        pass
            self.assertEqual(out.getvalue().count('BENCH_LOCKS names no lock folder, so no lock is taken'), 1)
            os.environ |= {'BENCH_LOCKS': str(self.locks), 'BENCH_HOME': str(self.locks)}
            with self.assertRaisesRegex(render.Refused, 'take BENCH_LOCKS away: then nothing waits'), render.held('a job', need=10 ** 6):
                self.fail('held')                                                   # and what it says is so: see above

    def test_a_lock_folder_that_is_not_there(self):
        from bench import render
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks / 'none'), BENCH_HOME=str(self.locks)):
            for module in (pace, render):
                with self.assertRaisesRegex(FileNotFoundError, 'BENCH_LOCKS names .*none, and there is no such folder'):
                    with module.held('a job', need=0):
                        self.fail('held')
        self.assertFalse((self.locks / 'none').exists())
        self.queue.rmdir()                                                          # a new lock folder has no queue yet
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks)), pace.held('a job', need=0):
            self.assertTrue(self.lock.is_dir() and self.names())

    def test_as_many_run_at_once_as_the_pc_says(self):
        for module in ('pace', 'render'):
            with self.subTest(module):
                (self.locks / 'slots.txt').write_text('3\n')
                code = self.CHILD.replace('import pace', f'import {module} as pace')
                jobs = []
                for lane in ('one', 'two', 'three', 'four'):
                    jobs.append(self.start(lane, code))
                    self.assertTrue(self.until(lambda: self.names(lane)))
                    time.sleep(1.1)                                                 # a ticket's name counts in seconds
                self.assertTrue(self.until(lambda: all('held\n' in j.said for j in jobs[:3])))
                self.assertEqual(sorted(p.name for p in self.locks.glob('*.lock')), ['gpu.lock', 'gpu2.lock', 'gpu3.lock'])
                self.assertTrue(self.until(lambda: ''.join(jobs[3].said).count('now: ') == 3))
                self.assertNotIn('held\n', jobs[3].said)
                jobs[1].kill()
                jobs[1].wait()
                if module == 'pace':                                                # the renderer's watcher does this itself
                    lock = next(p for p in self.locks.glob('*.lock') if f'born {jobs[1].pid} ' in (p / 'owner.txt').read_text())
                    shutil.rmtree(lock)
                self.assertTrue(self.until(lambda: 'held\n' in jobs[3].said))
                for j in jobs:
                    j.kill()
                    j.wait()
                self.assertTrue(module == 'pace' or self.until(lambda: not list(self.locks.glob('*.lock')) and not self.names()))
                for p in (*self.locks.glob('*.lock'), *self.queue.glob('*.txt')):
                    shutil.rmtree(p) if p.is_dir() else p.unlink()

    def test_how_many_slots(self):
        for text, n, sound in ((None, 1, True), (b'3', 3, True), ('\ufeff2 since today'.encode(), 2, True), ('4\r\n'.encode('utf-16'), 4, True),
                               (b'', 1, False), (b'many', 1, False), (b'0', 1, False), (b'99', 9, False), (b'\xff\xfe3', 1, False)):
            if text is not None:
                (self.locks / 'slots.txt').write_bytes(text)
            self.assertEqual([p.name for p in pace.doors(self.locks)], ['gpu.lock', *(f'gpu{k}.lock' for k in range(2, n + 1))])
            out = io.StringIO()
            with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks)), contextlib.redirect_stdout(out), pace.held('a job', need=0):
                pass
            self.assertEqual('begins with no number from 1 to 9' in out.getvalue(), not sound, text)

    def wait_with(self, seconds, memory, *, locks=1, module=pace, lane='big', at=(), **named):
        """A job that waits while `memory(seconds since it began)` GB are free; what it printed, and whether it got in. The seconds are planted."""
        (self.locks / 'slots.txt').write_text(str(locks))
        self.clock, out, got = Clock(seconds, at), io.StringIO(), []
        self.tickets, take = 0, pace.take

        def counted(*given):
            self.tickets += 1
            return take(*given)
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks), BENCH_LANE=lane, BENCH_HOME=str(self.locks)), \
                mock.patch.object(module, 'available', lambda: memory(self.clock.since())), mock.patch.object(pace, 'time', self.clock), \
                mock.patch.object(pace, 'take', counted), contextlib.redirect_stdout(out), \
                contextlib.suppress(KeyboardInterrupt):
            with module.held('a job', **{'need': 20} | named):
                got.append(self.clock.since())
        return out.getvalue(), got

    def test_a_big_job_keeps_its_place_while_others_have_the_memory(self):
        from bench import render
        with mock.patch.object(render, '_guard'):
            for module in (pace, render):
                with self.subTest(module.__name__):
                    lock = self.locks / 'gpu.lock'
                    lock.mkdir()
                    (lock / 'owner.txt').write_text('somebody a render\n')
                    said, got = self.wait_with(200, lambda t: 5, locks=2, module=module)
                    self.assertEqual(('To the back' in said, got, self.tickets), (False, [], 1), said)
                    shutil.rmtree(lock)
                    said, got = self.wait_with(200, lambda t: 5, locks=2, module=module)
                    self.assertIn('5 GB of memory are free, 20 are needed. To the back of the queue', said)     # nobody runs: it blocks no one

    def test_the_lock_of_a_dead_job_keeps_no_hungry_one_in_its_place(self):
        lock = self.locks / 'gpu.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'killed a render\nborn {self.dead()} 17.5\n')
        said, got = self.wait_with(200, lambda t: 5, locks=2)
        self.assertIn('To the back', said)                                     # else nobody behind it ever goes
        self.assertIn('THAT PROGRAM IS GONE AND LEFT THE LOCK', said)

    def test_a_job_behind_a_hungry_one_is_told_that_it_is_not_its_turn(self):
        for k in (1, 2):
            (self.queue / f'2000010{k}T000000Z-other-7.txt').write_text('other a render\n')
        said, _ = self.wait_with(30, lambda t: 30, locks=2)
        self.assertIn('a lock is free, but only the oldest 2 tickets may run, and this is not one of them', said)
        self.assertNotIn('GB of memory are free', said)

    def test_the_place_is_kept_when_the_pc_goes_quiet_at_that_moment(self):
        quiet, enter, calls = self.locks / 'quiet.flag', pace.enter, []

        def late(*given):
            calls.append(self.clock.since())
            if len(calls) == 1:
                quiet.touch()
                self.clock.at[calls[0] + 30] = quiet.unlink
            return enter(*given)
        with mock.patch.object(pace, 'enter', late):
            said, got = self.wait_with(200, lambda t: 30)
        self.assertEqual((len(got), self.tickets, self.lock.exists()), (1, 1, False), said)
        self.assertEqual((len(calls), got[0] - calls[0] >= 30), (2, True))

    def test_a_shortage_that_is_over_is_forgotten(self):
        lock = self.locks / 'gpu.lock'

        def comes():
            lock.mkdir()
            (lock / 'owner.txt').write_text('somebody a render\n')
        # Short for a minute, then another runs, then short for a minute again: never for the minute and a half that sends it to the back.
        for locks in (1, 2):                                                        # it has the only lock, or one of two
            said, got = self.wait_with(400, lambda t: 5 if t < 240 else 30, at={60: comes, 180: lambda: shutil.rmtree(lock)}, locks=locks)
            self.assertEqual(('To the back' in said, len(got), self.tickets), (False, 1, 1), said)
            self.assertGreaterEqual(got[0], 240)

    def test_what_a_waiter_says_of_the_locks(self):
        lock = self.locks / 'gpu.lock'
        lock.mkdir()
        said, _ = self.wait_with(30, lambda t: 30)
        self.assertIn('gpu.lock is held, and nobody wrote who holds it', said)
        self.assertNotIn('GB of memory are free', said)
        (lock / 'owner.txt').write_text('somebody a render\n')
        (self.locks / 'gpu3.lock').mkdir()                                          # there were three slots before
        (self.locks / 'gpu3.lock/owner.txt').write_text('another a fold\n')
        said, _ = self.wait_with(30, lambda t: 30)
        self.assertIn('now: somebody a render', said)
        self.assertIn('now: another a fold', said)
        shutil.rmtree(lock)
        shutil.rmtree(self.locks / 'gpu3.lock')
        (self.locks / 'quiet.flag').touch()
        self.assertIn('this PC is kept quiet', self.wait_with(30, lambda t: 30)[0])

    def test_neither_goes_on_is_said_only_where_it_is_so(self):
        (self.locks / 'slots.txt').write_text('2')
        ours, other = self.locks / 'gpu.lock', self.locks / 'gpu2.lock'
        for lock, text in ((ours, f'me outer\n{pace.born()}\n'), (other, 'a stranger a render\n')):
            lock.mkdir()
            (lock / 'owner.txt').write_text(text)
        said, _ = self.wait_with(30, lambda t: 30, locks=2)
        self.assertIn('ANOTHER THREAD OF THIS PROGRAM HOLDS IT', said)
        self.assertNotIn('neither ever goes on', said)                              # the stranger's lock comes free
        (other / 'owner.txt').write_text(f'me too\n{pace.born()}\n')
        self.assertIn('neither ever goes on', self.wait_with(30, lambda t: 30, locks=2)[0])

    def test_the_renderer_refuses_before_it_waits_and_says_why_a_lane_waits(self):
        from bench import render
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.locks), BENCH_LANE='me'), mock.patch.object(render, '_guard'):
            os.environ.pop('BENCH_HOME', None)
            with self.assertRaisesRegex(render.Refused, 'BENCH_HOME is not set'), render.held('a job', need=0):
                self.fail('held')                                                   # though the lock is free
            os.environ['BENCH_HOME'] = str(self.locks / 'new')
            out = io.StringIO()
            with contextlib.redirect_stdout(out), render.held('a job', need=0):
                self.assertTrue((self.locks / 'new').is_dir())
            self.assertEqual(out.getvalue(), '')                                    # who need not wait is told nothing
        for k in (1, 2):
            (self.queue / f'2000010{k}T000000Z-big-7.txt').write_text('big a render\n')
        (self.queue / '20000103T000000Z-not-big-7.txt').write_text('a lane of another name\n')
        with mock.patch.object(render, '_guard'):
            said, got = self.wait_with(30, lambda t: 30, module=render)
        self.assertEqual((said.count('takes no ticket yet, for big has 2 there'), got, len(self.names('-big-'))), (1, [], 3), said)

    def test_a_lane_with_a_slash_in_its_name(self):
        self.assertEqual(len(self.wait_with(30, lambda t: 30, lane='impl/a lane')[1]), 1)

    def test_the_toolbox_names_no_folder_of_one_pc(self):
        root = Path(__file__).resolve().parents[1]
        files = [p for top in ('scripts/bench', 'shelf') for p in (root / top).rglob('*')
                 if p.suffix in ('.py', '.md', '.toml', '.txt', '.html')]
        self.assertGreater(len(files), 20)
        for p in files:
            self.assertNotRegex(p.read_text('utf-8'), r'(?i)strehl-(scratch|work|out)\b|[a-z]:[\\/]+(users|dev|strehl)', p)


if __name__ == '__main__':
    unittest.main(verbosity=2)

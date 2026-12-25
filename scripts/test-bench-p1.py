"""The calls of step P1 on a small made shell: is what the eye sees what the file holds?

Run: python scripts/test-bench-p1.py, with BENCH_PROGRAM naming a strehl built from this source. No graphics card, no
capture, some 100 MB among the temporary files. The same on real masters: experiments/agent-toolbox-build/p1/checks.py.
"""
import ast
import contextlib
import functools
import inspect
import io
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest

import cv2
import numpy as np

os.environ['OPENCV_LOG_LEVEL'] = 'ERROR'
sys.path.insert(0, str(Path(__file__).resolve().parent))
STORE = tempfile.TemporaryDirectory(prefix='bench-p1-', ignore_cleanup_errors=True)
os.environ['BENCH_STORE'] = STORE.name
os.environ.pop('BENCH_LOCKS', None)
from bench import picture as bench                                      # noqa: E402
from bench import hunt as hunting, small                                # noqa: E402
from bench.photograph import digest                                     # noqa: E402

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
            'cleared': HAND[:HAND.index('marks')] + 'marks = []\nowed = []\n[[switch]]\nname = "STREHL_SITE_HITS"\n'
                                                    'value = "reject"\nmarks = ["timed and cleared"]\n',
            'nothing-set': HAND[:HAND.index('marks')] + 'marks = []\nowed = []\n'}
        for i, (name, text) in enumerate(texts.items()):
            light[5:9, 5 + 9 * i:9 + 9 * i] = .3                                    # six different masters
            render(folder, name, light, text)
        r, said = quiet(bench.renders, quiet(bench.stack, folder)[0])
        rows = {q.name: q for q in r.rows}
        three = {'STREHL_SITE_HITS': 'reject', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast', 'STREHL_GLINT_LAYER_RING': 'layer'}
        for name in ('first', 'today', 'debt-only'):
            self.assertEqual((rows[name].made_with, len(rows[name].cures), rows[name].cleared), (three, 3, False), name)
            self.assertEqual(rows[name].marks, ['NOT CLEARED', 'NOT TIMED'], name)
        self.assertEqual((rows['hand'].made_with, rows['hand'].cleared), ({'STREHL_GLINT_LAYER_RING': 'layer'}, False))
        self.assertEqual((rows['cleared'].made_with, rows['cleared'].cleared), ({'STREHL_SITE_HITS': 'reject'}, True))
        self.assertEqual((rows['nothing-set'].made_with, rows['nothing-set'].cleared), ({}, True))
        self.assertEqual(said.count('Not cleared'), 4)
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
            x, y = (int(v) for v in __import__('re').search(r'the largest at x (\d+), y (\d+)', said).groups())
            self.assertTrue(240 < x < 380 and 580 < y < 720, (x, y))
        said = quiet(bench.develop, eaten, out=Path(STORE.name) / 'eaten.tiff')[1]
        self.assertIn('DIM LIGHT GONE BLACK', said)
        self.assertNotIn('DIM', quiet(bench.develop, self.S, out=Path(STORE.name) / 'not-eaten.tiff')[1])
        settled = self._settled(self.S)                                             # and the key itself, with no code at all
        settled['backdrop']['threshold'] *= 400
        key = bench.develop(self.S, dim | {'backdrop': settled['backdrop'], 'ground_key_seeded': True})
        self.assertIn('DIM LIGHT GONE BLACK', quiet(bench.look, key)[1])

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
        drawn = sum(int(n) for n in __import__('re').findall(r'(\d+) drawn', said))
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
        for text, letter in {
                'B': 'B', 'b.': 'B', 'B!': 'B', '(B)': 'B', 'The bright one': 'B', 'bright': 'B', 'I like B': 'B', 'I prefer the darker one': 'C',
                'Take B, please': 'B', 'B is best': 'B', 'B, but not so dark': 'B', 'Definitely B': 'B', 'go with C': 'C',
                'A is the best one': 'A', 'yes, B': 'B', 'B because the wing is clearer': 'B'}.items():
            self.assertEqual(meant(text), letter, text)
        for text in ('B is awful', 'Neither. B is too bright', 'Is B sharper?', 'nicht B', 'not B', 'I do not like B', 'B?', 'A or B',
                     'B, no, wait', 'A bit too dark', 'Why is B so blue', 'B is too bright', 'B looks burnt', 'I like neither B nor C',
                     'B or something like it?', 'Take anything but B', "I don't want B", 'B, awful'):
            self.assertIsNone(meant(text), text)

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
            from bench.picture import *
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
        quiet(row.read, words, by='Ada')
        for text, letter in (('A', 'A'), ('b', 'B'), ('A is best', 'A'), ('The bright one', 'B'), ('B, but not so dark', 'B')):
            self.assertEqual(sys.modules['bench.offer']._meant(text, row._all['pictures'], False)['letter'], letter)
        code = textwrap.dedent('''
            import json, sys
            sys.path.insert(0, sys.argv[1])
            from bench.picture import *
            row = asks(stack('made'))[-1]
            print(); print(json.dumps([row.question, row.answers, row.chosen]))''')

        def elsewhere():
            p = subprocess.run([sys.executable, '-c', code, str(Path(__file__).parent)], capture_output=True, check=True)
            return json.loads(p.stdout.decode('utf-8', 'replace').strip().splitlines()[-1])
        question, answers, chosen = elsewhere()
        self.assertEqual((question, answers[0]['words'], answers[0]['by'], chosen), ('Which one?', words, 'Ada', 'darker'))
        for text in ('neither of them', 'A or B', 'A bit too dark', 'not B', 'anything but the bright one'):
            _, said = quiet(row.read, text)
            self.assertIn('stays open', said)
        question, answers, chosen = elsewhere()
        self.assertEqual((len(answers), answers[0]['words'], answers[1]['words'], chosen), (6, words, 'neither of them', None))

    def test_a_blind_offer_tells_nothing_before_it_is_answered(self):
        row, said = quiet(bench.offer, self.S, [bench.develop(self.S, {'shadows': 40}, name='soft')], ask='Which?', blind=True)
        everything = (row.folder / 'choice.json').read_text() + said + ''.join(f.name for f in row.files)
        self.assertNotIn('soft', everything)
        self.assertNotIn('plain,', everything)
        quiet(row.read, 'B')
        self.assertIn(row.chosen, ('plain', 'soft'))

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


class Turns(unittest.TestCase):
    """The PC's queue: a program that was killed must not stop everybody."""

    CHILD = textwrap.dedent('''\
        import sys, time
        sys.path.insert(0, sys.argv[1])
        from bench import pace
        with pace.held(sys.argv[2], need=0):
            print('held', flush=True)
            time.sleep(120)''')

    def start(self, locks, lane, what='a test'):
        env = os.environ | {'BENCH_LOCKS': str(locks), 'BENCH_LANE': lane}
        return subprocess.Popen([sys.executable, '-c', self.CHILD, str(Path(__file__).parent), what], env=env, stdout=subprocess.PIPE,
                                text=True)

    def until(self, f, seconds=30):
        end = time.time() + seconds
        while time.time() < end:
            if f():
                return True
            time.sleep(.05)
        return False

    def test_a_dead_ticket_is_passed_over(self):
        locks = Path(STORE.name) / 'locks'
        (locks / 'queue').mkdir(parents=True)
        names = lambda: sorted(p.name for p in (locks / 'queue').glob('*.txt'))
        by_hand = locks / 'queue' / '99990101T000000Z-lane-2026.txt'                # a name without a program's number stands
        by_hand.write_text('a lane whose name ends in a year\n')
        first, second, third = None, None, None
        try:
            first = self.start(locks, 'first')
            self.assertEqual(first.stdout.readline(), 'held\n')
            second = self.start(locks, 'second')
            self.assertTrue(self.until(lambda: any('second' in n for n in names())))
            time.sleep(1.1)                                                         # a ticket's name counts in seconds
            third = self.start(locks, 'third')
            self.assertTrue(self.until(lambda: any('third' in n for n in names())))
            dead = next(n for n in names() if 'second' in n)
            second.kill()                                                           # by force: it cannot take its ticket along
            second.wait()
            self.assertIn(dead, names())
            first.kill()
            first.wait()
            (locks / 'gpu.lock' / 'owner.txt').unlink()                             # the lock itself is given back here by hand
            (locks / 'gpu.lock').rmdir()
            said = []
            reader = __import__('threading').Thread(target=lambda: said.extend(iter(third.stdout.readline, 'held\n')), daemon=True)
            reader.start()
            reader.join(30)
            self.assertFalse(reader.is_alive(), 'the third waits behind a dead ticket')
            self.assertNotIn(dead, names())
            self.assertIn(dead, ''.join(said))                                      # and it says what it removed
            self.assertIn(by_hand.name, names())
            self.assertTrue(any('third' in n for n in names()))                     # nobody else's living ticket goes
        finally:
            for p in (first, second, third):
                if p:
                    p.kill()
                    p.wait()
                    p.stdout.close()

    def test_a_number_that_was_given_out_again(self):
        from bench import pace
        folder = Path(STORE.name) / 'numbers'
        folder.mkdir()
        me = folder / f'20260101T000000Z-lane-{os.getpid()}.txt'
        import psutil
        me.write_text(f'lane x\nborn {psutil.Process().create_time()}\n')
        self.assertFalse(pace.gone(me))
        me.write_text('lane x\n')                                                   # another program's ticket has no birth
        self.assertFalse(pace.gone(me))
        me.write_text('lane x\nborn 1000.0\n')
        self.assertTrue(pace.gone(me))
        child = subprocess.Popen([sys.executable, '-c', ''])
        child.wait()
        for name, dead in ((f'20260101T000000Z-lane-{child.pid}', True), (f'by-hand-{child.pid}', False),
                           ('20260101T000000Z-lane-2026', False), ('20260101T000000Z-lane-12', False)):
            (folder / f'{name}.txt').write_text('lane x\n')
            self.assertEqual(pace.gone(folder / f'{name}.txt'), dead, name)          # what names no program stands


class Pages(unittest.TestCase):
    PARTS = ('When', 'Changes', 'Group', 'Asked as', 'Arguments', 'Example', 'Gives', 'Costs', 'Cannot', 'Near')

    def faults(self, f, text=None):
        text = inspect.cleandoc(text or f.__doc__)
        out = [p for p in self.PARTS if f'\n{p}:' not in text]
        told = text.partition('\nArguments:')[2].partition('\nExample:')[0]
        out += [a for a in inspect.signature(f).parameters if not __import__('re').search(rf'^\s+([\w, ]*\b)?{a}\b[\w, ]*\(', told, 8)]
        return out

    def example(self, f, text=None):
        body = inspect.cleandoc(text or f.__doc__).partition('\nExample:\n')[2]
        return textwrap.dedent(body[:body.index('\nGives:')])

    def test_every_page_is_whole(self):
        for name in bench.__all__:
            self.assertEqual(self.faults(getattr(bench, name)), [], name)

    @unittest.skipUnless(PROGRAM, 'BENCH_PROGRAM names no strehl: the examples are not run')
    def test_every_example_runs(self):
        for name in bench.__all__:
            with self.subTest(name):
                quiet(exec, compile(ast.parse(self.example(getattr(bench, name))), name, 'exec'), dict(vars(bench)))

    def test_an_argument_renamed_in_the_code_alone_fails(self):
        def offer(S, pictures, question, *, blind=False, size=None):
            raise AssertionError
        self.assertEqual(self.faults(offer, bench.offer.__doc__), ['question'])
        with self.assertRaisesRegex(TypeError, 'ask'):
            offer(1, 2, ask='Which would you keep?')


class Identity(unittest.TestCase):
    """The same function is the same picture; another one never is."""

    def test_it_sees_what_a_function_leans_on(self):
        from bench.place import identity

        def make(k, table=np.arange(3)):
            return lambda p: p.light * k + table[0]
        self.assertEqual(identity(make(2)), identity(make(2)))
        self.assertNotEqual(identity(make(2)), identity(make(3)))
        self.assertNotEqual(identity(make(2)), identity(make(2, np.arange(1, 4))))
        self.assertNotEqual(identity(darker), identity(warmer))
        self.assertNotEqual(digest(identity(object())), digest(identity(object())))


if __name__ == '__main__':
    unittest.main(verbosity=2)

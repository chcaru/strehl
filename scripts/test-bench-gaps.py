"""The calls that agents had to write by hand: a fold of some planes, `drawing`, `price` and `sheet`. On made pictures,
with truth known and faults put in on purpose. Run: python scripts/test-bench-gaps.py

No engine is needed. With BENCH_PROGRAM, a strehl built from this source, the made beetle is folded as well: that takes
the graphics card, so follow the rules of your PC for sharing it.
"""
import concurrent.futures
import contextlib
import hashlib
import importlib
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

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                                       # noqa: E402
from bench.detail import blur                                      # noqa: E402

PROGRAM = os.environ.get('BENCH_PROGRAM')
sha = lambda data: hashlib.sha256(data).hexdigest()

EDGE = next((str(p) for p in (Path(os.environ.get(v, 'none')) / 'Microsoft/Edge/Application/msedge.exe'
                              for v in ('ProgramFiles(x86)', 'ProgramFiles')) if p.is_file()), None)


def setUpModule():
    """The faces of the sheets lie among the bench's files, and some tests here have a folder for those that goes with them."""
    for word in ('narrow', 'narrow bold'):
        importlib.import_module('bench.faces').face(word)


class SomePlanes(unittest.TestCase):
    """fold(w, planes=...): what the engine is given, and what is said of it. The engine here is made up."""
    N = 16

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-gaps-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.folder, store, program = root / 'kept', root / 'store', root / 'program'
        self.folder.mkdir()
        store.mkdir()
        program.write_bytes(b'a program')
        lot, data, frames, n = np.random.default_rng(1), b'', [], self.N
        for k in range(6):
            blocks = []
            for _ in range(5):
                block = lot.integers(0, 9000, n * n).astype('<u2').tobytes() + np.uint32(7).tobytes() + np.float32(k + .5).tobytes()
                blocks.append([len(data), 1, sha(block)])
                data += block
            frames.append({'plane': k + 4, 'chunk': 0, 'beta': [], 'blocks': blocks})
        (self.folder / 'planes.bin').write_bytes(data)
        whole = lot.uniform(0, 9000, (4, n, n)).astype('<f4').tobytes()
        (self.folder / 'whole.f32').write_bytes(whole)
        text = json.dumps({'form': 3, 'build': 'b', 'rect': [0, 0, n, n], 'grid': [2 * n, 2 * n], 'place': [8, 8, 16, 16],
                           'sites': [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]], 'thresholds': [1.0], 'recipe': {},
                           'whole_sha256': sha(whole), 'frames': frames}).encode()
        (self.folder / 'window.json').write_bytes(text)
        (self.folder / 'window.sha256').write_text(sha(text))
        self.w = bench.Window(self.folder, program, store, 0)
        self.before = {p.name: p.read_bytes() for p in self.folder.iterdir()}
        self.addCleanup(setattr, bench, '_run', bench._run)
        bench._run, self.given = self.answer, []

    def answer(self, cmd, env, log):
        """An engine that averages the planes of the folder that it is given, or takes their least with a clamp."""
        given = bench.Window(cmd[2], turn=0)                        # it reads as a sound window, or raises
        self.given.append((given.folder, given.numbers))
        self.asked = [str(c) for c in cmd]
        out = Path(cmd[cmd.index('--out') + 1])
        out.mkdir()
        all_ = np.array([given._read(k)[:4] for k in range(len(given.numbers))])
        (all_.mean(0) if '--without' in cmd else all_.min(0)).astype('<f4').tofile(out / 'light-card.f32')
        for k in range(2):
            np.ones((self.N >> k) ** 2, '<f4').tofile(out / f'chosen-card-{k}.f32')
        (out / 'fold.json').write_text(json.dumps({'at': [0, 0], 'size': [self.N] * 2, 'same_build': True, 'levels': [
            [self.N] * 2, [self.N // 2] * 2], 'card': {'judged': [True, True]}}))
        return ''

    def test_the_engine_gets_these_planes_and_no_others_and_the_answer_names_them(self):
        a = bench.fold(self.w, planes=range(6, 9))
        folder, numbers = self.given[0]
        self.assertEqual((numbers, a.numbers), ([6, 7, 8], [6, 7, 8]))
        self.assertTrue(np.array_equal(a.light, np.min([self.w.planes[k] for k in (2, 3, 4)], 0)))
        self.assertIn('planes 6 to 8 alone, 3 of the 6', repr(a))
        self.assertIn('all 6 planes', repr(bench.fold(self.w)))
        self.assertIn('planes 4 to 5, 9 alone', repr(bench.fold(self.w, planes=[9, 4, 5])))
        self.assertIn('all 6 planes, STREHL_X=2, without the clamp:', repr(bench.fold(self.w, {'STREHL_X': '2'}, without='clamp')))
        self.assertEqual(self.given[1][0], self.folder)             # all planes: the kept window itself, no copy

    def test_the_kept_window_is_not_changed_and_the_copy_is_gone(self):
        bench.fold(self.w, planes=[5])
        self.assertNotEqual(self.given[0][0], self.folder)
        self.assertFalse(self.given[0][0].exists())
        self.assertEqual(list(self.w.store.iterdir()), [])
        self.assertEqual({p.name: p.read_bytes() for p in self.folder.iterdir()}, self.before)

    def test_who_wrote_it_is_asked_of_the_same_planes(self):
        a = bench.fold(self.w, planes=[5, 8])
        self.assertTrue((a.written_by[a.moved < 0] == 3).all() and (a.moved < 0).any())
        self.assertEqual([n for _, n in self.given], [[5, 8], [5, 8]])
        self.assertEqual(set(np.unique(a.clamped_to)) - {-1}, {5, 8})

    def test_the_camera_is_handed_on_and_two_reads_do_not_ask_for_a_winner(self):
        """The engine refuses --winner beside two reads: from the processor no call could ask for them."""
        def answer(cmd, env, log, real=self.answer):
            said = real(cmd, env, log)
            out = Path(cmd[cmd.index('--out') + 1])
            (out / 'light-card.f32').rename(out / 'light-processor.f32')
            for k in range(2):
                (out / f'chosen-card-{k}.f32').rename(out / f'chosen-processor-{k}.f32')
                if '--winner' in cmd:
                    np.zeros((self.N >> k) ** 2, '<i4').tofile(out / f'winner-{k}.i32')
                    np.ones((self.N >> k) ** 2, '<f4').tofile(out / f'share-{k}.f32')
            told = json.loads((out / 'fold.json').read_text())
            (out / 'fold.json').write_text(json.dumps(told | {'processor': told['card']}))
            return said
        bench._run = answer
        a = bench.fold(self.w, on='processor')
        self.assertEqual(('--winner' in self.asked, '--camera' in self.asked, len(a.winner)), (True, False, 2))
        b = bench.fold(self.w, {'STREHL_PYRAMID_PITS': 'two-reads'}, on='processor', camera='ILCE-7CR:100')
        self.assertNotIn('--winner', self.asked)
        self.assertEqual(self.asked[self.asked.index('--camera') + 1], 'ILCE-7CR:100')
        self.assertFalse(hasattr(b, 'winner'))
        for ask in ('written_by', 'moved', 'clamped_to'):           # the engine folds no two reads without its clamp
            with self.assertRaisesRegex(bench.NotTold, 'two-reads'):
                getattr(b, ask)

    def test_a_clamp_at_each_size_beside_the_haze_switch_is_refused_and_not_a_panic(self):
        for haze in ('relative', 'relative-contrast'):
            with self.assertRaisesRegex(ValueError, 'per-level.*STREHL_PYRAMID_COARSE_EVIDENCE'):
                bench.fold(self.w, {'STREHL_HULL': 'per-level', 'STREHL_PYRAMID_COARSE_EVIDENCE': haze}, on='processor')
        self.assertEqual(self.given, [])
        for out in ('haze', 'clamp'):                               # which leaves one of the two out
            bench.fold(self.w, {'STREHL_HULL': 'per-level', 'STREHL_PYRAMID_COARSE_EVIDENCE': haze}, without=out)
        self.assertEqual(len(self.given), 2)

    def test_planes_that_the_window_lacks_are_refused(self):
        for planes, says in ((range(8, 12), '10, 11 not in this window. It holds 4 to 9'), ([], 'names none')):
            with self.assertRaisesRegex(ValueError, says):
                bench.fold(self.w, planes=planes)
        self.assertEqual((self.given, list(self.w.store.iterdir())), ([], []))


@unittest.skipUnless(PROGRAM, 'NOT RUN: BENCH_PROGRAM names no strehl')
class SomePlanesByTheEngine(unittest.TestCase):
    def test_a_rule_beside_some_planes_goes_by_their_own_numbers(self):
        m = bench.made_stack()
        w = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
        k = m.sharp['pit']
        some, near = range(k - 2, k + 3), (k, k + 1)
        rule = f'fn bounds(h: Here) -> vec2f {{ let on = step({near[0]}.0, h.plane) * step(h.plane, {near[1]}.0); return vec2f(on, on); }}'
        try:
            both = bench.fold(w, planes=some, rule=rule)
        except RuntimeError as why:
            if "unexpected argument '--rule'" in str(why):
                self.skipTest('this program is older than a rule in the merge')
            raise
        its = np.array([w.planes[w.numbers.index(n)] for n in near])
        free = bench.fold(w, planes=some, without='clamp').light
        self.assertTrue(np.array_equal(both.light, np.minimum(np.maximum(free, its.min(0)), its.max(0))))
        self.assertEqual((both.numbers, both.rule['functions']), (list(some), ['bounds']))
        self.assertFalse(np.array_equal(both.light, bench.fold(w, planes=some).light))
        one, round_ = (bench.fold(w, planes=some, rule=rule, placebo=n).light for n in (1, 6))        # five planes: 6 on is 1 on
        self.assertTrue(np.array_equal(one, round_))
        self.assertFalse(np.array_equal(one, both.light))

    def test_one_plane_alone_is_that_plane_and_all_of_them_are_the_merge(self):
        m = bench.made_stack()
        w = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
        k = m.sharp['pit']
        one = bench.fold(w, planes=[k])
        self.assertTrue(np.array_equal(one.light, w.planes[w.numbers.index(k)]))    # the last clamp leaves nothing else
        self.assertTrue(np.array_equal(bench.fold(w, planes=w.numbers).light, bench.fold(w).light))
        few = bench.fold(w, planes=range(k - 2, k + 3), on='both')
        self.assertTrue(few.equal)
        self.assertEqual(set(np.unique(few.winner[0])) - set(few.numbers) - {-1}, set())       # -1: none had any weight
        least, most = (f([w.planes[w.numbers.index(n)] for n in few.numbers], 0) for f in (np.min, np.max))
        self.assertTrue(((few.light >= least) & (few.light <= most)).all())

    def test_a_finished_place_of_some_planes_names_them(self):
        """What the foot of a sheet would say. The made stack has no photograph, so no sheet is drawn of it."""
        m = bench.made_stack()
        w = bench.window(m.stack, at=m.places['mirror'], size=300, store=m.store)
        few = bench.fold(w, planes=range(3, 8))
        a, b = bench.finish(w, light=few), bench.finish(w, light=few.light)
        self.assertTrue(np.array_equal(a.light, b.light))
        shot = bench.finish(w, {'STREHL_GLINT_LAYER': 'off'}, light=w.planes[5])
        with contextlib.redirect_stdout(io.StringIO()):
            bench.stack('made')
        for place, says in ((bench.finish(w), "made from the window's own merge"), (b, 'handed in without a source'),
                            (a, 'made from a merge of planes 3 to 7 alone, 5 of the 16 that the window holds'),
                            (shot, 'handed in without a source, STREHL_GLINT_LAYER=off')):
            words = importlib.import_module('bench.sheet')._of(place, None)[2]()
            self.assertTrue(words.startswith('a finished place') and says in words, words)
            self.assertEqual('; its light: a merge handed in, not timed, not cleared' in words, bool(place.marks))
        self.assertTrue(a.marks and shot.marks)


SIDE, PLANES, SHARP = 240, 26, 12
VARIANCE = lambda light: 1.8 + .4 * np.maximum(light, 0)
colours = lambda a: np.repeat(np.asarray(a, np.float32)[..., None], 3, 2)


class Made:
    """A window in memory: a skin sharp in one plane and blurred more in each beside it, with the sensor's noise, and what `more`
    adds to each plane. It has what `drawing` and `price` ask of a window, and counts how often a plane is read."""

    def __init__(self, more=None, skin=None, seed=5, planes=PLANES):
        lot = np.random.default_rng(seed)
        self.turn, self.shape, self._rect, self._size, self.read = 0, (SIDE, SIDE), [0, 0, SIDE, SIDE], [SIDE, SIDE], 0
        rough = blur(lot.standard_normal(self.shape), 1)
        self.skin = 200 + 40 * rough / rough.std() if skin is None else skin
        self.numbers, self.planes = [40 + k for k in range(planes)], []
        for k in range(planes):
            p = (blur(self.skin, .9 * abs(k - SHARP)) if k != SHARP else self.skin) + (more(k) if more else 0)
            self.planes.append(colours(p + np.sqrt(VARIANCE(p)) * lot.standard_normal(self.shape)))

    def _both(self, k):
        self.read += 1
        return self.planes[k], VARIANCE(self.planes[k][..., 1]).astype(np.float32)

    def where(self, i, j):
        return j, i


class Drawings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = Made()
        cls.sharp = cls.w.planes[SHARP]

    def test_what_is_wiped_is_found_where_it_is_and_the_sharp_plane_has_it_all(self):
        good = bench.drawing(self.w, self.sharp)
        self.assertTrue(good.real.all())
        self.assertEqual(good.lost.sum(), 0)
        self.assertGreater(good.kept.min(), .8)
        self.assertTrue((abs(good.plane - (40 + SHARP)) <= 1).all())
        flat = self.sharp.copy()
        flat[80:160, 120:200] = 200
        d = bench.drawing(self.w, flat)
        self.assertTrue(d.lost[2:4, 3:5].all())
        self.assertEqual(d.lost.sum(), 4)
        self.assertLess(abs(d.kept[d.lost]).max(), .05)
        self.assertIn(d.worst[0][:2], [(140, 100), (180, 100), (140, 140), (180, 140)])
        self.assertIn('4 cells (11.1 %) are lost', repr(d))
        self.assertEqual(good.back(d), (4, 4, 0))
        self.assertEqual(d.back(good), (0, 0, 4))

    def test_grain_and_planes_far_away_bring_nothing_back(self):
        flat = colours(blur(self.w.skin, 6))
        lost = bench.drawing(self.w, flat)
        self.assertEqual(lost.lost.sum(), 36)
        lot = np.random.default_rng(9)
        for light in (flat + colours(9 * lot.standard_normal(self.w.shape)), flat + colours(18 * lot.standard_normal(self.w.shape)),
                      self.w.planes[SHARP + 11], self.w.planes[SHARP - 11], colours(self.w.skin[::-1, ::-1])):
            self.assertEqual(bench.drawing(self.w, light).back(lost)[1], 0)
        self.assertEqual(bench.drawing(self.w, (self.w.planes[SHARP] + self.w.planes[SHARP + 1]) / 2).back(lost)[1], 36)
        loud = bench.drawing(self.w, self.w.planes[SHARP] + colours(90 * lot.standard_normal(self.w.shape)))
        self.assertGreater(np.median(loud.kept), .8)                # it holds the drawing, and nobody would see it for the grain
        self.assertEqual(loud.back(lost)[1], 0)

    def test_light_that_is_no_number_is_refused(self):
        for bad in (np.nan, np.inf):
            v = self.sharp.copy()
            v[100, 100, 1] = bad
            for call in (lambda: bench.drawing(self.w, v), lambda: bench.price(self.w, self.sharp, v), lambda: bench.price(self.w, v, self.sharp)):
                with self.assertRaisesRegex(ValueError, 'no number.*100, 100'):
                    call()

    def test_bright_drawing_does_not_drown_the_dark_beside_it(self):
        """Each pixel weighs less where light is bright: half a cell of bright skin that stands, half of dark that is wiped."""
        skin = self.w.skin.copy()
        skin[:, ::1] = np.where(np.indices(skin.shape)[1] % 40 < 20, skin, skin * 6)
        w = Made(skin=skin)
        wiped = np.where(np.indices(skin.shape)[1] % 40 < 20, blur(w.planes[SHARP][..., 1], 6), w.planes[SHARP][..., 1])
        kept = np.median(bench.drawing(w, colours(wiped)).kept)
        self.assertTrue(.68 < kept < .78, kept)                     # 0.73; unweighed the bright half would count for more: 0.83

    def test_grain_alone_and_the_rim_of_blurred_light_are_no_drawing(self):
        bare = bench.drawing(Made(skin=np.full((SIDE, SIDE), 200.)), self.sharp)
        self.assertEqual(bare.real.sum(), 0)
        self.assertIn('0 of 36 cells', repr(bare))
        i, j = np.indices((SIDE, SIDE))
        def rim(grows):
            disc = lambda k: 3000 * blur((np.hypot(i - 120, j - 120) < 50 + grows * k).astype(float), 3)
            return bench.drawing(Made(disc, np.full((SIDE, SIDE), 200.)), self.sharp)
        slow, quick = rim(.3), rim(2)                                # pixels a plane
        self.assertGreater(slow._found.strong.sum(), 10)            # it looks like drawing, and stays through the planes
        self.assertEqual(slow.real.sum(), 0)
        self.assertGreater(quick.real.sum(), 15)                    # the page says so: one that sweeps past fools it

    def test_the_least_of_all_planes_is_counted_to_the_pixel(self):
        least = np.min(self.w.planes, 0)
        light = self.sharp.copy()
        light[:80] = least[:80]
        d = bench.drawing(self.w, light)
        self.assertTrue((d.least[:2] == 1).all() and d.at_least[:2].all())
        self.assertLess(d.least[2:].max(), .3)
        self.assertEqual(d.at_least.sum(), 12)
        red, blue = (d.map[..., c] - d.map[..., 1] for c in (0, 2))
        self.assertTrue(((red > .1) | (blue > .1))[:80].all())
        self.assertFalse(((red > .1) | (blue > .1))[80:].any())

    def test_one_square_wherever_the_cells_lie(self):
        flat = self.sharp.copy()
        flat[100:140, 100:140] = 200
        d = bench.drawing(self.w, flat)
        self.assertLess(d.at(120, 120)['kept'], .1)
        self.assertGreater(d.at(60, 60)['kept'], .8)
        self.assertAlmostEqual(d.at(60, 60)['kept'], float(d.kept[1, 1]), 1)
        self.assertEqual(d.at(60, 60, plane=40 + SHARP)['plane'], 40 + SHARP)
        for bad in (dict(x=5, y=60), dict(x=60, y=60, plane=3)):
            with self.assertRaises(ValueError):
                d.at(**bad)

    def test_a_window_is_read_once_and_a_cut_edge_is_kept_away_from(self):
        w = Made()
        bench.drawing(w, self.sharp)
        bench.drawing(w, w.planes[3])
        self.assertEqual(w.read, PLANES)
        w = Made()
        w._size = [4000, SIDE]                                      # the picture goes on to the right
        d = bench.drawing(w, self.sharp)
        self.assertFalse(d.judged.any())
        self.assertIn('Nothing was judged', repr(d))

    def test_another_size_and_one_colour_a_pixel_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'the place of this window'):
            bench.drawing(self.w, self.sharp[:100])
        with self.assertRaisesRegex(ValueError, 'three'):
            bench.drawing(self.w, self.sharp[..., 0])

    def test_the_map_is_written_under_a_new_name_only(self):
        with tempfile.TemporaryDirectory() as there:
            file = bench.drawing(self.w, self.sharp).save(Path(there) / 'map.png')
            self.assertEqual(Path(file).read_bytes()[:4], b'\x89PNG')
            with self.assertRaises(FileExistsError):
                bench.drawing(self.w, self.sharp).save(file)

    def test_a_torn_glint_is_lost_though_its_noise_is_that_of_the_short_shots(self):
        """The green scarab: past the clip the noise is 40 times more. Weighed by it, 142 lost cells were 20."""
        class Short(Made):
            def _both(self, k):
                light, noise = super()._both(k)
                return light, noise * np.where(light[..., 1] > 1500, 80, 1)
        w = Short(skin=animal())
        torn = w.planes[SHARP].copy()
        torn[114:127, 104:117] = 200
        d = bench.drawing(w, torn)
        self.assertEqual([v[:2] for v in d.worst], [(100, 140)] if d.lost[3, 2] else [(100, 100)])
        self.assertFalse(bench.drawing(w, w.planes[SHARP]).lost.any())


def animal():
    """Skin with three glints on the left, bare black ground of 3 DN on the right."""
    rough = blur(np.random.default_rng(5).standard_normal((SIDE, SIDE)), 1)
    a = 200 + 40 * rough / rough.std()
    i, j = np.indices(a.shape)
    for y, x in ((60, 60), (120, 110), (190, 50)):
        a[np.hypot(i - y, j - x) < 4] = 4000
    a[:, 160:] = 3
    return a


class Prices(unittest.TestCase):
    """Each fault is put in by hand, and the price must name that one and no other."""
    @classmethod
    def setUpClass(cls):
        cls.w = Made(skin=animal())
        cls.good = cls.w.planes[SHARP]

    def named(self, spoilt, before=None):
        return bench.price(self.w, self.good if before is None else before, spoilt)

    def test_nothing_changed_costs_nothing(self):
        p = self.named(self.good)
        self.assertEqual((p.worst, p.drawing), ({}, (0, 0, 0)))
        self.assertEqual((len(p.glints), p.ground['most']), (3, 0))
        self.assertEqual({(g['x'] + 4) // 10 for g in p.glints}, {6, 11, 5})
        self.assertGreater(p.sees, .9)
        self.assertGreater(p.ground['pixels'], 10000)
        self.assertGreater(p.ground['at'][0], 160)
        self.assertIn('Within the line of 0.1 DN', repr(p))

    def test_dark_skin_that_is_drawn_is_no_ground(self):
        dark = np.where(np.indices((SIDE, SIDE))[0] < 120, animal() * .04, 3.)      # 8 DN, with its drawing
        w = Made(skin=dark)
        w.planes = [colours(dark if k == SHARP else blur(dark, .9 * abs(k - SHARP))) for k in range(PLANES)]       # and no grain
        g = bench.price(w, w.planes[SHARP], w.planes[SHARP]).ground
        self.assertGreater(g['at'][1], 120)
        self.assertLess(g['pixels'], 160 * 240)

    def test_a_veil(self):
        v = self.good.copy()
        v[80:120, 0:40] += 150
        p = self.named(v)
        self.assertEqual((list(p.worst), p.worst['new light'][0][:2]), (['new light'], (20, 100)))
        self.assertEqual((p.new_light.sum(), p.light_gone.sum(), p.new_dark.sum()), (1, 0, 0))
        self.assertIn('NEW light that no near plane has in 1,', repr(p))
        back = self.named(self.good, v)
        self.assertEqual((back.new_light.sum(), back.light_gone.sum(), list(back.worst)), (0, 1, ['light gone']))

    def test_one_veil_goes_and_another_comes_and_the_two_are_not_summed(self):
        one, two = self.good.copy(), self.good.copy()
        one[80:120, 0:40] += 150
        two[200:240, 80:120] += 150
        p = self.named(two, one)
        self.assertEqual((p.new_light.sum(), p.light_gone.sum()), (1, 1))
        self.assertEqual((p.worst['new light'][0][:2], p.worst['light gone'][0][:2]), ((100, 220), (20, 100)))

    def test_a_coloured_veil_is_seen(self):
        v = self.good.copy()
        v[80:120, 0:40, 2] += 150
        self.assertEqual(list(self.named(v).worst), ['new light'])
        v = self.good.copy()
        v[80:120, 0:40, 0] += 150
        self.assertEqual(list(self.named(v).worst), ['new light'])

    def test_a_veil_that_was_there_and_grows_is_told(self):
        one, two = self.good.copy(), self.good.copy()
        one[80:120, 0:40] += 300
        two[80:120, 0:40] += 3000
        p = self.named(two, one)
        self.assertEqual((p.new_light[2, 0], p.more_light.sum(), p.more_dark.sum()), (False, 1, 0))
        self.assertEqual(p.worst['more light'][0][:2], (20, 100))
        self.assertGreater(p.worst['more light'][0][2], 1500)
        self.assertIn('grew in 1', repr(p))
        less = self.named(one, two)
        self.assertEqual((less.more_light.sum(), less.new_light.sum()), (0, 0))
        same = self.named(one, one)
        self.assertEqual((same.more_light.sum(), same.worst), (0, {}))
        one, two = self.good.copy(), self.good.copy()
        one[80:120, 0:40] *= .5
        two[80:120, 0:40] *= .1
        p = self.named(two, one)
        self.assertEqual((p.new_dark.sum(), p.more_dark.sum()), (0, 1))
        self.assertLess(p.worst['more dark'][0][2], 0)
        one, two = self.good.copy(), self.good.copy()
        one[80:120, 0:40, 0] += 3000                                # a red veil goes and a blue one comes: told in the colour that grew
        two[80:120, 0:40, 2] += 300
        x, y, much = self.named(two, one).worst['more light'][0]
        self.assertTrue((x, y) == (20, 100) and 150 < much < 310, much)

    def test_after_develop_before_and_after_keep_their_order(self):
        look, S = importlib.import_module('bench.look'), object()
        class Side:
            def __init__(self, light):
                self.picture, self.S, self.light = self, S, light
            crop = lambda self, rect: self.light
        for name, stub in (('_side', lambda what, opts, quick: what), ('_shown', lambda codes, side, stops, *_: np.clip(codes * 2. ** stops, 0, 255))):
            self.addCleanup(setattr, look, name, getattr(look, name))
            setattr(look, name, stub)
        lifted = self.good.copy()
        lifted[:, 160:] += 5
        lifted[150, 200] += 30                                      # one pixel more: how rare it is and where is told with it
        p = bench.price(self.w, self.good, lifted, S=S, finished=(Side(self.good), Side(lifted)))
        self.assertAlmostEqual(p.developed[0]['ground after'] - p.developed[0]['ground before'], 5, delta=.6)
        self.assertNotIn('Of what was given', repr(p))
        with mock.patch.object(importlib.import_module('bench.sheet'), 'its_light', side_effect=['', 'its light: drawn']):
            q = bench.price(self.w, self.good, lifted, S=S, finished=(Side(self.good), Side(lifted)))
        self.assertIn('Of what was given as after: as developed, its light: drawn.', repr(q))
        ruled = types.SimpleNamespace(light=lifted, rule={'functions': ['bounds'], 'sha256': 'ab' * 32, 'placebo': None, 'marks': ['not timed', 'not cleared']})
        with mock.patch.object(importlib.import_module('bench.sheet'), 'its_light', side_effect=['', 'its light: drawn']):
            q = bench.price(self.w, self.good, ruled, S=S, finished=(Side(self.good), Side(lifted)))
        self.assertRegex(repr(q), 'as after: its light: a merge by a rule, bounds .*, not timed, not cleared; as developed, its light: drawn')
        self.assertGreater(p.developed[2]['ground after'], 3 * p.developed[0]['ground after'])
        self.assertIn('After Develop: the ground 2', repr(p))
        self.assertIn('the most, 35, at 200, 150', repr(p))
        self.assertAlmostEqual(p.developed[0]['ground changed'], 1, 2)
        with self.assertRaisesRegex(ValueError, 'the finished places are wanted'):
            bench.price(self.w, self.good, lifted, S=S)

    def test_a_lifted_ground(self):
        v = self.good.copy()
        v[:, 170:, 2] += .3
        p = self.named(v)
        self.assertEqual(list(p.worst), ['ground'])
        self.assertAlmostEqual(p.ground['most'], .3, 2)
        self.assertIn('blue +0.30 DN', repr(p))
        self.assertIn('OVER the line', repr(p))
        v[:, 170:, 2] -= .6                                         # darker is no fault of a black ground
        self.assertNotIn('ground', self.named(v).worst)
        v = self.good.copy()
        v[:, 168:176] += .3                                         # near the animal alone: the ring there has it, the mean hides it
        p = self.named(v)
        self.assertGreater(p.ground['most'], .1)
        self.assertLess((v - self.good)[:, 160:].mean(), .1)

    def test_a_dimmed_glint(self):
        v = self.good.copy()
        v[110:131, 100:121] = np.minimum(v[110:131, 100:121], 2600)
        p = self.named(v)
        self.assertEqual(list(p.worst), ['glint dimmed'])
        self.assertEqual(len(p.dimmed), 1)
        self.assertLess(np.hypot(p.dimmed[0]['x'] - 110, p.dimmed[0]['y'] - 120), 6)
        self.assertIn('1 have a top over a tenth lower', repr(p))

    def test_a_rim_round_a_glint_bright_or_dark(self):
        i, j = np.indices((SIDE, SIDE))
        ring = (np.hypot(i - 120, j - 110) > 8) & (np.hypot(i - 120, j - 110) < 12)
        for much, what in ((250, 'bright rim'), (-170, 'dark rim')):
            v = self.good.copy()
            v[ring] += much
            p = self.named(v)
            self.assertIn(what, p.worst)
            self.assertEqual(len(p.worst[what]), 1)
            self.assertNotIn({'bright rim': 'dark rim', 'dark rim': 'bright rim'}[what], p.worst)

    def test_a_hole(self):
        v = self.good.copy()
        v[80:120, 0:40] = 40
        p = self.named(v)
        self.assertEqual((list(p.worst), p.new_dark.sum(), p.drawing), (['new dark'], 1, (0, 0, 1)))

    def test_plain_skin_that_changed_is_named_as_not_known(self):
        w = Made(skin=np.where(np.indices((SIDE, SIDE))[1] < 120, animal(), 200.))
        v = w.planes[SHARP].copy()
        v[80:120, 160:200] += 150
        p = bench.price(w, w.planes[SHARP], v)
        self.assertEqual((list(p.worst), p.unknown.sum()), (['changed where no plane is sharp'], 1))
        self.assertIsNone(p.ground)
        self.assertIn('none found in this place', repr(p))

    def test_a_ground_drawn_by_hand_and_what_cannot_be_taken(self):
        mask = np.zeros((SIDE, SIDE))
        mask[:40, 200:] = 1
        v = self.good.copy()
        v[:40, 200:] += .2
        self.assertEqual(bench.price(self.w, self.good, v, ground=mask).ground['pixels'], 1600)
        for bad in (dict(after=v[:50]), dict(after=v, ground=mask[:9]), dict(after=v, S=object())):
            with self.assertRaises(ValueError):
                bench.price(self.w, self.good, **bad)

    def test_the_map_has_each_fault_in_its_colour(self):
        v = self.good.copy()
        v[80:120, 0:40] += 150
        v[200:240, 80:120] = 30
        m = self.named(v).map
        self.assertEqual(m.shape, (SIDE, SIDE, 3))
        self.assertEqual((m[90, 10].argmax(), m[210, 90].argmax()), (1, 0))


class Uses(unittest.TestCase):
    def test_what_moved_over_white_is_counted_and_told_apart(self):
        """t.used said "4.5 % moved" of a tool that changed nothing that anybody could see."""
        did = sys.modules['bench.shelf'].did
        light = np.full((100, 100, 3), .2)
        light[:10] = 4
        out = light.copy()
        out[:10] = 2                                                # over white before and after
        self.assertIn('10.0 % moved, in the middle by -1.00 stops', did(light, out))
        self.assertIn('; 10.0 % moved over the white of the sensor', did(light, out))
        out[:10] = .9                                               # and this one shows
        self.assertNotIn('white', did(light, out))
        light[:10, :, 2] = .5                                       # a glint that is white in two colours only shows its blue
        out[:10] = [2, 2, .25]
        self.assertNotIn('white', did(light, out))


def lacquer(p, depth=.4, radius=3, *, tint=None):
    return p.light * depth


class WhiteAndNumbers(unittest.TestCase):
    """What a picture says of the function that made it, and the light that it shows as white."""
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-gaps-', dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        env = {'BENCH_STORE': temp.name, 'BENCH_HOME': temp.name}
        if not PROGRAM:
            (Path(temp.name) / 'no-program').write_bytes(b'none')
            env['BENCH_PROGRAM'] = str(Path(temp.name) / 'no-program')
        patch = mock.patch.dict(os.environ, env)
        patch.start()
        self.addCleanup(patch.stop)
        with contextlib.redirect_stdout(io.StringIO()):
            self.S = bench.stack('made')

    def shown_by(self, curve):
        """Develop made up: this curve and nothing else."""
        def crop(picture, rect):
            return np.round(np.clip(curve(picture.code.run(rect)), 0, 1) * 65535).astype(np.uint16)
        with mock.patch.object(sys.modules['bench.develop'].Picture, 'crop', crop), contextlib.redirect_stdout(io.StringIO()) as said:
            return bench.develop(self.S).white(), said.getvalue()

    def test_a_function_with_a_function_or_a_generator_inside_is_taken(self):
        def soft(p):
            return p.light * max(k / 2 for k in range(3))
        self.assertIn("own code 'soft' before", bench.develop(soft, like=self.S).said)

    def test_the_white_of_a_known_curve(self):
        for white in (.5, 1, 13.44):
            self.assertAlmostEqual(self.shown_by(lambda v, w=white: v / w * 254.5 / 255)[0] / white, 1, 2)
        got, said = self.shown_by(lambda v: .8 * v / (v + 1))       # a curve that never gets there
        self.assertIsNone(got)
        self.assertIn('no grey light up to 64 is white here', said)

    def test_a_picture_names_the_numbers_of_its_function(self):
        for more, says in (({}, 'depth 0.4, radius 3, tint None'), ({'handles': {'depth': .25}, 'strength': .5}, 'depth 0.25, radius 3, tint None, strength 0.5')):
            self.assertIn(f"own code 'lacquer' ({says}) before the curve", bench.develop(lacquer, like=self.S, **more).said)

    def test_another_session_reads_the_text_and_the_numbers_of_a_kept_one(self):
        develop = sys.modules['bench.develop']
        def whole(picture):
            picture.folder.mkdir(parents=True, exist_ok=True)
            import tifffile
            tifffile.imwrite(picture.folder / 'whole.tiff', np.zeros((9, 6, 3), np.uint16))
        with mock.patch.object(develop.Picture, 'whole', whole), contextlib.redirect_stdout(io.StringIO()):
            bench.develop(lacquer, like=self.S, handles={'depth': .25}, name='deep')
            kept = develop.named(self.S, 'deep')
        self.assertIn('depth 0.25', kept.said)
        self.assertIn('depth 0.25', kept.text.splitlines()[0])
        self.assertIn('return p.light * depth', kept.text)
        texts = [f'def {name}(p):\n    # {words}\n    return p.light / 2\n' for name, words in (('f', 'first words'), ('g', 'other words'))]
        said = {}
        for n, text in enumerate(texts):                            # one code for the bench, and still two texts
            f = {}
            exec(text, f)
            f = f['fg'[n]]
            f.text = text
            with mock.patch.object(develop.Picture, 'whole', whole), contextlib.redirect_stdout(io.StringIO()):
                bench.develop(f, like=self.S, name=f'kept-{n}')
                said[n] = f'kept-{n}'
        for n, text in enumerate(texts):
            self.assertIn(text, develop.named(self.S, said[n]).text)

    def test_a_kept_one_is_not_shown_the_old_way_up(self):
        develop = sys.modules['bench.develop']
        def whole(picture):
            picture.folder.mkdir(parents=True, exist_ok=True)
            import tifffile
            tifffile.imwrite(picture.folder / 'whole.tiff', np.zeros((*self.S.size[::-1], 3), np.uint16))
        with mock.patch.object(develop.Picture, 'whole', whole), contextlib.redirect_stdout(io.StringIO()):
            bench.develop(lacquer, like=self.S, name='deep')
        self.assertEqual(develop.named(self.S, 'deep').crop((10, 10, 5, 5)).shape, (5, 5, 3))
        kept = develop.named(self.S, 'deep')
        self.S.turn += 2
        self.addCleanup(setattr, self.S, 'turn', self.S.turn - 2)
        with self.assertRaisesRegex(ValueError, 'another way up'):
            kept.crop((10, 10, 5, 5))
        with self.assertRaisesRegex(ValueError, 'another way up'):
            kept.whole()
        with self.assertRaisesRegex(ValueError, 'another way up'):
            bench.sheet(Path(self.S.folder).parent / 'k.png', {'deep': kept}, [('Its back', (300, 450))])

    def test_a_photograph_is_a_column_of_a_sheet_and_its_master_is_not_named(self):
        crop = lambda picture, rect: np.full((rect[3], rect[2], 3), 30000, np.uint16)
        with mock.patch.object(sys.modules['bench.develop'].Picture, 'crop', crop), contextlib.redirect_stdout(io.StringIO()):
            bright = bench.develop(self.S, {'exposure': .7})
            s = bench.sheet(Path(self.S.folder).parent / 's.png', {'as shot': self.S, 'brighter': bright}, [('Its back', (300, 450))])
        self.assertEqual(s.codes.shape[1], 1224)
        foot = ' '.join(s.said)
        self.assertIn('as shot: a master', foot)
        self.assertIn('exposure +0.7', foot)
        self.assertNotIn('layer-on', foot)                          # the name of the master's folder
        self.assertIn('layer-on', s.kept_back['brighter'])
        def tagged(p, tag='layer-on'):
            return p.light
        with mock.patch.object(sys.modules['bench.develop'].Picture, 'crop', crop), contextlib.redirect_stdout(io.StringIO()):
            s = bench.sheet(Path(self.S.folder).parent / 't.png', {'by code': bench.develop(tagged, like=self.S)}, [('Its back', (300, 450))])
        self.assertNotIn('layer-on', ' '.join(s.said))
        sheet = importlib.import_module('bench.sheet')              # a folder called Strehl is in every picture's words
        with mock.patch.object(sheet, '_names', lambda S: {'Strehl', 'plain', 'settings', 'brighter-ones'}):
            for name, kept in (('brighter-one', True), ('brighter-ones', False), ('Brighter-Ones', False)):
                p = bench.develop(tagged, like=self.S, handles={'tag': name})
                self.assertEqual('own code' in sheet._of(p, None)[2](), kept)

    DRAWN = {'id': 4, 'name': 'deeper skin', 'sha256': '0' * 64, 'curve': 'before', 'strength': 1.0, 'marks': ['drawn'],
             'owed': ['NOT TIMED', 'nobody looked at the claws']}

    def words(self, what):
        kind, words = importlib.import_module('bench.sheet')._of(what, None)[1:]
        return words()

    def test_the_foot_tells_what_a_layer_did_to_the_light_and_what_it_owes(self):
        develop = importlib.import_module('bench.develop')
        p = develop.Picture(self.S, develop.numbered(bench.develop(self.S).settings | {'layers': [self.DRAWN]}), full=True)
        said = self.words(p)
        self.assertIn('drawn and NOT TIMED; its light: drawn, NOT TIMED; it still owes: nobody looked at the claws', said)
        p.settings['layers'][0]['owed'][1] = 'look at C:' + '/somebody/claw.png'
        said = self.words(p)
        self.assertRegex(said, r'it still owes, in words that are kept back \(1\)$')
        self.assertIn('somebody', said.full)
        p.settings['layers'][0] |= {'name': 'of 2026-12-03'}        # the picture's words are kept back, its marks are not
        said = self.words(p)
        self.assertIn('kept off this sheet; its light: drawn, NOT TIMED; it still owes', said)
        p.settings['layers'][0]['owed'][1] = 'compare with layer-on'                 # the folder of the master
        said = self.words(p)
        self.assertNotIn('layer-on', said)
        self.assertIn('layer-on', said.full)

    def test_the_masters_own_marks_are_named_apart_and_no_name_hides_them(self):
        develop, renders = importlib.import_module('bench.develop'), importlib.import_module('bench.renders')
        def experiment(p):
            return p.light
        its = mock.Mock(marks=['EXPERIMENT', 'NOT TIMED'], owed=['a look at it'], why=None)
        with mock.patch.object(renders, 'Row', lambda *_: its):
            said = self.words(bench.develop(experiment, like=self.S))
            self.assertIn('its light: not declared; its master: EXPERIMENT, NOT TIMED; it still owes: a look at it', said)
            p = develop.Picture(self.S, develop.numbered(bench.develop(self.S).settings | {'layers': [self.DRAWN]}), full=True)
            self.assertIn('its light: drawn, NOT TIMED; its master: EXPERIMENT, NOT TIMED', self.words(p))
        history = importlib.import_module('bench.history')          # a step of the photograph that is no layer
        with mock.patch.object(history, 'marks_of', lambda _: history.Said(['added'], unknown=['with what the master was made: x'])):
            said = self.words(self.S)
        self.assertRegex(said, 'its light: added$')

    def test_the_foot_and_the_page_tell_what_the_record_of_a_file_says(self):
        import cv2
        root = Path(self.S.folder).parent
        file, bare = root / 'sent.png', root / 'bare.png'
        for f in (file, bare):
            cv2.imwrite(str(f), np.full((900, 900, 3), 90, np.uint8))
        (root / 'sent.png.made.toml').write_text(f'handed = ["a merge by a rule, bounds {"ab12" * 3}", "not timed"]\npicture = "sent.png"\n'
                                                 f'picture_sha256 = "{sha(file.read_bytes())}"\nlayers = ["mixed"]\nowed = ["the claws"]\n', 'utf-8')
        s = bench.sheet(root / 'files.png', {'sent': str(file), 'bare': str(bare)}, [('Its back', (300, 450))])
        foot = ' '.join(s.said)
        self.assertIn('its light: mixed, a merge by a rule, bounds, not timed, NOT CLEARED; it still owes: the claws.', foot)
        self.assertIn('nobody says what was done to its light: no record lies beside it.', foot)
        with contextlib.redirect_stdout(io.StringIO()):
            q = bench.questions(root / 'q.html', [('Better?', [], str(file)), ('Or this?', [], str(bare))])
        page = q.page.read_text('utf-8')
        self.assertEqual(page.count('Of this picture'), 2)
        self.assertIn('Of this picture, nobody says what was done to its light', page)
        self.assertIn('Of this picture, its light: mixed, a merge by a rule, bounds, not timed, NOT CLEARED; it still owes: the claws.', page)

    def finished(self, light, at, marks=()):
        F = importlib.import_module('bench.finish').Finish
        a = object.__new__(F)
        a._all, a._at, a.marks, a.edge, a._made_from = light, at, marks, 1, 'a merge somebody made'
        a._w = types.SimpleNamespace(turn=0, _size=tuple(self.S.size))
        return a

    def test_a_finished_place_says_its_marks_also_through_a_function_that_calls_it(self):
        develop = importlib.import_module('bench.develop')
        a = self.finished(np.full((40, 40, 3), .3, np.float32), (100, 100, 40, 40), ['a merge handed in', 'not timed', 'not cleared'])
        def deeper(p, of=None):
            return a(p) * .9
        def given(p, of=None):
            return of(p) * .9
        class Holds:
            __name__, of = 'holds', None
            def __init__(self, of): self.of = of
            def __call__(self, p): return self.of(p) * .9
        for what in (bench.develop(deeper, like=self.S), bench.develop(given, like=self.S, handles={'of': a}), bench.develop(Holds(a), like=self.S)):
            self.assertEqual(develop.marks_of(what), list(a.marks))     # before it ran: kept pixels are not made again
            self.assertIn('not timed', self.words(what))
        merge = bench.Folded()
        merge.light, merge.rule = np.ones((9, 9, 3), np.float32), {'functions': ['bounds'], 'sha256': 'ab' * 32, 'placebo': None, 'marks': ['not timed']}
        def reads(p):
            return p.light * merge.light.mean()
        self.assertEqual(develop.marks_of(bench.develop(reads, like=self.S)), ['a merge by a rule, bounds abababababab', 'not timed'])
        class Answers(dict):                                        # settings of somebody's own, which answer to any name
            __getattr__ = dict.get
        its, other = Answers(warm=.9), types.SimpleNamespace(rule={'warm': .9})
        def own(p):
            return p.light * its.warm * other.rule['warm']
        self.assertEqual(develop.marks_of(bench.develop(own, like=self.S)), [])
        said = self.words(a)
        self.assertIn('its light: a merge handed in, not timed, not cleared', said)
        self.assertNotIn('not declared', said)

    def test_a_finished_place_lies_under_the_layers_and_not_over_them(self):
        O = importlib.import_module('bench.overlay')
        a = self.finished(np.full((40, 40, 3), .2, np.float32), (100, 100, 40, 40))
        layer = types.SimpleNamespace(at=lambda r: (np.full((r[3], r[2], 3), .6, np.float32), np.full((r[3], r[2]), .5, np.float32)))
        beneath = object.__new__(O.Beneath)
        beneath.S, beneath.over = self.S, [({'strength': 1.0}, layer)]
        rect = (90, 90, 60, 60)
        code = types.SimpleNamespace(S=self.S, marks=[], beneath=beneath)
        out = a(types.SimpleNamespace(light=beneath(rect), at=(90, 90), _code=code))
        self.assertTrue(np.allclose(out[10:50, 10:50], .4))         # half the layer over the finished light
        self.assertTrue(np.array_equal(out[:10], beneath(rect)[:10]))
        code.beneath = None
        self.assertTrue(np.allclose(a(types.SimpleNamespace(light=beneath(rect), at=(90, 90), _code=code))[10:50, 10:50], .2))

    @unittest.skipUnless(PROGRAM, 'NOT RUN: BENCH_PROGRAM names no strehl')
    def test_the_white_of_strehls_own_curve(self):
        with contextlib.redirect_stdout(io.StringIO()):
            plain, bright = bench.develop(self.S).white(), bench.develop(self.S, {'exposure': 1}).white()
        self.assertAlmostEqual(plain / bright, 2, 1)                # a stop more, and half the light is white


class ManyQuestions(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-gaps-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def ask(self, asks, name='q.html', **more):
        with contextlib.redirect_stdout(io.StringIO()):
            return bench.questions(self.root / name, asks, **more)

    def test_the_page_has_them_all_and_the_answers_are_kept(self):
        q = self.ask([('May it begin?', ['yes', 'no & wait']), ('Is it whole?', [], np.full((9, 16, 3), 90, np.uint8)), 'Its name?'], foot='Else I wait.')
        page = q.page.read_text('utf-8')
        for words in ('1. May it begin?', 'value="no &amp; wait"', '2. Is it whole?', 'data:image/jpeg', '3. Its name?', 'Else I wait.'):
            self.assertIn(words, page)
        self.assertEqual((q.open, q.answers), ([1, 2, 3], {}))
        mark = json.loads(q.file.read_text('utf-8'))['mark']
        q.read(f'Questions {mark}\n1: yes. but slowly\n3: Barnaby')
        q.read('2) it is', by='somebody')
        again = bench.questions(q.file)
        self.assertEqual((again.answers, again.open), ({1: 'yes. but slowly', 2: 'it is', 3: 'Barnaby'}, []))
        self.assertIn('Barnaby', repr(again))

    def test_a_text_of_another_page_or_without_a_number_is_refused(self):
        q = self.ask(['One?'])
        for text, says in (('Questions 00000000\n1: yes', 'another page'), ('yes', 'names no question'), ('2: yes', 'no question 2')):
            with self.assertRaisesRegex(ValueError, says):
                q.read(text)
        self.assertEqual(bench.questions(q.file).answers, {})

    def test_a_condition_stays_with_its_answer_and_prose_is_no_answer(self):
        q = self.ask(['One?', 'Two?', 'Three?'])
        q.read('1: yes\nbut only the left side\n\n2:no\nat most 1.5 hours')
        self.assertEqual(q.answers, {1: 'yes but only the left side', 2: 'no at most 1.5 hours'})
        for prose in ('1.5 hours at most', '3:30 works for me', 'as you like\n1: yes'):
            with self.assertRaisesRegex(ValueError, 'names no question|begins with a figure'):
                q.read(prose)
        self.assertEqual(len(bench.questions(q.file)._said), 1)
        q.read('3: 5 mm')
        self.assertEqual(q.answers[3], '5 mm')
        q.read('1: yes\n1: no')                                      # both are kept, none is chosen for him
        self.assertEqual(q.answers[1], 'yes no')

    def test_no_answer_is_glued_to_the_one_above(self):
        q = self.ask(['One?', 'Two?', 'Three?'])
        for text in ('1: yes\n2 no', '1: yes\n2 - no', '1: yes\n2:5 mm', '1: yes\n1.5 hours at most', '1: yes 2: no', '1: yes, 2) no', '1: yes\nand 2: no', '1: yes, 2:no', '1: yes\nq2 no'):
            with self.assertRaisesRegex(ValueError, 'Nothing was kept'):
                q.read(text)
        self.assertEqual(q.open, [1, 2, 3])
        q.read('1: yes\nq2: no')
        self.assertEqual(q.answers, {1: 'yes', 2: 'no'})
        q.read('1: yes\n2:\nno\n3:')
        self.assertEqual((q.answers, q.open), ({1: 'yes', 2: 'no'}, [3]))
        q.read(f'Questions {q._mark}\n1: yes. as in 2: above')         # the page itself knows where an answer ends
        self.assertEqual(q.answers[1], 'yes. as in 2: above')

    def test_a_page_is_opened_by_either_of_its_files_and_a_mistaken_list_is_refused(self):
        q = self.ask(['One?'])
        self.assertEqual(bench.questions(q.page).asked, ['One?'])
        for asks in ('One?', [('One?', [], None, 'more')]):
            with self.assertRaises(ValueError):
                self.ask(asks, name='r.html')
        self.assertFalse((self.root / 'r.html').exists())

    @unittest.skipUnless(EDGE, 'NOT RUN: no browser that runs without a window was found')
    def test_the_page_itself_writes_what_was_tapped_and_typed(self):
        q = self.ask([('One?', ['yes', 'no']), ('Two?', ['a', 'b']), 'Three?'])
        page = q.page.read_text('utf-8').replace('</html>', """<script>
            const tap = k => document.querySelectorAll('input')[k].click();
            tap(0); tap(3); tap(3); tap(1);
            document.getElementById('w1').value = 'but  only\\nthe left';
            document.getElementById('w3').value = 'the head';
            document.getElementById('w3').dispatchEvent(new Event('input', {bubbles: true}));
            document.title = 'GAVE' + document.getElementById('text').value + 'END';</script></html>""")
        trial = self.root / 'trial.html'
        trial.write_text(page, 'utf-8')
        said = subprocess.run([EDGE, '--headless=new', '--disable-gpu', f'--user-data-dir={self.root / "edge"}', '--dump-dom', trial.as_uri()],
                              capture_output=True, encoding='utf-8', timeout=90).stdout
        q.read(re.search('GAVE(.*?)END', said, re.S)[1])
        self.assertEqual(q.answers, {1: 'no. but only the left', 3: 'the head'})      # the second tap took b back

    def test_a_page_has_the_name_that_it_says_and_a_lost_file_is_named(self):
        with self.assertRaisesRegex(ValueError, 'an .html file'):
            self.ask(['One?'], name='one.htm')
        q = self.ask(['One?'], name='one.html')
        q.file.unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'holds the questions'):
            q.read('1: yes')

    def test_two_who_answer_at_once_lose_nothing_and_a_failed_page_leaves_nothing(self):
        q = self.ask(['One?', 'Two?'])
        both = [bench.questions(q.file) for _ in range(8)]
        with contextlib.redirect_stdout(io.StringIO()), concurrent.futures.ThreadPoolExecutor(8) as pool:
            list(pool.map(lambda v: v[1].read(f'1: answer {v[0]}'), enumerate(both)))
        self.assertEqual(len(bench.questions(q.file)._said), 8)
        there = sorted(p.name for p in self.root.iterdir())
        with mock.patch.object(Path, 'write_text', side_effect=OSError('the disk is full')), self.assertRaises(OSError):
            self.ask(['One?'], name='full.html')
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), there)

    def test_what_must_not_leave_the_house_does_not(self):
        import tifffile
        tifffile.imwrite(self.root / 'light.tif', np.zeros((9, 9, 3), np.float32))
        for asks, more in ((['Is C:' + '/somebody/pictures/one.tiff the one?'], {}), ([('Which?', ['the one of 2026-12-03'])], {}),
                           (['Which?'], {'foot': 'see www.' + 'example.com'}), ([('Which?', [], self.root / 'light.tif')], {}),
                           ([('Which?', [], np.zeros((9, 9), np.float32))], {}), ([], {}), ([('Which?', 'yes')], {})):
            with self.assertRaises(ValueError):
                self.ask(asks, **more)
        self.assertEqual([p.name for p in self.root.iterdir()], ['light.tif'])
        self.ask(['One?'])
        with self.assertRaises(FileExistsError):
            self.ask(['Two?'])


class Sheets(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.w = Made(skin=animal())
        cls.a, cls.b = cls.w.planes[SHARP], cls.w.planes[SHARP + 4]

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-gaps-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)

    def sheet(self, columns=None, rows=None, name='s.png', **more):
        return bench.sheet(self.root / name, columns or {'today': self.a, 'the cure': self.b, 'a shot': self.a},
                           rows or [('A glint', (110, 120))], **{'w': self.w, 'size': 100} | more)

    def test_light_of_another_place_of_one_size_is_refused(self):
        def window(x, stack=('one',)):
            w = Made(skin=animal())
            w.about, w._place, w._size, w.folder = {'stack': list(stack), 'sites': range(12)}, [x, 0, SIDE, SIDE], [9 * SIDE] * 2, self.root
            w._rect, w.where = w._place, lambda i, j: (x + j, i)
            return w
        w, far, other = window(0), window(60), window(0, ('two',))
        def fold(of):
            a = bench.Folded()
            a.light, a._place_of, a.numbers, a._of = of.planes[SHARP], bench._whose(of), of.numbers, len(of.numbers)
            return a
        lying = importlib.import_module('bench.finish')._lying
        for name, call in (('sheet', lambda a: self.sheet(columns={'a': a}, name='x.png', w=w)), ('drawing', lambda a: bench.drawing(w, a)),
                           ('price', lambda a: bench.price(w, w.planes[SHARP], a)), ('finish', lambda a: lying(w, a)),
                           ('blind', lambda a: bench.blind(w, {'one': w.planes[SHARP], 'two': a}, rows=1, size=32, out=self.root)),
                           ('seam', lambda a: bench.seam(fold(w), np.arange(SIDE * SIDE).reshape(SIDE, SIDE) % SIDE < 90, a))):
            for a in (fold(far), fold(other)):
                with self.subTest(name), self.assertRaisesRegex(ValueError, 'another window|two windows'):
                    call(a)
        F, mark = importlib.import_module('bench.finish'), {'functions': ['bounds'], 'sha256': '1234567890' * 7, 'placebo': None, 'marks': ['not timed', 'not cleared']}
        w.store, w.program = self.root, None                        # and by the call itself, also where a rule made the merge
        for rule in (None, mark):
            a = fold(far)
            a.rule = rule
            with self.subTest(rule=rule), mock.patch.object(F, '_program', str), mock.patch.object(F, '_run', side_effect=AssertionError('it ran')), \
                    self.assertRaisesRegex(ValueError, 'another window'):
                bench.finish(w, light=a)
        old = fold(w)
        self.sheet(columns={'a': old}, w=w)
        w.turn = 2                                                  # the same window, turned after the fold
        with self.assertRaisesRegex(ValueError, 'turned otherwise'):
            bench.drawing(w, old)

    def test_the_foot_says_what_else_made_a_finished_place(self):
        F, R = importlib.import_module('bench.finish'), importlib.import_module('bench').RENDER
        w = types.SimpleNamespace(recipe={}, about={'switches': R | {'STREHL_CACHE_DIR': 'x', 'STREHL_DECODE_THREADS': '4'}})
        self.assertEqual(F._made_from(w, None, None), "the window's own merge")
        w.about['switches'] |= {'STREHL_HIGHLIGHT_REPORT': 'C:/a/b.json', 'STREHL_UI_PROGRESS': '1'}     # they change no pixel
        self.assertEqual(F._made_from(w, None, None), "the window's own merge")
        w.about['switches'] |= {'STREHL_GLINT_LAYER': 'off'}
        words = F._made_from(w, None, None, measured='x.json', alone=True, same_build=False)
        for said in ('filled under STREHL_GLINT_LAYER=off', 'a file that was handed in', 'this place alone', 'another build'):
            self.assertIn(said, words)
        self.assertNotIn('CACHE', words)
        w.recipe = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
        self.assertIn('filled under STREHL_GLINT_LAYER=off, STREHL_PYRAMID_COARSE_EVIDENCE=relative-contrast', F._made_from(w, None, None))
        a = bench.Folded()                                          # what the fill had stands last, and once
        a.numbers, a._of, a._filled = [1, 2], 2, bench._filled_with(w)
        words = F._made_from(w, {'STREHL_GLINT_LAYER_RADIUS': '8'}, a)
        self.assertRegex(words, '^a merge of all 2 planes, STREHL_GLINT_LAYER_RADIUS=8, in a window filled under [^,]*, [^,]*$')
        self.assertIn('filled under', a._source)
        plain = types.SimpleNamespace(recipe={}, about={'switches': dict(R)})      # the same place, filled plainly
        self.assertRegex(F._made_from(plain, None, a), 'relative-contrast, and finished in a window filled plainly$')
        a._filled = ''
        self.assertRegex(F._made_from(w, None, a), '^a merge of all 2 planes, and finished in a window filled under .*relative-contrast$')
        with mock.patch.object(sys.modules['bench.closed'], '_register', dict):     # a checkout without the engine's source
            self.assertNotIn('a/b.json', bench._filled_with(w))
        w.about['switches'] |= {'STREHL_DEFECT_MAP': 'C:/a/map.tiff'}                 # a file that changes pixels
        self.assertIn('STREHL_DEFECT_MAP=a file', bench._filled_with(w))
        self.assertIn(', STREHL_DEFECT_MAP=a file', bench._other(w, {'STREHL_DEFECT_MAP': 'maps/secret.tiff'}))
        del w.about['switches']['STREHL_RESTORE_GLINTS']
        self.assertIn('STREHL_RESTORE_GLINTS=not set', bench._filled_with(w))

    def test_the_foot_says_that_a_rule_made_a_merge(self):
        w = types.SimpleNamespace(recipe={}, numbers=[1, 2], planes=[], program=None, folder=self.root, store=self.root, about={}, turn=0)
        mark = {'functions': ['bounds'], 'sha256': '1234567890' * 7, 'placebo': 24, 'marks': ['not timed', 'not cleared']}
        def folded(*_):
            a = bench.Folded()
            a.rule = mark
            return a
        with mock.patch.multiple(bench, _run=mock.Mock(return_value=''), _folded=folded, _rule_command=lambda *_: [], _program=str):
            a = bench.fold(w, rule='fn bounds() {}', placebo=24)
        says = 'by a rule of its own (bounds, a placebo 24 planes on), not timed, not cleared'
        self.assertIn(says, a._source)
        self.assertIn(says, importlib.import_module('bench.finish')._made_from(w, None, a))
        self.assertNotIn('1234567', a._source)                      # a foot refuses figures as long as a serial number

    def test_a_sheet_is_there_whole_or_not_at_all(self):
        def ends(file, codes):
            Path(file).write_bytes(b'half')
            raise OSError('the disk is full')
        with mock.patch.object(sys.modules['bench.sheet'], 'save', ends), self.assertRaises(OSError):
            self.sheet()
        self.assertEqual(list(self.root.iterdir()), [])

    def test_its_letters_outlive_the_folder_that_kept_them(self):
        F = importlib.import_module('bench.faces')
        F._kept.cache_clear()
        with tempfile.TemporaryDirectory(dir=self.root) as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            self.sheet(name='one.png')
        with tempfile.TemporaryDirectory(dir=self.root, ignore_cleanup_errors=True) as t, mock.patch.dict(os.environ, BENCH_STORE=t):
            F._letters.cache_clear()
            self.sheet(name='two.png')
        F._kept.cache_clear(), F._letters.cache_clear()

    def test_it_is_as_wide_as_a_telephone_and_its_pixels_are_the_places_own(self):
        import cv2
        s = self.sheet(rows=[('A glint', (110, 120), 'as it is', '2 stops brighter'), ('Skin', (100, 100))])
        self.assertEqual(s.codes.shape[1], 1224)
        self.assertTrue(np.array_equal(cv2.imread(str(s.file))[..., ::-1], s.codes))
        cut = s.cuts['A glint', 'as it is']
        self.assertEqual({v.shape for v in cut.values()}, {(100, 100, 3)})
        self.assertTrue(np.array_equal(cut['today'], cut['a shot']))            # one light for the whole row
        white = max(np.percentile(v[70:170, 60:160], 99) for v in (self.a, self.b))
        lin = np.clip(self.a[70:170, 60:160] / white, 0, 1)
        want = np.where(lin <= .0031308, lin * 12.92, 1.055 * lin ** (1 / 2.4) - .055) * 255
        self.assertLess(np.abs(cut['today'].astype(float) - want).max(), .51)
        large = cut['the cure'].repeat(4, 0).repeat(4, 1)                       # each pixel 4 x 4, and nothing smoothed
        x = 412
        self.assertTrue(any(np.array_equal(s.codes[y:y + 400, x:x + 400], large) for y in range(s.codes.shape[0] - 400)))
        bright, plain = s.cuts['A glint', '2 stops brighter']['today'].astype(int), cut['today'].astype(int)
        self.assertTrue((bright >= plain).all() and (bright > plain).any())

    def test_the_foot_names_every_column_and_what_the_pictures_are(self):
        s = self.sheet(foot='Chosen by lot.')
        for words in ('Chosen by lot.', 'without a source, and so named by whoever made this sheet: today, the cure, a shot.', '100 x 100 pixels, drawn 4 times larger', 'before the finish'):
            self.assertIn(words, ' '.join(s.said))
        self.assertIn('1224 x', repr(s))

    def test_a_list_gives_one_for_each_row_and_two_columns_are_drawn_larger(self):
        s = self.sheet({'shot': [self.a, self.b], 'today': self.b}, [('one', (110, 120)), ('two', (110, 120))])
        self.assertFalse(np.array_equal(s.cuts['one', 'as it is']['shot'], s.cuts['one', 'as it is']['today']))
        self.assertTrue(np.array_equal(s.cuts['two', 'as it is']['shot'], s.cuts['two', 'as it is']['today']))
        self.assertIn('drawn 6 times larger', ' '.join(s.said))
        with self.assertRaisesRegex(ValueError, 'a list of 2, and there are 1 rows'):
            self.sheet({'shot': [self.a, self.b]}, [('one', (110, 120))], name='t.png')

    def test_it_never_writes_over_a_file_and_leaves_none_when_it_refuses(self):
        s = self.sheet()
        before = Path(s.file).read_bytes()
        with self.assertRaises(FileExistsError):
            self.sheet()
        self.assertEqual(Path(s.file).read_bytes(), before)
        for more, says in ((dict(rows=[('edge', (10, 120))]), 'not all in the window'), (dict(rows=[('x', (110, 120), 'huge')]), 'shown as it is'),
                           (dict(rows=[((110, 120), 'x')]), "'its title'"), (dict(w=None), 'does not know its place'),
                           (dict(columns={'a': self.a[:50]}), 'is not the light of')):
            with self.assertRaisesRegex(ValueError, says):
                self.sheet(name='t.png', **more)
        with self.assertRaisesRegex(ValueError, 'is a .png'):
            self.sheet(name='t.jpg')
        self.assertEqual([p.name for p in self.root.iterdir()], ['s.png'])

    def test_no_word_on_a_sheet_tells_a_path_or_a_day(self):
        path = 'C:' + '/somebody/pictures/one.tiff'
        for more in (dict(foot='see www.' + 'example.com'), dict(rows=[('of 2026-12-03', (110, 120))]), dict(columns={path: self.a})):
            with self.assertRaisesRegex(ValueError, 'leaves the house'):
                self.sheet(**more)
        self.assertEqual(list(self.root.iterdir()), [])

    def test_what_the_letters_or_the_width_cannot_show_is_refused(self):
        for more, says in ((dict(foot='\u4e2d'), 'no shape for'), (dict(rows=[('w' * 200, (110, 120))]), 'wider than'),
                           (dict(columns={f'c{k}': self.a for k in range(30)}), 'wide='), (dict(size=600), 'size='),
                           (dict(rows=[('one', (110, 120)), ('one', (100, 100))]), 'two rows')):
            with self.assertRaisesRegex(ValueError, says):
                self.sheet(**more)
        self.assertEqual(list(self.root.iterdir()), [])

    def stubbed(self, sizes, said='made up', at=None):
        """Columns of developed pictures of these sizes, without Strehl."""
        class Picture:
            S, name, flat = None, 'a picture', False
            crop = lambda self, rect: np.zeros((rect[3], rect[2], 3), np.uint16)
            size = lambda self: self.sized
        def one(size):
            p = Picture()
            p.picture, p.sized, p.said = p, size, said
            what = lambda p: p.light
            if at:
                what._at, what.edge = at, 0
            sides[id(what)] = p
            return what
        sides, module = {}, importlib.import_module('bench.sheet')
        self.addCleanup(setattr, module, '_side', module._side)
        module._side = lambda what, opts, quick: sides[id(what)]
        return {f'picture {k}': one(size) for k, size in enumerate(sizes, 1)}

    def test_pictures_of_unequal_frames_are_not_shown_as_one_place(self):
        with self.assertRaisesRegex(ValueError, '900 x 900.*450 x 450'):
            self.sheet(self.stubbed([(900, 900), (450, 450)]))
        s = self.sheet(self.stubbed([(900, 900), (900, 900)]))
        self.assertIn('not checked', ' '.join(s.said))
        self.assertNotIn('same light', ' '.join(s.said))

    def test_another_row_may_show_a_picture_of_another_size(self):
        a, b = self.stubbed([(900, 900), (450, 450)]).values()
        self.sheet({'one': [a, b], 'two': [a, b]}, [('large', (110, 120)), ('small', (110, 120))])

    def test_a_value_that_is_no_number_does_not_blacken_the_row(self):
        bad = self.b.copy()
        bad[118:122, 108:112] = np.nan
        with self.assertRaisesRegex(ValueError, "'the cure'.*no number"):
            self.sheet({'today': self.a, 'the cure': bad})
        self.assertEqual(list(self.root.iterdir()), [])

    def test_outside_a_finished_place_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'outside what was finished'):
            self.sheet(self.stubbed([(900, 900)], at=(100, 100, 200, 200)))

    def test_a_finished_place_says_what_it_was_made_from(self):
        finish = importlib.import_module('bench.finish')
        w = mock.Mock(about={}, recipe={'STREHL_A': '1', 'STREHL_B': '2'})
        merge = types.SimpleNamespace(_source='merge of planes 3 to 7 alone, 5 of the 16 that the window holds')
        for recipe, light, says in ((None, None, 'the window\'s own merge'), ({'STREHL_A': '3', 'STREHL_B': '2'}, None, 'the window\'s own merge, STREHL_A=3'),
                                    ({'STREHL_A': '1'}, None, 'STREHL_B=as the engine has it'), (None, merge, 'a merge of planes 3 to 7 alone'),
                                    ({'STREHL_GLINT_LAYER': 'off'}, self.a, 'light that was handed in without a source, STREHL_GLINT_LAYER=off')):
            self.assertIn(says, finish._made_from(w, recipe, light))
        given = bench.Folded()
        given.light, given.numbers, given._of = self.a, [3, 4], 16
        with self.assertRaisesRegex(ValueError, 'four shots'):      # it is taken as light, and only this window is not
            finish._lying(mock.Mock(about={'sites': []}, _rect=[0, 0, 9, 9], turn=0), given)
        with self.assertRaisesRegex(ValueError, 'finished already'):
            finish._lying(w, object.__new__(finish.Finish))
        develop = importlib.import_module('bench.develop')
        for made in (develop.Picture, develop.Kept, develop.Finished, sys.modules['bench.photograph'].Stack):
            with self.assertRaisesRegex(ValueError, 'picture|photograph'):
                finish._lying(w, object.__new__(made))
        columns = self.stubbed([(900, 900), (900, 900)], at=(0, 0, 900, 900))
        for what, source in zip(columns.values(), ('light that was handed in without a source', 'the window\'s own merge, STREHL_A=C:' + '/somebody/a.txt')):
            what._made_from = source
        s = self.sheet(columns)
        self.assertIn('picture 1: a finished place from kept shots, a preview and no whole render; made from light that was handed in without a source.', s.said)
        self.assertNotIn('somebody', ' '.join(s.said))
        self.assertIn('somebody', s.kept_back['picture 2'])

    def test_each_line_of_the_foot_stands_by_itself(self):
        real, lines = importlib.import_module('bench.sheet')._Page.type, []
        with mock.patch.object(importlib.import_module('bench.sheet')._Page, 'type', lambda page, text, *a, **k: (lines.append(text), real(page, text, *a, **k))[1]):
            s = self.sheet({'one': [self.a], 'two': self.b}, foot='Chosen by lot.')
        self.assertEqual(lines[-len(s.said):], s.said)

    def test_the_foot_keeps_back_what_would_tell_a_file_or_a_folder(self):
        for told in ('the file somebodys-beetle.png', "master x; own code 'of 2026-12-03'"):
            s = self.sheet(self.stubbed([(900, 900)], said=told), name=f'{len(told)}.png')
            self.assertNotIn(told, ' '.join(s.said))
            self.assertIn('picture 1: a finished picture', ' '.join(s.said))
            self.assertEqual(s.kept_back, {'picture 1': told})
            self.assertIn(told, repr(s))

    def test_a_merge_beside_a_developed_picture_is_refused(self):
        class Picture:
            S, picture, name, flat = None, None, 'a picture', False
            crop = lambda self, rect: np.zeros((rect[3], rect[2], 3), np.uint16)
            size = lambda self: (SIDE, SIDE)
        side = Picture()
        side.picture = side
        side.said = 'made up'
        module = importlib.import_module('bench.sheet')
        real, module._side = module._side, lambda what, opts, quick: side
        self.addCleanup(setattr, module, '_side', real)
        with self.assertRaisesRegex(ValueError, "'today' is a merge.*'finished' is as Strehl develops it"):
            self.sheet({'today': self.a, 'finished': lambda p: p.light})
        s = self.sheet({'finished': lambda p: p.light, 'again': lambda p: p.light})
        self.assertIn('finished: made up', ' '.join(s.said))
        self.assertNotIn('before the finish', ' '.join(s.said))


if __name__ == '__main__':
    unittest.main(verbosity=2)

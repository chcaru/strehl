"""`arms`, the strength of the drawing by size in `drawing`, and the table of `price`. On made pictures, with truth known and faults put in on
purpose. Run: python scripts/test-bench-arms.py

No engine is needed. With BENCH_PROGRAM, a strehl built from this source, arms of the made beetle are merged as well: that takes the graphics
card, so follow the rules of your PC for sharing it.
"""
import contextlib
import hashlib
import io
import json
import os
from pathlib import Path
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

import bench.strength as S                                         # noqa: E402

A, F = (sys.modules[f'bench.{n}'] for n in ('arms', 'finish'))
PROGRAM = os.environ.get('BENCH_PROGRAM')
SIDE, PLANES, SHARP, WHITE = 240, 26, 12, 14848.
HAZE, PITS = 'STREHL_PYRAMID_COARSE_EVIDENCE', 'STREHL_PYRAMID_PITS'
sha = lambda data: hashlib.sha256(data).hexdigest()
colours = lambda a: np.repeat(np.asarray(a, np.float32)[..., None], 3, 2)
noise_of = lambda light: 1.8 + .4 * np.maximum(light, 0)


def rough(size=1., seed=5, much=40):
    """Skin of 200 DN with drawing of one size."""
    a = blur(np.random.default_rng(seed).standard_normal((SIDE, SIDE)), size)
    return 200 + much * a / a.std()


def glints(skin, light=4000):
    i, j = np.indices(skin.shape)
    skin = skin.copy()
    for y, x in ((60, 60), (120, 110), (190, 50)):
        skin[np.hypot(i - y, j - x) < 4] = light
    return skin


class Made:
    """A window in memory: a skin sharp in two planes and blurred more in each beside them, with the sensor's noise."""

    def __init__(self, skin=None, soft=.9, noise=1., said=1., planes=PLANES, add=None):
        lot = np.random.default_rng(5)
        self.turn, self.shape, self._rect, self._size = 0, (SIDE, SIDE), [0, 0, SIDE, SIDE], [SIDE, SIDE]
        self.skin, self.numbers, self.planes, self.said, self.read = rough() if skin is None else skin, [40 + k for k in range(planes)], [], said, 0
        for k in range(planes):
            off = max(SHARP - k, k - SHARP - 1, 0)
            p = (blur(self.skin, soft * off) if off else self.skin) + (add(k) if add else 0)
            self.planes.append(colours(p + noise * np.sqrt(noise_of(p)) * lot.standard_normal(self.shape)))
        self.whole, self.wide, self.about = self.planes[SHARP], self, {}

    def _both(self, k):
        self.read += 1
        return self.planes[k], (self.said * noise_of(self.planes[k][..., 1])).astype(np.float32)

    def where(self, i, j):
        return j, i


class Strengths(unittest.TestCase):
    """drawing(w, ..., sizes=True): how strongly, by size."""
    @classmethod
    def setUpClass(cls):
        cls.w = Made(noise=.5)
        cls.skin = colours(cls.w.skin)

    def test_the_skin_reads_one_and_soft_strong_and_flat_read_what_they_are(self):
        soft, strong, flat = colours(blur(self.w.skin, .7)), self.skin + .3 * (self.skin - colours(blur(self.w.skin, 6))), np.full_like(self.skin, 200)
        grain = self.skin + colours(np.random.default_rng(9).standard_normal(self.w.shape) * 9)
        d = bench.drawing(self.w, {'skin': self.skin, 'soft': soft, 'strong': strong, 'flat': flat, 'grain': grain})
        self.assertEqual(d.withheld, {})
        for size in S.SIZES:
            self.assertAlmostEqual(d.middle['skin'][size], 1, delta=.03, msg=size)
            self.assertAlmostEqual(d.middle['strong'][size] / d.middle['skin'][size], 1.3, delta=.06, msg=size)
            self.assertAlmostEqual(d.middle['flat'][size], 0, delta=.02, msg=size)
            self.assertAlmostEqual(d.middle['grain'][size], d.middle['skin'][size], delta=.03, msg=size)
            self.assertLess(d.middle['soft'][size], .97, msg=size)
        self.assertLess(d.middle['soft']['finest'], d.middle['soft']['fine'])
        self.assertLess(d.middle['soft']['fine'], d.middle['soft']['middle'])
        self.assertGreater(d.cells.sum(), 30)
        self.assertEqual(set(np.unique(d.planes[d.cells])), {40 + SHARP})

    def test_one_picture_alone_and_the_map_as_before(self):
        self.assertIsInstance(bench.drawing(self.w, self.skin, sizes=True), S.Strength)
        self.assertIsInstance(bench.drawing(self.w, self.skin, glints=False), S.Strength)
        self.assertNotIsInstance(bench.drawing(self.w, self.skin), S.Strength)
        with self.assertRaisesRegex(ValueError, 'names no picture'):
            bench.drawing(self.w, {})

    def test_a_size_without_drawing_is_withheld_and_the_others_are_told(self):
        """Skin whose drawing is coarse: the finest size holds the shots' noise alone."""
        w = Made(rough(3.))
        d = bench.drawing(w, {'skin': colours(w.skin)})
        self.assertIn('finest', d.withheld)
        self.assertIsNone(d.middle['skin']['finest'])
        self.assertIsNone(d.together['skin']['finest'])
        self.assertNotIn('middle', d.withheld)
        self.assertAlmostEqual(d.middle['skin']['middle'], 1, delta=.03)
        self.assertIn('withheld', repr(d))
        self.assertIn('WITHHELD, finest:', repr(d))

    def test_drawing_so_coarse_that_the_known_blur_does_not_show_is_withheld(self):
        w = Made(rough(6.6, much=90), noise=.02, soft=4.)
        d = bench.drawing(w, {'skin': colours(w.skin)}, cell=24)
        self.assertRegex(d.withheld['middle'], 'the blurred shots read 0.9.*no less than the sharp')

    def test_the_grain_of_the_shots_themselves_is_named(self):
        w = Made(rough(2.2, much=60), noise=1.3)
        d = bench.drawing(w, {'one shot': w.planes[SHARP]})
        self.assertRegex(' '.join(d.withheld.values()), "the shots' own grain counts for drawing")

    def test_a_broken_measure_is_caught_by_each_control(self):
        real = S.bands
        broken = {'flat grain reads': lambda v: {n: b + .5 for n, b in real(v).items()},
                  'grain that was added reads as': lambda v: {n: np.abs(b) for n, b in real(v).items()},
                  'as strongly read': lambda v: {n: np.clip(b, -.3, .3) for n, b in real(v).items()}}
        for says, bands in broken.items():
            with mock.patch.object(S, 'bands', bands):
                w = Made(noise=.3)
                self.assertIn(says, ' '.join(bench.drawing(w, {'skin': colours(w.skin)}).withheld.values()), says)

    def test_too_few_cells_say_nothing(self):
        flat = np.full((SIDE, SIDE), 200.)
        flat[:40, :80] = rough()[:40, :80]
        w = Made(flat)
        d = bench.drawing(w, {'skin': colours(flat)})
        self.assertLess(d.cells.sum(), S.FEW)
        self.assertEqual(set(d.withheld), set(S.SIZES))
        self.assertIn('only', d.withheld['fine'])

    def test_cells_with_light_over_white_are_told_apart(self):
        w = Made(glints(rough(), 30000))
        torn = colours(w.skin)
        torn[w.skin > 10000] = 3000
        d = bench.drawing(w, {'torn': torn, 'skin': colours(w.skin)}, cell=20)
        with_, without = (d.apart['torn'][f'{q} clipped light']['fine'][0] if d.apart['torn'][f'{q} clipped light']['fine'] else None for q in ('with', 'without'))
        self.assertTrue(0 < d.clipped.sum() < d.cells.sum())
        self.assertAlmostEqual(without, 1, delta=.04)
        self.assertTrue(with_ is None or with_ < .6)
        i, j = np.argwhere(d.clipped)[0]
        x, y = d.where(i, j)
        self.assertLess(min(np.hypot(y - a, x - b) for a, b in ((60, 60), (120, 110), (190, 50))), 24)

    def test_glints_left_out(self):
        w = Made(glints(rough()))
        torn = colours(w.skin)
        i, j = np.indices(w.shape)
        for y, x in ((60, 60), (120, 110), (190, 50)):
            torn[np.hypot(i - y, j - x) < 6] = 200
        with_, without = (bench.drawing(w, {'torn': torn}, glints=g) for g in (True, False))
        self.assertLess(with_.together['torn']['fine'], .7)
        self.assertAlmostEqual(without.together['torn']['fine'], 1, delta=.04)
        self.assertIn('glints left out', repr(without))
        self.assertLess(S._blur(w._measured['shots', 40, False].keep, 1)[60, 60], .01)

    def test_the_shots_are_named_and_two_that_differ_are_warned_of(self):
        alike = bench.drawing(self.w, {'skin': self.skin})
        self.assertGreater(alike.shots['parted'], .9)
        self.assertFalse([t for t in alike.warnings if 'differ' in t])
        self.assertIn(f'neighbours among the planes {40 + SHARP} to', repr(alike))
        odd = Made(noise=.1)
        odd.planes[SHARP + 1] = colours(200 + .5 * (odd.planes[SHARP + 1][..., 1] - 200))       # alike, and drawn weaker
        d = bench.drawing(odd, {'skin': colours(odd.skin)})
        self.assertRegex(' '.join(d.warnings), 'the two shots differ much: the weaker one draws 0.[5-7]')
        self.assertIn('WARNING', repr(d))

    def test_coarse_steps_of_focus_are_warned_of(self):
        self.assertIn('the focus steps are coarse', ' '.join(bench.drawing(Made(soft=2.), {'skin': self.skin}).warnings))
        near = Made(soft=.12, planes=60)
        self.assertNotIn('focus steps', ' '.join(bench.drawing(near, {'skin': colours(near.skin)}).warnings))

    def test_blurred_light_that_passes_is_left_out_and_counted(self):
        """A rim that stands in every plane on the left: nothing there is sharp in one plane alone."""
        i, j = np.indices((SIDE, SIDE))
        w = Made(np.where(j < 120, 200., rough()), noise=.5, add=lambda k: np.where(j < 120, rough(seed=8) - 200, 0))
        d = bench.drawing(w, {'skin': colours(w.skin)}, cell=24)
        self.assertFalse(d.cells[:, :4].any())
        self.assertTrue(d.cells[:, 6:].any())
        self.assertGreater(d.rims, 6)
        self.assertNotAlmostEqual(d.with_rims['skin']['fine'][1], d.together['skin']['fine'], 1)

    def test_what_each_size_weighs_is_measured(self):
        self.assertEqual({n: round(S.wave_of(n), 1) for n in S.SIZES}, {'finest': 2.0, 'fine': 5.2, 'middle': 10.5, "judge's": 6.9})
        fine, coarse = (bench.drawing(w, {'skin': colours(w.skin)}).waves["judge's"][1] for w in (Made(rough(1.)), Made(rough(2.5))))
        self.assertLess(fine, coarse)

    def finished(self, light, numbers):
        rgb = np.maximum(light, 0) @ np.linalg.inv(self.forth(numbers)).T
        return types.SimpleNamespace(light=rgb.astype(np.float32), edge=256, merge=light, _numbers_from=numbers)

    @staticmethod
    def forth(numbers):
        xyz = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
        n = np.array(numbers['matrix'][0]) @ xyz
        return WHITE * n / n.sum(1, keepdims=True) / np.array(numbers['gains'])[:, None]

    def test_a_finished_place_is_led_back_to_the_cameras_green(self):
        numbers = {'gains': [1.78, 1., 2.57], 'matrix': [[[.82, -.2976, -.0719], [-.4296, 1.2053, .2532], [-.0429, .1282, .5774]], 'made']}
        light = self.skin * np.array([.7, 1, .4], np.float32)
        d = bench.drawing(self.w, {'merge': light, 'finished': self.finished(light, numbers)}, sizes=True)
        for size in S.SIZES:
            self.assertAlmostEqual(d.middle['merge'][size], d.middle['finished'][size], 3)
        with self.assertRaisesRegex(ValueError, 'without the numbers'):
            bench.drawing(self.w, {'finished': types.SimpleNamespace(light=light, edge=1, merge=None, _numbers_from=None)})

    def test_what_is_no_light_of_this_place_is_refused(self):
        for bad, says in ((self.skin[:100], 'the place of this window'), (self.skin[..., :2], 'the place of this window'), (lambda p: p, 'developed'), (self.skin * np.nan, 'no number')):
            with self.assertRaisesRegex(ValueError, says):
                bench.drawing(self.w, {'bad': bad})


class PriceOfArms(unittest.TestCase):
    """The rows that price gained, and the table of several arms. Skin with glints on the left, bare dark ground on the right."""
    @classmethod
    def setUpClass(cls):
        skin = glints(rough())
        skin[:, 160:] = 8
        cls.w = Made(skin)
        cls.good = colours(skin) * np.array([.7, 1, .4], np.float32)
        for k, p in enumerate(cls.w.planes):
            cls.w.planes[k] = p * np.array([.7, 1, .4], np.float32)
        cls.shot = cls.w.planes[SHARP]

    def test_grain_is_told_against_one_shot_and_where_it_grew(self):
        more = self.shot.copy()
        more[80:120, 200:240] += colours(np.random.default_rng(3).standard_normal((40, 40)) * 3)
        p = bench.price(self.w, self.shot, more)
        self.assertAlmostEqual(p.grain['before'], 1, delta=.1)
        self.assertAlmostEqual(p.grain['one'], 1, delta=.1)
        self.assertEqual([v[:2] for v in p.worst['more grain']], [(220, 100)])
        self.assertEqual(p.graining.sum(), 1)
        clean = bench.price(self.w, self.shot, self.good)
        self.assertLess(clean.grain['after'], .1)
        self.assertNotIn('more grain', clean.worst)
        self.assertIn("grain 1.0", repr(p))

    def test_grain_is_not_told_where_a_shot_reads_what_no_noise_can(self):
        w = Made(self.w.skin, said=.2)                              # the window says a fifth of the noise that is there
        p = bench.price(w, w.planes[SHARP], colours(w.skin))
        self.assertIsNone(p.grain['after'])
        self.assertIn('grain NOT TOLD', repr(p))
        self.assertNotIn('more grain', p.worst)
        self.assertIn('not told', repr(bench.price(w, w.planes[SHARP], {'arm': colours(w.skin)})))

    def test_the_tops_of_glints_are_told_against_the_shots_too(self):
        low = self.shot.copy()
        low[self.w.skin > 1000] *= .5
        p = bench.price(self.w, low, self.shot)
        self.assertAlmostEqual(p.tops[0], .5, delta=.08)
        self.assertAlmostEqual(p.tops[1], 1, delta=.1)
        self.assertIn('The middle glint has 0.', repr(p))

    def test_dark_light_that_rose(self):
        up = self.shot.copy()
        up[160:200, 200:240] += 4
        g = bench.price(self.w, self.shot, up).grain
        self.assertAlmostEqual(g['rose'], 0, 2)
        self.assertGreater(g['rose most'], 2)
        self.assertEqual(g['rose at'], (220, 180))

    def test_a_glint_that_lost_its_colour_and_one_that_got_it_back(self):
        off = self.shot.copy()
        off[110:131, 100:121, 0] *= 1.5
        p = bench.price(self.w, self.shot, off)
        self.assertEqual(len(p.tinted), 1)
        self.assertLess(np.hypot(p.tinted[0]['x'] - 110, p.tinted[0]['y'] - 120), 6)
        self.assertGreater(p.worst['glint tinted'][0][2], 30)
        back = bench.price(self.w, off, self.shot)                  # held against today alone this would count as well
        self.assertEqual((len(back.tinted), 'glint tinted' in back.worst), (0, False))

    def meshed(self, much, at=(160, 60), half=20):
        i, j = np.indices(self.w.shape)
        there = (abs(i - at[0]) < half) & (abs(j - at[1]) < half)
        return self.good * (1 + np.where(there, (-1.) ** (i + j) * much, 0))[..., None].astype(np.float32)

    def test_a_net_that_no_plane_holds_is_found_and_grain_and_a_flat_field_are_none(self):
        for much, least in ((.04, 40), (.12, 80)):
            p = bench.price(self.w, self.good, self.meshed(much))
            self.assertEqual(p.net['before'], 0)
            self.assertGreater(p.net['after'], least)
            self.assertLess(np.hypot(p.worst['more net'][0][0] - 60, p.worst['more net'][0][1] - 160), 45)
            self.assertTrue(p.net['left'])
        self.assertGreater(p.net['found'], .3)
        self.assertRegex(repr(bench.price(self.w, self.good, {'arm': self.meshed(.12)})), r'found of a planted +shots +0 to [1-9]\d+; ')
        for quiet in (self.shot, np.full_like(self.good, 200)):
            self.assertEqual(bench.price(self.w, self.good, quiet).net['after'], 0)

    def test_fine_texture_that_a_plane_holds_is_no_net_and_a_net_that_goes_is_no_cost(self):
        i, j = np.indices((SIDE, SIDE))
        skin = glints(rough()) * (1 + .08 * (-1.) ** j)                # scales of one px on and one off, in the sharp planes
        w = Made(skin)
        self.assertEqual(bench.price(w, colours(w.skin), w.planes[SHARP]).net['before'], 0)
        gone = bench.price(self.w, self.meshed(.12), self.good)
        self.assertEqual((gone.net['after'], 'more net' in gone.worst), (0, False))
        self.assertGreater(gone.net['before'], 80)

    def test_dark_that_grew_in_a_cell_that_rose_beside_it_has_its_size(self):
        was, now = self.shot.copy(), self.shot.copy()
        was[80:120, 40:80] = 60
        now[80:120, 40:60], now[80:120, 60:80] = 5, 130
        grew = bench.price(self.w, was, now).worst['more dark'][0]
        self.assertEqual(grew[:2], (60, 100))
        self.assertLess(grew[2], -10)

    def test_a_steep_slope_of_light_is_no_net(self):
        from bench.nets import Held
        h = Held((96, 96))
        h.noise[:] = 0
        i, j = np.indices((96, 96))
        self.assertEqual(h.net(colours(100. + 9 * j + 5 * i)).max(), 0)

    def test_the_net_is_not_told_where_a_planted_one_is_not_found(self):
        w = Made(self.w.skin, noise=6., said=1.)
        p = bench.price(w, colours(w.skin), self.meshed(.12) / np.array([.7, 1, .4], np.float32))
        self.assertLess(p.net['found'], .1)
        self.assertIn('Net NOT TOLD', repr(p))
        self.assertNotIn('more net', p.worst)

    def test_the_finest_detail_beside_white_is_told_apart(self):
        w = Made(glints(rough(much=60), 30000), noise=.3)
        shot = w.planes[SHARP]
        soft = shot.copy()
        soft[96:144, 72:96] = blur(shot, 1.5)[96:144, 72:96] if shot.ndim == 2 else np.stack([blur(shot[..., q], 1.5) for q in range(3)], -1)[96:144, 72:96]
        p = bench.price(w, shot, soft)
        names = [v[0] for v in p.alike()]
        self.assertEqual(names, ['beside light over white', 'further off'])
        self.assertGreater(p.alike()[0][4], 0)
        x, y = p.worst['finest detail less alike'][0][:2]
        self.assertTrue(72 <= x < 96 and 96 <= y < 144, (x, y))
        self.assertGreater(p.alike(inside=False)[0][3], 0)

    def test_two_places_that_differ_in_the_finish_alone_are_not_priced_as_free(self):
        place = lambda light: types.SimpleNamespace(light=light, edge=256, merge=self.shot)
        p = bench.price(self.w, place(self.shot), {'unsharpened': place(self.good), 'the same': place(self.shot)})
        self.assertIn('unsharpened: the merge is the same. What differs was done after it', repr(p))
        self.assertIn('the same: nothing over a line', repr(p))
        self.assertIn('THE TWO MERGES ARE THE SAME', repr(p['unsharpened']))

    def test_several_arms_stand_in_one_table_with_what_each_row_is_held_against(self):
        veil = self.shot.copy()
        veil[80:120, 0:40] += 150
        p = bench.price(self.w, self.shot, {'today': self.shot, 'a veil': veil, 'clean': self.good})
        self.assertEqual(list(p), ['a veil', 'clean'])
        self.assertEqual(p['a veil'].worst['new light'][0][:2], (20, 100))
        text = repr(p)
        self.assertIn('held against', text)
        self.assertRegex(text, r'light over every near shot: new, gone +shots +1, 0 +0, 0')
        self.assertRegex(text, r'a veil, new light: 20, 100')
        for wrong in ({}, {'today': self.shot}):
            with self.assertRaisesRegex(ValueError, 'no merge beside'):
                bench.price(self.w, self.shot, wrong)
        with self.assertRaisesRegex(ValueError, 'for one pair'):
            bench.price(self.w, self.shot, {'a': veil}, finished=(1, 2))


REFUSAL = ('Error: --set {0}: a kept window cannot be folded under it. It is unknown here, or acts before the merge (placing, decoding, the '
           'short exposures) or after it (tone; and, without --finish, the glint layer and the restoration); render the whole picture for it.\n'
           '  it takes: STREHL_HULL, STREHL_PYRAMID_PITS, STREHL_PYRAMID_COARSE_EVIDENCE, STREHL_PYRAMID_ONE_EXPOSURE\n')


class Sets(unittest.TestCase):
    """arms(w, {...}): what is asked of the engine, what is kept, and what is refused. The engine here is made up."""
    N = 16

    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-arms-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        root = Path(temp.name)
        self.folder, self.store, self.program = root / 'kept', root / 'store', root / 'program'
        self.folder.mkdir()
        self.store.mkdir()
        self.program.write_bytes(b'a program')
        lot, data, frames, n = np.random.default_rng(1), b'', [], self.N
        for k in range(6):
            blocks = []
            for _ in range(13):
                block = lot.integers(100, 9000, n * n).astype('<u2').tobytes()
                blocks.append([len(data), 0, sha(block)])
                data += block
            frames.append({'plane': k + 4, 'chunk': 0, 'beta': [], 'blocks': blocks})
        (self.folder / 'planes.bin').write_bytes(data)
        whole = lot.uniform(0, 9000, (12, n, n)).astype('<f4').tobytes()
        (self.folder / 'whole.f32').write_bytes(whole)
        sites = [[x, y, c] for y in (0, 1) for x in (0, 1) for c in (0, 1, 2)]
        text = json.dumps({'form': 3, 'build': 'b', 'rect': [0, 0, n, n], 'grid': [n, n], 'place': [8, 8, 16, 16], 'sites': sites, 'thresholds': [1.0],
                           'recipe': {'STREHL_PYRAMID_ONE_EXPOSURE': 'off'}, 'whole_sha256': sha(whole), 'frames': frames}).encode()
        (self.folder / 'window.json').write_bytes(text)
        (self.folder / 'window.sha256').write_text(sha(text))
        self.w = bench.Window(self.folder, self.program, self.store, 0)
        self.folds, self.asks = [], []
        for module in (bench, A):
            self.addCleanup(setattr, module, '_run', module._run)
            module._run = self.answer

    def answer(self, cmd, env, log, tell=None):
        """An engine that knows a few switches, looks at --out last of all before it reads, and merges by the least of the planes."""
        cmd = [str(c) for c in cmd]
        given = dict(v.split('=') for k, v in zip(cmd, cmd[1:]) if k == '--set')
        out = Path(cmd[cmd.index('--out') + 1])
        (self.asks if out.exists() else self.folds).append(given)
        for name in given:
            if name not in ('STREHL_HULL', PITS, HAZE, 'STREHL_PYRAMID_ONE_EXPOSURE', 'STREHL_PYRAMID_MEAN_COARSE', 'STREHL_PYRAMID_POOLED_EVIDENCE'):
                raise RuntimeError(f'window ended with 1; log says:\n{REFUSAL.format(name)}')
        if PITS in given and HAZE not in given:
            raise RuntimeError(f'window ended with 1; log says:\nError: {PITS}=two-reads is not possible here: it stands on the haze rule')
        if out.exists():
            raise RuntimeError('window ended with 1; log says:\nError: Cannot create a file when that file already exists. (os error 183)')
        out.mkdir()
        window = bench.Window(cmd[2], turn=0)
        all_ = np.array([window._read(k)[:12] for k in range(len(window.numbers))])
        light = all_.min(0) + (50 if given.get(HAZE) else 0)
        light.astype('<f4').tofile(out / 'light-card.f32')
        for k in range(2):
            np.ones((self.N >> k) ** 2, '<f4').tofile(out / f'chosen-card-{k}.f32')
        (out / 'fold.json').write_text(json.dumps({'at': [0, 0], 'size': [self.N] * 2, 'same_build': True, 'levels': [
            [self.N] * 2, [self.N // 2] * 2], 'card': {'judged': [True, True]}}))
        return 'said'

    SETS = {'today': {}, 'haze': {HAZE: 'relative-contrast'}, 'near': {'planes': range(5, 8)}}

    def test_each_is_made_once_and_used_again(self):
        a = bench.arms(self.w, self.SETS)
        self.assertEqual((list(a), a.made, len(self.folds)), (['today', 'haze', 'near'],) * 2 + (3,))
        self.assertTrue(np.array_equal(a['today'].light, bench.fold(self.w).light))
        self.assertEqual(a['near'].numbers, [5, 6, 7])
        self.assertTrue(np.array_equal(a['haze'].light, a['today'].light + 50))
        self.folds.clear()
        self.asks.clear()
        b = bench.arms(self.w, self.SETS | {'haze again': self.SETS['haze']})
        self.assertEqual((b.made, self.folds, self.asks), ([], [], []))
        self.assertTrue(all(np.array_equal(b[n].light, a[n].light) for n in a))
        self.assertIn('Kept before', repr(b))
        self.assertEqual(b['near']._source, a['near']._source)
        self.assertIn('planes 5 to 7 alone', repr(b['near']))
        self.assertEqual(bench.arms(self.w, {'x': {}}, again=True).made, ['x'])

    def test_another_program_another_place_or_another_window_is_another_arm(self):
        bench.arms(self.w, {'today': {}})
        self.program.write_bytes(b'another program')
        self.assertEqual(bench.arms(self.w, {'today': {}}).made, ['today'])
        self.assertEqual(bench.arms(self.w.wide, {'today': {}}).made, ['today'])
        self.assertEqual(bench.arms(self.w.wide, {'today': {}}).made, [])

    def test_a_kept_file_that_changed_is_refused(self):
        a = bench.arms(self.w, {'today': {}})
        file = a.folders['today'] / 'merge.npy'
        data = bytearray(file.read_bytes())
        data[-1] ^= 1
        file.write_bytes(data)
        with self.assertRaisesRegex(ValueError, 'not as it was kept'):
            bench.arms(self.w, {'today': {}})

    def test_an_arm_that_did_nothing_is_named(self):
        a = bench.arms(self.w, {'today': {}, 'nothing': {'STREHL_PYRAMID_ONE_EXPOSURE': None}, 'haze': self.SETS['haze']})
        self.assertIn("THE SAME LIGHT AS 'today'", repr(a))
        self.assertEqual(repr(a).count('THE SAME LIGHT'), 1)
        self.assertEqual(a.moved['nothing'][:2], (0, 0))
        self.assertEqual(a.moved['haze'][1], 50)
        self.assertNotIn('STREHL_PYRAMID_ONE_EXPOSURE', a.recipes['nothing'])
        self.assertEqual(a.recipes['haze'], {'STREHL_PYRAMID_ONE_EXPOSURE': 'off', HAZE: 'relative-contrast'})

    def refused(self, sets, **more):
        with self.assertRaises(ValueError) as why:
            bench.arms(self.w, sets, **more)
        self.assertEqual(self.folds, [], 'something was merged before the refusal')
        self.assertFalse((self.store / 'arms').exists())
        return str(why.exception)

    def test_all_that_is_wrong_stands_in_one_refusal_and_nothing_is_merged(self):
        said = self.refused({'today': {}, 'a': {'STREHL_PYRAMID_PITZ': 'two-reads'}, 'b': {'STREHL_ALIGN': 'off'}, 'c': {'STREHL_GLINT_LAYER': 'off'},
                             'd': {PITS: 'two-reads'}, 'e': {'plane': range(3)}, 'f': {'planes': range(90, 95)}, 'g': {HAZE: 'soup'}, 'h': {'STREHL_HULL': 1}})
        for words in ('8 of the 9 sets', "'a': STREHL_PYRAMID_PITZ: this program does not know it. It knows STREHL_PYRAMID_PITS",
                      "'b': STREHL_ALIGN acts before the merge", "'c': STREHL_GLINT_LAYER acts after the merge: add finished=True",
                      "'d': STREHL_PYRAMID_PITS=two-reads is not possible here: it stands on the haze rule", "'e': 'plane' is no switch", "Is it 'planes'?",
                      "'f': planes=: 90", f"'g': {HAZE}=soup: it takes off or relative or relative-contrast", "'h': STREHL_HULL=1: the value of a switch is a text"):
            self.assertIn(words, said)

    def test_one_fault_of_all_sets_is_said_once_in_the_calls_own_words(self):
        said = ('window ended with 1; log says:\nError: another build of the program filled this window: abc. Fill it again with this one, or fold it '
                'for a look with --filled-by a8a6\nmore')
        for module in (bench, A):
            module._run = mock.Mock(side_effect=RuntimeError(said))
        told = self.refused({'today': {}, 'haze': self.SETS['haze']})
        self.assertEqual(told.count('another build'), 1)
        self.assertIn("'today', 'haze': another build", told)
        self.assertTrue(told.endswith("with filled_by='a8a6'"), told)

    def test_a_switch_of_the_merge_that_an_older_program_lacks_is_said_to_be_that(self):
        said = self.refused({'whole': {'STREHL_SITE_LIFT_DETAIL': 'whole'}})
        self.assertIn('it acts in the merge, and this program does not take it here: it may be older', said)
        self.assertNotIn('before the merge', said)

    def test_what_the_engine_refuses_only_after_it_has_read_is_said_before(self):
        """Seen on the made stack: the first ended in a crash, the last two said so when the planes had been read."""
        haze = {HAZE: 'relative-contrast'}
        for more, says in ((haze | {'STREHL_PYRAMID_MEAN_COARSE': '2'}, 'do not go together'), (haze | {'STREHL_PYRAMID_POOLED_EVIDENCE': 'off'}, 'do not go together'),
                           (haze | {'STREHL_HULL': 'per-level'}, 'do not go together'), ({'STREHL_HULL': 'per-level'}, "on='processor'"),
                           ({'STREHL_PYRAMID_POOLED_EVIDENCE': 'off'}, "on='processor'"), ({'STREHL_PYRAMID_SIGNIFICANCE': 'on'}, "on='processor'")):
            self.assertIn(says, self.refused({'x': more}))
        self.assertEqual(A._together({'STREHL_PYRAMID_SIGNIFICANCE': '0', 'STREHL_PYRAMID_MEAN_COARSE': '2'}, 'card'), [])

    def test_a_value_out_of_its_range(self):
        said = self.refused({'x': {'STREHL_GLINT_LAYER_CORE': '99'}, 'y': {'STREHL_GLINT_LAYER_CORE': 'soup'}}, finished=True)
        self.assertEqual(said.count('it takes a number from 2 to 64'), 2)

    def test_words_that_do_not_fit(self):
        self.assertIn('add finished=True', self.refused({'x': {'without': 'restoration'}}))
        self.assertIn('a set is a dict', self.refused({'x': HAZE}))
        for wrong, more, says in ((['today'], {}, 'sets= is'), ({}, {}, 'sets= is'), ({'a': {}}, {'on': 'both'}, 'on= is'), ({'a': {}}, {'measured': 'x'}, 'finished=True')):
            with self.assertRaisesRegex(ValueError, says):
                bench.arms(self.w, wrong, **more)

    def test_each_takes_its_turn_under_the_lock_and_a_kept_one_takes_none(self):
        turns = []

        @contextlib.contextmanager
        def held(what, need, setting=''):
            turns.append((what, need))
            yield
        with mock.patch.object(A._pace, 'held', held):
            bench.arms(self.w, self.SETS)
            bench.arms(self.w, self.SETS)
        self.assertEqual(turns, [(f'arms: {n}', A.NEED) for n in self.SETS])

    def test_a_finished_place_comes_back_as_it_was_kept(self):
        lying = np.random.default_rng(2).random((self.N, self.N, 3)).astype(np.float32)
        f = F.Finish(self.w, {'true_from_border': 0, 'left_out': 0, 'measured': 'x'}, 'what it said', lying)
        f.merge, f._lying, f._made_from, f.marks = lying * 9, lying, 'made from this', ['a mark']
        f._numbers_from, f.warnings = {'gains': [2, 1, 2], 'matrix': [[[1, 0, 0]] * 3, 'x']}, None
        folder = self.store / 'arms' / 'x'
        A._keep(folder, {'a': 1}, f, 'its words')
        g = A._back(self.w, folder, A._ready(folder, {'a': 1}), None)
        self.assertIsInstance(g, F.Finish)
        self.assertTrue(np.array_equal(g.light, f.light) and np.array_equal(g.merge, f.merge))
        for name in ('_numbers_from', '_made_from', 'marks', 'said', 'edge'):
            self.assertEqual(getattr(g, name), getattr(f, name), name)
        with self.assertRaisesRegex(ValueError, 'another arm than its name'):
            A._ready(folder, {'a': 2})

    def test_an_arm_tells_who_wrote_it_and_says_what_it_has_not(self):
        a = bench.arms(self.w, {'today': {}})['today']
        self.assertEqual(a.moved.shape, a.light.shape)
        with self.assertRaisesRegex(bench.NotTold, 'keeps its light'):
            a.chosen


class Sheets(unittest.TestCase):
    """sheet(..., w=w) with a word for a column: the shot that is sharp at each row's place."""

    def setUp(self):
        for word in ('narrow', 'narrow bold'):
            sys.modules['bench.faces'].face(word)
        temp = tempfile.TemporaryDirectory(prefix='bench-arms-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.there = Path(temp.name)
        patch = mock.patch.object(sys.modules['bench.judge'], '_green', lambda w, k: w.planes[k][..., 1])
        patch.start()
        self.addCleanup(patch.stop)

    def two_depths(self):
        """The left is sharp in plane 12, the right in plane 20, where a glint is brightest in plane 5."""
        w, other = Made(noise=.2), rough(seed=9)
        i, j = np.indices((SIDE, SIDE))
        glint = np.hypot(i - 120, j - 180) < 8
        for k in range(PLANES):
            right = blur(other, .9 * abs(k - 20)) if k != 20 else other
            v = np.where(j < 120, w.planes[k][..., 1], right)
            v = np.where(glint, 9000 + 4000 * np.random.default_rng(1).random(v.shape) * (k in (5, 6)), v)
            w.planes[k] = colours(v)
        return w

    def test_each_row_has_its_own_sharp_shot_and_the_foot_names_it(self):
        w = self.two_depths()
        s = bench.sheet(self.there / 'a.png', {'one shot': 'sharp', 'in the dark': 'sharp in the dark', 'today': w.planes[3]},
                        [('Left', (60, 60)), ('Right', (180, 120))], w=w, size=60)
        said = ' '.join(s.said)
        self.assertRegex(said, 'one shot: a single shot, plane 5[23] of the stack, the sharpest there; a single shot, plane 4[56] of the stack')
        self.assertRegex(said, 'in the dark: a single shot, plane 52 of the stack, .* in the dark part; a single shot, plane (59|60) of the stack')
        self.assertFalse(np.array_equal(s.cuts['Right', 'as it is']['one shot'], s.cuts['Right', 'as it is']['in the dark']))

    def test_a_place_where_no_shot_is_sharp_is_called_a_guess(self):
        w = Made(np.full((SIDE, SIDE), 200.))
        said = bench.sheet(self.there / 'c.png', {'one shot': 'sharp', 'in the dark': 'sharp in the dark'}, [('Plain', (120, 120))], w=w, size=60).said
        self.assertEqual(' '.join(said).count('a guess: no shot is sharp there'), 2)

    def test_a_place_without_a_dark_part_and_one_outside_are_refused(self):
        w = self.two_depths()
        for v in w.planes:
            v[90:150, 150:210] = 9000
        for word, at, says in (('sharp in the dark', (180, 120), 'has no dark part'), ('sharp', (900, 20), "is not in the window's place")):
            with self.assertRaisesRegex(ValueError, says):
                bench.sheet(self.there / 'b.png', {'one shot': word}, [('Glint', at)], w=w, size=8)


class Unrestored(unittest.TestCase):
    def test_the_numbers_go_on_without_a_restoration_and_the_file_is_not_touched(self):
        with tempfile.TemporaryDirectory() as there:
            file, to = Path(there, 'finish.json'), Path(there, 'to.json')
            file.write_text(json.dumps({'gains': [2, 1, 2], 'restoration': 'Kernels', 'key': 'k'}))
            F._unrestored(types.SimpleNamespace(folder=Path(there), _note=None), None, to)
            self.assertEqual(json.loads(to.read_text()), {'gains': [2, 1, 2], 'restoration': 'Off', 'key': None})
            self.assertEqual(json.loads(file.read_text())['restoration'], 'Kernels')
            file.unlink()
            with self.assertRaisesRegex(RuntimeError, 'give measured='):
                F._unrestored(types.SimpleNamespace(folder=Path(there), _note=None), None, to)

    def test_another_part_is_refused(self):
        for more, says in (({'without': 'clamp'}, "without= is 'restoration' here"), ({'without': 'restoration', 'alone': True}, 'take one of the two')):
            with self.assertRaisesRegex(ValueError, says):
                bench.finish(types.SimpleNamespace(store='.'), **more)


# What a picture lane would type. The first two of each were not led there on the day that two lanes wrote these calls by hand, or name what
# they called it: an arm, a cost, a crop. The last is the root's.
TYPED = {
    'price': ('is there a net beside the glints', 'mesh of one pixel on and one off', 'what does an arm cost', 'price of the arm', 'what else moved between two arms', "compare an arm with today's merge"),
    'fold': ('leave out planes', 'merge without some planes', 'fold only the planes near the sharp one', 'leave out the planes far from the sharp one'),
    'sheet': ('crops of planes and merges in one light', 'crops of the single shots beside the arms', 'sharp shot, today and the arms side by side'),
    'noise_in': ('grain in dark plain skin', 'grain against the noise model', 'is the arm noisier than today'),
    'judge': ('decide between two arms', 'which of two arms is nearer to the shots'),
    'arms': ('fold several sets of switches', 'compare arms', 'try many switches at one place'),
    'drawing': ('how strongly the merge draws', 'modulation by band', 'strength of the finest detail', 'how sharp is the merge against the single shots'),
    'finish': ('restoration off', 'finish without the restoration'),
    'replay': ('replay a smaller place of a kept window', 'replay a smaller piece of a window'),
    'queue': ('one turn on the card for a test program', 'hold the card for my own program', 'wait for the card with a build', 'the queue for builds and the card'),
    'switches': ('add a switch to the engine', 'where is the register of switches', 'I added a new switch'),
    'render': ('render a whole stack with a switch', 'whole render under another recipe')}


class Words(unittest.TestCase):
    def test_what_a_picture_lane_types_names_the_call(self):
        with tempfile.TemporaryDirectory() as there, mock.patch.dict(os.environ, BENCH_STORE=there):
            for name, asked in TYPED.items():
                for words in asked:
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        bench.help(words)
                    self.assertNotIn('Nothing here fits', out.getvalue(), words)
                    self.assertRegex(out.getvalue(), rf'(?m)^  {name} \(', words)

    def test_the_pages_say_how_a_smaller_place_and_a_turn_are_had(self):
        for page, says in (('switches', 'python scripts/shelf.py --switches crates/strehl-cli/src/switches.toml'), ('replay', 'window(folder, at=(x, y), size=300)'), ('queue', 'render.held')):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                bench.help(page)
            self.assertIn(says, ' '.join(out.getvalue().split()))

    def test_the_name_of_a_switch_gives_its_page(self):
        for name, says in (('STREHL_PYRAMID_ONE_EXPOSURE', 'It acts in the merge: arms('), ('STREHL_GLINT_LAYER', 'finished=True'), ('STREHL_ALIGN', 'switches={...}')):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                bench.help(name)
            self.assertIn(f'{name}: a switch of the engine', out.getvalue())
            self.assertIn(says, ' '.join(out.getvalue().split()), name)
            self.assertLessEqual(max(map(len, out.getvalue().splitlines())), 104)

    def test_the_page_of_a_whole_render_names_calls_that_are_there(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            bench.help('render')
        self.assertIn("render.fold('beetle', switches=", out.getvalue())
        from bench import render
        import inspect
        self.assertTrue({'switches', 'recipe'} <= set(inspect.signature(render.fold).parameters))
        self.assertIn('BENCH_HOME', out.getvalue())

    def test_the_one_screen_says_what_the_weighing_calls_are_for(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            bench.help()
        self.assertIn('price (what each costs)', ' '.join(out.getvalue().split()))
        self.assertIn('render (a whole stack under a switch)', ' '.join(out.getvalue().split()))


@unittest.skipUnless(PROGRAM, 'NOT RUN: BENCH_PROGRAM names no strehl')
class ByTheEngine(unittest.TestCase):
    """The made beetle. What the program itself says to each set, and that the calls take what it gives."""

    def test_arms_drawing_and_price_of_the_made_beetle(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True) as there:
            m = bench.made_stack()
            w = bench.window(m.stack, at=m.places['mirror'], size=400, store=m.store)
            w.store = Path(there)
            k, haze = m.sharp['mirror'], {HAZE: 'relative-contrast'}
            a = bench.arms(w, {'today': {}, 'haze': haze, 'near': {'planes': range(k - 2, k + 3)}, 'no clamp': {'without': 'clamp'}})
            for name, its in (('today', bench.fold(w)), ('haze', bench.fold(w, w.recipe | haze)), ('no clamp', bench.fold(w, without='clamp'))):
                self.assertTrue(np.array_equal(a[name].light, its.light), name)
            self.assertEqual(bench.arms(w, {'today': {}}).made, [])
            self.assertIn('today', bench.drawing(w, a).middle)
            self.assertIn('held against', repr(bench.price(w, a['today'], a)))
            both = bench.arms(w, {'today': {}, 'no restoration': {'without': 'restoration'},
                                 'near': {'planes': range(k - 2, k + 3)}}, finished=True)
            self.assertTrue(np.array_equal(both['today'].light, bench.finish(w).light))
            self.assertIn('no restoration', bench.drawing(w, both).middle)
            self.assertEqual(list(bench.price(w, both['today'], both)), ['no restoration', 'near'])
            with self.assertRaises(ValueError) as why:
                bench.arms(w, {'a': {PITS: 'two-reads'}, 'b': {'STREHL_NOPE': '1'}, 'c': {'STREHL_PYRAMID_ENSEMBLE': 'soup'}, 'd': {'STREHL_ALIGN': 'off'}})
            for words in ('it stands on the haze rule', 'STREHL_NOPE: this program does not know it', 'it takes on or off', 'STREHL_ALIGN acts before'):
                self.assertIn(words, str(why.exception))


if __name__ == '__main__':
    unittest.main()

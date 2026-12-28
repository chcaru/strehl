"""`stripes`: a grid of lines two pixels apart. On made pictures, where the truth is known. No engine.
Run: python scripts/test-bench-stripes.py

How it behaves on real pictures stands in experiments/quality-fixes-2026-12-18/qf-stripes.
"""
import contextlib
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2                                                         # noqa: E402
import numpy as np                                                 # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                                       # noqa: E402
from bench import mix, stripes                                     # noqa: E402
from bench.small import write                                      # noqa: E402

T = sys.modules['bench.stripes']
WIDE, HIGH = 320, 400
y, x = np.mgrid[:HIGH, :WIDE].astype(np.float32)
on = lambda v: 1 - 2 * (v % 2)
uneven = lambda much, seed=3: 1 + much * np.random.default_rng(seed).standard_normal((HIGH, WIDE)).astype(np.float32)     # what makes a grid less pure


def grain(sigma, seed=5):
    g = cv2.GaussianBlur(np.random.default_rng(seed).standard_normal((HIGH, WIDE)).astype(np.float32), (0, 0), sigma)
    return g / g.std()


SKIN = .4 * np.exp(.015 * grain(1.2) + .2 * grain(6, 6))            # the root of the light


def light(root):
    return np.repeat(np.maximum(root, 0)[..., None], 3, 2).astype(np.float32) ** 2


def patch(cx, cy, side=24):
    return (abs(x - cx + .5) < side / 2) & (abs(y - cy + .5) < side / 2)


def asked(root, **more):
    return stripes(light(root), white=1., **more)


class Finds(unittest.TestCase):
    def test_a_grid_of_the_real_strength_is_found_and_a_tenth_of_it_is_not(self):
        for kind, wave in (('columns', on(x)), ('rows', on(y)), ('chequer', on(x + y))):
            s = asked(SKIN * (1 + .035 * wave * patch(200, 160)))
            self.assertGreaterEqual(s.count, 3, kind)
            self.assertEqual({c['kind'] for c in s.cells}, {kind})
            self.assertTrue(all(184 <= c['x'] < 216 and 144 <= c['y'] < 176 for c in s.cells), s.cells)
            self.assertAlmostEqual(s.middle, 3.5, delta=.5)
            self.assertEqual(asked(SKIN * (1 + .0035 * wave * patch(200, 160))).count, 0, kind)

    def test_a_grid_in_one_colour_is_found(self):
        a = light(SKIN)
        a[..., 2] *= (1 + .08 * on(x) * patch(200, 160)) ** 2
        self.assertGreaterEqual(stripes(a, white=1.).count, 3)

    def test_plain_skin_and_fine_things_that_are_no_grid_give_none(self):
        hair = lambda p=0, lean=0.: .4 * np.clip(1.5 - abs(x - 180 - p - lean * (y - 160)), 0, 1)
        dots = np.random.default_rng(3).integers(20, 300, (60, 2))
        for name, root in {
                'skin': SKIN, 'coarse grain': .4 * np.exp(.3 * grain(1.2)), 'fine grain': .4 * np.exp(.1 * grain(.8)), 'a hair': SKIN + hair(), 'a leaning hair': SKIN + hair(0, .1),
                'two hairs 6 px apart': SKIN + hair() + hair(6), 'two hairs 4 px apart': SKIN + hair() + hair(4), 'a line of one px': SKIN + .4 * (x == 180), 'an edge': .2 + .5 * (x > 180),
                'glints': SKIN + sum(np.exp(-((x - a) ** 2 + (y - b) ** 2) / 2) for a, b in dots), 'pits': SKIN - .3 * sum(np.exp(-((x - a) ** 2 + (y - b) ** 2) / 12) for a, b in dots),
                'scales 2.5 px apart': SKIN + .06 * np.sign(np.cos(2 * np.pi * x / 2.5 + .3)), 'scales 3 px apart': SKIN + .06 * np.sign(np.cos(2 * np.pi * x / 3 + .3)),
                'scales 4 px apart': SKIN + .06 * np.sign(np.cos(2 * np.pi * x / 4 + .3)), 'a chequer of 3 px': SKIN + .06 * np.sign(np.cos(np.pi * x / 3 + .1) * np.cos(np.pi * y / 3 + .1))}.items():
            self.assertEqual(asked(root).count, 0, name)

    def test_what_fools_it_upwards_and_downwards_is_as_its_page_says(self):
        self.assertGreater(asked(SKIN * (1 + .1 * on(x))).share, .9)                # real scales two px apart, for all it knows
        self.assertEqual(asked(SKIN * (1 + .035 * on(x) * patch(200, 160, 10))).count, 0)       # too narrow
        rough = SKIN * (1 + .12 * grain(.5, 9))
        self.assertEqual(asked(rough * (1 + .025 * on(x) * patch(200, 160))).count, 0)          # its own drawing is stronger
        half = cv2.resize(light(SKIN * (1 + .15 * on(x) * patch(200, 160))), None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA)
        self.assertEqual(stripes(half, white=1.).count, 0)                          # made smaller, it is gone or something else

    def test_lines_out_of_step_are_counted_as_chance_and_not_as_a_grid(self):
        wave = on(x) * np.where(x < 182, 1, -1)        # where one of the asked places has its middle
        s = asked(SKIN * (1 + .1 * wave * patch(182, 160, 24)))
        self.assertGreater(s.chance, 0)

    def test_dark_ground_is_not_looked_at(self):
        s = asked(np.where(x < 180, .4, .01) * (1 + .1 * on(y)))
        self.assertTrue(s.count and all(c['x'] < 184 for c in s.cells))
        self.assertLess(s.looked, .6 * (HIGH // 8) * (WIDE // 8))
        self.assertEqual(asked(0 * x + .001).share, 0)

    def test_steps_say_whether_it_could_be_seen(self):
        s = asked(.05 * (1 + .04 * on(x)))
        self.assertTrue(s.count)
        self.assertEqual(s.faint, s.count)
        self.assertIn('less than one step of 255', repr(s))
        self.assertEqual(asked(.5 * (1 + .04 * on(x))).faint, 0)

    def test_eight_bits_do_not_make_a_grid_of_their_own_rounding(self):
        soft = .25 + .1 * cv2.GaussianBlur(grain(9), (0, 0), 3)
        a = np.round(light(soft) ** (1 / 2.2) * 255).astype(np.uint8)
        self.assertEqual(stripes(a).count, 0)

    def test_a_chequer_must_be_purer_than_columns_are(self):
        root = .4 * (1 + .03 * on(x + y) * uneven(4))
        few = asked(root).count
        with mock.patch.object(T, 'CHEQUER', 0):
            many = asked(root).count
        self.assertLess(few, .5 * many)                         # the two greens of a shot write such chequers
        self.assertGreater(asked(.4 * (1 + .03 * on(x) * uneven(2))).count, 1000)

    def test_a_grid_that_no_colour_shows_by_itself_is_found_in_their_mean(self):
        root = np.stack([.4 * (1 + .03 * on(x) * uneven(4, seed)) for seed in (3, 4, 5)], -1)
        alone = [asked(root[..., c]).count for c in range(3)]
        self.assertGreater(stripes(root ** 2, white=1.).count, 3 * max(alone))

    def test_a_weak_cell_counts_only_beside_a_sure_one(self):
        spots = sum(patch(a, b, 10) for a in range(40, 300, 40) for b in range(40, 380, 40))
        root = lambda sure=0: .4 * (1 + .05 * on(x) * (uneven(1) * (1 - sure) + sure) * np.maximum(spots, sure))
        weak, found, _ = T.grid(np.repeat(root()[..., None], 3, 2), np.arange(18, 384, 4), np.arange(18, 304, 4))
        self.assertGreater(int((weak.max(2) > 0).sum()), 40)    # they are there, and pure enough to go with another
        self.assertFalse(found.any())
        self.assertEqual(asked(root()).count, 0)
        s = asked(root(patch(160, 160)))                        # one of the spots made larger and pure: it counts, and the others still do not
        self.assertTrue(s.count and all(abs(c['x'] - 160) < 24 and abs(c['y'] - 160) < 24 for c in s.cells), s.cells)

    def test_one_code_up_one_down_counts_in_16_bits_and_not_in_8(self):
        a = np.full((HIGH, WIDE, 3), 20, np.uint8)
        a[80:160, 80:160] += (np.arange(80) % 2).astype(np.uint8)[None, :, None]
        self.assertEqual(stripes(a).count, 0)                   # the rounding of 8 bits writes that by itself
        self.assertGreater(stripes(a.astype(np.uint16) * 257).count, 50)

    def test_cells_that_touch_are_one_place_and_others_are_not(self):
        s = asked(.4 * (1 + .05 * on(x) * (patch(100, 100) | patch(124, 124) | patch(240, 300))))
        self.assertEqual(len(s.places), 2)                      # the first two touch by a corner
        self.assertEqual(sum(p['cells'] for p in s.places), s.count)
        self.assertLess(abs(s.places[1]['x'] - 240) + abs(s.places[1]['y'] - 300), 40)
        self.assertEqual(s.places[1]['cells'], sum(c['x'] > 200 for c in s.cells))


class Reads(unittest.TestCase):
    GRID = SKIN * (1 + .05 * on(x) * patch(204, 100))

    def setUp(self):
        self.room = tempfile.TemporaryDirectory()
        self.addCleanup(self.room.cleanup)
        self.at = Path(self.room.name)
        old = os.environ.get('BENCH_STORE')
        os.environ['BENCH_STORE'] = str(self.at)
        self.addCleanup(lambda: os.environ.__setitem__('BENCH_STORE', old) if old else os.environ.pop('BENCH_STORE', None))

    def test_a_master_on_its_side_a_finished_file_and_an_array_say_the_same_places(self):
        a = light(self.GRID)
        master = self.at / 'one'
        master.mkdir()
        with contextlib.redirect_stdout(io.StringIO()):
            write(master / 'master.tiff', a)
            of = [stripes(master, white=1.), stripes(a, white=1.)]
        code = np.round(np.clip(a, 0, 1) ** (1 / 2.2) * 65535).astype(np.uint16)
        cv2.imencode('.png', code[..., ::-1])[1].tofile(self.at / 'finished.png')
        of.append(stripes(self.at / 'finished.png'))
        places = [{(c['x'], c['y'], c['kind']) for c in s.cells} for s in of]
        self.assertEqual(places[0], places[1])
        self.assertEqual(places[0], places[2])
        self.assertTrue(places[0])
        self.assertEqual(of[0].size, (WIDE, HIGH))

    def test_each_way_to_lie_gives_the_same_places_and_strips_show_no_seam(self):
        a = light(SKIN * (1 + .05 * on(x)))
        want = {(c['x'], c['y']) for c in stripes(a, white=1.).cells}
        for turn in range(4):
            r = T._Read(np.ascontiguousarray(np.rot90(a, -turn)), 1.)
            r.turn, r.size = turn, (WIDE, HIGH)
            for rows in (104, 512):
                got = np.zeros((HIGH, WIDE, 3), np.float32)
                for v, x0, y0, a0, b0, a1, b1 in r.strips(rows):
                    got[b0:b1, a0:a1] = v[b0 - y0:b1 - y0, a0 - x0:a1 - x0]
                np.testing.assert_allclose(got, np.sqrt(a), atol=1e-6)
            np.testing.assert_array_equal(r.cut(20, 30, 40, 50), a[30:80, 20:60])
        self.assertGreater(len(want), 500)

    def test_the_mask_goes_into_a_mix_and_takes_the_grid_away(self):
        s = stripes(light(self.GRID), white=1.)
        m = s.mask(grow=12)
        self.assertEqual((m.dtype, m.shape), (np.uint8, (HIGH, WIDE)))
        self.assertTrue((m[88:112, 192:216] == 255).all())
        self.assertEqual(m[:, :150].max(), 0)
        share = m[..., None] / 255
        self.assertEqual(stripes(light(self.GRID) * (1 - share) + light(SKIN) * share, white=1.).count, 0)
        self.assertEqual(asked(SKIN).mask().max(), 0)

    def test_also_names_what_two_pictures_share_in_two_frames(self):
        s = asked(SKIN * (1 + .05 * on(x) * (patch(100, 100) | patch(280, 200))))
        t = asked(np.roll(SKIN * (1 + .05 * on(x) * patch(100, 100)), (6, 10), (0, 1)))
        self.assertTrue(all(c['x'] < 150 for c in s.also(t, (10, 6))) and s.also(t, (10, 6)))
        self.assertEqual(s.also(t, (90, 90)), [])

    def test_without_takes_the_grid_off_and_leaves_the_rest(self):
        v = np.sqrt(light(self.GRID))
        w = T.without(v)
        self.assertEqual(stripes(w ** 2, white=1.).count, 0)
        plain = np.sqrt(light(SKIN))
        self.assertLess(float(np.sqrt(((w - plain)[92:108, 196:212] ** 2).mean())), .004)       # it was .02
        self.assertLess(float(np.abs(T.without(plain) - plain).max()), .006)

    def test_inside_asks_only_there(self):
        v = SKIN * (1 + .05 * on(x))
        s = asked(v, inside=x < 100)
        self.assertTrue(s.count and all(c['x'] < 100 for c in s.cells))
        self.assertEqual(s.count, asked(v, inside=np.where(x < 100, 255, 0).astype(np.uint8)).count)
        self.assertLess(s.looked, asked(v).looked)

    def test_sheets_and_a_map_go_into_a_new_folder(self):
        a = light(self.GRID)
        s = stripes(a, self.at / 'sheets', white=1., beside={'clean': light(SKIN)})
        self.assertEqual([f.name for f in s.files], ['stripes-01.png', 'map.png'])
        self.assertTrue(all(f.is_file() for f in s.files))
        with self.assertRaises(FileExistsError):
            stripes(a, self.at / 'sheets', white=1.)
        self.assertEqual([f.name for f in stripes(light(SKIN), self.at / 'none', white=1.).files], ['map.png'])

    def test_what_it_cannot_take_is_refused_in_words(self):
        a = light(SKIN)
        for wrong, words, kind in ((dict(beside={'b': a}), 'out=', ValueError), (dict(over=0), 'more than 0', ValueError), (dict(inside=np.ones((9, 9))), 'each px', ValueError),
                                   (dict(out=self.at / 'n', beside={'b': a[:200]}), 'one frame', ValueError)):
            with self.assertRaisesRegex(kind, words):
                stripes(a, **wrong)
        with self.assertRaises(FileNotFoundError):
            stripes(self.at / 'nothing.tif')
        for bad in (a[:20], np.zeros((100, 100, 4)), np.zeros((100, 100, 3), np.float32)):
            with self.assertRaises(ValueError):
                stripes(bad)
        (self.at / 'words.png').write_bytes(b'no picture')
        with self.assertRaisesRegex(ValueError, 'no picture'):
            stripes(self.at / 'words.png')
        self.assertFalse((self.at / 'n').exists())

    def test_it_says_what_it_found(self):
        said = repr(stripes(light(self.GRID), white=1.))
        self.assertIn('lines two px apart', said)
        self.assertIn('columns', said)
        self.assertIn('0 cells', repr(asked(SKIN)))


if __name__ == '__main__':
    unittest.main()

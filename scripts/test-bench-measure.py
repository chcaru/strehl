"""Checks of the measures that need no engine (bench/measure.py) and of the blind sheet (bench/blind.py), on made planes.

    python -B scripts/test-bench-measure.py

For each measure: an input that it must pass, one that must fail it, and one that fools it, as its page says.
"""
import json
import pathlib
import sys
import tempfile
import unittest
import os

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bench                                                       # noqa: E402
from bench.blind import Sheet, _by_chance                          # noqa: E402
from bench.detail import blur                                      # noqa: E402
from bench.measure import _with_its_neighbours                     # noqa: E402

N, SIDE, SHARP = 14, 240, 6


class Stack:
    """Planes of a skin of 200 DN, sharp in plane SHARP and blurred more in each plane beside it, with noise. No window: it has only
    what the measures read of one."""
    shape = (SIDE, SIDE)

    def __init__(self, more=None, sd=2.0):
        lot = np.random.default_rng(5)
        self.numbers = [40 + k for k in range(N)]
        rough = lot.standard_normal(self.shape)
        self.skin = 200 + 40 * blur(rough, 1) / blur(rough, 1).std()
        self.planes = []
        for k in range(N):
            p = blur(self.skin, 1.2 * abs(k - SHARP)) if k != SHARP else self.skin
            p = p + (more(k) if more else 0) + sd * lot.standard_normal(self.shape)
            self.planes.append(np.repeat(p[..., None], 3, 2).astype(np.float32))

    def where(self, i, j):
        return 1000 + j, 2000 + i


def colour(a):
    return np.repeat(a[..., None], 3, 2).astype(np.float32)


class Textures(unittest.TestCase):
    def test_the_sharp_plane_has_it_all_and_a_blurred_one_has_not(self):
        w = Stack()
        t = bench.texture(w, w.planes[SHARP])
        self.assertTrue(t.sure.all())
        self.assertTrue((t.plane == 40 + SHARP).all())
        self.assertGreater(t.strength.min(), .99)
        self.assertGreater(t.alike.min(), .99)
        soft = bench.texture(w, w.planes[SHARP + 3])
        self.assertLess(np.median(soft.strength), .5)
        self.assertEqual(t.where(1, 2), (1000 + 60, 2000 + 36))
        self.assertIn('0 are weak, under a half', repr(t))
        self.assertNotIn('not sure', repr(t))

    def test_noise_and_another_texture_are_strong_and_not_alike(self):
        w = Stack()
        lot = np.random.default_rng(9)
        noisy = bench.texture(w, w.planes[SHARP + 3] + 90 * colour(lot.standard_normal(w.shape)))
        self.assertGreater(np.median(noisy.strength), .9)
        self.assertLess(np.median(noisy.alike), .5)

    def test_a_named_plane_is_the_one_used(self):
        w = Stack()
        t = bench.texture(w, w.planes[SHARP + 1], plane=40 + SHARP + 1)
        self.assertGreater(t.alike.min(), .99)
        with self.assertRaisesRegex(ValueError, 'not in this window'):
            bench.texture(w, w.planes[0], plane=3)

    def test_a_glint_that_the_planes_show_in_place_of_the_skin_fools_it(self):
        # The page says so. Plane 11 holds a crisp pattern of a glint that adds little light; the skin is sharp in 6.
        lot = np.random.default_rng(6)
        crisp = blur(lot.standard_normal((SIDE, SIDE)), 1)
        w = Stack(lambda k: 60 * crisp / crisp.std() if k in (11, 12) else 0)
        t = bench.texture(w, w.planes[11])
        self.assertTrue((t.plane >= 40 + 11).all())
        self.assertGreater(np.median(t.alike[t.sure]), .9)              # full marks, and the skin is not in it
        self.assertLess(np.median(bench.texture(w, w.planes[11], plane=40 + SHARP).alike), .5)

    def test_a_brighter_glint_does_not_and_a_smooth_veil_does(self):
        lot = np.random.default_rng(6)
        crisp = blur(lot.standard_normal((SIDE, SIDE)), 1)
        w = Stack(lambda k: 200 + 60 * crisp / crisp.std() if k in (11, 12) else 0)
        t = bench.texture(w, w.planes[11])
        self.assertTrue((t.plane == 40 + SHARP).all())
        self.assertLess(np.median(t.alike), .5)
        w = Stack()
        veiled = w.planes[SHARP] + 400
        t = bench.texture(w, veiled)                                    # the page says so, and sends to foreign
        self.assertGreater(min(t.strength.min(), t.alike.min()), .98)
        self.assertEqual(bench.foreign(w, veiled).share, 1)

    def test_a_flat_patch_beside_a_glint_is_counted_though_its_plane_is_not_sure(self):
        # The left 96 px lie in the light of a bright glint, crisp in planes 12 and 13. Two patches of 48 px are flat, one there
        # and one far from it. Sure cells alone would tell of the second only.
        lot = np.random.default_rng(6)
        crisp = blur(lot.standard_normal((SIDE, SIDE)), 1)
        lit = np.zeros((SIDE, SIDE))
        lit[:, :96] = 1
        w = Stack(lambda k: lit * (2000 + 1000 * crisp / crisp.std()) if k in (12, 13) else 0)
        good = w.planes[SHARP]
        flat = good.copy()
        for x in (24, 168):
            flat[96:144, x:x + 48] = blur(good[..., 1], 4)[96:144, x:x + 48, None]
        before, after = bench.texture(w, flat), bench.texture(w, good)
        self.assertFalse(before.sure[:, :4].any())
        self.assertTrue(before.unsure[:, :3].all() and not before.unsure[:, 5:].any())
        self.assertEqual(int((before.weak & before.sure).sum()), 4)
        self.assertEqual(int((before.weak & before.unsure).sum()), 4)
        self.assertIn('4 are weak, under a half in one of the two. Weak, and the plane is not sure: 4 more.', repr(before))
        self.assertIn('0 are weak, under a half in one of the two. Weak, and the plane is not sure: 0 more.', repr(after))
        half = flat.copy()
        half[96:144, 168:216] = good[96:144, 168:216]                   # only the patch far from the glint is mended
        self.assertIn('0 are weak, under a half in one of the two. Weak, and the plane is not sure: 4 more.',
                      repr(bench.texture(w, half)))
        self.assertNotIn('not sure', repr(bench.texture(w, flat, plane=40 + SHARP)))

    def test_black_ground_beside_a_glint_is_not_counted(self):
        crisp = blur(np.random.default_rng(6).standard_normal((SIDE, SIDE)), 1)
        dark = np.zeros((SIDE, SIDE))
        dark[120:] = 195                                                # 5 DN are left
        w = Stack(lambda k: (2000 + 1000 * crisp / crisp.std() if k in (12, 13) else 0) - dark)
        t = bench.texture(w, w.planes[SHARP + 4])
        self.assertTrue(t.unsure[:4].all())
        self.assertGreater(t.weak[6:].mean(), .5)
        self.assertFalse(t.unsure[6:].any() or t.sure.any())

    def test_a_plane_that_its_neighbours_do_not_bear_out_is_not_counted(self):
        k = np.full((5, 5), 30)
        k[2, 2] = 80
        k[0, 0] = 36
        found = _with_its_neighbours(k)
        self.assertFalse(found[2, 2] or found[0, 0])
        self.assertEqual(found.sum(), 23)
        k[:, :3] = 80                                                   # an edge of two surfaces: both are borne out
        self.assertTrue(_with_its_neighbours(k).all())
        # The same in a print: one cell holds a dim glint in planes 15 and 16 and a bright one in 2 and 3, the skin is in 6.
        global N
        n, spot = N, np.zeros((SIDE, SIDE))
        spot[96:120, 96:120] = 1
        crisp = blur(np.random.default_rng(6).standard_normal((SIDE, SIDE)), 1)
        crisp /= crisp.std()
        N = 20
        try:
            w = Stack(lambda q: spot * (60 * crisp if q in (15, 16) else 2000 + 1000 * crisp if q in (2, 3) else 0))
        finally:
            N = n
        t = bench.texture(w, w.planes[SHARP])
        self.assertIn(t.plane[4, 4], (55, 56))
        self.assertTrue(t.weak[4, 4] and not t.sure[4, 4] and not t.unsure[4, 4])

    def test_a_bright_glint_over_the_skin_makes_it_unsure_and_not_wrong(self):
        lot = np.random.default_rng(6)
        crisp = blur(lot.standard_normal((SIDE, SIDE)), 1)
        w = Stack(lambda k: 2000 + 1000 * crisp / crisp.std() if k in (12, 13) else 0)
        t = bench.texture(w, w.planes[SHARP])
        self.assertTrue((t.plane == 40 + SHARP).all())
        self.assertFalse(t.sure.any())
        self.assertIn('In none of', repr(t))
        self.assertIn('the plane is not sure: 0 more', repr(t))
        self.assertIn(f'not sure: {t.unsure.sum()} more', repr(bench.texture(w, w.planes[SHARP + 4])))


class Foreigns(unittest.TestCase):
    def test_light_from_nowhere_is_found_where_it_is(self):
        w = Stack()
        clean = bench.foreign(w, w.planes[SHARP])
        self.assertTrue(clean.judged.all())
        self.assertEqual(clean.share, 0)
        v = w.planes[SHARP].copy()
        v[80:120, 60:100] += 150
        f = bench.foreign(w, v)
        self.assertGreater((f.over[84:116, 64:96] > 0).mean(), .95)
        self.assertEqual((f.over > 0)[130:].sum() + (f.over > 0)[:70].sum(), 0)
        self.assertAlmostEqual(f.share, 40 * 40 / SIDE ** 2, 2)

    def test_faint_light_is_not_seen(self):
        w = Stack()
        v = w.planes[SHARP].copy()
        v[80:120, 60:100] *= 1.03
        self.assertLess(bench.foreign(w, v).share, .001)

    def test_a_flat_dark_disc_is_not_seen_and_texture_sees_it(self):
        w = Stack()
        v = w.planes[SHARP].copy()
        v[72:144, 48:120] = 90
        self.assertEqual(bench.foreign(w, v).share, 0)
        self.assertLess(bench.texture(w, v).strength[4, 3], .1)         # the middle cell of 3 x 3

    def test_a_glint_blurred_in_a_near_plane_fools_it(self):
        spot = np.zeros((SIDE, SIDE))
        spot[80:120, 60:100] = 400
        for k, found in ((SHARP + 3, False), (None, True)):
            w = Stack(lambda q, k=k: spot if q == k else 0)
            f = bench.foreign(w, w.planes[SHARP] + colour(spot))
            self.assertEqual(f.share > .01, found)

    def test_a_plane_too_far_off_is_not_at_home(self):
        # Plane 6 is sharp and 8 to each side are at home: in 20 planes, plane 15 is not.
        global N
        n, spot = N, np.zeros((SIDE, SIDE))
        spot[80:120, 60:100] = 400
        N = 20
        try:
            w = Stack(lambda q: spot if q == 15 else 0)
            self.assertGreater(bench.foreign(w, w.planes[SHARP] + colour(spot)).share, .01)
        finally:
            N = n


class Seams(unittest.TestCase):
    def setUp(self):
        self.light = Stack().planes[SHARP]
        self.mask = np.zeros((SIDE, SIDE))
        self.mask[60:180, 50:170] = 1

    def test_a_planted_step_is_measured(self):
        for much in (.08, -.05):
            s = bench.seam(self.light * (1 + much * self.mask[..., None]), self.mask, self.light)
            self.assertAlmostEqual(float(np.median(s.step)), much, 2)
            self.assertGreater(s.arcs, 25)
            self.assertLess(np.quantile(np.abs(s.beside), .9), abs(much) / 2)
        none = bench.seam(self.light, self.mask, self.light)
        self.assertEqual(np.abs(none.step).max(), 0)

    def test_a_glint_beside_every_piece_hides_it_and_is_counted(self):
        v = self.light.copy()
        v[::8, ::8] = 9000
        s = bench.seam(v * (1 + .08 * self.mask[..., None]), self.mask, v)
        self.assertEqual(s.arcs, 0)
        self.assertGreater(s.dropped, 25)
        self.assertIn('No piece of the edge was judged', repr(s))

    def test_a_reference_with_the_same_step_and_a_soft_edge_fool_it(self):
        v = self.light * (1 + .08 * self.mask[..., None])
        self.assertLess(np.abs(bench.seam(v, self.mask, v).step).max(), .001)
        soft = self.light * (1 + .08 * blur(self.mask, 12)[..., None])
        self.assertLess(np.median(bench.seam(soft, self.mask, self.light).step), .03)

    def test_a_step_on_black_ground_is_left_out_uncounted_and_one_by_turns_shows_at_1_in_10_only(self):
        dark = self.light * .02                                         # 4 DN
        s = bench.seam(dark * (1 + .5 * self.mask[..., None]), self.mask, dark)
        self.assertEqual((s.arcs, s.dropped), (0, 0))
        turns = self.mask * np.where(np.indices(self.mask.shape).sum(0) // 32 % 2, 1, -1)
        s = bench.seam(self.light * (1 + .08 * turns[..., None]), self.mask, self.light)
        self.assertLess(abs(np.median(s.step)), .03)
        self.assertGreater(np.quantile(np.abs(s.step), .9), .07)

    def test_a_mask_without_an_edge_and_another_size_are_refused(self):
        with self.assertRaisesRegex(ValueError, 'no edge'):
            bench.seam(self.light, self.mask * 0, self.light)
        with self.assertRaisesRegex(ValueError, 'one place'):
            bench.seam(self.light[:50], self.mask, self.light)

    def test_one_colour_a_pixel_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'three'):
            bench.seam(self.light[..., 0], self.mask, self.light)


class Blinds(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self.temp.cleanup)
        self.w = Stack()
        self.w.shape = (1200, 1200)
        self.w.store = pathlib.Path(self.temp.name) / 'store'
        lot = np.random.default_rng(2)
        self.a = (100 + 20 * lot.random((1200, 1200, 3))).astype(np.float32)
        self.b = self.a.copy()
        self.b[:400] += 50
        self.both = {'old': self.a, 'new': self.b}

    def key(self, s):
        return json.loads(next((self.w.store / 'keys').glob(s.folder.name + '*')).read_text())

    def test_it_is_scored_right_and_once(self):
        s = bench.blind(self.w, self.both, rows=8, size=64)
        self.assertEqual((s.rows, len(s.files)), (10, 10))
        key = self.key(s)
        with self.assertRaisesRegex(ValueError, 'every row'):
            s.score({1: 'left'})
        self.assertFalse((s.folder / 'answers.json').exists())
        answers = {r['row']: 'none' if r['left'] == r['right'] else 'left' if r['left'] == 'new' else 'right' for r in key}
        r = Sheet(s.folder).score(answers)
        self.assertEqual((r.wins, r.none, r.same, r.fooled, r.first), ({'new': 8, 'old': 0}, 0, 2, 0, True))
        self.assertAlmostEqual(r.chance, 2 / 256)
        again = s.score({n: 'left' for n in range(1, 11)})
        self.assertEqual((again.wins, again.first), (r.wins, False))

    def test_who_always_says_left_wins_nothing_and_is_found_out(self):
        left = 0
        for lot in range(12):
            r = bench.blind(self.w, self.both, rows=8, size=64, lot=lot).score({n: 'left' for n in range(1, 11)})
            self.assertEqual(r.fooled, 2)
            left += r.wins['new']
        self.assertTrue(30 <= left <= 66, left)                         # of 96

    def test_the_key_is_told_nowhere_before_the_answers(self):
        s = bench.blind(self.w, self.both, rows=4, size=64)
        self.assertNotIn('old', repr(s) + ' '.join(s.files))
        self.assertNotIn('keys', repr(s))
        self.assertNotIn('left"', (s.folder / 'sheet.json').read_text())
        self.assertEqual({p.suffix for p in s.folder.iterdir()}, {'.png', '.json'})

    def test_places_lie_apart_and_away_from_what_was_seen(self):
        seen = [(1600, 2600)]
        rows = self.key(bench.blind(self.w, self.both, rows=12, size=64, seen=seen))
        at = np.array([(r['x'], r['y']) for r in rows] + seen)
        apart = np.hypot(*(at[:, None] - at[None]).transpose(2, 0, 1))
        self.assertGreaterEqual(apart[np.triu_indices(len(at), 1)].min(), 100)
        differ = [r for r in rows if r['kind'] == 'where they differ']
        self.assertTrue(differ and all(r['y'] < 2000 + 400 for r in differ))
        mask = np.zeros((1200, 1200))
        mask[700:, 900:] = 1
        for r in self.key(bench.blind(self.w, self.both, rows=4, size=64, kinds={'corner': mask})):
            self.assertTrue(r['x'] >= 1900 and r['y'] >= 2700)

    def test_a_draw_is_new_each_time_and_can_be_made_again(self):
        one, two = (self.key(bench.blind(self.w, self.both, rows=6, size=64)) for _ in range(2))
        self.assertNotEqual(one, two)
        one, two = (self.key(bench.blind(self.w, self.both, rows=6, size=64, lot=7)) for _ in range(2))
        self.assertEqual(one, two)

    def test_what_cannot_be_shown_is_refused(self):
        for more, says in ((dict(size=600), '32 to 400'), (dict(seen=[(1000 + x, 2000 + y) for x in range(0, 1300, 90)
                                                                      for y in range(0, 1300, 90)]), 'larger place')):
            with self.assertRaisesRegex(ValueError, says):
                bench.blind(self.w, self.both, **more)
        with self.assertRaisesRegex(ValueError, 'two pictures'):
            bench.blind(self.w, {'old': self.a})

    def test_chance(self):
        self.assertAlmostEqual(_by_chance(5, 5), 1 / 16)
        self.assertAlmostEqual(_by_chance(3, 6), 1)


if __name__ == '__main__':
    unittest.main(verbosity=2)

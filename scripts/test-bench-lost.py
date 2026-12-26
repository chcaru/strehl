"""What `lost` answers, on made shots whose truth is known. No engine, no file.
Run: python scripts/test-bench-lost.py
"""
import importlib
from pathlib import Path
import sys
import unittest
import os

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from bench import detail

lost = importlib.import_module('bench.lost')            # the file: `bench.lost` is the call in it

N, PLANES, SHARP = 96, 13, 6
DARK, SLOPE = 1.8, 0.4                      # noise variance: at black, and for each count of light


def mottled(seed, contrast=0.25, level=2000.0):
    """A surface with detail of 2 px and up."""
    a = detail.blur(np.random.default_rng(seed).standard_normal((N, N)), 1.0)
    return level * (1 + contrast * a / a.std())


def shot(light, seed):
    """`light` through a green mosaic with the sensor's noise, as `lost` lays it out."""
    noise = np.random.default_rng(seed).standard_normal((N, N)) * np.sqrt(DARK + SLOPE * np.maximum(light, 0))
    return detail.green(np.where(np.indices((N, N)).sum(0) % 2 == 1, light + noise, 0))


def stack(surface, seed=0, sharp=SHARP):
    return [shot(detail.blur(surface, 0.4 + 0.9 * abs(k - sharp)), 100 * seed + k) for k in range(PLANES)]


def judge(shots, master, **more):
    return lost._judge(shots, master, DARK, SLOPE, np.s_[8:-8, 8:-8], **more)


class LostTests(unittest.TestCase):
    def test_caught_and_kept(self):
        for seed in range(8):
            skin = mottled(seed)
            found = judge(stack(skin, seed), detail.blur(skin, 0.4))
            self.assertEqual((found['answer'], found['best']), ('in both', SHARP), found)
            self.assertGreater(found['agree'], 0.8)
            self.assertLess(found['control'], 0.4)

    def test_caught_and_lost_later(self):
        for seed in range(8):
            skin = mottled(seed)
            for master in (detail.blur(skin, 5.0), np.full((N, N), 1500.0)):
                self.assertEqual(judge(stack(skin, seed), master)['answer'], 'in the shots only')

    def test_never_caught(self):
        for seed in range(40):
            flat = np.full((N, N), 60.0 + 100 * seed)
            self.assertEqual(judge(stack(flat, seed), flat)['answer'], 'in neither')
            self.assertEqual(judge(stack(flat, seed), stack(flat, 50 + seed)[0])['answer'], 'in neither')

    def test_made_by_the_merge(self):
        for seed in range(8):
            flat = np.full((N, N), 2000.0)
            self.assertEqual(judge(stack(flat, seed), mottled(seed))['answer'], 'in the master only')
            self.assertEqual(judge(stack(mottled(seed), seed), mottled(90 + seed))['answer'], 'in the master only')

    def test_moved_between_two_shots(self):
        for seed in range(8):
            skin = mottled(seed)
            shots = stack(skin, seed)
            shots[SHARP + 1] = shot(detail.blur(np.roll(skin, 4, 1), 0.6), seed)
            self.assertEqual(judge(shots, detail.blur(skin, 0.4))['answer'], 'not still')

    def test_a_small_loss_inside_a_good_place_is_named(self):
        for seed in range(8):
            skin = mottled(seed)
            master = detail.blur(skin, 0.4)
            self.assertEqual(judge(stack(skin, seed), master)['holes'], [], seed)
            master[30:58, 40:68] = 1500.0                           # one flat pit
            found = judge(stack(skin, seed), master)
            self.assertEqual(found['answer'], 'in both')            # as the place as a whole reads
            row, col, plane, kept = found['holes'][0]
            self.assertLess(np.hypot(row + 8 - 44, col + 8 - 54), 12)
            self.assertLess(kept, 0.3)
            self.assertLessEqual(abs(plane - SHARP), 1)

    def test_the_blurred_rim_of_a_glint_is_no_detail(self):
        # Skin sharp in plane 6; beside it a glint, far brighter, a wide disc in every plane. Its rim is as
        # soft as those of the beetle; a hard one would still pass for detail.
        i, j = np.indices((N, N))
        for seed in range(8):
            skin = mottled(seed, 0.15, 300.0)
            shots = []
            for k in range(PLANES):
                disc = detail.blur((np.hypot(i - 48, j - 92) < 10 + 2 * k).astype(float), 3.5)
                shots.append(shot(detail.blur(skin, 0.4 + 0.9 * abs(k - SHARP)) + 3000 * disc, seed + k))
            found = judge(shots, detail.blur(skin, 0.4))
            self.assertLessEqual(abs(found['best'] - SHARP), 1, found['detail'])
            self.assertEqual(found['answer'], 'in both')

    def test_two_surfaces_are_two_depths(self):
        near, far = mottled(1), mottled(2)
        shots = [a + b for a, b in zip(stack(near, 1, 2), stack(far, 2, 10))]
        self.assertEqual(judge(shots, detail.blur(near, 0.4))['sharp'], [2, 10])

    def test_a_finished_master_may_be_brighter(self):
        skin = mottled(3)
        found = judge(stack(skin, 3), 7.0 * detail.blur(skin, 0.4), same_unit=False)
        self.assertEqual(found['answer'], 'in both')
        self.assertAlmostEqual(found['kept'], 1.0, delta=0.15)

    def test_planes_that_could_not_be_placed_are_told(self):
        skin = mottled(4)
        shots = stack(skin, 4)
        master = detail.blur(skin, 0.4)
        def told(refused):
            about = {'shots': [{'plane': k, 'file': f'{k}'} for k in range(PLANES)], 'wb': None, 'refused': refused}
            colour = lambda a: np.repeat(np.asarray(a)[..., None], 3, 2)
            return lost.Lost(judge(shots, master), list(range(PLANES)), [colour(s) for s in shots], colour(master),
                             about, (48, 48), True)
        self.assertEqual(told([]).unplaced, [])
        self.assertNotIn('could not be placed', str(told([])))
        found = told([20, 21])
        self.assertEqual(found.unplaced, [20, 21])
        self.assertIn('2 planes could not be placed and were not looked at: 20, 21', str(found))


    def test_two_hills_are_told_as_two_and_neither_is_called_sharp(self):
        near, far = mottled(1), mottled(2)
        told = str(self.printed([a + b for a, b in zip(stack(near, 1, 2), stack(far, 2, 10))], detail.blur(near, 0.4)))
        self.assertNotIn('sharp at plane', told)
        self.assertNotIn('sharpest shot', told)
        self.assertRegex(told, r'the most fine detail is in plane (2|10), and the answer is reckoned from it')
        self.assertRegex(told, r'plane (2|10) has a hill of detail too: another surface, or the blurred rim of something bright')
        self.assertIn('Draw them and look', told)
        one = str(self.printed(stack(near, 1), detail.blur(near, 0.4)))
        self.assertIn(f'the most fine detail is in plane {SHARP}', one)
        self.assertNotIn('hill', one)

    def test_where_no_plane_has_detail_no_share_of_it_is_told(self):
        flat = np.full((N, N), 500.0)
        found = self.printed(stack(flat, 1), flat)
        self.assertEqual((found.answer, found.sharp), ('in neither', []))
        self.assertIn('no plane has detail over its noise', str(found))
        self.assertNotIn('the master has', str(found))

    @staticmethod
    def printed(shots, master, placed=False):
        colour = lambda a: np.repeat(np.asarray(a)[..., None], 3, 2)                      # noqa: E731
        about = {'shots': [] if placed else [{'plane': k, 'file': f'{k}'} for k in range(PLANES)], 'wb': None,
                 'refused': None if placed else []}
        found = judge_placed(shots, master) if placed else judge(shots, master)
        return lost.Lost(found, list(range(PLANES)), [colour(s) for s in shots], colour(master), about, (48, 48), True)


HALF = 0.5                                  # a placed plane's green has about half the noise variance of a site


def judge_placed(planes, master, **more):
    return lost._judge(planes, master, inner=np.s_[8:-8, 8:-8], left=np.full(len(planes), HALF * detail.white_left()), **more)


def planes_of(surface, seed=0):
    """Placed planes: green at every pixel, with half a site's noise."""
    out = []
    for k in range(PLANES):
        light = detail.blur(surface, 0.4 + 0.9 * abs(k - SHARP))
        noise = np.random.default_rng(100 * seed + k).standard_normal((N, N))
        out.append(light + noise * np.sqrt(HALF * detail.expected(light, DARK, SLOPE)))
    return out


class FromThePlanes(unittest.TestCase):
    def test_the_same_five_answers(self):
        flat = np.full((N, N), 2000.0)
        for seed in range(8):
            skin = mottled(seed)
            planes = planes_of(skin, seed)
            self.assertEqual(judge_placed(planes, detail.blur(skin, 0.4))['answer'], 'in both')
            self.assertEqual(judge_placed(planes, detail.blur(skin, 5.0))['answer'], 'in the shots only')
            self.assertEqual(judge_placed(planes_of(flat, seed), skin)['answer'], 'in the master only')
            planes[SHARP + 1] = np.roll(planes[SHARP], 4, 1)
            self.assertEqual(judge_placed(planes, detail.blur(skin, 0.4))['answer'], 'not still')

    def test_a_blurred_glint_that_the_master_holds_does_not_answer_for_the_skin(self):
        for seed in range(4):
            skin, glint = 1000 + (mottled(seed) - mottled(seed).mean()) * .5, 4 * mottled(50 + seed)
            planes = planes_of(skin, seed)
            planes[0] = planes_of(glint, seed)[SHARP]               # out of focus on the skin, and full of the glint's rim
            master = detail.blur(glint, .4)                         # which the merge kept, and not the skin
            plain, named = judge_placed(planes, master), judge_placed(planes, master, named=SHARP)
            self.assertEqual((plain['answer'], plain['best']), ('in both', 0))
            self.assertEqual((named['best'], named['most']), (SHARP, 0))
            self.assertEqual(named['answer'], 'in the shots only')
            self.assertEqual({h[2] for h in named['holes']}, {SHARP})
        with self.assertRaisesRegex(ValueError, 'plane 99 was not looked at: there are 4 to 6'):
            lost._named(99, [4, 5, 6])

    def test_a_named_plane_on_flat_ground_is_told_without_figures_from_nothing(self):
        flat = np.full((N, N), 2000.)
        planes = planes_of(flat)
        for k in range(PLANES):
            found = judge_placed(planes, flat, named=k)
            self.assertTrue(all(abs(v) < 2 for v in found['beside'].values()), found['beside'])

    def test_noise_alone_is_no_detail(self):
        for seed in range(40):
            flat = np.full((N, N), 60.0 + 100 * seed)
            planes = planes_of(flat, seed)
            self.assertEqual(judge_placed(planes, np.mean(planes, 0))['answer'], 'in neither', seed)

    def test_noise_that_is_known_a_sixth_too_low_is_no_detail_either(self):
        side = 320                                              # a large place: its line would be low without `PLACED`
        level = 1000.0
        planes = [level + np.random.default_rng(k).standard_normal((side, side))
                  * np.sqrt(HALF * detail.expected(level, DARK, SLOPE)) for k in range(PLANES)]
        found = lost._judge(planes, np.mean(planes, 0), inner=np.s_[8:-8, 8:-8],
                            left=np.full(PLANES, HALF * detail.white_left() * 5 / 6))
        self.assertEqual(found['answer'], 'in neither')

    def test_a_merge_that_is_the_sharp_plane_holds_all_of_it(self):
        for seed in range(8):                                   # neither went through a mosaic
            skin = mottled(seed)
            found = judge_placed(planes_of(skin, seed), detail.blur(skin, 0.4))
            self.assertAlmostEqual(found['kept'], 1, delta=0.01)

    def test_it_says_that_it_read_the_planes(self):
        skin = mottled(5)
        found = LostTests.printed(planes_of(skin, 5), detail.blur(skin, 0.4), placed=True)
        self.assertEqual((found.read, found.unplaced, found.files), ('the placed planes', None, {}))
        self.assertIn('what was lost before the merge does not show here', str(found))
        self.assertNotIn('could not be placed', str(found))


if __name__ == '__main__':
    unittest.main()

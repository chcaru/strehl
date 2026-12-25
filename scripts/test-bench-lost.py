"""What `lost` answers, on made shots whose truth is known. No engine, no file.
Run: python scripts/test-bench-lost.py
"""
import importlib
from pathlib import Path
import sys
import unittest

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


if __name__ == '__main__':
    unittest.main()

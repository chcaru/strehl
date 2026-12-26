"""Checks of the merge in numpy (bench/replay.py), of by_size, and of the measures that stand on them.

    BENCH_PROGRAM=<a built strehl> python -B scripts/test-bench-replay.py

It fills windows of the made stack, so it renders that small stack a few times. The measures that need no engine
are checked in test-bench-measure.py.
"""
import importlib
import os
import pathlib
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bench                                                       # noqa: E402

R = importlib.import_module('bench.replay')
PROGRAM = os.environ.get('BENCH_PROGRAM')
HAZE = {R.HAZE: 'relative-contrast'}


def alone(k, bands):
    """A vote for one plane at every size, and the choice made everywhere: the merge is that plane then."""
    def vote(h):
        return {s: lambda q, s=s: np.full(h.weights[s].shape[1:], float(q == k)) for s in range(bands)}
    return dict(vote=vote, choose=lambda h: {s: 1 for s in range(bands)})


@unittest.skipUnless(PROGRAM, 'NOT RUN: name a built strehl in BENCH_PROGRAM')
class Replays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        os.environ['BENCH_STORE'] = cls.temp.name
        cls.made = bench.made_stack()
        cls.w = bench.window(cls.made.stack, at=cls.made.places['pit'], size=320, store=cls.made.store)
        cls.bands = len(cls.w.sizes)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def test_it_is_the_engines_merge(self):
        for recipe in ({}, HAZE, {R.HAZE: 'relative'}):
            a = bench.replay(self.w, recipe)
            engine, plain = (bench.fold(self.w, recipe, without=part) for part in (None, 'clamp'))
            for mine, its in ((a.light, engine.light), (a.total, plain.light)):
                self.assertLess(np.abs(mine - its).max(), 0.05, recipe)
            self.assertLessEqual(a.off[0], 0.002)
            np.testing.assert_array_equal(a.light, a.today)
        moved = np.abs(bench.replay(self.w, HAZE).light - bench.replay(self.w, {}).light).max()
        self.assertGreater(moved, 1, 'the haze switch does nothing here: the second case shows nothing')

    def test_it_is_the_engines_merge_with_one_shot_a_plane(self):
        w = bench.window(self.made.single, at=self.made.places['pit'], size=320, store=self.made.store,
                         switches={'STREHL_PIXEL_SHIFT': 'off'})
        a = bench.replay(w)
        self.assertEqual(a.light.shape, w.shape)
        self.assertLess(np.abs(a.light - bench.fold(w).light).max(), 0.05)
        with self.assertRaisesRegex(ValueError, 'three'):
            bench.noise_in(a)

    def test_a_replay_that_is_another_merge_is_refused(self):
        faults = {
            '_chosen': lambda *a: np.ones_like(a[2]),                       # the averaging left out
            '_slopes': lambda m: (0 * m, 0 * m, 0 * m),                     # the lift without its prediction
            'noise_gain': lambda bands: np.full(bands + 1, 1e-3, np.float32),
            'WIDE': 1,
        }
        for name, fault in faults.items():
            R._last.clear()
            with mock.patch.object(R, name, fault), self.subTest(name):
                with self.assertRaisesRegex(bench.NotTold, 'not the engine'):
                    bench.replay(self.w, {})
        R._last.clear()
        with mock.patch.object(R, '_haze_share', lambda e, most: np.ones(e.shape)):
            with self.assertRaisesRegex(bench.NotTold, 'not the engine'):
                bench.replay(self.w, HAZE)
        R._last.clear()

    def test_a_switch_it_does_not_know_and_a_place_too_large_are_refused(self):
        for recipe in ({'STREHL_HULL': 'off'}, {R.HAZE: 'relative', 'STREHL_PYRAMID_COARSE_EVIDENCE_FINEST': '1'},
                       {R.HAZE: 'other'}):
            with self.assertRaisesRegex(bench.NotTold, r'fold\(w, recipe\)'):
                bench.replay(self.w, recipe)
        R._last.clear()
        with mock.patch.object(R, 'MOST_GB', 0.01), self.assertRaisesRegex(bench.NotTold, 'smaller place'):
            bench.replay(self.w)
        with mock.patch.object(bench.render, 'available', lambda: 5), self.assertRaisesRegex(bench.NotTold, 'free'):
            bench.replay(self.w)

    def test_a_vote_for_one_plane_gives_that_plane(self):
        for k in (3, 9):
            a = bench.replay(self.w, **alone(k, self.bands))
            self.assertLess(np.abs(a.total - self.w.planes[k]).max(), 0.05)
            self.assertLess(np.abs(a.light - self.w.planes[k]).max(), 0.05)
            t = bench.by_size(a, plane=self.w.numbers[k])
            for s in range(self.bands):
                self.assertEqual(t.took[s][0][0], self.w.numbers[k])
                self.assertAlmostEqual(t.took[s][0][1], 1)
                self.assertAlmostEqual(t.kept[s], 1, 3)
        # As it stands no plane gives everything.
        self.assertLess(bench.by_size(self.w).took[0][0][1], 0.99)

    def test_weights_given_back_change_nothing_and_arrays_and_functions_are_one(self):
        same = bench.replay(self.w, vote=lambda h: dict(enumerate(h.weights)))
        self.assertLess(np.abs(same.light - same.today).max(), 0.1)
        a = bench.replay(self.w, vote=lambda h: {1: h.weights[1] ** 2})
        b = bench.replay(self.w, vote=lambda h: {1: lambda k: h.weights[1][k].astype(float) ** 2})
        self.assertLess(np.abs(a.light - b.light).max(), 1e-3 * a.light.max())
        self.assertGreater(np.abs(a.light - a.today).max(), 0.1)

    def test_nothing_chosen_is_the_mean_of_all_planes(self):
        a = bench.replay(self.w, choose=lambda h: {s: 0 for s in range(self.bands)})
        self.assertLess(np.abs(a.total - np.mean([p for p in self.w.planes], 0)).max(), 0.05)
        t = bench.by_size(a)
        self.assertEqual(t.chosen, [0] * self.bands)
        self.assertAlmostEqual(t.took[0][0][1], 1 / len(self.w.planes))

    def test_where_all_weights_are_0_it_is_the_mean_of_all_planes_and_not_the_engines_merge(self):
        sizes = range(self.bands)
        a = bench.replay(self.w, vote=lambda h: {s: 0 * h.weights[s] for s in sizes}, choose=lambda h: {s: 1 for s in sizes})
        self.assertLess(np.abs(a.total - np.mean([p for p in self.w.planes], 0)).max(), 0.05)
        self.assertGreater(np.abs(a.total - a.today).max(), 1)

    def test_even_and_odd_planes_apart_as_the_page_of_noise_in_says(self):
        sizes = range(self.bands)
        planes = np.array([p for p in self.w.planes])

        def merge(pick, chosen=None):
            """The planes that `pick` takes, with choose=1; `chosen` stands for h.chosen."""
            def vote(h):
                n, out = len(h.numbers), {}
                for s in sizes:
                    c, share = h.chosen[s] if chosen is None else chosen, h.weights[s] / np.maximum(h.weights[s].sum(0), 1e-30)
                    out[s] = np.array([pick(k) for k in range(n)])[:, None, None] * (c * share + (1 - c) / n)
                return out
            return bench.replay(self.w, vote=vote, choose=lambda h: {s: 1 for s in sizes}).total
        # With every plane taken it is the merge as it stands, so the recipe says the same as the engine's two parts.
        self.assertLess(np.quantile(np.abs(merge(lambda k: True) - bench.replay(self.w).total), .99), .05)
        # Where all is averaged each half is the mean of its own planes. Two votes alone give one picture there twice.
        for odd in (0, 1):
            self.assertLess(np.abs(merge(lambda k: k % 2 == odd, 0) - planes[odd::2].mean(0)).max(), .05)       # noqa: B023
        two = [bench.replay(self.w, vote=lambda h: {s: h.weights[s] * (np.arange(len(h.numbers)) % 2 == odd)[:, None, None]
                                                    for s in sizes}, choose=lambda h: {s: 0 for s in sizes}).total
               for odd in (0, 1)]
        self.assertEqual(np.abs(two[0] - two[1]).max(), 0)
        self.assertGreater(np.abs(planes[::2].mean(0) - planes[1::2].mean(0)).max(), 1)

    def test_a_place_in_the_picture_is_the_same_place_in_a_vote(self):
        x0, y0 = self.w.where(160, 160)

        def vote(h):
            out = {}
            for s in range(self.bands):
                x, y = h.at(s)
                upper = (y < y0) & (x < x0)
                out[s] = lambda q, upper=upper: np.where(upper, q == 3, q == 9).astype(float)
            return out
        a = bench.replay(self.w, vote=vote, choose=lambda h: {s: 1 for s in range(self.bands)})
        near = lambda k, cut: np.abs(a.total - self.w.planes[k])[cut].mean()                 # noqa: E731
        first, others = np.s_[:60, :60], (np.s_[-60:, :60], np.s_[:60, -60:], np.s_[-60:, -60:])
        self.assertLess(near(3, first), 0.5 * near(9, first))
        for cut in others:
            self.assertLess(near(9, cut), 0.5 * near(3, cut))

    def test_the_samples_lie_where_at_says_however_the_file_is_turned(self):
        m = R.opened(self.w, None, 'card', None)
        for turn in range(4):
            w = bench.Window(self.w.folder, self.w.program, self.w.store, turn).wide
            with mock.patch.object(m, 'w', w):
                h = R.Sizes(m)
                left, top = w.where(0, 0)
                x, y = h.at(0)
                self.assertEqual((x[0, 0] - left, y[0, 0] - top), (0.5, 0.5))
                self.assertEqual((x.max() - left, y.max() - top), (w.shape[1] - 1.5, w.shape[0] - 1.5))
                self.assertEqual((x[0, 1] - x[0, 0], y[1, 0] - y[0, 0]), (2, 2))
                self.assertEqual(x.shape, h.weights[0].shape[1:])
                # A straight ramp stays one from size to size, away from the edges.
                for s, t in ((0, 2), (2, 0)):
                    d = np.abs(h.to(h.at(s)[0], s, t) - h.at(t)[0])[12:-12, 12:-12]
                    self.assertLess(d.max(), 0.01, (turn, s, t))

    def test_inside_and_last_act_where_they_should(self):
        mask = np.zeros(self.w.shape)
        mask[120:200, 120:200] = 1
        a = bench.replay(self.w, inside=mask, **alone(9, self.bands))
        d = np.abs(a.light - a.today)
        self.assertGreater(d[150:170, 150:170].mean(), 20 * d[:20, :20].mean())
        zero = bench.replay(self.w, inside=0 * mask, **alone(9, self.bands))
        self.assertLess(np.abs(zero.light - zero.today).max(), 1e-3)
        free = bench.replay(self.w, last=lambda total, low, high: total)
        np.testing.assert_array_equal(free.light, free.total)
        self.assertGreater((free.total < free.low).mean(), 0.01)
        part = bench.replay(self.w, last=lambda total, low, high: 0 * total, inside=mask)
        self.assertEqual(part.light[150, 150, 1], 0)
        np.testing.assert_array_equal(part.light[:100], part.today[:100])

    def test_what_a_function_gives_is_looked_at(self):
        w = self.w
        with self.assertRaisesRegex(TypeError, 'dict'):
            bench.replay(w, vote=lambda h: h.weights[0])
        with self.assertRaisesRegex(ValueError, 'they run from 0'):
            bench.replay(w, vote=lambda h: {40: h.weights[0]})
        with self.assertRaisesRegex(ValueError, 'one array for each'):
            bench.replay(w, vote=lambda h: {0: h.weights[0][:3]})
        for bad in (lambda h: {1: h.weights[0]}, lambda h: {0: -h.weights[0] - 1}, lambda h: {0: h.weights[0] * np.nan}):
            with self.assertRaisesRegex(ValueError, 'vote, size'):
                bench.replay(w, vote=bad)
        with self.assertRaisesRegex(ValueError, '1 at most'):
            bench.replay(w, choose=lambda h: {0: 2})
        with self.assertRaisesRegex(ValueError, 'from 0 to 1'):
            bench.replay(w, inside=np.full(w.shape, 2))
        with self.assertRaises(ValueError):                             # the engine's own cannot be written to
            bench.replay(w, vote=lambda h: h.weights[0].__setitem__(0, 0))

    def test_by_size_adds_up(self):
        for recipe in ({}, HAZE):
            x, y = self.made.places['pit']
            t = bench.by_size(self.w, (x, y), 40, recipe=recipe)
            i, j = t.where[1] - self.w.where(0, 0)[1], t.where[0] - self.w.where(0, 0)[0]
            self.assertEqual(t.where, (x - 20, y - 20, 40, 40))
            cut = np.s_[i:i + 40, j:j + 40]
            self.assertLess(np.abs(sum(t.light) - t.total).max(), 0.05)
            self.assertLess(np.abs(t.total - bench.fold(self.w, recipe, without='clamp').light[cut]).max(), 0.05)
            np.testing.assert_array_equal(t.final, bench.replay(self.w, recipe).light[cut])
            for part, together in zip(t.parts, t.together):
                self.assertAlmostEqual(part.sum(), 1)
                self.assertAlmostEqual(np.sort(part)[-4:].sum(), together)

    def test_the_parts_are_what_the_planes_gave(self):
        # Twice the light of one plane, the weights held: what is added is that plane's part of the light.
        m, s = R.opened(self.w, {}, 'card', None), 5
        k = bench.by_size(self.w, recipe={}).parts[s].argmax()
        plain = lambda q: m.w._read(q)[:-1]                                                  # noqa: E731
        more = m.merged(planes=lambda q: plain(q) * (2 if q == k else 1))[s]
        less = m.merged(planes=lambda q: plain(q) * (0 if q == k else 1))[s]
        one = m.total(m.merged(planes=lambda q: R.F(100) + 0 * plain(q)))
        self.assertLess(np.abs(one - 100).max(), 0.01)
        both = m.merged(planes=plain)[s]
        self.assertLess(np.abs((more - both) - (both - less)).max(), 0.05)
        share = R.Replayed(self.w, m, m.levels, None, None, R.Sizes(m))._parts(s, (slice(None), slice(None)))[0][k]
        flat = m.merged(planes=lambda q: R.F(100. * (q == k)) + 0 * plain(q))[-1]
        last = bench.by_size(self.w.wide, recipe={}).parts[-1][k]
        self.assertAlmostEqual(flat[0].mean() / 100, last, 3)
        self.assertGreater(share, 0)

    def test_by_size_finds_the_plane_that_spoils_a_size(self):
        # Plane 12, far from the sharp one, takes size 2 alone.
        spoil = bench.replay(self.w, vote=lambda h: {2: lambda q: np.full(h.weights[2].shape[1:], float(q == 12))},
                             choose=lambda h: {2: 1})
        x, y = self.made.places['pit']
        for s, took in enumerate(bench.by_size(spoil, (x, y), 40).took):
            (self.assertEqual if s == 2 else self.assertNotEqual)(took[0][0], self.w.numbers[12])

    def test_the_noise_of_a_mean_is_that_of_one_plane_over_the_root_of_their_number(self):
        n = len(self.w.planes)
        mean = bench.noise_in(bench.replay(self.w, choose=lambda h: {s: 0 for s in range(self.bands)}))
        one = bench.noise_in(bench.replay(self.w, **alone(5, self.bands)))
        dim = mean.one < 40                                         # where the planes' light differs little
        self.assertGreater(dim.mean(), 0.05)
        self.assertAlmostEqual(float(np.median((mean.now / one.now)[dim])) * n ** .5, 1, delta=.15)
        self.assertAlmostEqual(float(np.median(one.now / one.one)), 1, delta=.15)
        self.assertGreater(np.median(one.now / one.today), 1.02)
        # What the window itself says of a plane's noise, twice that of the mean of its two greens, in dim and in lit places.
        data = self.w._read(5)
        light, var = 0.5 * (data[1] + data[2]).ravel(), 2 * data[-1].ravel()
        today = bench.replay(self.w).light[..., 1]
        for low, high in ((0, 25), (75, 95)):
            band = np.percentile(light, (low, high))
            theirs = var[(light >= band[0]) & (light <= band[1])]
            ours = one.one[(today >= band[0]) & (today <= band[1])] ** 2
            self.assertGreater(ours.size, 100)
            self.assertAlmostEqual(float(np.median(ours) / np.median(theirs)), 1, delta=.25)

    def test_noise_in_is_fooled_by_an_unsteady_choice(self):
        lot = np.random.default_rng(3)

        def restless(h):
            pick = lot.integers(4, 8, h.weights[0].shape[1:])
            return {0: lambda q: (pick == q).astype(float)}
        steady = bench.replay(self.w, vote=lambda h: {0: lambda q: np.full(h.weights[0].shape[1:], float(q == 5))},
                              choose=lambda h: {0: 1})
        loose = bench.replay(self.w, vote=restless, choose=lambda h: {0: 1})
        a, b = bench.noise_in(steady), bench.noise_in(loose)
        self.assertLess(abs(np.median(b.now / a.now) - 1), 0.1, 'it sees the unsteady choice: say so on its page')
        rough = lambda r: np.abs(np.diff(r.total[..., 1], axis=1)).mean()                   # noqa: E731
        self.assertGreater(rough(loose), 1.1 * rough(steady))


if __name__ == '__main__':
    unittest.main(verbosity=2)

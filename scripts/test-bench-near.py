"""The sharp planes near a place: `fold(w, inside=)`, `lost(w, at='grid')`, and `through`, a shot through a kept finish. On made light whose truth
is known, with faults put in on purpose. No engine and no card. Run: python scripts/test-bench-near.py"""
import contextlib
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                            # noqa: E402
from bench import drawing, lost, near                   # noqa: E402

J, R = sys.modules['bench.judge'], sys.modules['bench.remake']
old = importlib.import_module('test-bench-remake')      # its drawn animal and the finish of it
sha = lambda data: hashlib.sha256(data).hexdigest()
SITES = [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2], [0, 0, 1], [0, 0, 2], [1, 0, 0], [1, 0, 2], [0, 1, 0], [0, 1, 2], [1, 1, 0], [1, 1, 1]]


def soft(a, s):
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), s) if s else a


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def kept(folder, planes, whole, first=20):
    """A window over a whole picture, written as the engine keeps one. `planes`: a list of [i, j, 3]."""
    folder.mkdir(parents=True)
    h, w = (n // 2 for n in whole.shape[:2])
    lot, frames, at = np.random.default_rng(6), [], 0
    with open(folder / 'planes.bin', 'wb') as f:
        for k, light in enumerate(planes):
            light = light + lot.standard_normal(light.shape).astype(np.float32) * np.sqrt(1.8 + .4 * np.maximum(light, 0))
            blocks = []
            for data in [*(np.clip(light[dy::2, dx::2, c], 0, 65535).round() for dx, dy, c in SITES), np.full((h, w), 100)]:
                data = data.astype('<u2').tobytes()
                blocks.append([at, 0, sha(data)])
                at += f.write(data)
            frames.append({'plane': k + first, 'chunk': 0, 'beta': [], 'blocks': blocks})
    flat = np.stack([whole[dy::2, dx::2, c] for dx, dy, c in SITES]).astype('<f4').tobytes()
    (folder / 'whole.f32').write_bytes(flat)
    text = json.dumps({'form': 3, 'build': 'b', 'rect': [0, 0, w, h], 'grid': [w, h], 'place': [0, 0, 2 * w, 2 * h], 'sites': SITES, 'thresholds': [1.0],
                       'recipe': {}, 'noise': [[1.8, .4]] * 3, 'whole_sha256': sha(flat), 'frames': frames}).encode()
    (folder / 'window.json').write_bytes(text)
    (folder / 'window.sha256').write_text(sha(text))
    return bench.Window(folder, folder.parent / 'program', folder.parent, 0)


N, PLANES = 400, 30
HAIR, DEEP, SKIN = (120, 200), (300, 120), (300, 300)   # x, y: a hair sharp in plane 10, a second one in 22, and skin with nothing on it
FIRST = 20                                              # the number of the first plane


def animal():
    """Its two hairs, each sharp in a plane of its own and gone 6 planes on, over smooth skin. And the merge that has both whole."""
    skin = np.full((N, N, 3), (300, 600, 250), np.float32)
    hairs = []
    for (x, y), k in ((HAIR, 10), (DEEP, 22)):
        a = np.zeros((N, N), np.float32)
        a[y - 1:y + 2, x - 30:x + 31] = 900
        hairs.append((soft(a, .7), k))
    at = lambda k: skin + sum(soft(a, .9 * abs(k - q)) for a, q in hairs)[..., None]
    return [at(k) for k in range(PLANES)], skin + sum(a for a, _ in hairs)[..., None]


class Windows(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory(prefix='bench-near-', dir=os.environ.get('STREHL_TEST_TMP'))
        planes, cls.true = animal()
        cls.w = kept(Path(cls.room.name) / 'kept', planes, cls.true)

    @classmethod
    def tearDownClass(cls):
        cls.room.cleanup()

    def wiped(self, *spots):
        """The merge without the hairs at these places."""
        out = self.true.copy()
        for x, y in spots:
            out[y - 6:y + 7, x - 36:x + 37] = (300, 600, 250)
        return out

    def fold(self, w, recipe=None, planes=None, **_):
        """In place of the engine: the mean of the planes that are asked for."""
        self.asked.append(planes)
        a = bench.Folded.__new__(bench.Folded)
        a.light = np.mean([w.planes[w.numbers.index(p)] for p in planes or w.numbers], 0).astype(np.float32)
        a.numbers, a._of, a.warnings, a._planes, a._place_of, a.same_build = list(planes or w.numbers), len(w.numbers), [], w.planes, bench._whose(w), True
        return a

    def mend(self, inside, into, planes=None):
        self.asked = []
        with mock.patch.object(bench, 'fold', self.fold):
            return near.folded(self.w, None, inside, planes, into, {})


class Inside(Windows):
    def test_the_sharp_planes_are_found_and_no_plane_is_typed(self):
        """Each hair by its own planes, few of them, and the merge that they give has it back."""
        for (x, y), sharp in ((HAIR, 30), (DEEP, 42)):
            broken = self.wiped((x, y))
            a = self.mend((x, y, 34), broken)
            p = a.near[0]
            self.assertTrue(p.sure)
            self.assertIn(sharp, p.planes)
            self.assertTrue(near.LEAST <= len(p.planes) <= 5, p)
            self.assertLess(max(abs(k - sharp) for k in p.planes), 3)
            self.assertEqual(self.asked, [p.planes])                            # one merge, of these alone
            before, after = (drawing(self.w, v, cell=20).at(x, y, size=40, plane=sharp) for v in (broken, a))
            self.assertLess(before['kept'], .2)
            self.assertGreater(after['kept'], .8)
            self.assertGreater(after['alike'], .9)

    def test_nothing_else_moves(self):
        x, y = HAIR
        broken = self.wiped(HAIR)
        a = self.mend((x, y, 34), broken)
        i, j = np.indices(self.w.shape)
        far = np.hypot(i - y, j - x) > 34 + 1
        self.assertEqual(int((a.light != broken)[far].sum()), 0)
        self.assertGreater(int((a.light != broken).sum()), 1000)
        self.assertTrue((a.laid[np.hypot(i - y, j - x) < .7 * 34 - 1] == 1).all())
        with self.assertRaises(bench.NotTold):
            a.written_by

    def test_wrong_planes_given_on_purpose_do_not_mend(self):
        x, y = HAIR
        a = self.mend((x, y, 34), self.wiped(HAIR), planes=range(40, 44))
        self.assertLess(drawing(self.w, a, cell=20).at(x, y, size=40, plane=30)['kept'], .3)
        self.assertEqual(a.near[0].planes, (40, 41, 42, 43))
        b = self.mend((x, y, 34, 41), self.wiped(HAIR))                         # a plane in the place itself is the sharp one
        self.assertIn(41, b.near[0].planes)
        self.assertNotIn(30, b.near[0].planes)

    def test_places_of_one_depth_are_one_merge(self):
        a = self.mend([(*HAIR, 20), (HAIR[0] - 15, HAIR[1], 20), (*DEEP, 30)], self.wiped(HAIR, DEEP))
        self.assertEqual(len(a.near), 3)
        self.assertEqual(len(self.asked), len({p.planes for p in a.near}))
        self.assertIn('in 3 places', repr(a))

    def test_where_two_places_overlap_the_deeper_one_has_it(self):
        """The second place, of other planes, reaches over the first hair: it takes nothing of its middle, whichever is laid first."""
        x, y = HAIR
        for some in ([(x, y, 34, 30), (x + 40, y, 34, 42)], [(x + 40, y, 34, 42), (x, y, 34, 30)]):
            a = self.mend(some, self.wiped(HAIR))
            part = np.s_[y - 1:y + 2, x - 15:x + 16, 1]
            self.assertGreater(a.light[part].mean(), .75 * self.true[part].mean())

    def test_a_mask_and_an_answer_of_lost_are_places_too(self):
        m = np.zeros(self.w.shape)
        m[HAIR[1] - 10:HAIR[1] + 11, HAIR[0] - 40:HAIR[0] + 41] = 1
        a = self.mend(m, self.wiped(HAIR))
        np.testing.assert_array_equal(a.laid, m)
        self.assertIn(30, a.near[0].planes)
        found = lost(self.w, at='grid', master=self.wiped(HAIR, DEEP))
        b = self.mend(found, self.wiped(HAIR, DEEP))
        self.assertEqual(len(b.near), len(found))
        self.assertEqual(len(lost(self.w, at='grid', master=b)), 0)

    def test_the_edge_goes_where_the_two_agree(self):
        """A bright thing that only one of the two has stands on the circle: the edge goes round it, inside r, and is never further in than it says."""
        before, r, c = np.full((101, 101, 3), 500, np.float32), 40., 50
        after = before.copy()
        after[44:57, 82:101] = 5000                                             # on the circle, at its right
        i, j = np.indices((101, 101))
        far = np.hypot(i - c, j - c)
        plain = np.clip((r - far) / 2 + .5, 0, 1).astype(np.float32)
        m = near.edge(plain, c, c, r, before, after, (0, 0))
        crossed = lambda q: float((np.abs(after - before).sum(-1) * ((q > .02) & (q < .98))).sum())
        self.assertGreater(crossed(plain), 1e5)
        self.assertLess(crossed(m), .1 * crossed(plain))
        self.assertTrue((m[far < .7 * r - 2] == 1).all() and (m[far > r + 1] == 0).all())
        with mock.patch.object(near, 'YIELD', (1., 0)):                         # without room to go it is the circle again
            np.testing.assert_array_equal(near.edge(plain, c, c, r, before, after, (0, 0)), plain)

    def test_the_rim_of_a_blurred_light_is_not_sharp(self):
        """What is still there 10 planes on shares more, and is passed over; and planes that hold under 0.9 are left out."""
        shared = np.zeros((near.ASIDE + 1, 40))
        for d in range(near.ASIDE + 1):
            for k in range(40 - d):
                near_ = lambda q: np.exp(-((q - 12) / 4.) ** 2)
                shared[d, k] = 100 * near_(k) * near_(k + d) + 0
        a, b, best, sure = near.run(shared)
        self.assertTrue(sure and best in (11, 12) and a >= 10 and b <= 14, (a, b, best))
        rim = shared + 300                                                      # everywhere, in every plane
        self.assertFalse(near.run(rim)[3])

    def test_refusals(self):
        x, y = HAIR
        for inside, words in (((x, y, 2), '4 to 200'), ((5, y, 30), 'not inside this place'), ((x, y, 30, 99), 'not in this window'), ([], 'names no place'),
                              ((x, y), 'inside= is'), (np.full(self.w.shape, 2.), '0 to 1'), (np.zeros(self.w.shape), 'over 0 somewhere')):
            with self.assertRaisesRegex(ValueError, words):
                near.places(self.w, inside)
        with self.assertRaisesRegex(ValueError, 'into= is the merge'):
            bench.fold(self.w, into=self.true)
        with self.assertRaisesRegex(ValueError, 'fold with the rule first'):
            bench.fold(self.w, inside=(x, y, 30), rule='x')
        with self.assertRaisesRegex(ValueError, 'into= is a merge over the place'):
            self.mend((x, y, 30), self.true[:50])


class Everywhere(Windows):
    def test_what_is_wiped_is_named_and_nothing_else(self):
        self.assertEqual(lost(self.w, at='grid').places, [])                    # the whole merge has all
        for spots in ((HAIR,), (DEEP,), (HAIR, DEEP)):
            found = lost(self.w, at='grid', master=self.wiped(*spots))
            for x, y in (HAIR, DEEP):
                over = [p for p in found if np.hypot(p[0] - x, p[1] - y) <= p[2]]
                self.assertEqual(bool(over), (x, y) in spots, found)
                self.assertTrue(all(abs(p[3] - (30 if (x, y) == HAIR else 42)) <= 2 for p in over))
        self.assertIn('fold(w, inside=this)', repr(found))
        self.assertGreater(found.map[HAIR[1], HAIR[0]][0], found.map[SKIN[1], SKIN[0]][0])

    def test_plain_skin_that_is_flattened_is_not_named(self):
        a = self.true.copy()
        a[SKIN[1] - 40:SKIN[1] + 40, SKIN[0] - 40:SKIN[0] + 40] = 100
        self.assertEqual(lost(self.w, at='grid', master=a).places, [])

    def test_a_hair_on_the_line_between_two_cells_is_named_too(self):
        """A single net of cells would keep half of it on each side."""
        names = [bool(lost(self.w, at='grid', master=self.wiped(HAIR), size=s).places) for s in (12, 16, 20, 24)]
        self.assertEqual(names, [True] * 4)

    def test_the_nets_are_the_cells_of_drawing(self):
        """The four nets read at once are what each would be alone."""
        D = sys.modules['bench.drawing']
        (one,), four = D._Drawn.read(self.w, 20), D._Drawn.read(self.w, 20, [(0, 0), (0, 10), (10, 0), (10, 10)])
        for k in ('pair', 'first', 'second', 'weight', 'noise', 'least', 'top', 'strong', 'real', 'inside'):
            np.testing.assert_array_equal(getattr(one, k), getattr(four[0], k), k)
        moved = self.w.wide
        moved._place = [10, 10, N - 10, N - 10]
        last, = D._Drawn.read(moved, 20)
        np.testing.assert_array_equal(last.strong, four[3].strong)
        np.testing.assert_array_equal(last.pair[last.strong], four[3].pair[last.strong])
        self.assertGreater(int(last.strong.sum()), 5)

    def test_what_a_mend_took_beside_its_place_is_given_back(self):
        """Light laid over drawing that the merge held goes again, but not over what was lost."""
        broken = self.wiped(HAIR)
        found = lost(self.w, at='grid', master=broken)
        mended, laid = self.true.copy(), np.ones(self.w.shape, np.float32)
        mended[DEEP[1] - 9:DEEP[1] + 10, DEEP[0] - 40:DEEP[0] + 41] = (300, 600, 250)      # the mend of the first hair wiped the second one
        self.assertTrue(len(lost(self.w, at='grid', master=mended)))
        light, left = found.spared(self.w, broken, mended, laid)
        self.assertEqual(lost(self.w, at='grid', master=light).places, [])
        np.testing.assert_array_equal(light[HAIR[1], HAIR[0] - 20:HAIR[0] + 20], self.true[HAIR[1], HAIR[0] - 20:HAIR[0] + 20])
        self.assertLess(left[DEEP[1], DEEP[0]], .01)

    def test_refusals(self):
        for words, call in (('one place, x, y, or', lambda: lost(self.w, at='everywhere')), ('asks all of an opened window', lambda: lost('a folder', at='grid')),
                            ('takes no plane=', lambda: lost(self.w, at='grid', plane=30)), ('even number of pixels', lambda: lost(self.w, at='grid', size=7)),
                            ('a merge is taken with', lambda: lost(self.w, HAIR, size=60, shots=False, master=self.true))):
            with self.assertRaisesRegex(ValueError, words):
                call()
        bad = self.true.copy()
        bad[3, 4] = np.nan
        with self.assertRaisesRegex(ValueError, 'no number'):
            lost(self.w, at='grid', master=bad)


WHITE = 14848.
CAMERA = np.float32([[.5, .05, .02], [.1, .9, .1], [.03, .04, .6]])              # the merge's colours to the camera's


class ThroughAFinish(unittest.TestCase):
    """The drawn animal of test-bench-remake.py, its finish of seven rows, and a window over the whole of it: plane 21 is the merge, 20 is darker."""

    @classmethod
    def setUpClass(cls):
        old.Remake.setUpClass.__func__(cls)
        cls.NAME = 'drawn-animal'
        m = old.animal()
        light = m @ CAMERA * WHITE
        cls.w = kept(cls.top / 'kept-window', [light * .5, light, light], light)
        cls.m = m
        cls.S = bench.stack(cls.old)
        cls.t = quiet(bench.through, 'drawn-animal', on=cls.S)

    @classmethod
    def tearDownClass(cls):
        cls.t = None
        old.Remake.tearDownClass.__func__(cls)

    def test_with_nothing_laid_in_it_is_the_chosen_picture(self):
        self.assertTrue(self.t.same)
        self.assertEqual(self.t.lay().key, self.t.key)
        x, y, w, h = [int(v) for v in (*self.t._told['frame'], 0, 0)]
        full = old.tifffile.imread(self.kept.files[0])
        at = np.s_[self.t.corner[1] - y:self.t.corner[1] - y + self.t.codes.shape[0], self.t.corner[0] - x:self.t.corner[0] - x + self.t.codes.shape[1]]
        np.testing.assert_array_equal(full[at], self.t.codes)

    def test_the_merges_own_light_gives_the_same_pixels(self):
        codes, own = self.t.run([(0, 0, self.m, np.ones(self.m.shape[:2], np.float32))])
        self.assertEqual(int((codes != self.t.codes).sum()), 0)
        self.assertGreater(own, 0)                                              # the filled crumbs kept the light of the finish
        codes, _ = self.t.run([(0, 0, self.m * 1.01, np.ones(self.m.shape[:2], np.float32))])
        self.assertGreater(int((codes != self.t.codes).sum()), 1000)            # and a hundredth more light is seen

    def test_a_plane_goes_in_where_it_is_told_and_in_the_right_colours(self):
        x, y = 150, 260
        a = quiet(self.t.lay, (self.w, 21, (x, y, 24)))
        d = np.abs(a.codes.astype(int) - self.t.codes).max(-1)
        i, j = np.indices(d.shape)
        far = np.hypot(i + a.corner[1] - y, j + a.corner[0] - x)
        self.assertEqual(int(d[far > 26].max()), 0)
        self.assertLess(np.median(d[far < 20]) / 65535, .02)                    # the same light, but for the noise of a shot
        dark = quiet(self.t.lay, (self.w, 20, (x, y, 24)))
        ratio = np.median(dark.codes[far < 20] / np.maximum(self.t.codes[far < 20], 1.))
        self.assertAlmostEqual(ratio, .5, delta=.03)
        self.assertIn('plane 20, one shot at 150, 260', repr(dark))
        np.testing.assert_array_equal(dark.at(x, y, 20), dark.codes[y - 10 - a.corner[1]:y + 10 - a.corner[1], x - 10 - a.corner[0]:x + 10 - a.corner[0]])

    def test_a_filled_place_keeps_the_fill(self):
        x, y = old.CRUMBS[0]
        a = quiet(self.t.lay, (self.w, 20, (x, y, 24)))
        np.testing.assert_array_equal(a.at(x, y, 8), self.t.at(x, y, 8))
        self.assertGreater(a.drawn, 60)
        self.assertIn('kept the light of the finish', repr(a))

    def test_judge_takes_two_of_them_and_shots_go_through_the_finish(self):
        """The square of a shot on a card is that shot through the finish; and a picture from elsewhere is refused."""
        a = quiet(self.t.lay, (self.w, 20, (150, 200, 40)))
        pair = J._pair({'finished': self.t, 'laid': a}, [self.w], None, None, Path(self.top))
        self.assertEqual((pair.corner, pair.size, pair.rim > 40), (self.t.corner, tuple(self.S.size), True))
        half, x, y = J.CROP // 2, 150, 200
        q = {'x': x, 'y': y, 'cuts': []}
        light = np.ascontiguousarray(self.w.planes[0][y - half:y + half, x - half:x + half]) @ J._matrix([self.w], pair)
        quiet(J._through, pair, [(q, 0, light, (y - half, x - half))], Path(self.top), False)
        whole = quiet(self.t.lay, (self.w, 20))
        d = np.abs(q['cuts'][0].astype(int) - whole.at(x, y, J.CROP))
        self.assertLessEqual(int(d.max()), 1)
        with self.assertRaisesRegex(ValueError, 'a frame of its own'):
            J._pair({'finished': self.t, 'other': np.zeros((40, 40, 3), np.uint8)}, [], None, None, Path(self.top))

    def test_refusals(self):
        for words, call in (('takes', lambda: self.t.lay(self.w)), ('not in this window', lambda: self.t.lay((self.w, 99))),
                            ('not whole light', lambda: self.t.lay((self.w, self.m[:40]))), ('on= is a photograph', lambda: bench.through('drawn-animal', on='x'))):
            with self.assertRaisesRegex(ValueError, words):
                call()
        with self.assertRaises(R.Asks) as why:
            quiet(bench.through, 'drawn-animal', on=bench.stack(self.new))
        self.assertIn('Answer them here', str(why.exception))
        with self.assertRaises(R.Refused):                                       # nobody says what that merge owes
            quiet(bench.through, 'drawn-animal', on=bench.stack(self.bare))


if __name__ == '__main__':
    unittest.main()

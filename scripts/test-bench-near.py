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
import types
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                            # noqa: E402
from bench import drawing, lost, near, points           # noqa: E402

J, R = sys.modules['bench.judge'], sys.modules['bench.remake']
GR = importlib.import_module('bench.grid')
old = importlib.import_module('test-bench-remake')      # its drawn animal and the finish of it
sha = lambda data: hashlib.sha256(data).hexdigest()
SITES = [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2], [0, 0, 1], [0, 0, 2], [1, 0, 0], [1, 0, 2], [0, 1, 0], [0, 1, 2], [1, 1, 0], [1, 1, 1]]


def soft(a, s):
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), s) if s else a


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def kept(folder, planes, whole, first=20, left=0):
    """A window, written as the engine keeps one. `planes`: a list of [i, j, 3]. It holds the whole picture, or all but `left` px of it at the left."""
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
    text = json.dumps({'form': 3, 'build': 'b', 'rect': [left // 2, 0, w, h], 'grid': [w + left // 2, h], 'place': [left, 0, 2 * w, 2 * h], 'sites': SITES, 'thresholds': [1.0],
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
        a[y - 1:y + 1, x - 30:x + 31] = 900
        hairs.append((soft(a, .7), k))
    at = lambda k: skin + sum(soft(a, .9 * abs(k - q)) for a, q in hairs)[..., None]
    return [at(k) for k in range(PLANES)], skin + sum(a for a, _ in hairs)[..., None]


SHOW = lambda v: np.uint16(np.clip(v, 0, 255) * 257)


def _bent(a):
    """A finish that is no map of colours: a tone, then more local contrast, a glow about what is bright, and a curve that is steep in the middle."""
    v = np.sqrt(np.maximum(np.asarray(a, np.float32), 0)) * np.float32((5, 4, 6))
    v = v + .8 * (v - cv2.GaussianBlur(v, (0, 0), 6)) + .3 * cv2.GaussianBlur(np.maximum(v - 120, 0), (0, 0), 9)
    return SHOW(255 / (1 + np.exp(-(v - 110) / 28)))


FINISHES = (lambda a: SHOW(np.sqrt(np.maximum(np.asarray(a, np.float32), 0)) * (4, 4, 6))), _bent        # two unlike each other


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

    def test_the_mark_goes_with_it(self):
        """For this photograph only: in the print, and in the words that finish and develop take from a merge; beside the mark of a rule, not in its place."""
        from bench.rule import marks_of_light
        a = self.mend((*HAIR, 34), self.wiped(HAIR))
        self.assertIn('for this photograph only, not timed, not cleared', repr(a))
        self.assertEqual(marks_of_light(a, False), ['a merge with 1 place of a few planes each', 'for this photograph only', 'not timed', 'not cleared'])
        self.assertIn('for this photograph only', marks_of_light(a, True))
        a.rule = {'functions': ['bounds'], 'sha256': 'a' * 64, 'placebo': None, 'marks': ['not timed', 'not cleared']}
        self.assertTrue({'for this photograph only', 'a merge by a rule, bounds ' + 'a' * 12} <= set(marks_of_light(a, False)))
        whole = self.fold(self.w)
        self.assertEqual(marks_of_light(whole, True), [])
        self.assertNotIn('for this photograph', repr(whole))

    def test_what_belongs_to_one_merge_of_a_few_planes_is_not_told_of_the_whole(self):
        a = self.mend((*HAIR, 34), self.wiped(HAIR))
        self.assertEqual((a.chosen, a.winner, a.sure, a.equal), (None,) * 4)
        for name in ('written_by', 'moved', 'clamped_to'):
            with self.assertRaisesRegex(bench.NotTold, 'laid together with inside='):
                getattr(a, name)

    def test_where_two_places_overlap_the_deeper_one_has_it(self):
        """The second place, of other planes, reaches over the first hair: it takes nothing of its middle, whichever is laid first."""
        x, y = HAIR
        for some in ([(x, y, 34, 30), (x + 40, y, 34, 42)], [(x + 40, y, 34, 42), (x, y, 34, 30)]):
            a = self.mend(some, self.wiped(HAIR))
            part = np.s_[y - 1:y + 1, x - 15:x + 16, 1]
            self.assertGreater(a.light[part].mean(), .75 * self.true[part].mean())
        alone = self.mend((x, y, 34, 30), self.wiped(HAIR)).light
        a = self.mend([(x, y, 34, 30), (x + 24, y, 34, 42)], self.wiped(HAIR)).light
        part = np.s_[y - 3:y + 3, x + 2:x + 11]                                 # inside both, and deeper in the first, which is laid first
        self.assertLess(np.abs(a[part] - alone[part]).max(), 1)
        self.assertGreater(np.abs(a - alone)[y - 3:y + 3, x + 14:x + 28].max(), 100)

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


BAND, SPECK = 218, (124, 222)                           # a red band across the first hair's place, sharp in every plane, and a green speck of 3 px beside it


class Speck(Windows):
    """A speck of another depth stands inside the place of the first hair: sharp in plane 42, and gone from the planes that are merged there."""

    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory(prefix='bench-near-', dir=os.environ.get('STREHL_TEST_TMP'))
        planes, cls.true = animal()
        i, j = np.indices((N, N))
        band = np.float32((np.abs(i - BAND) < 2) & (np.abs(j - 120) < 40)) * 700
        speck = np.float32(np.hypot(i - SPECK[1], j - SPECK[0]) < 1.6) * 80
        for k, p in enumerate(planes):
            p[..., 0] += band
            p[..., 1] += soft(speck, .9 * abs(k - 22))
        cls.true[..., 0] += band
        cls.true[..., 1] += speck
        cls.w = kept(Path(cls.room.name) / 'kept', planes, cls.true)

    def broken(self):
        out = self.true.copy()
        x, y = HAIR
        out[y - 6:y + 7, x - 36:x + 37] = (300, 600, 250)
        return out

    def high(self, light, c=1):
        """How high the speck stands, in one colour of the light: within 1.3 px, over the ring from 2.8 to 5.6 px."""
        i, j = np.indices((N, N))
        far = np.hypot(i - SPECK[1], j - SPECK[0])
        return float(light[..., c][far < 1.3].mean() - light[..., c][(far > 2.8) & (far < 5.6)].mean())


class WhatAMendTakes(Speck):
    def test_a_speck_of_another_depth_is_spared_at_its_own_size(self):
        """Fault 1. It is no cell of 16 px. It keeps the light that it had, the answer says so, and the hair beside it is mended all the same."""
        broken = self.broken()
        a = self.mend(lost(self.w, at='grid', master=broken), broken)
        self.assertGreater(self.high(a.light), .9 * self.high(broken))
        one, = [s for s in a.spared if np.hypot(s.x - SPECK[0], s.y - SPECK[1]) < 2]
        self.assertEqual(one.colour, 'green')
        self.assertLessEqual(abs(one.plane - 42), 2)
        self.assertGreater(one.before, 1.5 * one.after)
        self.assertIn(f'{one.x}, {one.y} green', repr(a))
        self.assertLess(float((a.laid < .5)[SPECK[1] - 9:SPECK[1] + 10, SPECK[0] - 9:SPECK[0] + 10].sum()), 120)   # of its own size, no cell
        self.assertGreater(drawing(self.w, a, cell=20).at(*HAIR, size=30, plane=30)['kept'], .8)

    def test_a_speck_beside_a_brighter_one_is_a_thing_too(self):
        """Fault 1, what was left of it: four pixels off stands a brighter light that was there before. That one is no glint in the place of a ring."""
        planes, light = animal()
        i, j = np.indices((N, N))
        x, y = SPECK
        two = np.float32(np.hypot(i - y, j - x) < 1.6) * 80 + np.float32(np.hypot(i - y - 4, j - x + 2) < 1.6) * 260
        w = kept(Path(self.room.name) / 'two-specks', [p + soft(two, .9 * abs(k - 22))[..., None] for k, p in enumerate(planes)], light)
        ask = lambda had: points.asked(w, [(y, x, 1)], points.root(light + had[..., None]))[0]
        self.assertGreater(points.height(points.root(light + two[..., None]))[y - 3:y + 4, x - 3:x + 4, 1].max(), 1.2 * points.height(points.root(light + two[..., None]))[y, x, 1])
        k, high, itself = ask(two)
        self.assertTrue(itself)
        self.assertLessEqual(abs(k - 22), 2)
        alone = np.float32(np.hypot(i - y, j - x) < 1.6) * 80                   # the picture had nothing beside it: then the brighter one took its place
        self.assertIsNone(ask(alone))

    def test_a_ring_whose_glint_is_sharp_now_is_not_given_back(self):
        """In a far plane the glint is a ring, small and gone 10 planes on, a thing by its shape. The mend has the glint itself in its place, and that stays whole."""
        i, j = np.indices((N, N))
        x, y = 128, 214                                                         # inside the place, off the hair
        far = np.hypot(i - y, j - x)
        glint, ring = np.float32(far < 1.2) * 5000, np.float32(np.exp(-((far - 3) / .8) ** 2)) * 700
        planes, light = animal()
        planes = [p + (glint if abs(k - 10) < 3 else soft(ring, .5 * abs(k - 22)) if abs(k - 22) < 7 else 0 * ring)[..., None] for k, p in enumerate(planes)]
        w = kept(Path(self.room.name) / 'ring-and-glint', planes, light + ring[..., None])
        broken = light + ring[..., None]
        self.asked = []
        with mock.patch.object(bench, 'fold', self.fold):
            a = near.folded(w, None, (*HAIR, 34, 30), None, broken, {})
        self.assertEqual([s for s in a.spared if np.hypot(s.x - x, s.y - y) < 6], [])
        self.assertGreater(float(a.light[y, x].min()), 4000)
        point, piece = np.float32(far < 1) * 9000, soft(np.float32(np.hypot(i - y, j - x - 3) < 1.6) * 500, .5)       # and one round piece of the ring, 3 px off: there it is dark now
        planes, light = animal()
        planes = [p + (point if abs(k - 10) < 3 else soft(piece, .5 * abs(k - 22)) if abs(k - 22) < 7 else 0 * piece)[..., None] for k, p in enumerate(planes)]
        w = kept(Path(self.room.name) / 'piece-and-glint', planes, light + piece[..., None])
        took = lambda new: near._took(w, light + piece[..., None], new, np.ones((N, N), np.float32))[0]
        self.assertTrue([s for s in took(light) if np.hypot(s.x - x - 3, s.y - y) < 3])       # with no glint there it is a thing, and comes back
        self.assertEqual([s for s in took(light + point[..., None]) if np.hypot(s.x - x - 3, s.y - y) < 3], [])

    def test_a_list_of_places_spares_it_too(self):
        """Fault 2. One rule, whoever named the place."""
        broken = self.broken()
        for inside in ([(*HAIR, 34)], (*HAIR, 34), [(*HAIR, 34, 30)], near.disc(self.w, *HAIR, 34, np.s_[0:N, 0:N])):
            a = self.mend(inside, broken)
            self.assertGreater(self.high(a.light), .9 * self.high(broken))
            self.assertTrue(any(np.hypot(s.x - SPECK[0], s.y - SPECK[1]) < 2 for s in a.spared))

    def test_a_hair_beside_it_is_given_back_for_a_list_too(self):
        """Fault 2, at the size of a cell: the second hair stands whole, and the mend of a wide place of the first one's planes wipes it."""
        x, y = DEEP
        a = self.mend([(x, y, 40, 30)], self.true)
        self.assertGreater(drawing(self.w, a, cell=20).at(x, y, size=40, plane=42)['kept'], .8)

    def test_with_planes_of_your_own_nothing_is_given_back_and_it_says_what_fell(self):
        broken = self.broken()
        a = self.mend((*HAIR, 34), broken, planes=range(29, 32))
        self.assertLess(self.high(a.light), .5 * self.high(broken))
        self.assertEqual(a.spared, [])
        one, = [s for s in a.dimmed if np.hypot(s.x - SPECK[0], s.y - SPECK[1]) < 2]
        self.assertIn(f'{one.x}, {one.y} green', repr(a))
        self.assertIn('lower now', repr(a))


class WhatFell(Speck):
    """`fallen`, on finished pictures and on merges of the same place: the green speck beside the red band, which the brightest colour does not show."""

    def pictures(self):
        """The finished picture of the whole merge, 16 bits, and the same with the speck taken out by hand."""
        without = self.true.copy()
        i, j = np.indices((N, N))
        without[np.hypot(i - SPECK[1], j - SPECK[0]) < 3, 1] = 600
        show = lambda a: np.uint16(np.clip(np.sqrt(a) * (7, 4, 5), 0, 255) * 257)
        return show(self.true), show(without)

    def test_the_green_speck_beside_the_red_band_is_named(self):
        old, new = self.pictures()
        brightest = [points.height(a.max(2, keepdims=True).repeat(3, 2) / 257.)[SPECK[1], SPECK[0], 0] for a in (old, new)]
        self.assertLess(abs(brightest[0] - brightest[1]), 1)                    # what a search of the brightest colour sees of it: nothing
        found = bench.fallen(old, new, shots=self.w, least=3)
        self.assertEqual([(s.colour, s.sure, s.says) for s in found.against], [('green', True, 'fell and is real')])
        one, = found.against
        self.assertLess(np.hypot(one.x - SPECK[0], one.y - SPECK[1]), 2)
        self.assertLessEqual(abs(one.plane - 42), 2)
        self.assertGreater(one.shot, 1)
        self.assertIn(f'{one.x}, {one.y} green', repr(found))
        alone = bench.fallen(old, new, least=3)                                 # without a window it is named, and nobody can say
        self.assertEqual([(s.x, s.y, s.sure, s.plane) for s in alone.all], [(one.x, one.y, False, None)])
        self.assertEqual((len(alone.unseen), alone.unseen[0].says), (1, 'no shot is kept here, nobody can say'))
        self.assertIn('nobody can say, and that is no yes', repr(alone))

    def test_what_was_added_is_named_and_the_planes_say_which_side_is_right(self):
        """The same pair the other way round adds what is real; and a spot that no plane has is false."""
        old, new = self.pictures()
        back = bench.fallen(new, old, shots=self.w, least=3)
        self.assertEqual([(s.colour, s.says) for s in back.all], [('green', 'added and is real')])
        self.assertEqual(back.against, [])
        i, j = np.indices((N, N))
        x, y = HAIR[0] + 6, HAIR[1] - 4                                         # beside the hair, so that the planes have drawing there
        spot = np.uint16(np.clip(old + (np.float32(120 * 257) * np.exp(-((i - y) ** 2 + (j - x) ** 2) / 4.))[..., None], 0, 65535))
        light = self.true + (np.float32(6000) * np.exp(-((i - y) ** 2 + (j - x) ** 2) / 4.))[..., None]
        for one, says in ((bench.fallen(old, spot, shots=self.w, merges=(self.true, light)), 'added and is false'), (bench.fallen(spot, old, shots=self.w, merges=(light, self.true)), 'fell and is blur'),
                          (bench.fallen(old, spot, shots=self.w), 'the shots do not settle it')):
            near = [s for s in one.all if np.hypot(s.x - x, s.y - y) < 3]
            self.assertTrue(near)
            self.assertEqual({s.says for s in near}, {says}, near)

    def test_the_sharp_shot_itself_adds_nothing_false_on_two_finishes(self):
        """The judge of `fallen` is given its own reference: the hair's shot, whole, through a finish. Whatever that shot adds or lacks, none of it may be called false."""
        broken = self.broken()
        shot = bench.sharpest(self.w, at=[(*HAIR, 34)], into=broken)
        for show in FINISHES:
            for more in ({}, {'merges': shot}, {'merges': (broken, shot.light)}):
                found = bench.fallen(show(broken), show(shot.light), shots=self.w, **more)
                self.assertTrue(found.all)
                self.assertEqual([p for p in found.all if p.says == 'added and is false'], [], more)
            self.assertIn('No merges were given', repr(bench.fallen(show(broken), show(shot.light), shots=self.w)))
        found = bench.fallen(broken, shot.light, shots=self.w)
        self.assertEqual(found.counts['added and is false'], 0)
        for words, more in (('names 1, and shots= 2', {'merges': shot, 'shots': [self.w] * 2}), ('no finished picture', {'merges': (show(broken), show(broken))}), ('before, after', {'merges': 3})):
            with self.assertRaisesRegex(ValueError, words):
                bench.fallen(show(broken), show(shot.light), **{'shots': self.w} | more)
        with self.assertRaisesRegex(ValueError, 'under two finished pictures'):
            bench.fallen(broken, shot.light, shots=self.w, merges=shot)

    def test_a_hair_that_comes_back_out_of_a_smear_is_not_false(self):
        """The old merge has the hair as a plane out of focus has it, so that plane is alike with it. The new one has it whole, with other things of the skin beside it, so the sharp plane is less
        alike with that. Without the rule that a shown light is not false, and with witnesses that are out of focus, lights of the hair are called false."""
        k, (x, y) = self.w.numbers.index(30), HAIR
        skin = soft(np.random.default_rng(3).standard_normal((N, N)).astype(np.float32), .8)
        skin *= 120 / skin.std()
        skin[y - 3:y + 4] = 0
        s = np.s_[y - 22:y + 23, x - 34:x + 35]
        new = self.true.copy()
        new[s] = np.maximum(new[s] + skin[s][..., None] * np.float32((1, 2, 1)), 20)
        old = new.copy()
        old[s] = np.asarray(self.w.planes[k + 2], np.float32)[s]
        for show in FINISHES:
            false = {}
            for shows, nearly in ((9., .1), (points.SHOWS, .1), (points.SHOWS, points.NEARLY)):
                with mock.patch.multiple(points, SHOWS=shows, NEARLY=nearly):
                    found = bench.fallen(show(old), show(new), shots=self.w, merges=(old, new))
                of_it = [p for p in found.all if abs(p.y - y) < 3 and abs(p.x - x) < 27]
                self.assertTrue(of_it)
                false[shows, nearly] = sum(p.says == 'added and is false' for p in of_it)
            self.assertGreater(false.pop((9., .1)), 0)
            self.assertEqual(set(false.values()), {0}, false)

    def test_a_far_blurred_plane_is_no_witness(self):
        """A faint ring that lies in three far planes, where all else is blurred: they are alike, and still say nothing."""
        planes, light = animal()
        i, j = np.indices((N, N))
        ring = np.float32(np.exp(-((np.hypot(i - HAIR[1] - 10, j - HAIR[0]) - 14) / 2.) ** 2)) * 100
        planes = [cv2.GaussianBlur(p, (0, 0), 6) + ring[..., None] if k in (4, 5, 6) else p for k, p in enumerate(planes)]
        w = kept(Path(self.room.name) / 'ringed', planes, light)
        at = [(HAIR[1] - 4, HAIR[0], 1)]                                        # on the ring, 4 px from the hair
        flat = points.root(planes[20])
        got = {}
        for least in (0., points.NEARLY):
            with mock.patch.object(points, 'NEARLY', least):
                (_, (like, plane), *_), = points.asked(w, at, points.root(planes[5]), other=flat)
                got[least] = like, w.numbers[plane]
        self.assertIn(got[0.][1], w.numbers[4:7], got)
        self.assertGreater(got[0.][0], .95)
        self.assertNotIn(got[points.NEARLY][1], w.numbers[4:7], got)

    def test_every_answer_says_what_it_asked_and_what_it_cannot_see(self):
        old, new = self.pictures()
        for one, least in ((bench.fallen(old, new, shots=self.w, least=3), '3'), (bench.fallen(old, new), '6'), (bench.fallen(old, old.copy(), shots=self.w), '6')):
            self.assertIn(f'{least} steps of 255 or more', repr(one))
            self.assertIn('Not seen: a lower or a broader one', repr(one))

    def test_a_picture_against_itself_names_nothing(self):
        old, new = self.pictures()
        for a in (old, new, (old // 257).astype(np.uint8), self.true):
            found = bench.fallen(a, a.copy(), shots=self.w)
            self.assertEqual((found.all, found.moved), ([], 0))
            self.assertIn('nothing fell and nothing was added', repr(found))

    def test_a_hair_that_fell_is_a_line_with_its_length(self):
        for a, b in ((self.true, self.broken()), [np.uint16(np.sqrt(v) * 4 * 257) for v in (self.true, self.broken())]):
            found = bench.fallen(a, b, shots=self.w)
            lines = [s for s in found.against if s.long and np.hypot(s.x - HAIR[0], s.y - HAIR[1]) < 35]
            self.assertEqual({s.colour for s in lines}, {'red', 'green', 'blue'})
            for s in lines:
                self.assertAlmostEqual(s.long, 60, delta=14)
                self.assertLessEqual(abs(s.plane - 30), 2)
            self.assertFalse([s for s in found.all if not s.long and abs(s.y - HAIR[1]) < 3])     # and is not told again as points

    def test_the_glow_of_another_depth_that_went_is_not_sure(self):
        """A piece of a ring: no plane has it as a thing."""
        i, j = np.indices((N, N))
        ring = np.float32(np.abs(np.hypot(i - 300, j - 250) - 9) < 1.2) * 300 * (i < 300)
        found = bench.fallen(self.true + ring[..., None], self.true, shots=self.w)
        self.assertEqual(found.against, [])
        self.assertTrue(found.all)

    def test_a_crop_and_a_sheet(self):
        old, new = self.pictures()
        found = bench.fallen(old, new, shots=self.w, least=3)
        a = found.crop(0, 12)
        self.assertEqual(a.shape, (25, 75, 3))
        self.assertGreater(int(a[12, 12, 1]), int(a[12, 37, 1]))
        self.assertGreater(int(a[12, 62, 1]), int(a[12, 55, 1]))                # the plane has the speck
        file = Path(self.room.name) / 'fell.png'
        found.save(file)
        with self.assertRaises(FileExistsError):
            found.save(file)

    def test_what_is_not_of_one_size_and_kind_is_refused(self):
        old, new = self.pictures()
        for words, a, b, more in (('not of one size', old, new[1:], {}), ('one is a finished picture', old, self.true, {'shots': self.w}), ('give that window', self.true, self.true, {}),
                                  ('8 or 16 bits', old.astype(np.int32), new, {}), ('over 0', old, new, {'least': 0}),
                                  ('whose place is', self.true[1:], self.true[1:], {'shots': self.w})):
            with self.assertRaisesRegex(ValueError, words):
                bench.fallen(a, b, **more)


class OnePixel(Windows):
    """Lights of one and two px, whose mean within 1.3 px says little: a change smears them, or puts them where no plane has them. And what a mend gives back of small lights."""
    SPOTS = {'one': (200, 60), 'two': (260, 300), 'hit': (60, 320), 'made': (340, 330)}
    UP = 900.

    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory(prefix='bench-near-', dir=os.environ.get('STREHL_TEST_TMP'))
        planes, cls.true = animal()
        spots = np.zeros((N, N), np.float32)
        for name in ('one', 'two'):
            x, y = cls.SPOTS[name]
            spots[y, x:x + 1 + (name == 'two')] = cls.UP
        for k, p in enumerate(planes):
            p[..., 2] += soft(spots, .25 * abs(k - 22))
        x, y = cls.SPOTS['hit']
        planes[15][y, x, 2] += cls.UP                                           # one plane alone has it: a hit on the sensor, or grain
        cls.plain = cls.true.copy()
        cls.true[..., 2] += spots
        cls.w = kept(Path(cls.room.name) / 'kept', planes, cls.true)

    def at(self, some, name, r=2.9):
        x, y = self.SPOTS[name]
        return [s for s in some if np.hypot(s.x - x, s.y - y) <= r and s.colour == 'blue']

    def smeared(self, light, s=.8):
        out = light.copy()
        out[..., 2] = soft(light[..., 2], s)
        return out

    def with_(self, light, *names, up=None):
        out = light.copy()
        for name in names:
            x, y = self.SPOTS[name]
            out[y, x, 2] += up or self.UP
        return out

    def says(self, old, new, name, **more):
        out = [bench.fallen(old, new, shots=self.w)]
        out += [bench.fallen(show(old), show(new), shots=self.w, merges=(old, new)) for show in FINISHES]
        return [{s.says for s in self.at(found.all, name)} for found in out]

    def test_a_smeared_light_of_one_or_two_px_is_named_and_the_planes_say_that_it_is_real(self):
        old, new = self.true, self.smeared(self.true)
        for name in ('one', 'two'):
            for some, word in ((self.says(old, new, name), 'fell and is real'), (self.says(new, old, name), 'added and is real')):
                for said in some:
                    self.assertFalse(said & {'fell and is blur', 'added and is false'})
                for said in some[:2]:                                           # the third has local contrast, and turns a light round where its ground went up
                    self.assertEqual(said, {word})
        dim = np.uint16(np.clip(points.root(old) * 6, 0, 255) * 257), np.uint16(np.clip(points.root(new) * 6, 0, 255) * 257)
        x, y = self.SPOTS['one']
        dim = [np.where(np.arange(3) == 2, v, 0).astype(np.uint16) for v in dim]
        self.assertTrue(self.at(bench.fallen(*dim).all, 'one'))
        one, *_ = self.at(bench.fallen(*dim).all, 'one')
        a = points.patch(dim[0][..., 2] / 257., y, x)
        if one.small:                                                           # its heights are of the px itself then
            self.assertAlmostEqual(one.before, float(points.tip(a)), delta=.2)

    def test_the_three_heights_of_a_light_are_of_one_measure(self):
        """Of the mean, or where the brightest px alone found the light, of that px: before, after and in the plane."""
        kinds = set()
        for s in (.8, 1.2):
            for light in bench.fallen(self.true, self.smeared(self.true, s), shots=self.w).all:
                if light.colour != 'blue' or light.long or not light.sure:
                    continue
                kinds.add(light.small)
                plane = points.root(self.w.planes[self.w.numbers.index(light.plane)])
                px, mean = float(points.tip(points.patch(plane[..., 2], light.y, light.x))), float(points.height(plane)[light.y - 1:light.y + 2, light.x - 1:light.x + 2, 2].max())
                self.assertGreater(px, 1.4 * mean)
                self.assertAlmostEqual(light.shot, px if light.small else mean, delta=.15 * mean)
        self.assertIn(False, kinds)

    def test_the_mean_of_a_faint_one_is_under_least_and_it_is_named_all_the_same(self):
        i, j = np.indices((61, 61))
        old = np.zeros((61, 61, 3), np.float32) + 40
        old[30, 30, 2] += 21                                                    # as the light that a picture lane found: 21 at the px, and its mean under 6
        new = old.copy()
        new[..., 2] = soft(old[..., 2], .8)
        old, new = (np.uint16(v * 257) for v in (old, new))
        self.assertLess(points.height(old / 257.).max(), 6)
        one, = bench.fallen(old, new).all
        self.assertEqual((one.x, one.y, one.colour, one.small, one.before), (30, 30, 'blue', True, 21.))
        self.assertLess(one.after, .8 * 21)

    def test_what_one_plane_alone_has_is_not_real(self):
        with_it = self.with_(self.true, 'hit')
        for old, new, word in ((with_it, self.true, 'fell and is real'), (self.true, with_it, 'added and is real')):
            for said in self.says(old, new, 'hit'):
                self.assertTrue(said)
                self.assertNotIn(word, said)

    def test_a_light_of_one_px_that_no_plane_has_is_false_and_its_loss_is_none(self):
        with_it = self.with_(self.true, 'made', up=4000)
        for some, word in ((self.says(self.true, with_it, 'made'), 'added and is false'), (self.says(with_it, self.true, 'made'), 'fell and is blur')):
            for said in some:                                                   # and pieces of the ring that the measure sees round so strong a one are open
                self.assertIn(word, said)
                self.assertLessEqual(said, {word, 'the shots do not settle it'})

    def test_the_px_of_a_broad_light_is_not_asked(self):
        """What the mean measure sees is its own: a broad light that is a little dimmer is not told twice, nor called small."""
        i, j = np.indices((61, 61))
        old = np.zeros((61, 61, 3), np.float32) + 40
        old += (np.exp(-((i - 30) ** 2 + (j - 30) ** 2) / 8) * 60)[..., None]
        new = 40 + (old - 40) * .7
        self.assertFalse([s for s in bench.fallen(np.uint16(old * 257), np.uint16(new * 257)).all if s.small])
        cone = np.repeat(np.float32(40 + 60 * np.maximum(1 - np.hypot(i - 30, j - 30) / 6, 0))[..., None], 3, 2)
        self.assertEqual(bench.fallen(np.uint16(cone * 257), np.uint16(np.minimum(cone, 88) * 257)).all, [])         # its very point is cut off, and its mean keeps over four fifths

    def test_two_px_alike_are_one_light(self):
        old = np.zeros((61, 61, 3), np.float32) + 5
        old[30, 30:32, 2] += 9
        one, = points.specks(old, np.full_like(old, 5.), np.ones((61, 61), bool), 1.)
        self.assertEqual(one, (30, 30, 2, 9., 0., True))

    def test_a_plane_holds_a_small_light_only_over_its_grain_and_not_at_every_depth(self):
        tips, grain = np.zeros(40), np.full(40, .2)
        tips[19:22] = .7, .9, .7                                                # under five grains
        self.assertIsNone(points.holds(tips, grain))
        self.assertEqual(points.holds(tips * 2, grain), 20)
        self.assertIsNone(points.holds(tips * 2 * (np.arange(40) == 20), grain))
        self.assertIsNone(points.holds(np.full(40, 1.8), grain))

    def planes_say(self, change):
        """The planes answer as `change` has it: of each light (stands, alike with the first, with the second, the sharpest plane, whether it may speak, five heights, those of the px)."""
        real = points.asked
        return mock.patch.object(points, 'asked', side_effect=lambda w, at, *a, **k: [change(q, *got) for q, got in zip(at, real(w, at, *a, **k))])

    def test_a_small_light_is_real_only_where_the_px_and_what_lies_round_it_name_one_plane(self):
        old, new = self.true, self.smeared(self.true)
        nobody = (0., 0), (0., 0)
        far = lambda by, share=1.: lambda q, stands, a, b, best, may, high, px: ((int(px[2].argmax()) + by, 9., False), *nobody, best, may, high, (*px[:2], px[2] / px[2].max() * px[0] * share, px[3] * .01, px[4]))
        for by, share, word in ((0, 1., 'fell and is real'), (-3, 1., 'fell and is real'), (-9, 1., 'the shots do not settle it'), (0, .6, 'the shots do not settle it')):     # the last is nearer to the smear
            with self.subTest(by=by, share=share), self.planes_say(far(by, share)):
                self.assertEqual({s.says for s in self.at(bench.fallen(old, new, shots=self.w).all, 'one')}, {word})

    def test_what_lies_round_a_small_light_does_not_speak_against_its_px(self):
        """The drawing round it is that of the old picture, or of the new one: but no two planes hold the px, or a plane shows it half as high."""
        old, (x, y) = self.true.copy(), self.SPOTS['one']
        old[(y - 1, y + 1, y, y), (x, x, x - 1, x + 1), 2] += 40                # on perfectly smooth skin five means are alike, and one light is named five times
        new = self.smeared(old, 1.2)
        for share, first, second, word in ((.3, .95, .5, 'the shots do not settle it'), (.6, .5, .95, 'the shots do not settle it'), (.3, .5, .95, 'fell and is blur')):    # fell: a tenth of it in the plane
            flat = lambda q, stands, a, b, best, may, high, px: (None, (first, 20), (second, 20), best, may, (*high[:2], high[0], 0., True), (*px[:2], np.full_like(px[2], share * px[0]), px[3], px[4]))
            with self.subTest(share=share, first=first), self.planes_say(flat):
                self.assertEqual({(s.says, s.small) for s in self.at(bench.fallen(old, new, shots=self.w).all, 'one') if not s.long}, {(word, False)})      # its mean fell too

    def test_a_small_light_is_not_real_because_another_colour_beside_it_is(self):
        x, y = self.SPOTS['one']
        old = self.true.copy()
        old[y, x, 1] += 60
        new = self.smeared(self.true)
        new[y, x, 1] += 20

        def green(q, *got):
            if q[2] != 1:
                return got
            *some, px = got
            return None, *some[1:], (*px[:2], np.where(np.arange(len(px[2])) == self.w.numbers.index(42), .4 * px[0], 0.), px[3], px[4])       # one plane has it, and faintly
        with self.planes_say(green):
            found = bench.fallen(old, new, shots=self.w)
        some = [s for s in found.all if np.hypot(s.x - x, s.y - y) <= 2.9]
        self.assertEqual({(s.colour, s.small, s.says) for s in some if s.colour == 'green'}, {('green', True, 'the shots do not settle it')})
        self.assertIn('fell and is real', {s.says for s in some if s.colour == 'blue'})

    def test_both_rules_ask_the_old_light_and_the_shot(self):
        for old, new, shot, given in ((100, 70, 100, True), (72, 70, 100, False), (100, 70, 72, False)):       # it is not darker than it was; it is as its shot is
            self.assertEqual(points.darker(old, new, shot), given)
        for old, new, shot, went, given in ((10, 4, 10, 6, True), (10, 4, 6, 6, False), (6, 4, 10, 2, False), (10, 4, 10, 2, False), (10, -1, 0, 11, False)):
            self.assertEqual(points.gone(old, new, shot, went), given)

    def test_a_speck_whose_px_is_of_another_depth_is_not_given_back(self):
        for by, given in ((0, True), (-9, False)):
            with self.subTest(by=by), self.planes_say(lambda q, stands, *got: ((int(got[-1][2].argmax()) + by, 9., False), *got)):
                self.assertEqual(bool(self.at(self.took(self.true, self.plain), 'one')), given)

    def test_a_speck_that_the_next_plane_has_blurred_is_held_by_its_mean(self):
        """One plane alone has its px, as with a hit. Where the mean stands there as a thing of its own, in its height, it comes back all the same."""
        old = points.height(points.root(self.true))
        for itself, share, given in ((True, 1., True), (False, 1., False), (True, 2., False)):
            def one_plane(q, stands, *got):
                k, px = int(got[-1][2].argmax()), got[-1]
                return (k, share * float(old[tuple(q)]), itself), *got[:-1], (*px[:2], np.where(np.arange(len(px[2])) == k, px[2], 0.), *px[3:])
            with self.subTest(itself=itself, share=share), self.planes_say(one_plane):
                self.assertEqual(any(s.small for s in self.at(self.took(self.true, self.plain), 'one')), given)

    def took(self, before, light, *finished):
        return near._took(self.w, before, light, np.ones((N, N), np.float32), *finished)[0]

    def test_a_mend_gives_back_a_speck_that_is_all_but_gone_and_no_other(self):
        """Given back: what two planes hold and the mend wiped. Not: what one plane alone has, what none has, and a light round which only the ring came up."""
        old = self.with_(self.true, 'hit', 'made')
        sure = self.took(old, self.plain)
        self.assertTrue(self.at(sure, 'one') and self.at(sure, 'two'))
        self.assertFalse(self.at(sure, 'hit') + self.at(sure, 'made'))
        x, y = self.SPOTS['one']
        far = np.hypot(*(q - c for q, c in zip(np.indices((N, N)), (y, x))))
        ring = self.true.copy()
        ring[..., 2] = np.where((far > 1.5) & (far < 8), ring[..., 2] + .7 * self.UP, ring[..., 2])
        self.assertLess(points.tip(points.patch(points.root(ring)[..., 2], y, x)), .5 * points.tip(points.patch(points.root(self.true)[..., 2], y, x)))
        self.assertFalse(self.at(self.took(self.true, ring), 'one'))

    def broad(self, *levels):
        """A window with a light 5 px across, sharp in plane 42 at the last of these levels, and merges with it at the others."""
        x, y = 200, 330
        i, j = np.indices((N, N))
        spot = np.float32(np.hypot(i - y, j - x) < 2.6)
        planes, light = animal()
        of = lambda level, s=0: soft(spot * (level - 250), s)
        for k, p in enumerate(planes):
            p[..., 2] += of(levels[-1], .5 * abs(k - 22))
        out = []
        for level in levels:
            out.append(light.copy())
            out[-1][..., 2] += of(level)
        w = kept(Path(self.room.name) / ('broad-' + '-'.join(map(str, levels))), planes, light)
        near_ = lambda some: [s for s in some if np.hypot(s.x - x, s.y - y) < 4 and s.colour == 'blue']
        return lambda old, new, *more: near_(near._took(w, out[old], out[new], np.ones((N, N), np.float32), *(bench._finished(w, more[0](out[old])),) if more else ())[0])

    def test_a_light_is_given_back_only_where_the_shot_holds_it(self):
        """Rule C: its own level under that of the old one, and of the shot. One that the old merge had much brighter than its shot is not given back when the mend has it as the shot does."""
        ask = self.broad(2400, 1200, 1200)
        self.assertFalse(ask(0, 1))                                             # the old one was twice the shot
        ask = self.broad(2400, 1200, 2400)
        self.assertTrue(ask(0, 1))
        ask = self.broad(2400, 1900, 2400)                                      # .89 of its root: darker by a little
        self.assertFalse(ask(0, 1))

    def test_with_the_finished_picture_its_steps_decide(self):
        """The same mend under two finishes. On the flat shoulder of the one the light hardly loses a step, and the other shows the loss."""
        ask = self.broad(3000, 2000, 3000)
        shoulder = lambda a: SHOW(255 * (1 - np.exp(-np.maximum(a, 0) / 500)))
        steep = lambda a: SHOW(255 * np.maximum(a, 0) / 4000)
        self.assertTrue(ask(0, 1))                                              # by the root of light, .82
        self.assertTrue(ask(0, 1, steep))
        self.assertFalse(ask(0, 1, shoulder))
        self.assertFalse(self.broad(3000, 2500, 3000)(0, 1, steep))             # .83 of its steps, and those are asked at .8, not at the root's .87
        between = lambda a: SHOW(255 * (1 - np.exp(-np.maximum(a, 0) / 1700)))  # the root has lost enough to ask, .82, and of these steps .84 are left
        self.assertFalse(ask(0, 1, between))

    def test_the_mend_says_which_scale_it_used_and_refuses_what_does_not_cover(self):
        x, y = self.SPOTS['one']
        self.asked = []
        with mock.patch.object(bench, 'fold', self.fold):
            for finished, words in ((None, 'no finished picture was given'), (FINISHES[0](self.true), 'steps read off the finished picture')):
                a = near.folded(self.w, None, (*HAIR, 34, 30), None, self.wiped(HAIR), {}, finished=bench._finished(self.w, finished))
                b = near.folded(self.w, None, (x, y, 20, 21), None, self.true, {}, finished=bench._finished(self.w, finished))
                self.assertIn(words, repr(b) + repr(a))
        with self.assertRaisesRegex(ValueError, '400 x 200 px and the photograph 400 x 400: it was cut'):
            bench._finished(self.w, FINISHES[0](self.true)[:200])
        x, y = self.w.where(0, 0)
        for what in (self.true, (FINISHES[0](self.true), (x + 10, y))):         # the light of a merge, and a picture that begins 10 px further right
            with self.assertRaisesRegex(ValueError, 'covers the place'):
                bench._finished(self.w, what)
        with self.assertRaisesRegex(ValueError, 'goes with inside='):
            bench.fold(self.w, finished=FINISHES[0](self.true))

    def test_a_finished_file_that_was_cut_is_not_read_as_if_it_began_at_the_corner(self):
        """The window begins 40 px from the left edge of its photograph. The file of a finish has a margin of 30 px beyond that edge: it is large enough to hold the window from 0, 0 on."""
        w = kept(Path(self.room.name) / 'cut-file', [self.true] * 3, self.true, left=40)
        full = np.pad(FINISHES[0](self.true), ((0, 0), (40, 0), (0, 0)))
        cut = np.pad(full, ((0, 0), (30, 0), (0, 0)))
        file = Path(self.room.name) / 'cut.tif'
        old.tifffile.imwrite(file, cut)
        for what in (str(file), file, cut):
            with self.assertRaisesRegex(ValueError, r'470 x 400 px and the photograph 440 x 400: it was cut, and nobody knows where it begins'):
                bench._finished(w, what)
        whole = bench._finished(w, full)
        for what in ((str(file), (-30, 0)), (cut, (-30, 0))):
            a = bench._finished(w, what)
            np.testing.assert_array_equal(a.cut(np.s_[:, 40 - a.corner[0]:440 - a.corner[0]]), whole.cut(np.s_[:, 40:440]))

    def test_past_its_places_a_mend_moves_no_px_and_one_that_is_laid_alone_leaves_the_others(self):
        """As the page says it: a second place is folded into the mended merge, and the first stands to the bit."""
        self.asked, (x, y) = [], self.SPOTS['one']
        past = lambda x, y, r: np.hypot(*(v - q for v, q in zip(np.mgrid[:self.w.shape[0], :self.w.shape[1]], (y, x)))) > r + 1
        before = self.wiped(HAIR)
        with mock.patch.object(bench, 'fold', self.fold):
            a = near.folded(self.w, None, (*HAIR, 34, 30), None, before, {})
            b = near.folded(self.w, None, (x, y, 20, 21), None, a, {})
        self.assertGreater(int((a.light != before).any(-1).sum()), 100)
        self.assertGreater(int((b.light != a.light).any(-1).sum()), 100)
        np.testing.assert_array_equal(a.light[past(*HAIR, 34)], before[past(*HAIR, 34)])
        np.testing.assert_array_equal(b.light[past(x, y, 20)], a.light[past(x, y, 20)])

    def test_a_picture_lane_asks_the_same_rules_of_three_finished_squares(self):
        flat = np.zeros((25, 25), np.float32) + 60
        light = lambda px, r=0.: flat + np.float32(np.hypot(*np.mgrid[-12:13, -12:13]) <= r) * px
        for old, new, shot, want in ((light(60), flat, light(60), True), (light(60), flat, flat, False), (light(60), light(40), light(60), False), (light(120, 3), light(30, 3), light(120, 3), True),
                                     (light(120, 3), light(30, 3), light(30, 3), False), (light(120, 3), light(100, 3), light(120, 3), False),
                                     (light(30) + 40, light(12) + 40, light(30) + 40, True), (light(30, 1.5) + 40, light(12, 1.5) + 40, light(30, 1.5) + 40, True),     # as a speck, of 1 px and of 9
                                     (light(30, 2) + 40, light(12, 2) + 40, light(30, 2) + 40, False), (light(30, 3) + 40, light(12, 3) + 40, light(30, 3) + 40, False)):    # and no broader light, of 13 px and of 29
            self.assertEqual(bool(points.wanted(old, new, shot)), want)


class HowSharp(Speck):
    """`sharpest`: the hair that is sharp in plane 30, the speck in 42, and a thing that no plane has sharp."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        planes, light = animal()
        i, j = np.indices((N, N))
        blob = np.float32(np.exp(-((i - 330) ** 2 + (j - 90) ** 2) / 2 / 7. ** 2)) * 500    # broad in every plane
        dim = np.float32((abs(i - 60) < 1) & (abs(j - 200) < 30)) * 3                       # a hair of 3 steps on black
        black = np.float32(np.clip((np.hypot(i - 60, (j - 200) / 2) - 40) / 10, 0, 1))
        cls.s = bench.sharpest(kept(Path(cls.room.name) / 'broad', [(p + blob[..., None]) * black[..., None] + dim[..., None] for p in planes], light, left=20))
        cls.one = bench.sharpest(cls.w)

    def test_a_hair_is_sharp_and_in_its_plane_and_a_broad_thing_never(self):
        hair, broad = self.s.thing((*HAIR, 5)), self.s.thing((90, 330, 12))
        self.assertEqual(hair.answer, 'sharp', hair)
        self.assertLessEqual(abs(hair.plane - 30), 1)
        self.assertLess(hair.width, 4)
        self.assertEqual(broad.answer, 'never sharp', broad)
        self.assertIn('broader than', broad.why)

    def test_a_mask_with_its_address_says_the_same_as_the_circle(self):
        i, j = np.mgrid[-5:6, -5:6]
        self.assertEqual(self.s.thing(np.hypot(i, j) <= 5, at=(HAIR[0] - 5, HAIR[1] - 5)).plane, self.s.thing((*HAIR, 5)).plane)

    def test_it_says_where_it_cannot_tell_and_answers_near_a_cut_edge(self):
        x0, y0 = self.s.corner
        for place, words in (((x0 + 3, 200, 3), 'edge of what was kept'), ((200, 60, 4), 'over the grain'), ((x0 - 60, 200, 10), 'nothing of it lies')):
            one = self.s.thing(place)
            self.assertEqual(one.answer, 'cannot tell', one)
            self.assertIn(words, one.why)
        self.assertFalse(lost(self.s.w, at='grid', master=self.s.w.whole).judged)           # 380 px wide with a cut edge: the grid gives nothing here
        self.assertEqual(self.s.thing((*HAIR, 5)).answer, 'sharp')

    def test_a_green_speck_beside_a_red_band_has_a_plane_of_its_own(self):
        green, red = (self.one.thing((*SPECK, 3), colour=c) for c in ('green', 'red'))
        self.assertLessEqual(abs(green.plane - 42), 1)
        self.assertGreater(red.times, 2 * green.times)

    def test_the_sharpest_shot_is_light_of_one_plane_and_says_why(self):
        a = bench.sharpest(self.w, at=(*HAIR, 34))
        self.assertLessEqual(abs(a.plane - 30), 1)
        i, j = a.corner[1], a.corner[0]
        k = self.w.numbers.index(a.plane)
        np.testing.assert_array_equal(a.light, self.w.planes[k][i:i + a.light.shape[0], j:j + a.light.shape[1]])
        self.assertIn(f'plane {a.plane} has the most detail', a.why)
        self.assertEqual(a.next[0], (a.plane, 1.0))
        self.assertIn('broader than', self.s.shot((90, 330, 12)).why)
        self.assertNotIn('never sharp', self.s.shot((90, 330, 12)).why)                     # a circle cannot say that of the thing in it
        self.assertIn('most of the circle', self.s.thing((90, 330, 12)).why)
        with self.assertRaisesRegex(ValueError, 'not inside'):
            bench.sharpest(self.w, at=(5, 5, 30))


class ManyShots(Speck):
    """`sharpest` of many places, and what `lost` keeps between runs."""

    def test_each_place_has_its_own_shot_and_the_rest_is_the_merge(self):
        broken = self.broken()
        s = bench.sharpest(self.w, at=[(*HAIR, 34), (*DEEP, 34)], into=broken)
        of = [p[3] for p in s.places]
        self.assertLessEqual(abs(of[0] - 30), 2)
        self.assertLessEqual(abs(of[1] - 42), 2)
        for (x, y), plane in zip((HAIR, DEEP), of):
            np.testing.assert_array_equal(s.light[y - 20:y + 20, x - 20:x + 20], self.w.planes[self.w.numbers.index(plane)][y - 20:y + 20, x - 20:x + 20])
        np.testing.assert_array_equal(s.light[s.laid == 0], broken[s.laid == 0])
        i, j = np.indices(s.laid.shape)
        self.assertTrue((s.laid[np.hypot(i - HAIR[1], j - HAIR[0]) < 73] == 1).all())       # what a finish reads round the place is the shot's too
        self.assertIn('2 places', repr(s))
        for words, more in (('names no place', {'at': []}), ('many places', {'at': (*HAIR, 34), 'into': broken}), ('say which', {'into': broken})):
            with self.assertRaisesRegex(ValueError, words):
                bench.sharpest(self.w, **more)

    def test_a_fold_with_places_gives_them(self):
        a = self.mend([(*HAIR, 34), (*DEEP, 34)], self.broken())
        self.assertEqual([p[:3] for p in bench.sharpest(self.w, at=a).places], [(*map(float, HAIR), 34.), (*map(float, DEEP), 34.)])

    def test_what_the_planes_draw_is_kept_for_the_next_run_and_for_every_merge(self):
        grid = GR
        broken = self.broken()
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as store, mock.patch.dict(os.environ, {'BENCH_STORE': store}), mock.patch.object(grid, 'LARGE', 0):
            again = lambda: bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn)       # as a new program opens it
            first = lost(again(), at='grid', master=broken)
            files = list(Path(store, 'readings').iterdir())
            self.assertEqual(len(files), 1)
            with mock.patch.object(grid._Drawn, 'read', side_effect=AssertionError('the planes were read again')):
                second, other = lost(again(), at='grid', master=broken), lost(again(), at='grid')
            self.assertEqual((first.places, first.cells), (second.places, second.cells))
            self.assertNotEqual(other.cells, first.cells)
            files[0].write_bytes(files[0].read_bytes()[:5000])                  # half a file is read as none
            self.assertEqual(lost(again(), at='grid', master=broken).cells, first.cells)
            self.assertGreater(list(Path(store, 'readings').iterdir())[0].stat().st_size, 5000)
        with mock.patch.dict(os.environ):
            os.environ.pop('BENCH_STORE', None)
            self.assertEqual(lost(again(), at='grid', master=broken).cells, first.cells)

    def readings(self, calls, *, spoil=False, file=None):
        """What each call gives with a store of its own for all of them, and what it gives with no store at all. `spoil`: what the first one kept says from then on that nothing is drawn anywhere.
        `file`: under what path the code of the grid stands from the second call on."""
        plain = []
        with mock.patch.dict(os.environ):
            os.environ.pop('BENCH_STORE', None)
            plain = [call() for call in calls]
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as store, mock.patch.dict(os.environ, {'BENCH_STORE': store}), mock.patch.object(GR, 'LARGE', 0):
            out = [calls[0]()]
            if spoil:
                one, = Path(store, 'readings').iterdir()
                with np.load(one) as z:
                    all_ = {n: z[n] * 0 for n in z.files}
                np.savez(one, **all_)
            with mock.patch.object(GR, '__file__', str(file or GR.__file__)):
                out += [call() for call in calls[1:]]
        return plain, out

    def test_what_is_kept_is_of_one_place_one_turn_and_one_size_of_cell(self):
        """The same window's folder, opened at two places of one size, two turns, or asked with two cells: each gets its own answer."""
        def ask(place=(0, 0), turn=0, cell=16):
            def cells():                                                        # a window of its own each time, for a window remembers what was measured in it
                w = bench.Window(self.w.folder, self.w.program, self.w.store, turn, [*place, 300, 300])
                x, y = w.where(0, 0)
                whole = np.rot90(self.broken(), turn)
                return [c[:3] for c in lost(w, at='grid', master=np.array(whole[y:y + 300, x:x + 300]), size=cell).cells]
            return cells
        for what, other in (('place', ask(place=(40, 60))), ('turn', ask(turn=2)), ('cell', ask(cell=24))):
            with self.subTest(what):
                plain, got = self.readings([ask(), other])
                self.assertTrue(plain[0] and plain[1])
                self.assertNotEqual(plain[0], plain[1])
                self.assertEqual(got, plain)

    def test_what_an_older_code_kept_is_not_read(self):
        """The kept file is spoiled by hand. The same code goes by it, so it was read; another code asks the planes again and is right."""
        ask = lambda: [c[:3] for c in lost(bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn), at='grid', master=self.broken()).cells]
        plain, got = self.readings([ask, ask], spoil=True)
        self.assertTrue(plain[0])
        self.assertEqual(got, [plain[0], []])
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as there:
            for name in ('grid', 'drawing', 'measure', '__init__'):
                Path(there, f'{name}.py').write_bytes(Path(GR.__file__).with_name(f'{name}.py').read_bytes())
            Path(there, 'drawing.py').write_bytes(Path(there, 'drawing.py').read_bytes() + b'\n# another code\n')
            plain, got = self.readings([ask, ask], spoil=True, file=Path(there, 'grid.py'))
        self.assertEqual(got, plain)

    def test_all_that_finish_may_take_is_one_word(self):
        whole = self.w.inner
        self.assertEqual((whole.where(0, 0), whole.shape), ((0, 0), self.true.shape[:2]))     # the picture's own edge is no cut
        planes, light = animal()
        wide = lambda a: np.pad(a, ((0, 0), (300, 0), (0, 0)), mode='edge')
        w = kept(Path(self.room.name) / 'cut', [wide(p) for p in planes[:2]], wide(light), left=100)
        self.assertEqual((w.inner.where(0, 0), w.inner.shape), ((356, 0), (N, wide(light).shape[1] - 256)))
        with self.assertRaisesRegex(ValueError, 'nothing is left'):
            kept(Path(self.room.name) / 'small', [p[:, :200] for p in planes[:2]], light[:, :200], left=100).inner


class WhichIsNearer(Windows):
    """`nearer`: the torn hair mended, not mended, and mended with a plane of another depth. The skin is not all of one light, or no colour could be led anywhere."""

    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory(prefix='bench-near-', dir=os.environ.get('STREHL_TEST_TMP'))
        planes, cls.true = animal()
        i, j = np.indices((N, N))
        ramp = np.float32(1 + .4 * np.sin(i / 9) * np.sin(j / 11))[..., None]
        cls.ramp, cls.true = ramp, cls.true * ramp
        cls.w = kept(Path(cls.room.name) / 'kept', [p * ramp for p in planes], cls.true)

    def broken(self):
        out = self.true.copy()
        x, y = HAIR
        s = np.s_[y - 6:y + 7, x - 36:x + 37]
        out[s] = np.float32((300, 600, 250)) * self.ramp[s]
        return out

    def test_a_mended_hair_is_nearer_and_a_wrong_plane_is_not(self):
        broken = self.broken()
        good, bad = self.mend((*HAIR, 34), broken), self.mend((*HAIR, 34), broken, planes=range(40, 44))
        found = bench.nearer(broken, good, good, shots=self.w)
        one, = found.places
        self.assertEqual(one['answer'], 'nearer', one)
        self.assertLess(one['q'], .5)
        self.assertLessEqual(abs(one['plane'] - 30), 2)                         # it found the sharp plane itself
        self.assertGreater(min(one['far'], one['blurred']), .8)                 # the controls gain next to nothing
        self.assertIn('nearer its sharp shot at 1', repr(found))
        self.assertNotEqual(bench.nearer(broken, bad, (*HAIR, 34), shots=self.w).places[0]['answer'], 'nearer')
        self.assertEqual(bench.nearer(good, broken, (*HAIR, 34), shots=self.w).places[0]['answer'], 'farther')

    def test_two_finished_pictures_are_held_against_the_finished_shot_or_refused(self):
        """A bare shot says nothing of a finish. On two finishes: without the finished shot a refusal in words; with it the shot itself is nearer, by all there is."""
        broken = self.broken()
        shot = bench.sharpest(self.w, at=[(*HAIR, 34)], into=broken)
        for show in FINISHES:
            with self.assertRaisesRegex(ValueError, 'sharp='):
                bench.nearer(show(broken), show(self.true), (*HAIR, 34), shots=self.w)
            one, = bench.nearer(show(broken), show(self.true), (*HAIR, 34), shots=self.w, sharp=show(shot.light)).places
            self.assertEqual(one['answer'], 'nearer', one)
            one, = bench.nearer(show(broken), show(shot.light), (*HAIR, 34), shots=self.w, sharp=show(shot.light)).places
            self.assertEqual((one['answer'], one['q']), ('nearer', 0.), one)
            one, = bench.nearer(show(self.true), show(self.true), (*HAIR, 34), shots=self.w, sharp=show(shot.light)).places
            self.assertEqual(one['answer'], 'cannot tell')
            self.assertIn('moved', one['why'])
        with self.assertRaisesRegex(ValueError, 'by themselves'):
            bench.nearer(broken, self.true, (*HAIR, 34), shots=self.w, sharp=shot.light)

    def test_the_shot_itself_is_nearer_in_the_merges(self):
        broken = self.broken()
        shot = bench.sharpest(self.w, at=[(*HAIR, 34)], into=broken)
        one, = bench.nearer(broken, shot, shot, shots=self.w).places
        self.assertEqual(one['answer'], 'nearer', one)
        self.assertLess(one['q'], .3)                                           # it is held against two planes, and a shot has its own grain

    def test_where_a_control_passes_no_place_has_an_answer(self):
        """Five places where nothing but a blur would have helped: old is the sharp shot with grain, so the blurred old one is nearer to it at each."""
        some = [(x, y, 20) for x, y in ((60, 60), (60, 330), (200, 60), (330, 330), (200, 330))]
        grain = np.random.default_rng(3).normal(0, 60, self.true.shape).astype(np.float32)
        found = bench.nearer(self.true + grain, self.true + grain * .5, some, shots=self.w)
        self.assertIn('blurred', found.blind, found.controls)
        self.assertEqual({p['answer'] for p in found.places}, {'cannot tell'})
        self.assertIn('blind here', repr(found))

    def test_a_plane_that_somebody_names_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'against itself'):
            bench.nearer(self.true, self.true, [(*HAIR, 34, 30)], shots=self.w)
        with self.assertRaisesRegex(ValueError, 'one window'):
            bench.nearer(self.true, self.true, bench.sharpest(self.w, at=[(*HAIR, 34)]), shots=[self.w] * 2)

    def test_a_place_that_no_window_holds_is_told(self):
        show = lambda a: np.uint16(np.sqrt(a) * 4 * 257)
        big = np.pad(show(self.true), ((0, 400), (0, 400), (0, 0)))
        one, = bench.nearer(big, big, (N + 200, N + 200, 20), shots=self.w, sharp=big).places
        self.assertIn('no window', one['why'])

    def test_a_sheet_of_the_places_that_lost_names(self):
        broken = self.broken()
        found = lost(self.w, at='grid', master=broken)
        mended = self.mend(found, broken)
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as room:
            for name, after in (('one', None), ('two', mended)):
                file = Path(room) / f'{name}.png'
                found.sheet(file, after=after)
                with self.assertRaises(FileExistsError):
                    found.sheet(file, after=after)
            with self.assertRaisesRegex(ValueError, 'over the place'):
                found.sheet(Path(room) / 'three.png', after=mended.light[1:])


class Everywhere(Windows):
    def test_what_is_wiped_is_named_and_nothing_else(self):
        self.assertEqual(lost(self.w, at='grid').places, [])                    # the whole merge has all
        for spots in ((HAIR,), (DEEP,), (HAIR, DEEP)):
            found = lost(self.w, at='grid', master=self.wiped(*spots))
            for x, y in (HAIR, DEEP):
                over = [p for p in found if np.hypot(p[0] - x, p[1] - y) <= p[2]]
                self.assertEqual(bool(over), (x, y) in spots, found)
                self.assertTrue(all(abs(p[3] - (30 if (x, y) == HAIR else 42)) <= 2 for p in over))
        self.assertIn('fold(w, inside=this.only(', repr(found))
        self.assertNotIn('mends them all', repr(found))
        self.assertGreater(found.map[HAIR[1], HAIR[0]][0], found.map[SKIN[1], SKIN[0]][0])

    def test_plain_skin_that_is_flattened_is_not_named(self):
        a = self.true.copy()
        a[SKIN[1] - 40:SKIN[1] + 40, SKIN[0] - 40:SKIN[0] + 40] = 100
        self.assertEqual(lost(self.w, at='grid', master=a).places, [])

    def test_a_hair_on_the_line_between_two_cells_is_named_too(self):
        """A single net of cells would keep half of it on each side."""
        names = [bool(lost(self.w, at='grid', master=self.wiped(HAIR), size=s).places) for s in (12, 16, 20, 24)]
        self.assertEqual(names, [True] * 4)

    def test_the_cells_lie_four_times_over(self):
        """Of a wiped hair the lost cells begin at both halves of a cell, down and across: a hair on the line between two cells of one net is whole in another."""
        cells = lost(self.w, at='grid', master=self.wiped(HAIR)).cells
        x0, y0 = self.w.where(0, 0)
        self.assertEqual({(c[0] - x0) % 16 for c in cells}, {0, 8})
        self.assertGreater(len({(c[1] - y0) % 16 for c in cells} | {(c[1] - y0) // 8 for c in cells}), 1)

    def test_lost_cells_of_two_depths_are_two_places(self):
        cell = lambda x, plane, strength: (x, 100, plane, .1, strength, .3)
        self.assertEqual(len(GR.Grid._joined([cell(100, 30, 9.), cell(108, 31, 8.)], 16)), 1)
        two = GR.Grid._joined([cell(100, 30, 9.), cell(108, 45, 8.)], 16)
        self.assertEqual([(p.x, p.plane, p.strength) for p in two], [(100, 30, 9.), (108, 45, 8.)])

    def glint(self, folder, rate=.25):
        """A window of one bright glint on dark skin, sharp in plane 35, that widens by `rate` px a plane."""
        a = np.zeros((208, 208), np.float32)
        a[96:104, 92:108] = 9000
        light = [np.full((208, 208, 3), 20, np.float32) + soft(a, np.hypot(.6, rate * abs(k - 15)))[..., None] for k in range(30)]
        return kept(Path(folder) / 'glint', light, light[15]), light

    def test_a_glint_that_widens_slowly_counts_though_its_weight_grows(self):
        """Out of focus it is dim, and by its weight it is as strong ten planes on; without the weight it has fallen, and the cell is asked."""
        with tempfile.TemporaryDirectory(dir=self.room.name, ignore_cleanup_errors=True) as folder:
            w, light = self.glint(folder)
            d, = sys.modules['bench.drawing']._Drawn.read(w, 16, finest=True)
            self.assertGreater(int((d.falls & ~d.real).sum()), 0)
            wiped = lost(w, at='grid', master=np.full_like(light[0], 20), most=None)
            only = {(16 * j + 8, 16 * i + 8) for i, j in np.argwhere(d.falls & ~d.real)}
            self.assertTrue(only <= {c[:2] for c in wiped.cells})

    def test_a_torn_glint_comes_before_the_disc_of_a_blurred_one(self):
        """Both are drawn, by light. The merge holds the bright glint whole and lacks the small one. The bright one's disc, planes away, is drawn more
        strongly than the small glint is, and the merge lacks it too, as it should."""
        def spot(x, y, r, bright):
            i, j = np.indices((240, 240))
            return np.where(np.hypot(i - y, j - x) < r, np.float32(bright), 0)
        dark, bright, small = 20, (70, 120), (180, 120)
        disc = lambda k: soft(spot(*bright, 2 + .9 * abs(k - 3), 30000 / (1 + .3 * abs(k - 3))), .6 + .12 * abs(k - 3))
        points = sum(spot(small[0] + q, small[1] + v, 1.2, 1500) for q, v in ((-4, -3), (3, -4), (0, 1), (5, 4), (-5, 5)))
        glint = lambda k: soft(points, np.hypot(.5, .8 * abs(k - 15)))
        light = [np.repeat((dark + disc(k) + glint(k))[..., None], 3, 2) for k in range(30)]
        true = np.repeat((dark + disc(3) + glint(15))[..., None], 3, 2)
        torn = np.repeat((dark + disc(3))[..., None], 3, 2)
        with tempfile.TemporaryDirectory(dir=self.room.name, ignore_cleanup_errors=True) as folder:
            w = kept(Path(folder) / 'two', light, true)
            found = lost(w, at='grid', master=torn)
            side = [np.hypot(p.x - small[0], p.y - small[1]) < 40 for p in found.all]
            first = side.index(False)                                           # small glint, then disc: and none of the small one's after it
            self.assertEqual(side, [True] * first + [False] * (len(side) - first))
            self.assertGreater(first, 0)
            self.assertGreater(found.all[first].strength, found.all[0].strength)
            self.assertTrue(found.places and all(np.hypot(p.x - small[0], p.y - small[1]) < 40 for p in found.places))
            for p in lost(w, at='grid', master=torn, most=None):                # fault 5: all are named, and the disc's are named doubtful
                self.assertEqual(p.doubt, '' if np.hypot(p.x - small[0], p.y - small[1]) < 40 else "a disc's rim", p)
            self.assertIn("DOUBTFUL: a disc's rim", repr(lost(w, at='grid', master=torn, most=None)))

    def test_a_disc_of_blurred_light_is_not_named_and_stands_last(self):
        """The glint is whole in the merge. A second one that only blurred planes show is a disc: its drawing is real by the band, and has no finest detail."""
        g = object.__new__(GR.Grid)
        D = types.SimpleNamespace
        nets = [D(first=None, second=None, weight=None, real=np.ones((1, 3), bool), falls=np.zeros((1, 3), bool), inside=np.ones((1, 3), bool), pair=np.array([[10, 11, 12]]),
                  top=np.float32([[90, 13, 44]]), crisp=np.float32([[.02, .3, .15]]))] + [
                D(first=None, second=None, weight=None, real=np.zeros((1, 3), bool), falls=np.zeros((1, 3), bool), inside=np.ones((1, 3), bool), pair=np.zeros((1, 3), int),
                  top=np.zeros((1, 3)), crisp=np.zeros((1, 3))) for _ in range(3)]
        w = self.w.wide
        w.__dict__['_measured'] = {('nets', 60): nets}
        with mock.patch.object(GR, '_held', lambda *a: (np.float32([[-.4, .3, .1]]), None)):
            g.__init__(w, self.true, 60)
            self.assertEqual([p.plane for p in g.all], [31, 32, 30])            # crisp, then less crisp though stronger, then the disc
            self.assertEqual([p.plane for p in g.places], [31, 32])
            self.assertIn('1 of them are soft', repr(g))
            self.assertEqual(g.all[2].kept, -.4)                                # with its sign
            g.__init__(w, self.true, 60, None)
            self.assertEqual(len(g.places), 3)

    def test_the_strongest_come_first_twenty_of_them_and_one_glint_does_not_fill_the_list(self):
        found = lost(self.w, at='grid', master=self.wiped(HAIR, DEEP), most=None)
        self.assertEqual(found.places, found.all)
        some = [p for p in found.all if p.crisp >= .2]
        self.assertEqual([p.strength for p in some], sorted((p.strength for p in some), reverse=True))
        few = lost(self.w, at='grid', master=self.wiped(HAIR, DEEP))
        self.assertLess(len(few), len(found))
        for k, p in enumerate(few):
            self.assertTrue(all(np.hypot(p.x - q.x, p.y - q.y) >= GR.APART for q in few.places[:k]))
        self.assertEqual(few.places[0], found.all[0])
        one = lost(self.w, at='grid', master=self.wiped(HAIR, DEEP), most=1)
        self.assertEqual(one.places, few.places[:1])
        self.assertEqual(GR.MOST, 20)
        self.assertEqual(few.only(1).inside, few.inside[1:2])
        self.assertEqual(len(self.mend(few.only(1), self.wiped(HAIR, DEEP)).near), 1)
        for bad in ((), (99,), (-1,)):
            with self.assertRaisesRegex(ValueError, 'numbers of places'):
                few.only(*bad)

    def smeared(self, end):
        """The merge without its first hair, and with a smear over it that goes on to the right as far as the column `end`: 30 px wide, and a third brighter."""
        a = np.zeros((N, N), np.float32)
        a[HAIR[1] - 15:HAIR[1] + 15, HAIR[0] - 10:end] = 1
        return self.wiped(HAIR) * (1 + .33 * soft(a, 2.)[..., None])

    def test_a_place_ends_where_the_thing_ends_or_says_that_it_is_cut(self):
        """Fault 4. A smear that ends 14 px past the place is taken whole; one that goes on for 120 px is cut at the right, and lost and fold both say so; and a hair in
        quiet skin is not called cut."""
        whole, short, long = (lost(self.w, at='grid', master=m) for m in (self.wiped(HAIR), self.smeared(170), self.smeared(280)))
        self.assertEqual([p.cut for p in whole], [''] * len(whole))
        self.assertNotIn('cut:', repr(whole))
        self.assertEqual([p.cut for p in short], [''] * len(short), short)
        a = self.mend(short, self.smeared(170))
        self.assertLess(np.abs(a.light / self.wiped(HAIR) - 1)[HAIR[1] - 14:HAIR[1] - 6, 100:180].max(), .2)
        self.assertEqual([n.cut for n in a.near], [''] * len(a.near))
        one, = long
        self.assertRegex(one.cut, '^right [0-9]+ %$')
        self.assertIn('cut: right', repr(long))
        b = self.mend(long, self.smeared(280))
        self.assertRegex(b.near[0].cut, '^right')
        self.assertIn('in the middle of something', repr(b))
        c = self.mend((*HAIR, 34), self.smeared(280))                           # a place of your own ends where you said, and says the same
        self.assertRegex(c.near[0].cut, '^right')

    def test_nothing_is_judged_near_a_cut_edge(self):
        """The same picture as a part of a wider one: within 500 px of the cut nothing is named, and each of the four nets counts from where it begins."""
        D = sys.modules['bench.drawing']
        planes, true = animal()
        with tempfile.TemporaryDirectory(dir=self.room.name, ignore_cleanup_errors=True) as folder:
            w = kept(Path(folder) / 'cut', planes[8:26], true, left=600)
            broken = self.wiped(HAIR, DEEP)
            none = lost(w, at='grid', master=broken)
            self.assertEqual((none.all, none.cells), ([], []))
            self.assertIn('Nothing was judged', repr(none))
            with mock.patch.object(D, 'EDGE', 108):
                w.__dict__.pop('_measured')
                self.assertTrue(lost(w, at='grid', master=broken).all)
                for begin, d in zip([(0, 0), (0, 8), (8, 0), (8, 8)], w._measured['nets', 16]):
                    middles = begin[1] + 16 * np.arange(d.inside.shape[1]) + 8
                    np.testing.assert_array_equal(d.inside.all(0), middles >= 108)
                    np.testing.assert_array_equal(d.inside.any(0), middles >= 108)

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
                            ('leave shots= out', lambda: lost(self.w, at='grid', shots=False)),
                            ('from 1 on, or None', lambda: lost(self.w, at='grid', most=0)), ('asks one place', lambda: lost(self.w, HAIR, most=5, shots=False)),
                            ('a merge is taken with', lambda: lost(self.w, HAIR, size=60, shots=False, master=self.true))):
            with self.assertRaisesRegex(ValueError, words):
                call()
        bad = self.true.copy()
        bad[3, 4] = np.nan
        with self.assertRaisesRegex(ValueError, 'no number'):
            lost(self.w, at='grid', master=bad)


WHITE = 14848.
CAMERA = np.float32([[.5, .05, .02], [.1, .9, .1], [.03, .04, .6]])              # the merge's colours to the camera's


def strangers(w):
    """[(what, a window)] of one size with `w` that are not of its place, its turn, or its photograph; and `w` itself remembers all three from now on."""
    w.about['stack'] = {'made': 'C:/a-folder/of-somebody'}
    at = lambda q, size, place: (setattr(q, '_size', size), setattr(q, '_place', place), q)[-1]
    x, y, a, b = w._place
    fresh = lambda turn=w.turn: bench.Window(w.folder, w.program, w.store, turn, [x, y, a, b])
    beside, turned, other = at(fresh(), [w._size[0] + 40, w._size[1]], [x + 40, y, a, b]), fresh(w.turn + 2), fresh()
    w._size = list(beside._size)
    turned._size = list(beside._size)
    other._size = list(beside._size)
    for q in (beside, turned):
        q.about['stack'] = dict(w.about['stack'])
    other.about['stack'] = {'made': 'C:/another-folder/of-somebody'}
    return [('place', beside), ('turn', turned), ('photograph', other)]


def folded_of(w, light):
    a = bench.Folded.__new__(bench.Folded)
    a.light, a._place_of, a.numbers, a._of, a.warnings, a.same_build = light, bench._whose(w), w.numbers, len(w.numbers), [], True
    return a


class LightOfAnotherPlace(Windows):
    """Two places of one size have one shape. Light that remembers its place is refused over another one, in words that name both by px."""

    def refuses(self, call):
        """`call(light)` is asked with light of three strange windows, and with all that is of this place."""
        w = bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn)
        for what, other in strangers(w):
            a = folded_of(other, self.true)
            with self.subTest(what), self.assertRaisesRegex(ValueError, 'another window') as why:
                call(w, a)
            for q in (w, other):
                self.assertIn(str(q.where(0, 0)), str(why.exception))
            self.assertNotIn('folder', str(why.exception))
        turned = folded_of(w, self.true)
        turned.same_build = False                                               # and a fold by another build that was let in
        w.turn += 1
        w.turn -= 1
        for what, a in (('fold', folded_of(w, self.true)), ('turned and back', turned), ('array', self.true), ('whole', w.whole)):
            with self.subTest(what):
                call(w, a)

    def test_fallen_refuses_it(self):
        self.refuses(lambda w, a: bench.fallen(a, self.true, shots=w))
        self.refuses(lambda w, a: bench.fallen(self.true, a, shots=w))

    def test_fallen_refuses_it_as_a_merge_under_a_finish(self):
        f = FINISHES[0](self.true)
        self.refuses(lambda w, a: bench.fallen(f, f, shots=w, merges=(self.true, a)))
        self.refuses(lambda w, a: bench.fallen(f, f, shots=w, merges=(a, self.true)))

    def test_nearer_refuses_it(self):
        self.refuses(lambda w, a: bench.nearer(a, self.true, (*HAIR, 20), shots=w))
        self.refuses(lambda w, a: bench.nearer(self.true, a, (*HAIR, 20), shots=w))

    def test_nearer_refuses_a_mend_of_another_place(self):
        def ask(w, a):
            if isinstance(a, np.ndarray):
                a = folded_of(w, a)
            a.laid = near.disc(w, *HAIR, 20, np.s_[0:N, 0:N])
            a.near = near.Nears([near.Near(*map(float, HAIR), 20., (20,), 20, True, '')], a.laid)
            bench.nearer(self.true, self.true, a, shots=w)
        self.refuses(ask)

    def test_the_shots_of_many_places_are_not_laid_into_it(self):
        self.refuses(lambda w, a: bench.sharpest(w, at=[(*HAIR, 20)], into=a))

    def test_the_shots_and_the_places_of_a_mend_remember_theirs(self):
        w, beside = (bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn, [x, 60, 300, 300]) for x in (0, 40))
        for q in (w, beside):
            q.about['stack'] = {'made': 1}
        s = bench.sharpest(beside, at=[(*HAIR, 20)])
        with self.assertRaisesRegex(ValueError, 'another window'):
            bench.fallen(w.whole, s, shots=w)
        self.asked = []
        with mock.patch.object(bench, 'fold', self.fold):
            a = near.folded(beside, None, (*HAIR, 20), None, beside.whole, {})
        for q in (a, a.near):
            with self.assertRaisesRegex(ValueError, 'another window'):
                bench.nearer(w.whole, w.whole, q, shots=w)


class _Teal:
    """The drawn animal with deep teal skin, whose red lies below black at every second px. Its finish fills the crumbs. The row `patch` tones one square and cuts all colours of a box at black, which
    hides nothing; `newer` is for another merge and is left out; the row `spot` tones another square. `SAYS`: what the row `patch` says of its tone."""
    BOX, SQUARE, SPOT, SAYS = np.s_[240:330, 105:195], np.s_[250:270, 160:180], np.s_[250:265, 108:123], ''

    @classmethod
    def setUpClass(cls):
        drawn = old.animal

        def teal(new=False):
            m = drawn(new)
            skin = np.zeros(m.shape[:2], bool)
            skin[cls.BOX] = m[cls.BOX][..., 0] < .4                             # all but the crumb
            m[skin] = m[skin] * np.float32((0, 1, 4)) + np.float32((.004, 0, 0))
            skin[(np.indices(skin.shape).sum(0) % 2) == 0] = False
            m[skin, 0] = -.002
            return m
        start, more = "if sys.argv[1] == 'find':", """if sys.argv[1] == 'patch':
    out = np.load(D + 'up-clean.npy'); s = out[250:270, 160:180]; s *= .8; b = out[240:330, 105:195]
    np.maximum(b, 0, out=b); np.save(D + 'patched.npy', out); sys.exit()
if sys.argv[1] == 'spot':
    out = np.load(D + 'newer.npy'); s = out[250:265, 108:123]; s *= .8; np.save(D + 'spotted.npy', out); sys.exit()
"""
        assert start in old.DUST and "'up-clean.npy'" in old.LOOK
        rows = [r for r in old.ROWS if r[0] != 'look'] + [('patch', 'light', 'toned', 'dust.py', ['patch'], ['up.npy', 'up-clean.npy'], ['patched.npy'], ''),
                                                          ('newer', 'light', 'toned', 'dust.py', ['newer'], ['patched.npy'], ['newer.npy', 'newer-mask.npy'], ''),
                                                          ('spot', 'light', 'toned', 'dust.py', ['spot'], ['up.npy', 'newer.npy'], ['spotted.npy'], ''),
                                                          *((*r[:5], [q.replace('up-clean', 'spotted') for q in r[5]], *r[6:]) for r in old.ROWS if r[0] == 'look')]
        card = old.card
        with mock.patch.multiple(old, animal=teal, DUST=old.DUST.replace(start, more + start), LOOK=old.LOOK.replace('up-clean', 'spotted'),
                                 card=lambda notes: card(rows, notes).replace('name = "patch"\n', 'name = "patch"\n' + cls.SAYS).replace(
                                     'name = "newer"\n', 'name = "newer"\nonly = "another merge"\nwas = "patched.npy"\nnow = "newer.npy"\n')):
            old.Remake.setUpClass.__func__(cls)
        cls.m = teal()
        light = cls.m @ CAMERA * WHITE
        cls.w = kept(cls.top / 'kept-window', [light * .5, light, light], light)
        cls.S = bench.stack(cls.old)
        cls.t = quiet(bench.through, 'drawn-animal', on=cls.S)
        cls.now = np.load(cls.t._folder / cls.t._told['light'])

    @classmethod
    def tearDownClass(cls):
        cls.t = None
        old.Remake.tearDownClass.__func__(cls)


class AFinishThatCutsAtBlack(_Teal, unittest.TestCase):
    """And no row says that its tone is of the merge: so every tone stays."""

    def test_a_mend_takes_every_px_that_was_only_cut_at_black(self):
        x, y = 150, 305                                                         # no crumb and no tone within 20 px
        self.assertGreater(int((self.m[y - 10:y + 11, x - 10:x + 11, 0] < 0).sum()), 200)
        self.assertEqual(float(self.now[y - 10:y + 11, x - 10:x + 11, 0].min()), 0)       # the finish did cut them
        a = quiet(self.t.lay, (self.w, 20, (x, y, 20)), bare=True)
        self.assertEqual(a.drawn, 0)
        self.assertGreater(float((a.at(x, y, 20) != self.t.at(x, y, 20)).any(-1).mean()), .99)       # half as bright, at every px

    def test_what_was_filled_or_toned_stays_held(self):
        """Green and blue are nowhere below black: so a px in which one of them changed was filled or toned."""
        changed = (np.abs(self.now - self.m)[..., 1:] > 1e-5 * np.abs(self.m[..., 1:]) + 1e-7).any(-1)
        self.assertTrue(changed[self.SQUARE].all())
        self.assertGreater(int(changed.sum()), 400 + 3 * 100)                   # the square and three crumbs
        whole = np.ones(self.m.shape[:2], np.float32)
        codes, own = self.t.run([(0, 0, self.m * .5, whole)])
        self.assertEqual(own, int(changed.sum()))
        x, y = 170, 260
        a = quiet(self.t.lay, (self.w, 20, (x, y, 24)), bare=True)
        np.testing.assert_array_equal(a.at(x, y, 20), self.t.at(x, y, 20))
        (*_, by), = a.drawn_at
        self.assertEqual(by, f'patch, toned, {a.drawn}')                        # by its row, and nothing of the cut at black

    def test_a_store_of_the_form_before_is_asked_again_and_the_finish_does_not_run(self):
        held = self.t._folder / 'held.npy'
        was = held.read_bytes()
        held.unlink()
        np.save(self.t._folder / 'drawn.npy', np.ones(self.m.shape[:2], bool))
        with mock.patch.object(R, '_make', side_effect=AssertionError('the finish ran')):
            quiet(bench.through, 'drawn-animal', on=self.S)
        self.assertEqual(held.read_bytes(), was)
        by = self.t._folder / 'held-by.npy'                                     # and which row it was, such a store cannot say
        by.rename(self.top / 'away.npy')
        try:
            a = quiet(quiet(bench.through, 'drawn-animal', on=self.S).lay, (self.w, 20, (170, 260, 20)), bare=True)
            self.assertRegex(a.drawn_at[0][-1], 'a row that this store does not name [0-9]+$')
        finally:
            (self.top / 'away.npy').rename(by)


class AToneThatIsOfTheMerge(_Teal, unittest.TestCase):
    """The row `patch` says that it tones what the merge showed there. Under a mend it has nothing left to tone; what `spot` toned, and what was filled, stays."""
    SAYS = 'tone_of = "the merge"\n'

    def lay(self, *some, **more):
        return quiet(self.t.lay, *((self.w, 20, q) for q in some), bare=True, **more)

    def test_a_mend_over_the_whole_patch_keeps_none_of_its_tone(self):
        a = self.lay((170, 260, 24))
        self.assertEqual((a.drawn, a.drawn_at, a.stumps), (0, [], []))
        np.testing.assert_array_equal(a.codes, self.lay((170, 260, 24), freed=True).codes)
        self.assertGreater(float((a.at(170, 260, 20) != self.t.at(170, 260, 20)).any(-1).mean()), .99)

    def test_the_tone_of_another_row_and_a_fill_stay_held(self):
        """To the px: all that they laid, and nothing of the row that says so."""
        held = np.load(self.t._folder / 'held.npy')
        changed = (np.abs(self.now - self.m)[..., 1:] > 1e-5 * np.abs(self.m[..., 1:]) + 1e-7).any(-1)
        want = changed.copy()
        want[self.SQUARE] = False
        self.assertTrue(want[self.SPOT].all())
        self.assertGreater(int(want.sum()), 225 + 3 * 100)
        np.testing.assert_array_equal(held, want)
        for (x, y), size, by in (((115, 257), 12, 'spot, toned'), (old.CRUMBS[2], 8, 'fill, drawn')):
            a = self.lay((x, y, 14))
            np.testing.assert_array_equal(a.at(x, y, size), self.t.at(x, y, size))
            self.assertIn(by, a.drawn_at[0][-1])

    def test_a_mend_smaller_than_its_patch_names_the_stump(self):
        a = self.lay((165, 256, 5), (150, 305, 12))
        (x, y, n), = a.stumps
        self.assertEqual((x, y), (165, 256))
        self.assertGreater(n, 10)
        self.assertIn(f'165, 256 ({n} px of its edge)', repr(a))
        self.assertIn('stump', repr(a))
        far = np.hypot(*(v - c for v, c in zip(np.mgrid[250:270, 160:180], (256, 165)))) > 7
        left, top = self.t.corner
        at = np.s_[250 - top:270 - top, 160 - left:180 - left]
        np.testing.assert_array_equal(a.codes[at][far], self.t.codes[at][far])  # the rest of the patch keeps its tone
        two = np.zeros(self.w.shape, np.float32)
        two[252:258, 162:168] = two[300:306, 140:146] = 1
        (x, y, n), = quiet(self.t.lay, (self.w, 20, two), bare=True).stumps     # one mask with two mends in it
        self.assertLess(np.hypot(x - 164.5, y - 254.5), 1)
        self.assertEqual(json.loads((a.files(self.top / 'stump')[0].parent / 'laid.json').read_text('utf-8'))['mends that end inside a toned patch'], [list(q) for q in a.stumps])

    def test_two_mends_that_cover_a_patch_together_leave_no_stump(self):
        self.assertEqual(self.lay((163, 260, 16), (177, 260, 16)).stumps, [])
        self.assertEqual(len(self.lay((163, 260, 6), (177, 260, 6)).stumps), 2)

    def test_only_a_rule_that_tones_may_say_so(self):
        f = R.Finish('drawn-animal')
        self.assertEqual(R.wrong_rows(f), [])
        good = next(r for r in f.rows if r['name'] == 'patch')
        for change in ({'kind': ['hand']}, {'kind': ['rule', 'drawn'], 'mark': 'drawn'}, {'mark': 'cut to black'}, {'tone_of': 'the place'}):
            f.rows = [r | change if r is good else r for r in f.rows]
            self.assertIn('only a rule that tones may say it', '; '.join(R.wrong_rows(f)), change)
            f.rows = R.Finish('drawn-animal').rows
            good = next(r for r in f.rows if r['name'] == 'patch')

    def test_the_word_changes_no_px_of_the_finish_so_it_is_the_same_finish(self):
        f = R.Finish('drawn-animal')
        said = f.text
        for r in f.card['row']:
            r.pop('tone_of', None)
        self.assertEqual(f.text, said)
        self.assertTrue(self.t.same)

    def test_a_store_from_before_the_row_said_so_is_made_again(self):
        file = self.t._folder / 'told.json'
        was = file.read_text('utf-8')
        told = json.loads(was)
        del told['tones of the merge']
        file.write_text(json.dumps(told), 'utf-8')
        try:
            with mock.patch.object(R, '_make', side_effect=RuntimeError('the finish runs')), self.assertRaisesRegex(RuntimeError, 'the finish runs'):
                quiet(bench.through, 'drawn-animal', on=self.S)
        finally:
            file.write_text(was, 'utf-8')


class WhatARowLaid(unittest.TestCase):
    """A row that fills one square, and a rule that tones another for what the merge showed there, with rows beside them whose light nobody can read. a: the fill alone; b: the tone alone; c: both."""
    A, B = np.s_[10:20, 10:20], np.s_[30:40, 30:40]
    LIGHTS = {'a.npy': [A], 'a2.npy': [A], 'b.npy': [B], 'c.npy': [A, B], 'c2.npy': [A, B]}
    TWO = 'fill, which gives no one light to read, or patch, toned,'

    def patch(self, reads, gives):
        return {'name': 'patch', 'mark': 'toned', 'changes': 'light', 'tone_of': 'the merge', 'reads': reads, 'gives': [gives]}

    def fill(self, *gives, reads=('up.npy',)):
        return {'name': 'fill', 'mark': 'drawn', 'changes': 'light', 'reads': list(reads), 'gives': list(gives)}

    def outline(self, name='outline', *gives):
        return {'name': name, 'mark': 'cut to black', 'changes': 'light', 'reads': ['up.npy'], 'gives': list(gives) or ['alpha.npy']}

    def asked(self, rows, reads):
        """(the px that are held, those that a rule of the merge toned, the names of the rows at A and at B)."""
        T, merge = sys.modules['bench.through'], np.full((60, 60, 3), .2, np.float32)
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP'), ignore_cleanup_errors=True) as top, mock.patch.object(T.ph, 'opened', return_value=merge):
            for name in ('alpha.npy', 'drawn.npy'):
                np.save(Path(top) / name, np.ones((60, 60), np.float32))
            for name, places in ({'up.npy': []} | self.LIGHTS).items():
                a = merge.copy()
                for at in places:
                    a[at] = .5 if at is self.A else .16
                np.save(Path(top) / name, a)
            up = {'name': 'upright', 'changes': 'nothing', 'reads': ['the merge'], 'gives': ['up.npy']}
            f = types.SimpleNamespace(rows=[up, *rows, {'name': 'look', 'changes': 'light', 'gives': ['out.tif'], 'reads': reads}])
            names, places = T._by(types.SimpleNamespace(master='', turn=0), Path(top), f, Path(top))
            by, toned = (np.array(np.load(Path(top) / n)) for n in ('held-by.npy', 'toned.npy'))
        np.testing.assert_array_equal(places, by > 0)
        return places, toned, names[by[self.A][0, 0]], names[by[self.B][0, 0]]

    def is_so(self, rows, reads, held, toned, *names):
        got = self.asked(rows, reads)
        for a, some in zip(got, (held, toned)):
            want = np.zeros((60, 60), bool)
            for at in some:
                want[at] = True
            np.testing.assert_array_equal(a, want)
        self.assertEqual(got[2:], names)

    def test_each_row_is_known_by_its_own_light(self):
        self.is_so([self.fill('a.npy'), self.patch(['a.npy'], 'c.npy'), self.outline()], ['c.npy', 'alpha.npy'], [self.A], [self.B], 'fill, drawn,', '')

    def test_a_fill_that_gives_two_lights_is_not_let_go_by_the_next_row(self):
        """And the next row is not blamed alone. After that one the finish goes on as before."""
        self.is_so([self.fill('a.npy', 'a2.npy'), self.patch(['a.npy'], 'c.npy')], ['c.npy'], [self.A, self.B], [], self.TWO, self.TWO)
        self.is_so([self.fill('a.npy', 'a2.npy'), self.fill('a2.npy') | {'name': 'cover'}, self.patch(['a2.npy of cover'], 'c.npy')], ['c.npy'], [self.A], [self.B],
                   'fill, which gives no one light to read, or cover, drawn,', '')

    def test_what_a_row_read_tells_whether_its_change_is_its_own(self):
        """A fill whose light is in a file that nobody can read here. The rule after it reads that, by a row between them too, or it does not."""
        through = {'name': 'between', 'changes': 'nothing', 'reads': ['fill.npz'], 'gives': ['same.npz']}
        for rows in ([self.patch(['up.npy', 'fill.npz'], 'c.npy')], [self.patch(['up.npy', 'fill.npz of fill'], 'c.npy')], [through, self.patch(['up.npy', 'same.npz'], 'c.npy')]):
            with self.subTest(len(rows)):
                self.is_so([self.fill('fill.npz'), *rows], ['c.npy'], [self.A, self.B], [], self.TWO, self.TWO)
        self.is_so([self.fill('fill.npz'), self.patch(['up.npy'], 'b.npy')], ['b.npy'], [], [self.B], '', '')
        self.is_so([self.fill('fill.npz'), self.patch(['up.npy', 'fill.npz of another'], 'b.npy')], ['b.npy'], [], [self.B], '', '')
        self.is_so([self.fill('fill.npz'), self.patch(['up.npy'], 'b.npy'), self.patch(['b.npy', 'fill.npz'], 'c.npy')], ['c.npy'], [self.A], [self.B], self.TWO, '')      # a row later
        self.is_so([self.fill('a.npy'), self.outline(), self.patch(['up.npy'], 'c.npy')], ['c.npy'], [self.A, self.B], [], 'fill, drawn,',
                   'outline, which gives no one light to read, or patch, toned,')               # it reads another light than the last

    def test_an_outline_before_a_rule_holds_its_tone_only_if_the_rule_reads_it(self):
        self.is_so([self.outline(), self.patch(['up.npy'], 'b.npy')], ['b.npy'], [], [self.B], '', '')
        self.is_so([self.outline(), self.patch(['up.npy', 'alpha.npy'], 'b.npy')], ['b.npy'], [self.B], [], '', 'outline, which gives no one light to read, or patch, toned,')
        self.is_so([self.outline(), self.outline('hold'), self.patch(['up.npy', 'alpha.npy of hold'], 'b.npy')], ['b.npy'], [self.B], [], '', 'hold, which gives no one light to read, or patch, toned,')

    def test_an_outline_before_a_fill_is_not_named_for_it(self):
        self.is_so([self.outline(), self.fill('a.npy', reads=['up.npy', 'alpha.npy']), self.outline()], ['a.npy', 'alpha.npy'], [self.A], [], 'fill, drawn,', '')

    def test_as_the_last_one_before_the_look_it_is_held_too(self):
        self.is_so([self.patch(['up.npy'], 'b.npy'), self.fill('c.npy', 'c2.npy', reads=['b.npy']), self.outline()], ['c2.npy', 'alpha.npy'], [self.A], [self.B],
                   'fill, which gives no one light to read,', '')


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

    def test_light_of_another_place_is_not_laid(self):
        """Of a fold, of what finish gave, and the mask of a mend. Two places of one size have one shape."""
        from bench.finish import Finish
        w = bench.Window(self.w.folder, self.w.program, self.w.store, self.w.turn)
        size, light, spot = list(w._size), np.array(w.whole, np.float32), (150, 260, 20)
        laid = near.disc(w, *spot, np.s_[0:w.shape[0], 0:w.shape[1]])

        def of(other, how):
            a = folded_of(other, light) if how != 'finish' else Finish.__new__(Finish)
            if how == 'finish':
                a.light, a.marks, a._w, a._place_of = light, [], other, bench._whose(other)
            return a
        some = strangers(w)
        for q in (w, *(q for _, q in some)):                                    # the photograph is as large as it is
            q._size = size
        for what, other in some:
            for how in ('fold', 'finish'):
                with self.subTest(what, how=how), self.assertRaisesRegex(ValueError, 'another window'):
                    self.t.lay((w, of(other, how), spot), bare=how == 'fold')
        a = of(some[0][1], 'fold')
        a.laid, a.near = laid, near.Nears([near.Near(150., 260., 20., (20,), 20, True, '')], laid)
        with self.assertRaisesRegex(ValueError, 'another window'):
            self.t.lay((w, 20, a), bare=True)
        want = quiet(self.t.lay, (w, light, spot), bare=True)
        self.assertEqual(quiet(self.t.lay, (w, of(w, 'fold'), spot), bare=True).key, want.key)
        self.assertTrue((quiet(self.t.lay, (w, of(w, 'finish'), spot)).codes != self.t.codes).any())       # its own finished light goes in

    def test_the_sharpest_shot_goes_through_the_finish(self):
        a = bench.sharpest(self.w, at=(150, 260, 24))
        self.assertIn(a.plane, self.w.numbers)
        b = quiet(a.through, self.t, bare=True)
        self.assertEqual(b.key, quiet(self.t.lay, (self.w, a.plane, (150, 260, 24)), bare=True).key)
        self.assertIn('without the glint layer', repr(b))

    def test_a_mend_is_laid_by_the_mask_that_it_used(self):
        """A mend may end past its r. Its places laid as circles cut it there: so .near brings its mask, and a part of .near, which has none, is refused."""
        i, j = np.indices(self.m.shape[:2])
        laid = np.float32(np.hypot(i - 260, j - 150) <= 34)
        one = near.Near(150., 260., 24., (20,), 20, True, '')
        some = near.Nears([one], laid)
        want = quiet(self.t.lay, (self.w, 20, laid), bare=True)
        for inside in (some, types.SimpleNamespace(laid=laid, near=some)):
            self.assertEqual(quiet(self.t.lay, (self.w, 20, inside), bare=True).key, want.key)
        for part in (some[:1], one, [one]):
            with self.assertRaisesRegex(ValueError, 'no mask'):
                quiet(self.t.lay, (self.w, 20, part), bare=True)

    def test_a_row_that_gets_no_time_makes_the_call_speak(self):
        """The row stands still for three seconds, as it does beside many programs of normal priority; the call says which row, how long, and what to do."""
        import threading
        import psutil
        from bench import pace
        real, said = pace.Started.__enter__, []

        def still(started):
            p = real(started)
            one = psutil.Process(p.pid)
            one.suspend()
            threading.Timer(3, one.resume).start()
            return p
        for load, words in ((97., 'do not end it'), (12., 'not full')):
            with mock.patch.object(pace, 'STILL_S', 1., create=True), mock.patch.object(pace.Started, '__enter__', still), mock.patch.object(psutil, 'cpu_percent', return_value=load), \
                    mock.patch.object(pace, '_say', said.append):
                got = quiet(self.t.lay, (self.w, 20, (150, 260, 20 + load / 40)), bare=True)
            self.assertEqual(len(got.laid), 1)                                  # it went on, and the picture is there
            self.assertRegex('\n'.join(said), r"row '[^']+': 0\.\d s of processor in \d+ seconds")
            self.assertIn(words, said[-1])
        self.assertIn('nice(', said[0])

    def test_a_row_that_works_is_not_spoken_of(self):
        from bench import pace
        said = []
        with mock.patch.object(pace, 'STILL_S', 1., create=True), mock.patch.object(pace, '_say', said.append), pace.Started([sys.executable, '-c', 'import time\nt = time.time()\nwhile time.time() - t < 3: pass'], what='busy') as p:
            p.wait()
        self.assertEqual(said, [])

    def test_a_sheet_takes_what_through_gave(self):
        got = quiet(self.t.lay, (self.w, 20, (150, 260, 24)), bare=True)
        quiet(bench.stack, self.old)                                            # a file is placed on the photograph that was opened last
        s = bench.sheet(self.top / 'of-through.png', {'before': self.t, 'after': got, 'the file': str(self.kept.files[0])}, [('The place', (150, 260), 'as it is', '2 stops brighter')], size=60)
        a, b = (s.cuts['The place', 'as it is'][n] for n in ('before', 'after'))
        h, w = a.shape[:2]
        np.testing.assert_array_equal(a, np.uint8((self.t.at(150, 260, h).astype(np.uint32) + 128) // 257))
        self.assertTrue((a != b).any())
        self.assertIn('with other light laid in', str(s.said))
        self.assertIn('without the glint layer', str(s.said))
        for name, column in (('a file', str(self.kept.files[0])), ('through', self.t)):            # no Develop made these whole, and the foot says no such thing
            page, typed = sys.modules['bench.sheet']._Page, []
            with mock.patch.object(page, 'type', autospec=True, side_effect=lambda it, text, *a, type=page.type, **k: (typed.append(text), type(it, text, *a, **k))[1]):
                bench.sheet(self.top / f'{name}.png', {name: column}, [('The place', (150, 260), 'as it is')], size=60)
            self.assertIn('finished pictures, each as it was made', typed)
            self.assertNotIn('as Strehl develops it', typed)

    def test_px_of_another_merge_go_in_where_a_mask_says_and_nothing_else_moves(self):
        """The other merge is this one at half its light. Two islands of a mask from it, and a shot beside them, in one lay."""
        there = self.top / 'at-half' / 'master.tiff'
        there.parent.mkdir()
        a = bench.photograph.opened(self.S.master)
        old.tifffile.imwrite(there, np.asarray(a) * np.asarray(.5, a.dtype), photometric='rgb', description='Strehl scene-linear master v1; made for a test')
        other = quiet(bench.stack, str(there))
        other.turn = self.S.turn
        a = np.rot90(a, self.S.turn)
        h, w = a.shape[:2]
        i, j = np.indices((h, w))
        first, second = np.hypot(i - 260, j - 150) <= 14, np.hypot(i - 200, j - 150) <= 9
        got = quiet(self.t.lay, (other, np.float32(first | second)))
        moved = np.zeros((h, w), bool)
        s = np.s_[got.corner[1]:got.corner[1] + got.codes.shape[0], got.corner[0]:got.corner[0] + got.codes.shape[1]]
        moved[s] = (got.codes != self.t.codes).any(-1)
        self.assertGreater(moved[first].mean(), .9)
        self.assertGreater(moved[second].mean(), .9)
        self.assertFalse(moved[(np.hypot(i - 260, j - 150) > 17) & (np.hypot(i - 200, j - 150) > 12)].any())
        self.assertEqual(len(got.laid), 2)
        self.assertIn('px of another merge', repr(got))
        both = quiet(self.t.lay, (other, [(150, 260, 14)]), (self.w, 20, (150, 200, 9)), bare=True)      # from a merge and from a window in one lay
        self.assertEqual(len(both.laid), 2)
        with self.assertRaisesRegex(ValueError, 'not inside'):
            self.t.lay((other, [(5000, 5000, 9)]))
        fills = [(x, y, 24) for x, y in old.CRUMBS[:1]]                         # where the finish had filled a crumb its fill stays, whichever merge is laid there
        np.testing.assert_array_equal(quiet(self.t.lay, (other, fills)).at(*old.CRUMBS[0], 8), self.t.at(*old.CRUMBS[0], 8))

    def test_the_files_of_the_finish_with_that_light_in_a_folder_of_ones_own(self):
        a = quiet(self.t.lay, (self.w, 20, (150, 260, 24)), bare=True)
        to = self.top / 'files-of-it'
        got = quiet(a.files, to)
        self.assertEqual([p.name for p in got], [Path(n).name for n in a.finish.card['pictures']])
        told = json.loads((to / 'laid.json').read_text('utf-8'))
        self.assertEqual((told['laid'], told['marks']), (a.laid, a.marks))
        self.assertEqual(told['files'][got[0].name], bench.closed.sha(got[0]))
        codes = sys.modules['bench.through']._picture(got[0], self.t._told['frame'], self.S.size)[0]
        np.testing.assert_array_equal(codes, a.codes)
        (to / 'laid.json').unlink()
        got[0].unlink()
        before = {p.name: p.stat().st_mtime_ns for p in to.iterdir()}
        with self.assertRaisesRegex(FileExistsError, 'another folder'):         # one name that is taken is enough, and then nothing is written
            quiet(a.files, to)
        self.assertEqual({p.name: p.stat().st_mtime_ns for p in to.iterdir()}, before)
        plain = quiet(self.t.files, self.top / 'files-plain')                   # with nothing laid in: the finished picture's own
        np.testing.assert_array_equal(old.tifffile.imread(plain[0]), old.tifffile.imread(self.kept.files[0]))

    def test_the_kept_windows_of_a_photograph(self):
        """The store holds a window of this photograph and one of another; the share is of the animal."""
        with self.assertRaisesRegex(ValueError, 'stores= names the folders'):
            bench.windows(self.S)
        store = self.w.folder.parent
        light = np.rot90(self.m @ CAMERA * WHITE, -self.S.turn)                   # as the camera lay: windows() stands it upright as the photograph
        own = kept(self.top / 'lying-store' / 'one', [light] * 3, light)
        near_ = kept(self.top / 'other-store' / 'another', [np.ones((N, N, 3), np.float32) * 300] * 3, np.ones((N, N, 3), np.float32) * 300)
        found = quiet(bench.windows, self.S, [own.folder, near_.folder.parent], animal=np.ones(self.S.size[::-1], np.float32))
        self.assertEqual([q.folder for q in found.all], [own.folder])
        self.assertEqual((found.share, found.judged, found.left), (1., 1., None))
        self.assertEqual([q.why for q in found.others], ['of a picture of another size'])
        self.assertEqual(found.open(0).shape, self.w.shape)
        self.assertIn('hold', repr(found))
        with self.assertRaises(FileNotFoundError):
            bench.windows(self.S, store / 'not-there')
        with mock.patch.dict(os.environ), self.assertRaisesRegex(FileNotFoundError, 'BENCH_PROGRAM. Or give animal='):
            os.environ.pop('BENCH_PROGRAM', None)
            bench.windows(self.S, own.folder)
        self.assertIn('Without animal= it needs BENCH_PROGRAM', bench.windows.__doc__)

    def test_it_says_at_once_that_it_waits_behind_the_quiet_sign_and_why(self):
        every, said = np.ones(self.S.size[::-1], np.float32), io.StringIO()
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as room, mock.patch.dict(os.environ, {'BENCH_LOCKS': room}):
            (Path(room) / 'quiet.flag').write_text('kept quiet')
            with mock.patch.object(J, '_animal', return_value=(every[::8, ::8] > 0, 'as a test says')) as asked, contextlib.redirect_stdout(said):
                bench.windows(self.S, self.w.folder)
            self.assertEqual(asked.call_count, 1)
            self.assertIn('waits until the sign is gone', said.getvalue())
            self.assertIn('With animal=', said.getvalue())
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                bench.windows(self.S, self.w.folder, animal=every)
            self.assertNotIn('waits', said.getvalue())

    def test_a_plane_goes_in_where_it_is_told_and_in_the_right_colours(self):
        x, y = 150, 260
        a = quiet(self.t.lay, (self.w, 21, (x, y, 24)), bare=True)
        d = np.abs(a.codes.astype(int) - self.t.codes).max(-1)
        i, j = np.indices(d.shape)
        far = np.hypot(i + a.corner[1] - y, j + a.corner[0] - x)
        self.assertEqual(int(d[far > 26].max()), 0)
        self.assertLess(np.median(d[far < 20]) / 65535, .02)                    # the same light, but for the noise of a shot
        dark = quiet(self.t.lay, (self.w, 20, (x, y, 24)), bare=True)
        ratio = np.median(dark.codes[far < 20] / np.maximum(self.t.codes[far < 20], 1.))
        self.assertAlmostEqual(ratio, .5, delta=.03)
        self.assertIn('plane 20, one shot without the glint layer and the restoration at 150, 260', repr(dark))
        np.testing.assert_array_equal(dark.at(x, y, 20), dark.codes[y - 10 - a.corner[1]:y + 10 - a.corner[1], x - 10 - a.corner[0]:x + 10 - a.corner[0]])

    def test_a_filled_place_keeps_the_fill(self):
        x, y = old.CRUMBS[0]
        a = quiet(self.t.lay, (self.w, 20, (x, y, 24)), bare=True)
        np.testing.assert_array_equal(a.at(x, y, 8), self.t.at(x, y, 8))
        self.assertGreater(a.drawn, 60)
        self.assertIn('kept the light of the finish', repr(a))

    def test_a_finish_that_cuts_nothing_at_black_holds_what_it_held(self):
        """To the px: every px that a row changed."""
        now = np.load(self.t._folder / self.t._told['light'])
        self.assertGreaterEqual(float(self.m.min()), 0)
        changed = (np.abs(now - self.m) > 1e-5 * np.abs(self.m) + 1e-7).any(-1)
        self.assertGreater(int(changed.sum()), 300)
        np.testing.assert_array_equal(np.load(self.t._folder / 'held.npy'), changed)

    def test_a_mend_names_the_places_where_the_finish_kept_its_own_light(self):
        """Two crumbs that the finish filled lie in what is laid in, and a place without one. Each mend with a filled crumb is named, with how many px and how far they are from the light meant for them."""
        two = old.CRUMBS[:2]
        a = quiet(self.t.lay, *((self.w, 20, (x, y, 24)) for x, y in two), (self.w, 20, (150, 200, 20)), bare=True)
        own, up = np.load(self.t._folder / 'held.npy'), np.load(self.t._folder / self.t._told['light'])
        self.assertEqual((len(a.drawn_at), sum(q[2] for q in a.drawn_at)), (2, a.drawn))
        lack = [q[2] * q[3] for q in a.drawn_at]
        self.assertEqual(lack, sorted(lack, reverse=True))
        meant = self.w.planes[0] @ self.t._matrix(self.w)
        for x, y in two:
            px, py, n, middle, largest, by = min(a.drawn_at, key=lambda q: np.hypot(q[0] - x, q[1] - y))
            self.assertTrue(own[py, px])
            self.assertLess(np.hypot(px - x, py - y), 4)
            at = np.s_[y - 20:y + 21, x - 20:x + 21]                            # well inside the mend, so the whole of the shot was meant
            self.assertEqual(n, int(own[at].sum()))
            off = np.abs(points.root(meant[at][own[at]] * 14848) - points.root(up[at][own[at]] * 14848)).max(1)
            self.assertAlmostEqual(middle, float(np.median(off)), delta=.02)
            self.assertAlmostEqual(largest, float(off.max()), delta=.02)
            self.assertGreater(middle, 1)
            self.assertEqual(by, f'fill, drawn, {n}')
            self.assertIn(f'{px}, {py} ({n} px, {middle:g} and {largest:g}; {by})', repr(a))
        self.assertIn('px by px', repr(a))
        files = a.files(self.top / 'with-two-fills')
        said = json.loads((files[0].parent / 'laid.json').read_text('utf-8'))
        self.assertEqual([tuple(q) for q in said['mends with px of the finish']], a.drawn_at)

    def test_one_mask_over_two_filled_places_names_two_mends(self):
        mask = np.zeros(self.w.shape, np.float32)
        for x, y in old.CRUMBS[:2]:
            x0, y0 = self.w.where(0, 0)
            mask[y - y0 - 20:y - y0 + 21, x - x0 - 20:x - x0 + 21] = 1
        self.assertEqual(len(quiet(self.t.lay, (self.w, 20, mask), bare=True).drawn_at), 2)

    def test_where_nothing_is_held_nothing_is_said(self):
        clean = quiet(self.t.lay, (self.w, 20, (150, 200, 20)), bare=True)
        self.assertEqual((clean.drawn, clean.drawn_at, self.t.drawn_at), (0, [], []))
        self.assertNotIn('px by px', repr(clean))

    def test_the_freed_shot_holds_nothing(self):
        """The shot that a filled place is held against: with freed=True the crumb of the shot is there, without it the fill stands; elsewhere the two are one."""
        x, y = old.CRUMBS[0]
        one = (self.w, 20, (x, y, 24))
        held, freed = quiet(self.t.lay, one, bare=True), quiet(self.t.lay, one, bare=True, freed=True)
        own = np.load(self.t._folder / 'held.npy')[y - 12:y + 12, x - 12:x + 12]
        a, b = held.at(x, y, 24), freed.at(x, y, 24)
        self.assertGreater(float((a != b).any(-1)[own].mean()), .9)
        np.testing.assert_array_equal(a[~own], b[~own])
        self.assertEqual((freed.drawn, freed.drawn_at), (0, []))
        self.assertNotEqual(held.key, freed.key)
        self.assertIn('freed', repr(freed))
        self.assertNotIn('freed:', repr(held))
        self.assertEqual(quiet(freed.files, self.top / 'freed-files')[0].name, held.files(self.top / 'held-files')[0].name)
        codes, kept = self.t.run([(0, 0, self.m, np.ones(self.m.shape[:2], np.float32))], freed=True)
        self.assertEqual(kept, 0)
        self.assertGreater(int((codes != self.t.codes).sum()), 0)               # the merge's own crumbs are back

    def test_the_shots_of_a_deck_are_freed(self):
        """A card's shot at a filled crumb shows what the camera saw, and not the fill."""
        x, y = old.CRUMBS[0]
        pair = J._pair({'finished': self.t, 'laid': quiet(self.t.lay, (self.w, 20, (150, 200, 40)), bare=True)}, [self.w], None, None, Path(self.top))
        half = J.CROP // 2 + pair.rim
        q = {'x': x, 'y': y, 'cuts': []}
        i, j = max(y - half, 0), max(x - half, 0)
        J._through(pair, [(q, 0, self.w.planes[1][i:y + half, j:x + half] @ self.t._matrix(self.w), (i, j))], None, False)
        own = np.load(self.t._folder / 'held.npy')[y - 12:y + 12, x - 12:x + 12]
        mid = np.s_[J.CROP // 2 - 12:J.CROP // 2 + 12, J.CROP // 2 - 12:J.CROP // 2 + 12]
        freed = quiet(self.t.lay, (self.w, 21, (x, y, 60)), bare=True, freed=True).at(x, y, 24)
        np.testing.assert_array_equal(q['cuts'][0][mid][own], freed[own])

    def test_the_pages_say_what_no_call_sees_at_px_that_the_finish_held(self):
        page = lambda call: ' '.join(call.__doc__.split())
        for call in (bench.nearer, bench.fallen):
            self.assertIn('where the finish held its own px the shot has them too, and this call sees no fault there', page(call))
        self.assertIn('with a sharp= that was laid without freed=True: where the finish held', page(bench.nearer))

    def test_nearer_says_where_the_finish_held_the_place(self):
        """A mend over a crumb that the finish filled: the fill stands, and nothing moved. Nearer says that, and how many px. A shot that was not freed shows the fill too, and may not speak for it."""
        (x, y), mend = old.CRUMBS[0], (150, 200, 20)
        some = [(x, y, 4), mend]
        new = quiet(self.t.lay, *((self.w, 21, q) for q in some), bare=True)
        shot, stiff = (quiet(self.t.lay, *((self.w, 20, q) for q in some), bare=True, freed=f) for f in (True, False))
        i, j = np.mgrid[:self.m.shape[0], :self.m.shape[1]]
        own = np.load(self.t._folder / 'held.npy')
        for a, b, c in ((self.t, new, shot), (self.t, shot, stiff)):
            with self.subTest(new=b is new):
                held, other = bench.nearer(a, b, some, shots=self.w, sharp=c).places
                on = np.hypot(i - y, j - x) <= 4
                self.assertGreaterEqual(int(own[on].sum()), .9 * int(on.sum()))
                self.assertEqual((held['answer'], held['why']), ('cannot tell', f'the finish held {int(own[on].sum())} of its {int(on.sum())} px'))
                self.assertNotIn('held', other.get('why', ''))
        crumb, _ = bench.nearer(self.t, shot, some, shots=self.w, sharp=shot).places
        self.assertNotIn('held', crumb.get('why', ''))
        half, = bench.nearer(self.t, new, (x, y, 14), shots=self.w, sharp=shot).places       # some px of a place are held, and not nine tenths
        self.assertNotIn('held', half.get('why', ''))

    def test_the_sharp_shot_of_every_page_is_the_freed_one(self):
        """And nobody checks the word of a row, and says so."""
        page = lambda call: ' '.join(call.__doc__.split())
        for call in (bench.nearer, bench.sharpest, bench.through):
            self.assertIn('finish(w, light=s), s), freed=True)', page(call))
            self.assertNotIn('finish(w, light=s), s))', page(call))
        with self.assertRaisesRegex(ValueError, r'finish\(w, light=s\), s\), freed=True\)'):
            bench.nearer(self.t, self.t, (150, 260, 20), shots=self.w)
        self.assertIn('Nobody checks that word', page(bench.through))
        self.assertIn('Tell a change from grain', page(bench.fallen))
        a = bench.sharpest(self.w, at=(*old.CRUMBS[0], 24))
        self.assertEqual(quiet(a.through, self.t, bare=True, freed=True).drawn, 0)
        self.assertGreater(quiet(a.through, self.t, bare=True).drawn, 0)

    def test_judge_takes_two_of_them_and_shots_go_through_the_finish(self):
        """The square of a shot on a card is that shot through the finish; and a picture from elsewhere is refused."""
        a = quiet(self.t.lay, (self.w, 20, (150, 200, 40)), bare=True)
        pair = J._pair({'finished': self.t, 'laid': a}, [self.w], None, None, Path(self.top))
        self.assertEqual((pair.corner, pair.size, pair.rim > 40), (self.t.corner, tuple(self.S.size), True))
        half, x, y = J.CROP // 2, 150, 200
        q = {'x': x, 'y': y, 'cuts': []}
        light = np.ascontiguousarray(self.w.planes[0][y - half:y + half, x - half:x + half]) @ J._matrix([self.w], pair)
        quiet(J._through, pair, [(q, 0, light, (y - half, x - half))], Path(self.top), False)
        whole = quiet(self.t.lay, (self.w, 20), bare=True, freed=True)
        d = np.abs(q['cuts'][0].astype(int) - whole.at(x, y, J.CROP))
        self.assertLessEqual(int(d.max()), 1)
        beside = Path(str(self.t._folder) + '-of-another-merge')
        beside.mkdir()
        (beside / 'told.json').write_bytes((self.t._folder / 'told.json').read_bytes())
        with self.assertRaisesRegex(ValueError, 'went through two finishes'):
            J._pair({'finished': self.t, 'other': type(self.t)(self.t.finish, self.S, beside)}, [], None, None, Path(self.top))
        with self.assertRaisesRegex(ValueError, 'a frame of its own'):
            J._pair({'finished': self.t, 'other': np.zeros((40, 40, 3), np.uint8)}, [], None, None, Path(self.top))

    def test_a_merge_goes_through_finish_first_or_says_that_it_did_not(self):
        """A merge as fold gives it is refused in words; what finish gave is laid in, in its own colours, with its marks; and bare=True takes the merge and says so."""
        P = (150, 260, 24)
        with self.assertRaisesRegex(ValueError, r'finish\(w, light=merge\)'):
            self.t.lay((self.w, self.w.whole, P))
        done = object.__new__(sys.modules['bench.finish'].Finish)
        done.light, done.marks = self.m, ['a merge with 1 place of a few planes each', 'for this photograph only']
        a = quiet(self.t.lay, (self.w, done, P))
        np.testing.assert_array_equal(a.codes, self.t.codes)                    # the finished light of the picture itself: not one pixel differs
        self.assertIn('for this photograph only', repr(a))
        a.save(self.top / 'laid.png', at=P[:2], size=40)
        self.assertIn('for this photograph only', json.loads((self.top / 'laid.png.json').read_text())['marks'])
        self.t.save(self.top / 'bare.png', at=P[:2], size=40)
        self.assertFalse((self.top / 'bare.png.json').exists())
        b = quiet(self.t.lay, (self.w, self.w.whole * 1.1, P), bare=True)
        self.assertIn('without the glint layer', repr(b))
        self.assertIn('not cleared', b.marks)
        self.assertEqual(quiet(self.t.lay, (self.w, self.w.whole, P), bare=True).marks, ['a merge without the glint layer and the restoration'])
        with self.assertRaisesRegex(ValueError, r'finish\(w, light=w.planes'):     # fault 3: a bare shot lacks the same two things, and one rule holds for both
            self.t.lay((self.w, 21, P))
        c = quiet(self.t.lay, (self.w, 21, P), bare=True)
        for said in (repr(c), ' '.join(c.marks)):
            self.assertIn('without the glint layer', said)
        np.testing.assert_array_equal(quiet(self.t.lay, (self.w, done, [P])).codes, a.codes)

    def test_refusals(self):
        for words, call in (('takes', lambda: self.t.lay(self.w)), ('not in this window', lambda: self.t.lay((self.w, 99))),
                            ('not whole light', lambda: self.t.lay((self.w, self.m[:40]), bare=True)), ('on= is a photograph', lambda: bench.through('drawn-animal', on='x'))):
            with self.assertRaisesRegex(ValueError, words):
                call()
        with self.assertRaises(R.Asks) as why:
            quiet(bench.through, 'drawn-animal', on=bench.stack(self.new))
        self.assertIn('Answer them here', str(why.exception))
        with self.assertRaises(R.Refused):                                       # nobody says what that merge owes
            quiet(bench.through, 'drawn-animal', on=bench.stack(self.bare))


if __name__ == '__main__':
    unittest.main()

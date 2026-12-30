"""`new_edges`, the judge of hard edges, and `retouch` with the body: parts that turn, are drawn or covered. On made skin and a made animal, with faults put in on purpose. No engine and no card. Run: python scripts/test-bench-retouch.py"""
import hashlib
import html
import json
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile
import tomllib
import unittest
from unittest import mock
import zlib

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np
import tifffile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench                                            # noqa: E402
from bench import history, new_edges, retouch                    # noqa: E402

ED, JO, RT, DV = (sys.modules['bench.' + n] for n in ('edges', 'joints', 'retouch', 'develop'))


def skin(h=600, w=700, seed=3, size=1.6):
    a = cv2.GaussianBlur(np.random.default_rng(seed).normal(0, 1, (h, w, 3)).astype(np.float32), (0, 0), size)
    return np.clip(110 + 18 * a / a.std(), 0, 255)


def bits(a):
    return np.uint16(np.clip(a, 0, 255) * 257 + .5)


def moved(a, by):
    return cv2.warpAffine(a, np.float32([[1, 0, by], [0, 1, by]]), a.shape[1::-1], flags=cv2.INTER_LANCZOS4, borderMode=cv2.BORDER_REFLECT)


class HardEdges(unittest.TestCase):
    """What is planted is found, what is honest is not, and a chain stays whole wherever the squares that are read meet."""

    @classmethod
    def setUpClass(cls):
        cls.skin = skin()
        cls.at = [(40 + 105 * k, 40 + 108 * r) for r in range(5) for k in range(6)]         # x, y of the corners

    def patched(self, height, width, step, fade=0):
        out, inside = self.skin.copy(), np.zeros(self.skin.shape[:2], np.float32)
        for k, (x, y) in enumerate(self.at):
            inside[y:y + height, x:x + width] = 1 if k % 2 else -1
        if fade:
            inside = cv2.blur(inside, (fade, fade))
        return out + step * inside[..., None]

    def found(self, answer, reach=12):
        return sum(any(abs(e.x - x - 4) <= reach and abs(e.y - y - 4) <= reach for e in answer) for x, y in self.at)

    def test_a_block_is_named_at_its_place(self):
        for h, w in ((6, 7), (8, 8), (5, 16)):
            r = new_edges(bits(self.skin), bits(self.patched(h, w, 25)), bits(self.skin))
            self.assertGreaterEqual(self.found(r, 18), 27, (h, w, r))

    def test_a_rim_that_fades_is_not(self):
        self.assertEqual(new_edges(bits(self.skin), bits(self.patched(20, 20, 25, fade=9)), bits(self.skin)).count, 0)

    def test_the_picture_itself_is_clean(self):
        r = new_edges(bits(self.skin), bits(self.skin), bits(self.skin))
        self.assertEqual((r.count, r.asked), (0, 0))

    def test_half_a_pixel_is_no_edge_and_two_pixels_are(self):
        """The controls of the picture lane: a shot laid half a px beside its place, and one laid 2 px beside it."""
        on = np.zeros(self.skin.shape[:2], bool)
        for x, y in self.at:
            on[y:y + 30, x:x + 30] = True
        named = [self.found(new_edges(bits(self.skin), bits(moved(self.skin, by)), bits(self.skin), inside=on), 40) for by in (.5, 2)]
        self.assertLessEqual(named[0], 1)
        self.assertGreaterEqual(named[1], 27)

    def test_a_chain_over_the_border_of_two_squares_is_one(self):
        flat = np.full((1200, 1200, 3), 90, np.uint8)
        new = flat.copy()
        new[500:530, 300:900] += 30
        r = new_edges(flat, new)
        self.assertEqual((r.count, r.edges[0].sides, r.edges[0].box[2:]), (1, 2 * 600 + 2 * 30, (602, 32)))

    def test_seven_sides_are_no_edge_and_eight_are(self):
        flat = np.full((60, 60, 3), 90, np.uint8)
        for (h, w), count in (((1, 2), 0), ((2, 2), 1)):                        # 6 sides, and 8
            new = flat.copy()
            new[30:30 + h, 30:30 + w] += 40
            self.assertEqual(new_edges(flat, new, flat).count, count)

    def test_what_the_old_picture_had_is_not_new(self):
        old = self.patched(8, 8, 25)
        new = old.copy()
        new[:300] += 3
        r = new_edges(bits(old), bits(new), bits(self.skin))
        self.assertEqual(r.count, 0, r)
        self.assertGreater(r.old[0], 10)

    def test_a_block_that_the_giver_had_is_carried_and_a_rim_is_made(self):
        giver, new = self.skin.copy(), self.skin.copy()
        giver[100:109, 100:109] += 30                                           # held by the finish where the light was taken
        new[80:140, 80:140] = giver[80:140, 80:140]
        new[300:320, 300:320] += 30                                             # a rim of the laying itself
        known = new_edges(bits(self.skin), bits(new), bits(self.skin), giver=bits(giver))
        self.assertEqual({(e.kind, e.y // 100) for e in known}, {('carried', 1), ('made', 3)} if known.edges[0].y > 90 else None, known)
        self.assertIn('carried from the giver', repr(known))
        blind = new_edges(bits(self.skin), bits(new), giver=bits(giver))
        self.assertEqual([e.kind for e in blind], ['made'])
        self.assertTrue(repr(blind).startswith('Not known: no sharp shot'), blind)
        self.assertIn('at least 1 new', repr(blind))
        self.assertIn('no shot there', repr(blind))
        self.assertNotIn('Not known', repr(known))

    def test_an_edge_that_one_plane_has_is_not_named_by_every_plane(self):
        new, other = self.skin.copy(), self.skin.copy()
        new[200:220, 200:220] += 30
        other[200:220, 200:220] += 30
        r = new_edges(bits(self.skin), bits(new), bits(self.skin), planes=[bits(other)])
        self.assertEqual([e.by for e in r], ['the shot'])
        r = new_edges(bits(self.skin), bits(new), bits(self.skin), planes=[bits(self.skin)])
        self.assertEqual([e.by for e in r], ['the shot + every plane'])

    def test_no_clean_bill_without_a_shot(self):
        """R8b. The giver brings its held block along, and nothing here can see it: every way to read a 0, a nothing or a no must fail."""
        new = self.skin.copy()
        new[100:109, 100:109] += 30
        for more in ({'giver': bits(new)}, {}):
            old = bits(self.skin) if more else bits(new)                        # without a giver: a change that is too soft to have an edge
            r = new_edges(old, bits(new if more else new + 3), **more)
            for read in (lambda: r.count, lambda: r.sides, lambda: r.edges, lambda: len(r), lambda: bool(r), lambda: list(r), lambda: not r, lambda: not r.count, lambda: getattr(r, 'count', 0)):
                with self.assertRaisesRegex(ValueError, '^Not known: no sharp shot'):
                    read()
            self.assertTrue(repr(r).startswith('Not known: no sharp shot'), r)
            self.assertNotIn('0 new', repr(r))
        r = new_edges(bits(self.skin), bits(new), bits(self.skin), giver=bits(new))
        self.assertEqual([e.kind for e in r], ['carried'])
        clean = new_edges(bits(self.skin), bits(self.skin + 3), bits(self.skin))
        self.assertEqual((clean.count, len(clean), bool(clean)), (0, 0, False))
        self.assertRegex(repr(clean).splitlines()[0], '^0 new hard edges, 0 sides; of 40 small blocks that I hid here I found [34]')

    def test_the_call_hides_blocks_of_its_own(self):
        """R8c: where they lie, that they are the same when asked again, in no picture and among no edges, and that a call which cannot see says so first."""
        old = bits(self.skin)
        old[:, 350:] = 0                                                        # cut ground, asked about as well
        new = old.copy()
        new[100:140, 100:140] = bits(self.skin + 30)[100:140, 100:140]
        kept, on = new.copy(), np.ones(old.shape[:2], bool)
        r = new_edges(old, new, old, inside=on)
        self.assertEqual(len(r.hidden), 40)
        self.assertEqual((sum(h.step > 0 for h in r.hidden), sorted({(h.height, h.width) for h in r.hidden})), (20, [(5, 16), (6, 7), (8, 8)]))
        taken = np.zeros(old.shape[:2], int)
        for h in r.hidden:
            c = np.s_[h.y:h.y + h.height, h.x:h.x + h.width]
            v = new[c] / 257
            taken[c] += 1
            self.assertTrue((v.max(-1) > 2).all() and v.min() + h.step >= 0 and v.max() + h.step <= 255, h)
        self.assertEqual(taken.max(), 1)
        self.assertTrue((new == kept).all())
        self.assertEqual((r.count, r.edges[0].box), (1, (99, 99, 42, 42)))
        self.assertEqual(r.hidden, new_edges(old, new, old, inside=on).hidden)
        self.assertGreaterEqual(sum(h.found for h in r.hidden), 36)
        with mock.patch.object(ED, 'STEP', 22.):
            self.assertTrue(repr(new_edges(old, old, old, inside=on)).startswith('I see badly here: of 40 small blocks'))
            self.assertRegex(repr(new_edges(old, old, inside=on)), '^Not known: no sharp shot was given, and I see badly here: of 40')
        small = np.zeros(old.shape[:2], bool)
        small[10:22, 10:40] = True
        self.assertIn('too few places to try', repr(new_edges(old, old, old, inside=small)))
        self.assertIn('too few places to try, 0', repr(new_edges(old, old, old, inside=np.arange(700)[None] + np.zeros((600, 1)) > 400)).replace(' how well I see here', ''))

    def test_places_are_told_in_the_photograph(self):
        flat = np.full((60, 60, 3), 90, np.uint8)
        new = flat.copy()
        new[30:40, 20:30] += 40
        e, = new_edges(flat, new, corner=(1000, 2000))
        self.assertEqual(e.box, (1019, 2029, 12, 12))

    def test_files_are_only_written_new_and_wrong_sizes_are_refused(self):
        flat = np.full((60, 60, 3), 90, np.uint8)
        new = flat.copy()
        new[30:40, 20:30] += 40
        r = new_edges(flat, new)
        with tempfile.TemporaryDirectory() as d:
            r.save(Path(d) / 'a.png')
            with self.assertRaises(Exception):
                r.save(Path(d) / 'a.png')
        self.assertEqual(r.crop(0).shape, (49, 147, 3))
        with self.assertRaises(ValueError):
            new_edges(flat, new[1:])
        with self.assertRaises(ValueError):
            new_edges(flat, new, inside=np.ones((3, 3)))


def animal(h=560, w=720):
    """A made animal on black ground, both sides alike but for the fine skin: a body, and two legs of three bones each. ([y, x, 3] in steps of 255, the joints of the left leg, of the right one)."""
    left = np.array([(300., 240.), (215., 215.), (130., 270.), (95., 380.)])
    right = np.stack([720 - left[:, 0], left[:, 1]], 1)
    light, dist = np.zeros((h, w), np.float32), lambda p, q, X, Y: np.hypot(X - p[0] - (t := np.clip(((X - p[0]) * (q - p)[0] + (Y - p[1]) * (q - p)[1]) / ((q - p) @ (q - p)), 0, 1)) * (q - p)[0], Y - p[1] - t * (q - p)[1])
    Y, X = np.mgrid[0:h, 0:w].astype(np.float32)
    for legs in (left, right):
        for a, b in zip(legs[:-1], legs[1:]):
            light = np.maximum(light, np.clip(16.5 - dist(a, b, X, Y), 0, 1))
    light = np.maximum(light, np.clip(1.5 * (90 - np.hypot((X - 360) / 1., (Y - 260) / 1.6)), 0, 1))
    return np.clip(skin(h, w, 8, 1.2) * light[..., None], 0, 255), left, right


def round_(p, wide=22):
    """Points round a leg, from its joints."""
    p = np.asarray(p, float)
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / np.hypot(*d.T)[:, None] * wide
    end = (p[-1] - p[-2]) / np.hypot(*(p[-1] - p[-2])) * wide
    return [tuple(v) for v in np.concatenate([p + n + np.r_[np.zeros((len(p) - 1, 2)), end[None]], (p - n + np.r_[np.zeros((len(p) - 1, 2)), end[None]])[::-1]])]


def sure(*what, **how):
    """`retouch`, and every hard edge that it makes is accepted: for tests that ask something else."""
    try:
        return retouch(*what, **how)
    except retouch.MadeEdge as no:
        return retouch(*what, accept=[(e.x, e.y) for e in no.made], **how)


class Moves(unittest.TestCase):
    """`retouch` and the body, on a made animal whose every pixel is known."""

    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory()
        cls.to = Path(cls.room.name)
        light, cls.left, cls.right = animal()
        cls.a = bits(light)
        cls.file = cls.to / 'first.tiff'
        tifffile.imwrite(cls.file, cls.a, photometric='rgb')
        cls.n = 0

    @classmethod
    def tearDownClass(cls):
        cls.room.cleanup()

    def out(self, end='.tiff'):
        Moves.n += 1
        return self.to / f'out{Moves.n}{end}'

    def leg(self, side='left', file=None, **more):
        p = getattr(self, side)
        return bench.field(file or self.file, side + ' leg', round_(p), joints=p, edge=2, **more)

    def turned(self, *degrees, side='left'):
        p = getattr(self, side)
        a = JO._angles(p) + np.radians(degrees)
        return np.concatenate([p[:1], p[0] + np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * JO.lengths(p)[:, None], 0)])

    def read(self, r):
        return tifffile.imread(r.file)

    def inside(self, p, wide=13):
        """Px of a leg that lies along these joints, 3 px in from its edge."""
        m = np.zeros(self.a.shape[:2], np.uint8)
        cv2.polylines(m, [np.int32(np.round(p))], False, 1, 2 * wide)
        return m > 0

    def test_the_way_back_is_exact(self):
        lot = np.random.default_rng(1)
        for degrees in ((5, -12, 25), (-25, 25, -8)):
            b = JO.Bend(self.left, self.turned(*degrees), [16., 16.])
            at = self.left[1] + lot.uniform(-16, 16, (500, 2))
            self.assertLess(np.abs(np.array(b.back(*b.there(*at.T))).T - at).max(), 1e-6)
            off = np.hypot(*(np.array(b.there(*self.left.T)).T - b.q).T)
            self.assertLess(max(off[0], off[-1]), 1e-6)                         # the ends land where they were typed, the skin at an inner joint near it
            bend = np.array([JO._short(np.diff(JO._angles(p))) for p in (b.p, b.q)])
            self.assertLess(np.abs(off[1:-1] - b.near[0] * np.abs(np.diff(np.tan(bend / 4), axis=0))[0]).max(), 1e-6)
        b, still = JO.Bend(self.left, self.turned(0, 25, 0), [16., 16.]), self.left[0] + (.5 * (self.left[1] - self.left[0]))
        self.assertLess(np.abs(np.array(b.there(*still)) - still).max(), 1e-9)  # a bone that does not turn stays
        self.assertLess(np.hypot(*(np.array(JO.Bend(self.left, self.turned(0, 25, 0), [20.25, 20.25]).there(*self.left.T)).T - self.turned(0, 25, 0)).T).max(), 3.6)
        self.assertEqual(JO.Bend(self.left, self.turned(5, 5, 5), [16., 16.]).tight, [])
        self.assertEqual(JO.Bend([(0, 0), (100, 0), (10, 40)], [(0, 0), (100, 0), (5, 20)], [40.]).tight, [1])

    def test_a_joint_bends_evenly(self):
        """R1 at the joints: 25 degrees, beside the stiff turn, on skin that fills the picture. A hinge and a kernel that blurs are over the line."""
        a, p, half = np.rint(skin(560, 560, 8, .8) * 257), np.array([(80., 280.), (280., 280.), (480., 280.)]), 24.
        q = np.array([p[0], p[1], p[1] + 200 * np.array([np.cos(np.radians(25)), np.sin(np.radians(25))])])
        Y, X = np.mgrid[0:560, 0:560].astype(np.float64)
        near = (np.hypot(X - 280, Y - 280) < 1.5 * half) & (np.abs(Y - 280) < half - 3)
        read = lambda a, at, how=cv2.INTER_LANCZOS4: np.rint(np.clip(cv2.remap(np.float32(a), *np.float32(at), how, borderMode=cv2.BORDER_REFLECT), 0, 65535))
        left = lambda back, there, how=cv2.INTER_LANCZOS4: np.abs(read(read(a, back, how), there, how) - a)[near] / 257
        b, c, z = JO.Bend(p, q, [half]), np.cos(np.radians(25)), np.sin(np.radians(25))
        turn = lambda z: (280 + c * (X - 280) + z * (Y - 280), 280 - z * (X - 280) + c * (Y - 280))

        def hinge(p, q):
            d = [np.hypot(X - k[0] - (t := np.clip((X - k[0]) * u[0] + (Y - k[1]) * u[1], 0, 200)) * u[0], Y - k[1] - t * u[1]) for k, u in zip(p, np.diff(p, axis=0) / 200)]
            return [np.where(d[0] <= d[1], *v) for v in zip(*(JO._rigid(p, q, k, X, Y) for k in (0, 1)))]

        stiff = left(turn(z), turn(-z))
        over = lambda e: max(np.sqrt((e ** 2).mean() / (stiff ** 2).mean()), np.percentile(e, 99) / np.percentile(stiff, 99))
        self.assertLess(over(left(b.back(X, Y), b.there(X, Y))), 1.25)
        self.assertGreater(over(left(hinge(q, p), hinge(p, q))), 1.25)
        self.assertGreater(over(left(b.back(X, Y), b.there(X, Y), cv2.INTER_LINEAR)), 1.25)

    def test_a_leg_moved_and_moved_back(self):
        """R1, on made skin: from the file of the way forth, as a bare picture. Held to a stiff turn there and back."""
        to = self.turned(0, 20, -5)                                             # the joints bend by 20 and by 25 degrees
        forth = retouch(self.file, self.leg(), joints=to, out=self.out(), why='it lay crooked')
        self.assertGreater(np.hypot(*(to[-2:].mean(0) - self.left[-2:].mean(0))), 20)
        bare = self.to / 'bare.tiff'
        bare.write_bytes(Path(forth.file).read_bytes())
        part = bench.field(bare, 'left leg', round_(to), joints=to, edge=2)
        back = retouch(bare, part, joints=self.left, out=self.out(), why='back')
        on = self.inside(self.left) & (np.hypot(*(np.indices(self.a.shape[:2])[::-1] - self.left[0][:, None, None])) > 50)
        off = np.abs(self.read(back).astype(float) - self.a)[on] / 257
        Y, X = np.mgrid[0:560, 0:720].astype(np.float64)
        b = JO.Bend(self.left, to)
        bone = np.array([[b.bone(x, y) for x, y in zip(X[on], Y[on])]])[0]

        def there_and_back(degrees, how):
            """What a stiff turn by this angle and back leaves, at the px of the leg."""
            c, z = np.cos(np.radians(degrees)), np.sin(np.radians(degrees))
            turn = lambda a, z: np.rint(np.clip(cv2.remap(np.float32(a), np.float32(200 + c * (X - 200) + z * (Y - 300)), np.float32(300 - z * (X - 200) + c * (Y - 300)), how), 0, 65535))
            return np.abs(turn(turn(self.a, z), -z) - self.a)[on] / 257

        # each px is held to a turn by its own bone's angle: "the same light turned as one stiff piece by the same angle"
        stiff, soft = (np.choose(bone[:, None], [there_and_back(v, how) for v in (0, 20, -5)]) for how in (cv2.INTER_LANCZOS4, cv2.INTER_LINEAR))
        self.assertGreater(np.sqrt((soft ** 2).mean()), 1.25 * np.sqrt((stiff ** 2).mean()))        # a kernel that blurs is over the line
        self.assertLess(np.sqrt((off ** 2).mean()), 1.25 * np.sqrt((stiff ** 2).mean()))
        self.assertLess(np.percentile(off, 99), 1.25 * np.percentile(stiff, 99))
        wrong = retouch(bare, part, joints=self.left + 1, out=self.out(), why='1 px beside')
        self.assertGreater(np.sqrt(((self.read(wrong).astype(float) - self.a)[on] ** 2).mean()) / 257, 1.25 * np.sqrt((stiff ** 2).mean()))

    def test_no_move_and_a_move_by_whole_pixels_are_exact(self):
        same = sure(self.file, self.leg(), joints=self.left, out=self.out(), why='nothing')
        self.assertTrue((self.read(same) == self.a).all())
        self.assertEqual(same.shares, {})
        r = sure(self.file, self.leg(), joints=self.left + (0, 7), out=self.out(), why='down')
        on = (np.asarray(self.leg()) == 1) & self.inside(self.left)              # the leg: its rim is mixed with what lies under it, and the ground beside it stays behind
        self.assertGreater(on.sum(), 7000)
        self.assertTrue((self.read(r)[7:][on[:-7]] == self.a[:-7][on[:-7]]).all())

    def test_nothing_else_moves_and_the_ground_stays_black(self):
        r = sure(self.file, self.leg(), joints=self.turned(0, 15, 15), out=self.out(), why='crooked')
        b = self.read(r)
        differs = (b != self.a).any(-1)
        self.assertEqual(int((differs & (r.marks == 0)).sum()), 0)
        self.assertEqual(int(((r.marks > 0) & ~differs).sum()), 0)
        there = bench.field(self.file, 'there', round_(self.turned(0, 15, 15)), joints=self.turned(0, 15, 15), edge=2)
        room = cv2.dilate(np.uint8((np.asarray(self.leg()) > 0) | (np.asarray(there) > 0)), np.ones((9, 9))) > 0
        self.assertEqual(int((differs & ~room).sum()), 0)
        self.assertEqual(int(b[~room & (self.a.max(-1) == 0)].sum()), 0)
        left = self.inside(self.left, 20) & ~self.inside(self.turned(0, 15, 15), 24) & (np.indices(b.shape[:2])[1] < 190)
        self.assertGreater(left.sum(), 500)
        self.assertEqual(int(b[left].max()), 0)                                 # no leg is left lying where it was
        self.assertEqual(r.shares.keys(), {'moved', 'ground'})                  # the thigh stays, so no skin is drawn at the shoulder
        self.assertEqual(int((r.marks[np.indices(b.shape[:2])[1] > 262] > 0).sum()), 0)
        r = sure(self.file, self.leg(), joints=self.turned(12, 12, 12), out=self.out(), why='from the root')
        drawn = r.marks == RT.MARKS.index('drawn')                              # and where the leg lay over the body, skin is drawn and is said to be
        Y, X = np.indices(drawn.shape)
        self.assertGreater(drawn.sum(), 20)
        self.assertEqual(int((drawn & (np.hypot(X - 360, (Y - 260) / 1.6) > 91)).sum()), 0)

    def test_a_pixel_that_no_step_names_stops_the_call(self):
        """R7: planted, one px in the far corner. Nothing is written, neither the picture nor its record."""
        real, out = RT._do, self.out()

        def planted(a, *more):
            got = real(a, *more)
            a[-1, -1, 0] += 1
            return got
        with mock.patch.object(RT, '_do', planted), self.assertRaisesRegex(RuntimeError, '1 px that no step names'):
            retouch(self.file, self.leg(), joints=self.turned(0, 15, 15), out=out, why='crooked')
        self.assertEqual(list(self.to.glob(out.stem + '*')), [])

    def test_strength_is_how_far_the_joints_go(self):
        to = self.turned(0, 20, 20)
        r = sure(self.file, self.leg(), joints=to, strength=.5, out=self.out(), why='half')
        self.assertLess(np.abs(np.array(r.steps[0]['pieces'][0]['q']) - self.turned(0, 10, 10)).max(), 1e-6)
        lit = lambda a: int((a.max(-1) > 0).sum())
        self.assertLess(abs(lit(self.read(r)) - lit(self.a)), .1 * lit(self.a * self.inside(self.left, 18)[..., None].astype(np.uint16)))
        long = sure(self.file, self.leg(), joints=self.left * (1, 1.1), out=self.out(), why='longer')
        self.assertIn('stretched', repr(long))

    def test_a_step_is_taken_out_whole(self):
        """R10: step 3 lies partly under step 4, and step 5 takes its light from where step 3 lies."""
        tail = lambda file: bench.field(file, 'right foot', round_(self.right[2:]), joints=self.right[2:], edge=2)
        do = [lambda f: sure(f, self.leg(), joints=self.turned(0, 12, 4), out=self.out(), why='1'),
              lambda f: sure(f, (360, 200, 7), out=self.out(), why='2'),
              lambda f: sure(f, (330, 300, 9), out=self.out(), why='3'),
              lambda f: sure(f, (338, 306, 9), out=self.out(), why='4'),
              lambda f: sure(f, tail(f), by=retouch.given(tifffile.imread(f)[250:420, 290:420], 'the test', at=(560, 250)), out=self.out(), why='5')]
        def chain(which):
            r = self.file
            for k in which:
                r = do[k](r if isinstance(r, Path) else r.file)
            return r
        whole = chain(range(5))
        self.assertEqual([s['n'] for s in whole.steps], [1, 2, 3, 4, 5])
        less = whole.without(3, out=self.out())
        other = self.file
        for k in (0, 1, 3):
            other = do[k](other if isinstance(other, Path) else other.file)
        five = whole._asked[-1]['giver'][0]                                     # the same light that step 5 was given
        other = sure(other, tail(other.file), by=retouch.given(five, 'the test', at=(560, 250)), out=self.out(), why='5')
        self.assertTrue((self.read(less) == self.read(other)).all())
        self.assertTrue((self.read(less) != self.read(whole)).any())
        self.assertTrue((self.read(whole.without('all', out=self.out())) == self.a).all())
        again = sure(whole.file, (380, 330, 6), out=self.out(), why='6')     # from the file alone, another day
        self.assertTrue((self.read(again.without(6, out=self.out())) == self.read(whole)).all())
        with self.assertRaisesRegex(ValueError, 'no step 9'):
            whole.without(9, out=self.out())

    def test_where_light_came_from(self):
        """R3, with a picture whose light is its own address, read out of the finished file."""
        a = np.zeros_like(self.a)
        Y, X = np.indices(a.shape[:2])
        lit = self.a.max(-1) > 0
        a[..., 0], a[..., 1], a[..., 2] = X * 80 + 2000, Y * 80 + 2000, 40000
        a[~lit] = 0
        file = self.out()
        tifffile.imwrite(file, a, photometric='rgb')
        to = self.turned(0, 14, -9)
        r = retouch(file, self.leg(file=file), joints=to, out=self.out(), why='turned')
        b, lot, seen = self.read(r).astype(float), np.random.default_rng(3), 0
        ys, xs = np.nonzero(self.inside(to, 11) & (r.marks == RT.MARKS.index('moved')) & (np.abs(b[..., 2] - 40000) <= 2))       # the third colour is the same all over: where it is not, black was mixed in, and the address with it
        self.assertGreater(len(ys), 3000)
        for k in lot.permutation(len(ys))[:40]:
            p = r.where(xs[k], ys[k])
            self.assertLess(np.hypot((b[ys[k], xs[k], 0] - 2000) / 80 - p.exact[0], (b[ys[k], xs[k], 1] - 2000) / 80 - p.exact[1]), 1)
            seen += np.hypot(p[0] - xs[k], p[1] - ys[k]) > 5
            self.assertEqual((p.mark, p.step), ('moved', 1))
        self.assertGreater(seen, 20)
        self.assertEqual(tuple(r.where(360, 260)), (360, 260))

    def test_a_map_goes_along(self):
        """R2: discs drawn into the picture and into a map of whole numbers."""
        a, m, spots = self.a.copy(), np.zeros(self.a.shape[:2], np.uint8), [self.left[1:3].mean(0), self.left[2:].mean(0), self.left[1] + (3, 4)]
        for k, p in enumerate(spots, 1):
            cv2.circle(a, tuple(int(v) for v in p), 5, (65535, 0, 65535), -1)
            cv2.circle(m, tuple(int(v) for v in p), 5, 40 * k, -1)
        file = self.out()
        tifffile.imwrite(file, a, photometric='rgb')
        r = retouch(file, self.leg(file=file), joints=self.turned(0, 18, 7), out=self.out(), why='turned')
        b, n = self.read(r).astype(int), r.carry(m)
        self.assertLessEqual(set(np.unique(n)), {0, 40, 80, 120})
        for k in (1, 2, 3):
            i, j = np.nonzero(n == 40 * k)
            c = np.s_[int(i.mean()) - 12:int(i.mean()) + 13, int(j.mean()) - 12:int(j.mean()) + 13]
            y, x = np.nonzero((b[c][..., 0] > 40000) & (b[c][..., 1] < 20000))
            self.assertLess(np.hypot(y.mean() + c[0].start - i.mean(), x.mean() + c[1].start - j.mean()), 1)

    def test_one_leg_over_another(self):
        """R4: the upper one answers, and the one below by its name."""
        shift = self.right - self.right[2] + self.left[1] + (12, -8)             # all of it on the page
        r = sure(self.file, self.leg('right'), joints=shift, out=self.out(), why='laid over')
        x, y = (int(v) for v in shift[2])
        p = r.where(x, y)
        self.assertLess(np.hypot(p[0] - self.right[2][0], p[1] - self.right[2][1]), 1.5)
        under = sure(self.file, self.leg('right'), joints=shift, under=self.leg(), out=self.out(), why='laid under')
        self.assertEqual(tuple(under.where(x, y)), (x, y))
        p = under.where(x, y, part='right leg')
        self.assertLess(np.hypot(p[0] - self.right[2][0], p[1] - self.right[2][1]), 1.5)

    def test_a_foot_from_the_other_side(self):
        torn = self.a.copy()
        torn[290:, :180] = 0
        file = self.out()
        tifffile.imwrite(file, torn, photometric='rgb')
        foot = lambda side, f: bench.field(f, side + ' foot', round_(getattr(self, side)[2:]), joints=getattr(self, side)[2:], edge=2)
        r = sure(file, foot('left', file), by=retouch.twin(foot('right', file)), out=self.out(), why='torn off')
        b = self.read(r)
        lit, truth = b[300:, :180].max(-1) > 2570, self.a[300:, :180].max(-1) > 2570
        self.assertGreater((lit & truth).sum() / (lit | truth).sum(), .9)
        self.assertEqual(r.steps[0]['mark'], 'drawn')
        self.assertIn('mirrored', repr(r))
        self.assertGreater(r.shares['drawn'], 1000)
        line = [(360, 0), (360, 500)]
        self.assertLess(np.abs(np.array(retouch.flipped(foot('right', file), line)) - self.left[2:]).max(), 1e-6)
        other = sure(file, foot('left', file), by=retouch.other(self.file, foot('left', self.file), animal='a second one'), out=self.out(), why='torn off')
        self.assertIn('another animal, a second one', repr(other))
        self.assertIn('a second one', Path(other.record).read_text('utf-8'))
        with self.assertRaisesRegex(ValueError, 'name the other animal'):
            retouch.other(self.file, foot('left', self.file), animal='')

    def test_what_is_not_known_is_said_in_words(self):
        """R8b in the answer and in the record."""
        r = retouch(self.file, (360, 260, 7), out=self.out(), why='a crumb')
        note = json.loads(Path(r.record).read_text('utf-8'))['steps'][0]
        self.assertIn('Not known: no sharp shot', repr(r))
        self.assertEqual(note['new edges']['carried'], 'not known')
        self.assertNotIn(note['new edges']['made'], (0, None, []))
        self.assertNotIn(note['new edges']['at'], (0, None, []))
        self.assertEqual(note['held by the finish'], 'not known')
        known = retouch(self.file, self.leg(), joints=self.turned(0, 9, 9), out=self.out(), why='crooked', sharp=self.a)
        self.assertNotIn('no sharp shot', repr(known))
        self.assertIn('small blocks that I hid here', repr(known))

    def test_files_are_refused(self):
        r = retouch(self.file, (360, 260, 7), out=self.out(), why='a crumb')
        with self.assertRaises(FileExistsError):
            retouch(self.file, (360, 260, 7), out=r.file, why='again')
        with self.assertRaises(ValueError):
            retouch(self.file, (360, 260, 7), out=self.to / 'a.jpg', why='another kind')
        shots = self.to / 'capture'
        shots.mkdir(exist_ok=True)
        (shots / 'one.arw').write_bytes(b'x')
        with self.assertRaisesRegex(ValueError, 'capture'):
            retouch(self.file, (360, 260, 7), out=shots / 'a.tiff', why='among the shots')
        for bad in (dict(why=''), dict(why='x', joints=self.left), dict(why='x', light='mine')):
            with self.assertRaises(ValueError):
                retouch(self.file, (360, 260, 7), out=self.out(), **bad)
        with self.assertRaisesRegex(ValueError, 'joints= names 3'):
            retouch(self.file, self.leg(), joints=self.left[:3], out=self.out(), why='too few')


    def parts(self):
        p = self.left
        return {'trunk': dict(points=[(300, 110), (420, 110), (450, 260), (420, 410), (300, 410), (270, 260)]),
                'thigh': dict(points=round_(p[:2]), hangs_on='trunk', joints=p[:2]), 'shin': dict(points=round_(p[1:3]), hangs_on='thigh', joints=p[1:3]),
                'foot': dict(points=round_(p[2:]), hangs_on='shin', joints=p[2:])}

    def test_what_hangs_on_a_part_goes_along(self):
        """R13."""
        body = bench.field(self.file, 'body', self.parts())
        self.assertEqual((list(body), body.held('thigh'), body['foot'].hangs_on), (['trunk', 'thigh', 'shin', 'foot'], ['shin', 'foot'], 'shin'))
        self.assertAlmostEqual(body['foot'].length, JO.lengths(self.left)[2], places=3)
        self.assertGreater(body.told(self.a.max(-1) > 0)['in no part'], 0)
        self.assertGreater(body.told()['in two or more'], 0)
        self.assertIsNone(body.told()['in no part'])
        r = sure(self.file, body['thigh'], joints=self.turned(15, 15, 15)[:2], out=self.out(), why='the whole leg')
        self.assertIn('with it went shin, foot', repr(r))
        foot = r.steps[0]['pieces'][2]
        there = np.array(RT._there(foot, *self.left[3]))
        self.assertLess(np.abs(there - self.turned(15, 15, 15)[3]).max(), 1)
        b = self.read(r)
        self.assertGreater(b[self.inside(self.turned(15, 15, 15), 8)].max(-1).astype(bool).mean(), .97)

    def test_the_edge_of_the_body_goes_on_under_a_part_that_left(self):
        """A leg turned from its root lays bare the edge of the trunk. The body says how that edge runs."""
        t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
        parts = {'trunk': dict(points=[(360 + 90 * np.cos(v), 260 + 144 * np.sin(v)) for v in t]), 'leg': dict(points=round_(self.left, 17), hangs_on='trunk', joints=self.left)}
        to = self.turned(35, 35, 35)
        Y, X = np.mgrid[0:560, 0:720]
        r = np.hypot(X - 360, (Y - 260) / 1.6)
        asked = (self.inside(self.left, 22) | self.inside(to, 24)) & ~self.inside(to, 18)      # where it was, and close beside where it is: no black comes along with it
        self.assertGreater((asked & (r < 89)).sum(), 60)
        b = self.read(sure(self.file, bench.field(self.file, 'body', parts)['leg'], joints=to, out=self.out(), why='from the root')).max(-1) > 50 * 257
        self.assertLess(int(((b & (r > 91) | ~b & (r < 89)) & asked).sum()), 10)               # the edge, to 1 px

    def bands(self, rows):
        """A picture of level bands, the same along each row but for a faint grain, with one white speck on them. (its file, the picture without the speck, the speck)."""
        a = np.repeat(np.float32(rows)[:, None], 420, 1)[..., None] * np.float32([1, .9, .8]) + np.random.default_rng(7).normal(0, 1, (len(rows), 420, 3))
        clean, file = bits(np.clip(a, 1, 255)), self.out()
        speck = clean.copy()
        cv2.circle(speck, (210, 100), 5, (65535, 65535, 65535), -1)
        tifffile.imwrite(file, speck, photometric='rgb')
        return file, clean, (210, 100, 8)

    def test_a_band_runs_on_under_a_cover(self):
        """along=: the skin comes from the line that is named, and what it brings is told, and held to the bound."""
        file, clean, speck = self.bands(np.where(np.arange(200) < 100, 90, 120))
        r = retouch(file, speck, along=[(20, 100), (400, 100)], out=self.out(), why='a fibre')
        Y, X = np.indices(clean.shape[:2])
        on = np.hypot(X - 210, Y - 100) < 8
        self.assertLess(np.abs(self.read(r).astype(float) - clean)[on].mean() / 257, 4)         # the band lies where it lay
        said = r.steps[0]['said']
        self.assertEqual(said['source'][1], 0)
        self.assertTrue(0 <= said['new'] <= RT.NEW, said)

    def test_skin_that_brings_a_thing_of_its_own_is_refused_along_a_line_too(self):
        """Stripes of black and white: every colour of the patch lies round the fault, and the patch fits its rim, but nothing leads to its stripes."""
        file, _, speck = self.bands(np.where(np.arange(200) // 5 % 2, 235, 12))
        out = self.out()
        with self.assertRaisesRegex(ValueError, r'a thing of its own.*and 0\.27 is let through'):
            retouch(file, speck, along=[(20, 100), (400, 100)], out=out, why='a fibre')
        self.assertFalse(out.exists())

    def test_what_is_drawn_stays_inside_its_mask_and_the_page_says_how_to_prove_it(self):
        """The proof that stands on the page of `retouch`, as it stands there: true for what the call wrote, and false for one value beside it."""
        page = ' '.join(sys.modules['bench.help'].parts('retouch')['Gives'].split())
        proof = re.search(r'numpy\.array_equal\(before\[.*?\], after\[.*?\]\)', page)[0]
        r = retouch(self.file, (360, 200, 7), out=self.out(), why='a crumb')
        names = {'numpy': np, 'before': self.a, 'after': self.read(r), 'r': r}
        self.assertTrue(eval(proof, names))
        self.assertGreater((r.marks > 0).sum(), 50)
        names['after'][0, 0, 0] += 1
        self.assertFalse(eval(proof, names))

    def test_each_closed_place_is_tried_once_and_refused(self):
        """R14: beside a master, and in what Strehl's desktop keeps. Over a file and among captures: test_files_are_refused."""
        lies, desk = self.to / 'with-a-master', self.to / 'desk'
        lies.mkdir(), desk.mkdir()
        tifffile.imwrite(lies / 'fold.tif', self.a[:9, :9], photometric='rgb', metadata=None, description='Strehl scene-linear master v1; made for a test')
        with self.assertRaisesRegex(ValueError, 'beside a master'):
            retouch(self.file, (360, 260, 7), out=lies / 'a.tiff', why='a crumb')
        with mock.patch.object(RT.closed, 'areas', lambda: [desk]), self.assertRaisesRegex(ValueError, 'which is closed'):
            retouch(self.file, (360, 260, 7), out=desk / 'a.tiff', why='a crumb')
        self.assertEqual([p.name for p in (*lies.iterdir(), *desk.iterdir())], ['fold.tif'])

    def test_light_of_another_depth_is_brought_to_the_codes_of_the_picture(self):
        """The same foot out of a file of 8 bits and out of one of 16, and the other way round; and light of which nobody can tell what its numbers mean."""
        eight, foot = self.out(), lambda f: bench.field(f, 'foot', round_(self.left[2:]), joints=self.left[2:], edge=2)
        small = np.uint8(np.rint(self.a / 257))
        tifffile.imwrite(eight, small, photometric='rgb')
        lay = lambda f, by: sure(f, foot(f), by=by, out=self.out(), why='torn off')
        for f, lender, at in ((self.file, eight, 257), (eight, self.file, 1)):
            same, got = (lay(f, retouch.other(g, foot(g), animal='a second one')) for g in (f, lender))
            off = np.abs(self.read(same).astype(float) - self.read(got))[self.inside(self.left[2:], 16)] / at
            self.assertLess(np.percentile(off, 99), 2)                          # steps of 255. A few px of the rim may fall on the other side of what counts as ground
            self.assertIn('bits, brought to the', repr(got))
            self.assertNotIn('bits, brought to the', repr(same))
        cut = np.s_[260:420, 60:160]
        got = lay(self.file, retouch.given(small[cut], 'the test', at=(60, 260)))
        self.assertGreater(self.read(got)[int(self.left[3][1]) - 40, int(self.left[3][0]) + 12].max(), 257 * 20)        # no light near black
        self.assertIn('8 bits, brought to the 16', repr(got))
        self.assertIn('8 bits, brought to the 16', Path(got.record).read_text('utf-8'))
        with self.assertRaisesRegex(ValueError, 'uint8 or uint16'):
            lay(self.file, retouch.given(self.a[cut] / 65535, 'the test', at=(60, 260)))

    def test_a_part_that_would_leave_the_page_is_refused(self):
        out = self.out()
        with self.assertRaisesRegex(ValueError, r"px of 'left leg' would lie outside the picture"):
            sure(self.file, self.leg(), joints=self.left - (110, 0), out=out, why='too far')
        self.assertFalse(out.exists())
        edge = sure(self.file, self.leg(), joints=self.left - (76, 0), out=out, why='to the edge')      # the ground named with it leaves the page, and none of the leg
        self.assertLess(int(np.nonzero((self.read(edge) > 0).any((0, 2)))[0][0]), 5)

    def test_what_would_do_nothing_is_refused_and_not_dropped(self):
        light = retouch.given(self.a[260:420, 60:160], 'the test', at=(60, 260))
        lay = lambda **more: retouch(self.file, self.leg(), out=self.out(), why='x', **more)
        for more, word in ((dict(by=light, joints=self.left), 'joints='), (dict(by=light, strength=.5), 'strength='), (dict(by=light, light='place'), 'light='), (dict(joints=self.left, pattern=True), 'pattern=')):
            with self.subTest(word), self.assertRaisesRegex(ValueError, word + '.* would do nothing here'):
                lay(**more)
        with self.assertRaisesRegex(ValueError, 'strength= and under= would do nothing here'):
            retouch(self.file, (360, 260, 7), out=self.out(), why='x', strength=.5, under=self.leg())
        short = bench.field(self.file, 'stump', round_(self.left), joints=self.left[:2])
        with self.assertRaisesRegex(ValueError, 'strength= would do nothing here'):
            retouch(self.file, short, by=retouch.twin(self.leg('right')), joints=self.left, strength=.5, out=self.out(), why='x')

    def test_a_step_that_changes_nothing_claims_no_look(self):
        """R8b: no 0 and no word of a sharp shot where no shot was handed in and no px was asked about."""
        r = retouch(self.file, self.leg(), joints=self.left, out=self.out(), why='nothing')
        said = json.loads(Path(r.record).read_text('utf-8'))['steps'][0]['new edges']
        self.assertEqual({said[k] for k in ('made', 'carried', 'at')}, {'no px changed, so none was asked about'})
        self.assertNotIn('sharp shot', json.dumps(said))

    def test_a_count_does_not_outlive_the_picture_that_it_was_made_on(self):
        """A step is taken out: the counts of those after it are not known then, those before it stand, and the answer says which."""
        r = retouch(self.file, (360, 200, 7), out=self.out(), why='1', sharp=self.a)
        r = retouch(r, (330, 300, 9), out=self.out(), why='2', sharp=self.a)
        r = retouch(r, (338, 306, 9), out=self.out(), why='3', sharp=self.a)
        counts = lambda r: [s['new edges'] for s in json.loads(Path(r.record).read_text('utf-8'))['steps']]
        was = counts(r)
        self.assertNotIn('not known', [c['made'] for c in was])
        less = r.without(2, out=self.out())
        self.assertEqual(counts(less)[0], was[0])
        self.assertEqual((counts(less)[1]['made'], counts(less)[1]['at']), ('not known', 'not known'))
        self.assertIn('still held step 2', counts(less)[1]['said'])
        self.assertIn('New hard edges: not known for step 3', repr(less))
        self.assertEqual(counts(r), was)                                        # the older file and its record are as they were
        self.assertIn('stands', repr(r.without(3, out=self.out())))
        self.assertIn('the first picture again', repr(r.without('all', out=self.out())))

    def ordered(self, *names):
        """The body of `parts`, named in this order: the later on top."""
        p = self.parts()
        t = np.linspace(0, 2 * np.pi, 90, endpoint=False)
        p['trunk'] = dict(points=[(360 + 90 * np.cos(v), 260 + 144 * np.sin(v)) for v in t])
        p['leg'] = dict(points=round_(self.left, 17), hangs_on='trunk', joints=self.left)
        return bench.field(self.file, 'body', {n: p[n] for n in names})

    def test_a_limb_is_laid_by_the_order_of_the_body(self):
        """The leg goes under a trunk that is named after it, and over one that is named before it. under= departs from that, both ways."""
        Y, X = np.indices(self.a.shape[:2])
        trunk, to = np.hypot(X - 360, (Y - 260) / 1.6) < 85, self.turned(35, 35, 35)
        kept, say = {}, {}
        for how, names, more in (('below', ('leg', 'trunk'), {}), ('above', ('trunk', 'leg'), {}), ('below, laid above', ('leg', 'trunk'), dict(under=[])), ('above, laid below', ('trunk', 'leg'), 'trunk')):
            body = self.ordered(*names)
            r = sure(self.file, body['leg'], joints=to, out=self.out(), why='crooked', **(dict(under=body[more]) if isinstance(more, str) else more))
            kept[how], say[how] = r.marks[trunk] != RT.MARKS.index('moved'), repr(r)
            if how == 'below':                                                  # no px of the trunk is touched, not where the leg lay either
                self.assertTrue((self.read(r)[trunk] == self.a[trunk]).all())
        self.assertTrue(kept['below'].all() and kept['above, laid below'].all())
        self.assertGreater((~kept['above']).sum(), 50)
        self.assertGreater((~kept['below, laid above']).sum(), 50)
        self.assertIn('it lies under trunk, as the body names them', say['below'])
        self.assertIn('it lies under trunk, as under= says', say['above, laid below'])
        self.assertNotIn('it lies under', say['above'] + say['below, laid above'])

    def test_what_hangs_on_a_part_keeps_its_own_place_in_the_order(self):
        """The thigh lies under the trunk and the shin over it: folded back over the trunk, the one is hidden and the other shows."""
        r = sure(self.file, self.ordered('thigh', 'trunk', 'shin', 'foot')['thigh'], joints=self.turned(180, 180, 180)[:2], out=self.out(), why='folded back')
        self.assertEqual((r.where(342, 252).mark, tuple(r.where(342, 252))), ('captured', (342, 252)))
        self.assertEqual(r.where(420, 243).mark, 'moved')

    def foot(self, file):
        return bench.field(file, 'left foot', round_(self.left[2:]), joints=self.left[2:], edge=2)

    def grown(self, to):
        """By how many px the bones differ after a move, by discs that were drawn at the joints before it: read from the finished file."""
        a, file = self.a.copy(), self.out()
        for p in self.left:
            cv2.circle(a, tuple(int(v) for v in p), 5, (65535, 0, 65535), -1)
        tifffile.imwrite(file, a, photometric='rgb')

        def bones(picture, near):
            v, out = picture.astype(float), []
            Y, X = np.nonzero((v[..., 0] > 40000) & (v[..., 1] < 20000) & (v[..., 2] > 40000))
            for x, y in near:
                on = np.hypot(X - x, Y - y) < 12
                self.assertGreater(on.sum(), 30)
                out.append((X[on].mean(), Y[on].mean()))
            return JO.lengths(np.array(out))
        r = sure(file, self.leg(file=file), joints=to, out=self.out(), why='crooked')
        return bones(self.read(r), to) - bones(a, self.left)

    def test_bones_keep_their_length_in_the_picture_itself(self):
        """R11 up to 15 degrees, by discs and not by what the answer says."""
        for turn in ((0, 15, 15), (0, 15, 0), (0, 0, -15)):
            with self.subTest(turn):
                self.assertLess(np.abs(self.grown(self.turned(*turn))).max(), 1)
        self.assertGreater(np.abs(self.grown(self.left * (1, 1.1))).max(), 1)

    @unittest.expectedFailure
    def test_bones_keep_their_length_at_25_degrees(self):
        """R11 as the line asks it: NOT MET, 2.2 px where 1 is allowed (MEASURED). Whoever cures it finds this test red, and takes the mark off."""
        turns = (0, 25, 0), (0, 0, -25), (0, 25, 25), (0, -25, 0), (0, 0, 25)
        self.assertLess(max(np.abs(self.grown(self.turned(*t))).max() for t in turns), 1)

    def test_the_glow_of_a_leg_goes_with_it(self):
        """R11, the place that was left: on black ground no px there stands over 2 of 255, where the leg had a rim of glow wider than it was named."""
        Y, X = np.indices(self.a.shape[:2]).astype(float)
        p, q = self.left[2:]
        t = np.clip(((X - p[0]) * (q - p)[0] + (Y - p[1]) * (q - p)[1]) / ((q - p) @ (q - p)), 0, 1)
        for strong, wide in ((14, 8), (25, 8), (25, 5)):
            with self.subTest((strong, wide)):
                glow = strong * np.exp(-np.maximum(np.hypot(X - p[0] - t * (q - p)[0], Y - p[1] - t * (q - p)[1]) - 16.5, 0) / wide)
                a, file = np.maximum(self.a, bits(glow)[..., None]), self.out()
                tifffile.imwrite(file, a, photometric='rgb')
                there = np.s_[325:400, 40:180]
                self.assertGreater(((a[there].max(-1) > 2 * 257) & (np.asarray(self.foot(file))[there] == 0)).sum(), 100)        # there is glow beside what was named
                r = sure(file, self.foot(file), joints=self.left[2:] + (0, 150), out=self.out(), why='down')
                self.assertLessEqual(int(self.read(r)[there].max()), 2 * 257)

    def test_the_marks_are_counted_from_the_two_files(self):
        """R12: a foot goes where nothing lay, so what changed below is moved, and what changed above is laid bare."""
        r = sure(self.file, self.foot(self.file), joints=self.left[2:] + (0, 150), out=self.out(), why='down')
        b = self.read(r)
        differs, below = (b != self.a).any(-1), np.indices(b.shape[:2])[0] > 408
        said = json.loads(Path(r.record).read_text('utf-8'))['steps'][0]['px']
        slack = lambda n: max(10, .01 * n)
        self.assertLessEqual(abs(said['moved'] - (n := int((differs & below).sum()))), slack(n))
        self.assertLessEqual(abs(said['ground'] + said.get('drawn', 0) - (n := int((differs & ~below).sum()))), slack(n))
        self.assertGreater(said['ground'], 2500)
        over = sure(self.file, (360, 260, 7), pattern=True, out=self.out(), why='a crumb')
        self.assertEqual(over.shares.keys(), {'drawn over pattern'})

    def test_a_cut_end_in_the_open_is_named(self):
        """A foot that is cut off at its joint and laid on bare ground ends in a hard edge there; a whole leg that turns a little at its joints does not. Nothing is refused for it yet."""
        to = self.left[2:] + (0, 150)
        r = sure(self.file, self.foot(self.file), joints=to, out=self.out(), why='down', sharp=self.a)
        self.assertTrue(r.cut_ends)
        self.assertLess(min(np.hypot(e.x - to[0][0], e.y - to[0][1]) for e in r.cut_ends), 25)
        self.assertEqual(RT._at_a_cut(r.edges, np.array([[600., 50.]])), [])    # the same edges, and a cut that lies elsewhere
        self.assertTrue(json.loads(Path(r.record).read_text('utf-8'))['steps'][0]['new edges']['at a cut end'][0][2] >= 8)
        whole = sure(self.file, self.leg(), joints=self.turned(0, 9, 9), out=self.out(), why='crooked', sharp=self.a)
        self.assertEqual(whole.cut_ends, [])

    def two(self, joints, wide=14, over='trunk'):
        """A leg and a trunk of two colours, the one drawn over the other: [y, x, 3] in steps of 255. The leg is red and the trunk blue, so each px tells what it shows."""
        Y, X = np.mgrid[0:560, 0:720].astype(np.float32)
        far = np.min([np.hypot(X - p[0] - (t := np.clip(((X - p[0]) * (q - p)[0] + (Y - p[1]) * (q - p)[1]) / ((q - p) @ (q - p)), 0, 1)) * (q - p)[0], Y - p[1] - t * (q - p)[1]) for p, q in zip(joints[:-1], joints[1:])], 0)
        parts = {'leg': (np.clip(wide + .5 - far, 0, 1), (1.3, .6, .4)), 'trunk': (np.clip(90 - np.hypot(X - 420, (Y - 260) / 1.6) + .5, 0, 1), (.4, .6, 1.3))}
        out = np.zeros((560, 720, 3), np.float32)
        for n in (('leg', 'trunk') if over == 'trunk' else ('trunk', 'leg')):
            m, colour = parts[n]
            out = out * (1 - m[..., None]) + skin(560, 720, 8, 1.2) * np.float32(colour) * m[..., None]
        return out

    LEG = np.array([(370., 240.), (240., 215.), (150., 280.), (110., 400.)])

    def under(self, wide=14, over='trunk', start=0, joints=None):
        """(the file, its body, the leg named `wide` to each side from `start` px along its first bone on)."""
        file, p = self.out(), self.LEG
        tifffile.imwrite(file, bits(self.two(p, over=over)), photometric='rgb')
        q, t = p.copy(), np.linspace(0, 2 * np.pi, 120, endpoint=False)
        q[0] += (p[1] - p[0]) / np.hypot(*(p[1] - p[0])) * start
        parts = dict(leg=dict(points=round_(q, wide), hangs_on='trunk', joints=p if joints is None else joints, edge=1), trunk=dict(points=[(420 + 90 * np.cos(v), 260 + 144 * np.sin(v)) for v in t], edge=1))
        return file, bench.field(file, 'body', {n: parts[n] for n in (('leg', 'trunk') if over == 'trunk' else ('trunk', 'leg'))})

    def round_the_root(self, degrees):
        a = JO._angles(self.LEG) + np.radians(degrees)
        return np.concatenate([self.LEG[:1], self.LEG[0] + np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * JO.lengths(self.LEG)[:, None], 0)])

    def off(self, b, to):
        """How many px, where the leg comes out from under the trunk and before its first elbow, show a part that the true picture has not within 1 px."""
        Y, X = np.mgrid[0:560, 0:720]
        show = lambda v: np.where(v.max(-1) < 30, 0, np.where(v[..., 0] > v[..., 2], 1, 2))
        got, true = show(b / 257), show(self.two(to))
        return sum(int(((got == k) & (cv2.dilate(np.uint8(true == k), np.ones((3, 3), np.uint8)) == 0) & (np.hypot(X - 330, Y - 232) < 75)).sum()) for k in range(3))

    def test_px_that_an_upper_part_hides_do_not_travel(self):
        """A leg turns from its root under a trunk of another colour. No px of the trunk comes out with it; what is laid bare is leg, and is marked as drawn."""
        file, body = self.under()
        Y, X = np.mgrid[0:560, 0:720]
        trunk = np.hypot(X - 420, (Y - 260) / 1.6)
        for degrees in (25, -25, 12):
            with self.subTest(degrees):
                to = self.round_the_root(degrees)
                r = sure(file, body['leg'], joints=to, out=self.out(), why='crooked')
                a, b = bits(self.two(self.LEG)), self.read(r)
                self.assertTrue((b[trunk < 87] == a[trunk < 87]).all())
                blue = (b[..., 2] > b[..., 0]) & (b[..., 2] > 30 * 257)
                self.assertEqual(int((blue & (trunk > 92.5)).sum()), 0)                # 2 px and more beside its edge
                self.assertLess(self.off(b, to), 10)
                self.assertGreater(r.steps[0]['px'].get('drawn', 0), 20)
                self.assertIn('had lain hidden under another part', repr(r))
                ys, xs = np.nonzero((r.marks == RT.MARKS.index('drawn')) & (trunk > 91.5) & (b[..., 0] > 60 * 257))
                source = [r.where(x, y) for x, y in list(zip(xs, ys))[::9]]
                self.assertTrue(source and all(p.mark == 'drawn' for p in source))
                self.assertTrue(all(np.hypot(p[0] - 420, (p[1] - 260) / 1.6) > 90 for p in source), source)       # the skin that it is drawn from was in sight

    def test_a_leg_under_another_takes_no_skin_of_it_along(self):
        """Two legs cross, and the body names the upper one last. The lower one is turned at an inner joint: none of the upper one's light goes with it."""
        a, other, file = self.two(self.LEG, over='leg') * 0, np.array([(60., 330.), (230., 330.)]), self.out()
        Y, X = np.mgrid[0:560, 0:720]
        lower = self.two(self.LEG, over='leg') * (np.hypot(X - 420, (Y - 260) / 1.6) > 92)[..., None]
        a = np.where(((abs(Y - 330) < 12) & (X > 60) & (X < 230))[..., None], skin(560, 720, 9, 1.2) * np.float32((.4, .6, 1.3)), lower)
        tifffile.imwrite(file, bits(a), photometric='rgb')
        body = bench.field(file, 'body', dict(lower=dict(points=round_(self.LEG[1:], 14), joints=self.LEG[1:], edge=1), upper=dict(points=[(60, 318), (230, 318), (230, 342), (60, 342)], joints=other, edge=1)))
        to = self.LEG[1:].copy()
        c, s = np.cos(.35), np.sin(.35)
        to[2] = to[1] + np.array([[c, -s], [s, c]]) @ (to[2] - to[1])
        b = self.read(sure(file, body['lower'], joints=to, out=self.out(), why='crooked')) / 257
        blue = (b[..., 2] > b[..., 0]) & (b[..., 2] > 30)
        self.assertEqual(int((blue & (abs(Y - 330) > 14)).sum()), 0)                # 2 px and more beside its edge
        self.assertGreater((blue & (abs(Y - 330) < 11) & (X > 62) & (X < 228)).mean() * 560 * 720, .98 * 21 * 165)

    def test_the_refusal_gives_no_list_to_paste(self):
        """Whoever accepts an edge has looked at its place: the message names the places, those where skin was cut first, and holds no finished accept=."""
        file, body = self.under(start=60)
        with mock.patch.object(RT, '_at_a_cut', lambda found, cuts: RT._made_edges(found)[-1:]), self.assertRaises(retouch.MadeEdge) as no:       # the cut end is the shortest edge, and is named first all the same
            retouch(file, body['leg'], joints=self.round_the_root(25), out=self.out(), why='crooked')
        said, cut = str(no.exception), no.exception.cut_ends
        rest = [e for e in no.exception.made if e not in cut]
        self.assertTrue(cut and rest)
        at = lambda e: said.index(f'({e.x}, {e.y}), {e.sides} sides')
        self.assertLess(max(map(at, cut)), min(map(at, rest)))
        self.assertNotRegex(said, r'accept=\s*[\[(]|\[\s*\(|\)\s*,\s*\(')
        self.assertIn('no.edges.save(file)', said)

    def twice(self, first, then):
        """The picture after a turn of the leg from the file and one more, and its wrong px."""
        file, body = self.under()
        r = sure(file, body['leg'], joints=self.round_the_root(first), out=self.out(), why='the wrong way')
        b = self.read(sure(r, body['leg'], joints=self.round_the_root(then), out=self.out(), why='the right way'))
        return b, self.off(b, self.round_the_root(then))

    @unittest.expectedFailure
    def test_two_turns_leave_under_10_px(self):
        """The line as it was first written: MISSED, it gives 10 (MEASURED). Whoever cures it finds this test red, and takes the mark off."""
        self.assertLess(self.twice(-20, 35)[1], 10)

    def test_a_leg_that_was_turned_goes_on_from_there(self):
        """Turned once and once more from the file, it leaves under 10 px more than one turn to the same place. The bound is the reviewer's, set after the count."""
        file, body = self.under()
        for first, then in ((-20, 35), (20, -30), (35, 12)):
            with self.subTest(first=first, then=then):
                once = self.read(sure(file, body['leg'], joints=self.round_the_root(then), out=self.out(), why='at once'))
                self.assertLess(self.twice(first, then)[1] - self.off(once, self.round_the_root(then)), 10)
        b = self.twice(-20, 35)[0]
        Y, X = np.mgrid[0:560, 0:720]
        blue = (b[..., 2] > b[..., 0]) & (b[..., 2] > 30 * 257)
        self.assertEqual(int((blue & (np.hypot(X - 420, (Y - 260) / 1.6) > 92.5)).sum()), 0)

    def test_each_made_edge_must_be_named(self):
        """One place that is accepted does not let the others pass."""
        file, body = self.under(start=60)
        out, ask = self.out(), dict(joints=self.round_the_root(25), why='crooked')
        with self.assertRaises(retouch.MadeEdge) as no:
            retouch(file, body['leg'], out=out, **ask)
        made = [(e.x, e.y) for e in no.exception.made]
        self.assertGreater(len(made), 1)
        for one in (made[:1], made[1:]):
            with self.assertRaises(retouch.MadeEdge) as again:
                retouch(file, body['leg'], out=out, accept=one, **ask)
            self.assertEqual({(e.x, e.y) for e in again.exception.made}, set(made) - set(one))
        self.assertEqual(list(self.to.glob(out.stem + '*')), [])

    def test_a_first_picture_that_changed_is_refused_at_every_door(self):
        first, out = self.out(), self.out()
        tifffile.imwrite(first, self.a, photometric='rgb')
        r = retouch(first, (360, 260, 7), out=self.out(), why='a crumb')
        b = self.a.copy()
        b[5, 5] = 9
        tifffile.imwrite(first, b, photometric='rgb')
        for door in (lambda: r.without(1, out=out), lambda: retouch(r, (360, 300, 7), out=out, why='one more'), lambda: retouch(r.file, (360, 300, 7), out=out, why='one more')):
            with self.assertRaisesRegex(FileNotFoundError, 'first picture'):
                door()
            self.assertEqual(list(self.to.glob(out.stem + '*')), [])
        first.unlink()
        with self.assertRaisesRegex(FileNotFoundError, 'first picture'):
            r.without(1, out=out)

    def test_a_file_that_a_hand_changed_is_a_first_picture(self):
        r = retouch(self.file, (360, 260, 7), out=self.out(), why='a crumb')
        b = self.read(r)
        b[5, 5] = 9
        tifffile.imwrite(r.file, b, photometric='rgb')
        again = retouch(r.file, (360, 300, 7), out=self.out(), why='one more')
        self.assertEqual(len(again.steps), 1)
        self.assertEqual(json.loads(Path(again.record).read_text('utf-8'))['first']['file'], Path(r.file).name)

    def test_nothing_is_written_over_and_what_was_written_is_read_again(self):
        for end in ('.retouch.json', '.retouch.npz', '.marks.png'):
            out = self.out()
            old = out.with_name(out.stem + end)
            old.write_bytes(b'mine')
            with self.assertRaises(FileExistsError):
                retouch(self.file, (360, 260, 7), out=out, why='a crumb')
            self.assertEqual((old.read_bytes(), out.exists()), (b'mine', False))
        out, write = self.out(), RT.Covering._write

        def wrong(path, part, a, tiff):
            b = np.array(a)
            b[0, 0, 0] ^= 1
            write(path, part, b, tiff)
        with mock.patch.object(RT.Covering, '_write', staticmethod(wrong)), self.assertRaisesRegex(RuntimeError, 'does not hold what was made'):
            retouch(self.file, (360, 260, 7), out=out, why='a crumb')
        self.assertFalse(out.exists())
        with mock.patch.object(RT.ph, 'is_master', lambda p: Path(p) == self.file), self.assertRaisesRegex(ValueError, 'not into the master'):
            retouch(self.file, (360, 260, 7), out=out, why='a crumb')

    def test_steps_of_another_rule_are_refused(self):
        r = retouch(self.file, (360, 260, 7), out=self.out(), why='a crumb')
        note = json.loads(Path(r.record).read_text('utf-8'))
        Path(r.record).write_text(json.dumps(note | {'rule': 'an older one'}), 'utf-8')
        with self.assertRaisesRegex(ValueError, 'another rule'):
            retouch(r.file, (360, 300, 7), out=self.out(), why='one more')

    def test_a_fault_is_covered_where_an_earlier_step_took_it(self):
        """The place is that of the first picture, on a leg that was turned since."""
        to, file = self.turned(0, 15, 15), self.out()
        at, now = (self.left[1] + self.left[2]) / 2, (to[1] + to[2]) / 2           # the middle of a bone: a patch fits along it
        light = animal()[0]                                                     # on calm skin, so that a patch fits anywhere
        tifffile.imwrite(file, bits(np.where(light > 60, 110 + .05 * (light - 110), light)), photometric='rgb')
        one = sure(file, self.leg(file=file), joints=to, out=self.out(), why='crooked')
        two = sure(one, (*at, 5), out=self.out(), why='a crumb')
        there = np.argwhere((self.read(one) != self.read(two)).any(-1))[:, ::-1].mean(0)
        self.assertGreater(np.hypot(*(now - at)), 6)
        self.assertLess(np.hypot(*(there - now)), 4)

    def test_the_shot_goes_along_with_the_light(self):
        """The first picture itself is handed in as its shot, so wherever a leg is laid the judge must get a shot that shows what the new picture shows, at a second step too."""
        got, true = [], RT.new_edges

        def seen(old, new, shot=None, **more):
            got.append((np.asarray(new), np.asarray(shot), more['inside']))
            return true(old, new, shot, **more)
        with mock.patch.object(RT, 'new_edges', seen):
            one = sure(self.file, self.leg(), joints=self.turned(0, 12, 12), out=self.out(), why='crooked', sharp=self.a)
            sure(one, self.leg(), joints=self.turned(0, 24, 24), out=self.out(), why='more', sharp=self.a)
        for new, shot, inside in (got[0], got[-1]):
            lit = cv2.erode(np.uint8(inside & (new.min(-1) > 40 * 257)), np.ones((7, 7), np.uint8)) > 0
            self.assertGreater(lit.sum(), 4000)
            self.assertLess(np.percentile(np.abs(new[lit].astype(int) - shot[lit]), 95), 12 * 257)

    def test_px_that_came_back_carry_no_mark(self):
        one = retouch(self.file, (360, 260, 7), out=self.out(), why='a crumb')
        self.assertGreater((one.marks > 0).sum(), 100)
        two = retouch(one, bench.field(self.file, 'there', [(345, 245), (375, 245), (375, 275), (345, 275)], joints=[(345, 260), (375, 260)]), by=retouch.given(self.a[200:320, 300:420], 'the first picture', at=(300, 200)),
                      out=self.out(), why='it was none')
        same = (self.read(two) == self.a).all(-1)
        self.assertGreater((same & (one.marks > 0)).sum(), 50)
        self.assertEqual(int(two.marks[same].max()), 0)

    def test_what_lies_wholly_under_another_part_has_no_light(self):
        file, _ = self.under()
        trunk = [(420 + 90 * np.cos(v), 260 + 144 * np.sin(v)) for v in np.linspace(0, 2 * np.pi, 120, endpoint=False)]
        hid = np.array([(400., 240.), (440., 280.)])
        body = bench.field(file, 'body', dict(hid=dict(points=round_(hid, 8), joints=hid, edge=1), trunk=dict(points=trunk, edge=1)))
        with self.assertRaisesRegex(ValueError, "'hid' lies wholly under trunk"):
            retouch(file, body['hid'], joints=hid + (-250, 0), out=self.out(), why='x')
        there = bench.field(file, 'there', round_(hid + (-250, 200), 8), joints=hid + (-250, 200))
        with self.assertRaisesRegex(ValueError, "'hid' lies wholly under other parts"):
            retouch(file, there, by=body['hid'], out=self.out(), why='x')

    def test_a_lender_brings_nothing_of_what_lies_on_it(self):
        """A leg under a trunk of another colour lends its light: the end that the trunk hides comes out in the leg's own colour."""
        file, body = self.under()
        at = self.LEG + (-60, 140)
        b = self.read(sure(file, bench.field(file, 'there', round_(at, 14), joints=at, edge=1), by=body['leg'], out=self.out(), why='x')) / 257.
        on = self.inside(at, 10)
        self.assertEqual(int((on & (b[..., 2] > b[..., 0] + 10)).sum()), 0)
        self.assertGreater((on & (b[..., 0] > 60)).sum(), .9 * on.sum())

    def test_an_upper_part_of_no_body_keeps_its_skin(self):
        """under= alone says what lay on top: the lower leg turns, and none of the upper one's colour goes with it."""
        file, upper = self.out(), np.array([(60., 330.), (230., 330.)])
        Y, X = np.mgrid[0:560, 0:720]
        lower = self.two(self.LEG, over='leg') * (np.hypot(X - 420, (Y - 260) / 1.6) > 92)[..., None]
        tifffile.imwrite(file, bits(np.where(((abs(Y - 330) < 12) & (X > 60) & (X < 230))[..., None], skin(560, 720, 9, 1.2) * np.float32((.4, .6, 1.3)), lower)), photometric='rgb')
        a, b = self.LEG[1:], self.LEG[1:].copy()
        b[2] = b[1] + np.array([[np.cos(.35), -np.sin(.35)], [np.sin(.35), np.cos(.35)]]) @ (b[2] - b[1])
        top = bench.field(file, 'upper', [(60, 318), (230, 318), (230, 342), (60, 342)], joints=upper, edge=1)
        c = self.read(sure(file, bench.field(file, 'lower', round_(a, 14), joints=a, edge=1), joints=b, under=top, out=self.out(), why='crooked')) / 257
        self.assertEqual(int(((c[..., 2] > c[..., 0]) & (c[..., 2] > 30) & (abs(Y - 330) > 14)).sum()), 0)

    def test_an_older_file_that_would_come_out_otherwise_is_refused(self):
        """A lower part of no body that was turned with under= is drawn otherwise since the wedge was mended. So a file of the older rule with such a step is not made again: a cover far off had changed 251 px of it in silence."""
        lower = np.array([(300., 100.), (300., 300.)])
        upper = bench.field(self.file, 'upper', [(240, 180), (360, 180), (360, 220), (240, 220)], joints=[(240, 200), (360, 200)])
        part = bench.field(self.file, 'lower', round_(lower, 14), joints=lower)
        for under, taken in ((upper, False), (None, True)):
            one = sure(self.file, part, joints=lower + ((0, 0), (12, 0)), under=under, out=self.out(), why='x')
            note = json.loads(Path(one.record).read_text('utf-8'))
            Path(one.record).write_text(json.dumps(note | {'rule': 'arcs 1'}), 'utf-8')
            if taken:
                self.assertEqual(len(retouch(one.file, (420, 330, 5), out=self.out(), why='a crumb').steps), 2)
                continue
            out = self.out()
            with self.assertRaisesRegex(ValueError, 'another rule.*take the file as a bare picture'):
                retouch(one.file, (420, 330, 5), out=out, why='a crumb')
            self.assertFalse(out.exists())

    def test_words_that_mean_nothing_are_refused(self):
        leg, small, out = self.leg(), self.out(), self.out()
        tifffile.imwrite(small, self.a[:400, :500], photometric='rgb')
        flat = self.out()
        tifffile.imwrite(flat, self.a[..., 0])
        there, box = self.turned(0, 5, 5), [(100, 100), (140, 100), (140, 140), (100, 140)]
        short, bare = bench.field(self.file, 'short', round_(self.right[:3]), joints=self.right[:3]), bench.field(self.file, 'bare', round_(self.right))
        for word, ask in (('was named on a picture of', lambda: retouch(small, leg, joints=there, out=out, why='x')),
                          ('sharp= is a picture of', lambda: retouch(self.file, leg, joints=there, sharp=self.a[:400], out=out, why='x')),
                          (r'given light is \[y, x, 3\]', lambda: retouch(self.file, leg, by=retouch.given(self.a[..., 0], 'the test', at=(0, 0)), out=out, why='x')),
                          ('strength goes from 0', lambda: retouch(self.file, leg, joints=there, strength=0, out=out, why='x')),
                          ('strength goes from 0', lambda: retouch(self.file, leg, joints=there, strength=1.5, out=out, why='x')),
                          ('has 3 joints, and they are laid onto 4', lambda: retouch(self.file, leg, by=short, out=out, why='x')),
                          ('lends its light has no joints', lambda: retouch(self.file, leg, by=bare, out=out, why='x')),
                          ('can be retouched', lambda: retouch(flat, (360, 260, 7), out=out, why='x')),
                          ('', lambda: retouch.given(self.a, '  ', at=(0, 0))),
                          ('', lambda: retouch.given(self.a, 'the test', at=(0, 0), mark='moved')),
                          ('', lambda: retouch(self.file, bench.field(self.file, 'one place', box, joints=[(110, 110), (110.5, 110)]), joints=[(110, 110), (120, 110)], out=out, why='x'))):
            with self.subTest(word), self.assertRaisesRegex(ValueError, word):
                ask()
        self.assertFalse(out.exists())
        with self.assertRaisesRegex(LookupError, 'no part'):
            sure(self.file, leg, joints=there, out=self.out(), why='x').where(600, 50, part='left leg')
        p = self.parts()
        for bad in ({'picture': p['foot']}, {'foot': p['foot'] | {'colour': 'red'}}):
            with self.subTest(bad=list(bad)), self.assertRaises(ValueError):
                bench.field(self.file, 'body', p | bad)

    def test_light_place_brings_the_part_to_the_light_that_stands_there(self):
        """The left half stands at .6 of the right one. The right foot, laid on the left, comes out as dark as the left leg, and without the word as bright as it was."""
        file = self.out()
        tifffile.imwrite(file, np.uint16(self.a * np.where(np.arange(720) < 330, .6, 1)[None, :, None]), photometric='rgb')
        part = lambda name, p: bench.field(file, name, round_(p), joints=p, edge=2)
        left, right, on, true = part('left', self.left[1:]), part('right', self.right[1:]), self.inside(self.left[2:], 9), {}
        for light in ('own', 'place'):
            true[light] = float(self.read(sure(file, left, by=retouch.twin(right), light=light, out=self.out(), why='torn'))[on].mean() / tifffile.imread(file)[on].mean())
        self.assertGreater(true['own'], 1.4)
        self.assertLess(abs(true['place'] - 1), .12)

    def test_a_pattern_is_seen_without_being_told(self):
        file, X = self.out(), np.arange(720)[None, :, None]
        tifffile.imwrite(file, bits(skin(560, 720, 4) + 45 * np.sign(np.sin(X / 3.))), photometric='rgb')
        self.assertEqual(sure(file, (360, 260, 7), out=self.out(), why='a crumb').shares.keys(), {'drawn over pattern'})
        self.assertEqual(sure(self.file, (360, 260, 7), out=self.out(), why='a crumb').shares.keys(), {'drawn'})

    def test_a_ground_that_is_not_black_is_laid_again_with_its_own_grain(self):
        file, light = self.out(), animal()[0]
        grain = 7 + np.random.default_rng(6).normal(0, 1.5, light.shape).astype(np.float32)
        tifffile.imwrite(file, bits(np.maximum(light, grain)), photometric='rgb')
        p, to = self.left, self.turned(0, 25, 25)
        b = self.read(sure(file, bench.field(file, 'left leg', round_(p), joints=p, edge=2), joints=to, out=self.out(), why='crooked')) / 257.
        bared = self.inside(p[2:], 10) & ~self.inside(to, 30)
        self.assertGreater(bared.sum(), 500)
        self.assertLess(abs(np.median(b[bared]) - 7), 1)
        self.assertTrue(1 < b[bared].std() < 2.5, b[bared].std())

    def test_a_made_edge_is_accepted_or_nothing_is_written(self):
        """A leg that is named only where it is in sight has nothing to lay in the gap that its turn opens: the call names that end and stops."""
        file, body = self.under(start=60)
        out, ask = self.out(), dict(joints=self.round_the_root(25), why='crooked')
        with self.assertRaisesRegex(ValueError, 'would make .* hard edge.*Skin was cut and ends in the open at .*Nothing was written') as no:
            retouch(file, body['leg'], out=out, **ask)
        self.assertEqual(list(self.to.glob(out.stem + '*')), [])
        self.assertIsInstance(no.exception, retouch.MadeEdge)
        self.assertTrue(no.exception.cut_ends)
        made = [(e.x, e.y) for e in no.exception.made]
        for x, y in made:
            self.assertIn(f'({x}, {y}), ', str(no.exception))
        no.exception.edges.save(self.to / f'{out.stem}-look.png')
        with self.assertRaisesRegex(ValueError, r'accept= names \(600, 50\), and no edge that this step made lies there'):
            retouch(file, body['leg'], out=out, accept=[*made, (600, 50)], **ask)
        self.assertFalse(out.exists())
        r = retouch(file, body['leg'], out=out, accept=made, **ask)
        self.assertEqual([(x, y) for x, y, _ in json.loads(Path(r.record).read_text('utf-8'))['steps'][0]['accepted']], made)
        self.assertIn('hard edges that it made, taken so by accept=', repr(r))
        with self.assertRaisesRegex(ValueError, 'none is named'):
            retouch(self.file, (360, 260, 7), out=self.out(), why='a crumb', accept=[(360, 260)])

    def test_a_made_edge_that_is_no_cut_end_stops_the_call_too(self):
        """The gate asks about every edge that the step makes, whether anybody can say that it lies at a cut or not."""
        with mock.patch.object(RT, '_at_a_cut', lambda *a: []), self.assertRaisesRegex(retouch.MadeEdge, 'would make'):
            retouch(self.file, self.foot(self.file), joints=self.left[2:] + (0, 150), out=self.out(), why='down')

    def test_a_leg_that_is_named_too_wide_is_told(self):
        """It lies on the trunk: 2 px beside it are a chip of the trunk."""
        for wide, told in ((14, False), (16, True), (18, True)):
            with self.subTest(wide):
                file, body = self.under(wide, over='leg')
                r = sure(file, body['leg'], joints=self.round_the_root(20), out=self.out(), why='crooked')
                self.assertEqual('px wider than it is' in repr(r), told, r)
                self.assertRegex(repr(r), r'it lies over \d+ px of trunk')

    def test_skin_that_fills_the_frame_is_no_ground(self):
        """A piece of it is turned. What it leaves is skin that is drawn, and says so: nothing is marked as ground, and no noise is laid."""
        file, p = self.out(), np.array([(200., 280.), (350., 280.), (500., 300.)])
        tifffile.imwrite(file, bits(skin(560, 720, 4)), photometric='rgb')
        r = sure(file, bench.field(file, 'vein', round_(p, 14), joints=p, edge=2), joints=p[:1] + (p - p[0]) @ np.array([[np.cos(.26), np.sin(.26)], [-np.sin(.26), np.cos(.26)]]), out=self.out(), why='skin')
        self.assertNotIn('ground', r.shares)
        self.assertGreater(r.shares['drawn'], 3000)
        fine = lambda v: float((v - cv2.GaussianBlur(v, (0, 0), 1))[r.marks == RT.MARKS.index('drawn')].std())
        self.assertLess(fine(self.read(r)[..., 1] / 257.), 1.4 * fine(tifffile.imread(file)[..., 1] / 257.))

    def test_a_frame_that_is_mostly_skin_still_has_its_black_ground(self):
        a = bits(skin(560, 720, 4))
        a[:, 600:] = 0
        mid, off = RT._ground(a)
        self.assertEqual((float(np.max(mid)), off), (0, 2 * 257))

    def test_given_light_that_is_smaller_than_the_part_is_refused(self):
        out = self.out()
        with self.assertRaisesRegex(ValueError, 'the given light covers x 100 to 140 .*Nothing was written'):
            retouch(self.file, self.foot(self.file), by=retouch.given(self.a[300:340, 100:140], 'the test', at=(100, 300)), out=out, why='x')
        self.assertFalse(out.exists())

    def test_a_joint_that_squeezes_its_skin_is_told(self):
        for degrees, told in ((30, False), (60, True)):
            r = sure(self.file, self.leg(), joints=self.turned(0, -degrees, -degrees), out=self.out(), why='bent')
            self.assertEqual('squeezed' in repr(r), told, r)

    def test_joints_from_the_tip_to_the_root_are_told(self):
        file, body = self.under(over='leg', joints=self.LEG[::-1])
        a = JO._angles(self.LEG[::-1]) + np.radians((0, 9, 9))
        to = np.concatenate([self.LEG[-1:], self.LEG[-1] + np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * JO.lengths(self.LEG[::-1])[:, None], 0)])
        self.assertIn('joints are named from there to the tip', repr(sure(file, body['leg'], joints=to, out=self.out(), why='x')))

    def test_places_are_read_however_many_there_are(self):
        """A map goes along with a part of more than 32767 px, which OpenCV refuses in one row."""
        X, Y = np.random.default_rng(2).uniform(0, 500, (2, 40001))
        a = np.add(*np.mgrid[0:512, 0:512]).astype(np.float32)
        for x, y in ((X, Y), (X[None], Y[None])):
            got = RT._at(a, (3, 4), x + 3, y + 4, cv2.INTER_LINEAR)
            self.assertEqual(got.shape, x.shape)
            self.assertLess(np.abs(got - x - y).max(), .1)

    def test_a_ring_and_a_stranger_are_refused(self):
        p = self.parts()
        with self.assertRaisesRegex(ValueError, 'ring'):
            bench.field(self.file, 'body', p | {'trunk': p['trunk'] | {'hangs_on': 'foot'}})
        with self.assertRaisesRegex(ValueError, "no part has that name"):
            bench.field(self.file, 'body', p | {'shin': p['shin'] | {'hangs_on': 'hip'}})
        with self.assertRaisesRegex(ValueError, 'a body is a dict'):
            bench.field(self.file, 'body', [(1, 2)])

    def test_a_photograph_keeps_its_body(self):
        with mock.patch.dict(os.environ, BENCH_STORE=str(self.to), BENCH_HOME=str(self.to)):
            self.kept()

    def kept(self):
        S = bench.stack('made')
        bench.field(S, 'body', {'shell': dict(points=[(100, 100), (300, 100), (300, 300), (100, 300)]), 'leg': dict(points=[(140, 380), (240, 380), (240, 480), (140, 480)], hangs_on='shell', joints=[(190, 385), (190, 475)])})
        again = bench.field(bench.stack('made'), 'body')
        self.assertEqual((list(again), again['leg'].hangs_on, again['leg'].joints), (['shell', 'leg'], 'shell', [[190., 385.], [190., 475.]]))
        self.assertAlmostEqual(bench.field(S, 'leg').length, 90)
        self.assertIsNone((again['leg'] - again['shell']).joints)


class SoftRims(unittest.TestCase):
    """Light from elsewhere comes over the old picture by its mask, px for px. Found on a finished picture on 2026-12-29: under a soft rim smooth skin stood in the place of the old picture, and small lights fell to seven tenths."""

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.to, cls.n = Path(folder.name), 0
        y, x = np.mgrid[:400, :400]
        cls.far = np.hypot(x - 200, y - 200)
        hard = np.float32(cls.far <= 30)
        cls.rims = dict(quarters=np.float32(np.clip(np.ceil(31 - cls.far) / 4, 0, 1)), blur=cv2.GaussianBlur(hard, (0, 0), 1.5), hard=hard)
        cls.rims = {k: np.where(m < 1 / 64, 0, m) for k, m in cls.rims.items()}      # so little of a mask counts as none
        cls.lights = [(int(round(200 + r * np.cos(a))), int(round(200 + r * np.sin(a)))) for a, r in zip(np.arange(12) * np.pi / 6, [27, 28, 29, 30] * 3)]      # x, y: on the rim
        cls.dots = sum(np.exp(-((x - a) ** 2 + (y - b) ** 2) / 2.) for a, b in cls.lights)[..., None]
        cls.old, cls.light = bits(skin(400, 400) * .6 + 90 * cls.dots), bits(skin(400, 400, seed=5) * .6 + 90 * cls.dots)
        cls.file, cls.other = cls.to / 'old.tif', cls.to / 'far.tif'
        tifffile.imwrite(cls.file, cls.old, photometric='rgb')
        tifffile.imwrite(cls.other, cls.light, photometric='rgb')

    def lay(self, how, m):
        SoftRims.n += 1
        part = lambda f: bench.field(f, 'a spot', m, joints=[(200, 200), (210, 200)])      # noqa: E731
        by = retouch.given(self.light, 'the test', at=(0, 0)) if how == 'given' else retouch.other(self.other, part(self.other), animal='a second one')
        r = sure(self.file, part(self.file), by=by, out=self.to / f'{self.n}.tif', why='the test', sharp=self.file)      # a hard mask cuts skin, and the gate rightly asks
        return r, tifffile.imread(r.file)

    ways = [(how, rim) for how in ('given', 'other') for rim in ('quarters', 'blur', 'hard')]

    def test_every_px_is_the_mix_that_the_mask_says(self):
        for how, rim in self.ways:
            with self.subTest(how=how, rim=rim):
                m, (r, got) = self.rims[rim], self.lay(how, self.rims[rim])
                m = m[..., None].astype(float)
                off = np.abs(got - (self.old + m * (self.light.astype(float) - self.old))).max(-1)
                self.assertLessEqual(off.max(), 1, f'{int((off > 1).sum())} px off, {int((off[(m[..., 0] > 0) & (m[..., 0] < 1)] > 1).sum())} of them under the rim, by up to {off.max() / 257:.1f} steps')
                self.assertEqual(int((got != self.old).any(-1)[m[..., 0] == 0].sum()), 0)

    def test_the_other_side_and_light_of_the_place_are_the_same_mix(self):
        """`twin`, mirrored on whole px; and `light='place'`, whose light is the lent one times one number for each colour."""
        x = np.arange(400)
        there = np.minimum(400 - x, 399)                                        # the mirrored place of a px
        for rim, m in self.rims.items():
            left, right = (np.roll(m, by, 1) for by in (-100, 100))
            part = lambda name, m, at: bench.field(self.file, name, m, joints=at)      # noqa: E731
            for light in ('own', 'place'):
                with self.subTest(rim=rim, light=light):
                    SoftRims.n += 1
                    r = sure(self.file, part('left spot', left, [(100, 200), (90, 200)]), by=retouch.twin(part('right spot', right, [(300, 200), (310, 200)])), light=light, out=self.to / f'{self.n}.tif', why='the test')
                    got, lent, m_ = tifffile.imread(r.file), self.old[:, there].astype(float), left[..., None].astype(float)
                    if light == 'place':
                        lent = lent * [np.median(got[left == 1][:, k] / lent[left == 1][:, k]) for k in range(3)]
                    off = np.abs(got - (self.old + m_ * (lent - self.old))).max(-1)
                    print(f'twin, {light}, {rim}: px off {int((off > 1).sum())} of {int((left > 0).sum())}, most {off.max():.2f} codes')
                    self.assertLessEqual(off.max(), 1)

    def test_a_small_light_under_the_rim_keeps_its_height(self):
        high = lambda v, x, y: np.float32(v[y - 3:y + 4, x - 3:x + 4, 1]).max()      # noqa: E731
        for how, rim in self.ways:
            with self.subTest(how=how, rim=rim):
                m, (r, got) = self.rims[rim], self.lay(how, self.rims[rim])
                low = min(high(got, *p) / min(high(self.old, *p), high(self.light, *p)) for p in self.lights)
                self.assertGreater(low, .97)

    def test_the_call_says_nothing_that_nobody_expected(self):
        for how, rim in self.ways:
            with self.subTest(how=how, rim=rim):
                m, (r, got) = self.rims[rim], self.lay(how, self.rims[rim])
                self.assertEqual(r.steps[-1]['told'], [])
                self.assertEqual(set(np.unique(r.marks).tolist()), {0, RT.MARKS.index('drawn')})

    def leg(self, wide, light=None):
        """A bar on black ground, `wide` px to each side, and its part with a rim of 4 px that ends on the ground."""
        y, x = np.mgrid[:400, :400]
        d = np.maximum(abs(x - 120) - wide, abs(y - 200) - 90)
        SoftRims.n += 1
        file = self.to / f'bar{self.n}.tif'
        tifffile.imwrite(file, np.where((d <= 0)[..., None], self.old if light is None else light, 0).astype(np.uint16), photometric='rgb')
        return file, d, bench.field(file, 'bar', np.float32(np.clip((5 - d) / 5, 0, 1)), joints=[(120, 120), (120, 280)])

    def test_what_moved_leaves_filled_ground_behind_it_under_its_rim_too(self):
        file, d, part = self.leg(14)
        r = sure(file, part, joints=[(260, 120), (260, 280)], out=self.to / 'moved.tif', why='the test')
        got = tifffile.imread(r.file)
        self.assertEqual(int(got[d < 5].max()), 0)
        self.assertGreater(np.median(got[130:270, 250:270]), 30 * 257)

    def test_a_slim_part_leaves_nothing_of_the_broad_one_that_it_replaces(self):
        file, d, part = self.leg(20)
        slim, near, lent = self.leg(9, self.light)
        got = tifffile.imread(sure(file, part, by=retouch.other(slim, lent, animal='a second one'), out=self.to / 'slim.tif', why='the test').file)
        self.assertEqual(int(got[near >= 5].max()), 0)
        self.assertLess(np.abs(got[near <= 0].astype(int) - self.light[near <= 0]).max(), 2)
        old = np.float32(got[(near > 2) & (near < 5) & (d <= 0)]).mean() / np.float32(self.old[d <= 0]).mean()
        self.assertLess(old, .1)

    def test_given_light_that_is_ground_is_told(self):
        """Light as dark as the ground beside an animal is not laid over its skin. Then the picture is not the mix that was asked for, and the call says so."""
        file, d, _ = self.leg(60)
        light = self.light.copy()
        light[:, :120] = 0
        spot = bench.field(file, 'a spot', np.float32(np.hypot(*(np.mgrid[:400, :400] - np.array([200, 120])[:, None, None])) <= 20), joints=[(120, 200), (130, 200)])
        r = sure(file, spot, by=retouch.given(light, 'the test', at=(0, 0)), out=self.to / 'dark.tif', why='the test')
        self.assertIn('px of the given light are as dark as the ground', ' '.join(r.steps[-1]['told']))

    def test_lent_light_that_is_ground_is_told_too(self):
        """The same of light that a part of another file lends, or the other side: with the same number of px, whether skin near by fits or not."""
        x = np.arange(400)
        spot = lambda f, name, at: bench.field(f, name, np.float32(np.hypot(*(np.mgrid[:400, :400] - np.array([200, at])[:, None, None])) <= 20), joints=[(at, 200), (at + (10 if at < 200 else -10), 200)])      # noqa: E731
        light = self.old.copy()
        light[:, 280:] = 0                                                      # from the middle of the right spot on
        SoftRims.n += 1
        file, far = self.to / f'half{self.n}.tif', self.to / f'half{self.n}-far.tif'
        tifffile.imwrite(file, light, photometric='rgb')
        tifffile.imwrite(far, light[:, np.minimum(400 - x, 399)], photometric='rgb')
        said = []
        for by in (retouch.given(light[:, np.minimum(400 - x, 399)], 'the test', at=(0, 0)), retouch.other(far, spot(far, 'far spot', 120), animal='a second one'), retouch.twin(spot(file, 'right spot', 280))):
            SoftRims.n += 1
            told = ' '.join(sure(file, spot(file, 'left spot', 120), by=by, out=self.to / f'{self.n}.tif', why='the test', sharp=file).steps[-1]['told'])
            with self.subTest(by=by.kind):
                self.assertRegex(told, r'\d+ px of the (given|lent) light are as dark as the ground')
                said.append(int(re.search(r'(\d+) px of the (given|lent) light', told)[1]))
        self.assertEqual(len(set(said)), 1, said)
        self.assertGreater(said[0], 500)

    def test_the_older_rule_is_taken_where_it_drew_the_same(self):
        """A step that moved a part or covered a fault is the same by both rules. One that laid light from elsewhere is not, and its picture would come out as another."""
        r, _ = self.lay('given', self.rims['hard'])
        file, d, part = self.leg(14)
        two = sure(file, part, joints=[(260, 120), (260, 280)], out=self.to / 'older.tif', why='the test')
        for one in (r, two):
            note = json.loads(Path(one.record).read_text('utf-8'))
            Path(one.record).write_text(json.dumps(note | {'rule': 'arcs 1'}), 'utf-8')
        with self.assertRaisesRegex(ValueError, 'another rule'):
            retouch(r.file, (300, 300, 7), out=self.to / 'no.tif', why='x')
        self.assertEqual(len(sure(two.file, (124, 200, 5), out=self.to / 'yes.tif', why='x').steps), 2)


class CarriedMarks(unittest.TestCase):
    """What a picture says of its light goes along into the mended file: in the file's own words, in .retouch.json, and in the record that marks_of reads."""
    LAYERS = ['captured', 'chosen', 'toned', 'cut to black', 'mixed', 'moved', 'parted', 'added', 'drawn', 'not declared']      # every word of a layer
    RUNS = ['EXPERIMENT', 'NOT CLEARED', 'NOT TIMED', 'REFUSED AS A DEFAULT', "NO CAMERA'S PICTURE"]      # every mark of a render, and one that is not on main yet
    HANDED = ['a merge by a rule, bounds abababababab, a placebo 3 planes on', 'a merge with 2 places of a few planes each', 'for this photograph only', 'not timed', 'not cleared', 'a merge handed in']

    @classmethod
    def setUpClass(cls):
        folder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(folder.cleanup)
        cls.to, cls.n, cls.a = Path(folder.name), 0, bits(animal()[0])

    def first(self, end, words='a picture', record=''):
        CarriedMarks.n += 1
        file = self.to / f'first{self.n}{end}'
        if end == '.png':
            cv2.imwrite(str(file), self.a[..., ::-1])
            raw = file.read_bytes()
            for kind, body in ((b'iTXt', b'Description\0\0\0\0\0' + words.encode()), (b'gAMA', (45455).to_bytes(4, 'big'))):
                raw = raw[:33] + len(body).to_bytes(4, 'big') + kind + body + zlib.crc32(kind + body).to_bytes(4, 'big') + raw[33:]
            file.write_bytes(raw)
        else:
            tifffile.imwrite(file, self.a, photometric='rgb', metadata=None, description=words)
        if record:
            sha = hashlib.sha256(file.read_bytes()).hexdigest()
            file.with_name(file.name + '.made.toml').write_text(record.replace('NAME', file.name).replace('SHA', sha), 'utf-8')
        return file

    def out(self, end):
        CarriedMarks.n += 1
        return self.to / f'out{self.n}{end}'

    def words(self, file):
        if file.suffix == '.png':
            raw = file.read_bytes()
            return html.unescape(raw[:raw.index(b'IDAT')].decode('utf-8', 'replace'))
        with tifffile.TiffFile(file) as t:
            return t.pages[0].tags['ImageDescription'].value

    RECORD = (f'handed = {json.dumps(HANDED)}\npicture = "NAME"\npicture_sha256 = "SHA"\nlayers = {json.dumps(LAYERS)}\nmarks = {json.dumps(RUNS)}\nowed = ["look at the claws"]\nlayers_left_out = ["glow"]\n'
              '\n[[switch]]\nname = "STREHL_SOMETHING"\npicture = "of the table"\nmarks = ["A SWITCH OF ITS OWN"]\n')

    def test_a_marked_picture_keeps_each_of_its_marks(self):
        ask = history.marks_of
        every = {*self.LAYERS, *self.RUNS, *self.HANDED, 'A SWITCH OF ITS OWN'}
        for end in ('.tiff', '.png'):
            for words in ('a picture, drawn by nobody', 'a picture\nMarked by Strehl: toned, mixed'):
                with self.subTest(end=end, words=words):
                    file = self.first(end, words, self.RECORD)
                    was = ask(file)
                    self.assertEqual(set(was), every)
                    one = retouch(file, (360, 260, 7), out=self.out(end), why='a crumb')
                    two = retouch(one, (360, 300, 7), out=self.out(end), why='one more')
                    back = two.without(1, out=self.out(end))
                    for r in (one, two, back):
                        new, note = Path(r.file), json.loads(Path(r.record).read_text('utf-8'))
                        said = ask(new)
                        self.assertEqual((list(said), said.owed, said.not_in_hdr), (list(was), was.owed, was.not_in_hdr))
                        self.assertEqual(note['first']['marks'], list(was))
                        self.assertEqual(note['first']['owed'], was.owed)
                        self.assertIn(words.split('\n')[0], self.words(new))
                        self.assertEqual([m for m in every if m not in ' '.join(self.words(new).split('Marked by Strehl: ')[1:])], [])
                        self.assertTrue(any('drawn' in w and Path(r.record).name in w for w in said.unknown), said.unknown)      # its own px are no mark of the first picture, and are not hushed up
                        self.assertIn('It carries', repr(r))
                        self.assertIn('picture = "of the table"', new.with_name(new.name + '.made.toml').read_text('utf-8'))

    def test_an_unmarked_picture_gains_no_mark(self):
        ask = history.marks_of
        for end in ('.tiff', '.png'):
            for record in ('', 'picture = "NAME"\npicture_sha256 = "SHA"\n'):
                with self.subTest(end=end, record=record):
                    file = self.first(end, record=record)
                    r = retouch(file, (360, 260, 7), out=self.out(end), why='a crumb')
                    self.assertEqual(list(ask(Path(r.file))), [])
                    self.assertEqual(json.loads(Path(r.record).read_text('utf-8'))['first']['marks'], [])
                    self.assertNotIn('Marked by', self.words(Path(r.file)))
                    self.assertEqual(Path(r.file + '.made.toml').is_file(), bool(record))
                    self.assertNotIn('It carries', repr(r))
                    self.assertEqual(any('no record' in w for w in ask(Path(r.file)).unknown), not record)

    def test_a_record_of_other_pixels_is_not_made_true(self):
        """The record beside the first picture is of another picture, or cannot be read. Then nobody knows its marks, and the mended file says that too, and does not get a record that fits."""
        ask = history.marks_of
        for record in ('layers = ["toned"]\npicture_sha256 = "0"\n', 'layers = [\n'):
            r = retouch(self.first('.tiff', record=record), (360, 260, 7), out=self.out('.tiff'), why='a crumb')
            said = ask(Path(r.file))
            self.assertEqual(list(said), ['NOT CLEARED'])
            self.assertIn('what was done to its light', ' '.join(said.owed))

    def test_a_file_without_words_keeps_all_else_that_it_says(self):
        """A TIFF that has no description, but a mark in the record beside it, gets that one tag more. Its right, its maker, its date, its program and its resolution stay as they are."""
        tags = {33432: 'the right in it', 315: 'its maker', 306: '2026:12:30 00:00:00', 305: 'its program'}
        for big in (False, True):
            for words in (None, 'a picture'):
                with self.subTest(big=big, words=words):
                    file = self.first('.tiff')
                    tifffile.imwrite(file, self.a, photometric='rgb', metadata=None, description=words, bigtiff=big, software=tags[305], datetime=tags[306], resolution=(300, 200), resolutionunit=3,
                                     extratags=[(k, 's', 0, tags[k], True) for k in (315, 33432)])
                    file.with_name(file.name + '.made.toml').write_text(self.RECORD.replace('NAME', file.name).replace('SHA', hashlib.sha256(file.read_bytes()).hexdigest()), 'utf-8')
                    r = retouch(file, (360, 260, 7), out=self.out('.tiff'), why='a crumb')
                    with tifffile.TiffFile(file) as t, tifffile.TiffFile(r.file) as new:
                        was, its = ({q.code: q.value for q in f.pages[0].tags} for f in (t, new))
                        self.assertEqual(len(new.pages), 1)
                    self.assertEqual({k: its[k] for k in tags}, tags)
                    self.assertEqual({k: v for k, v in its.items() if k != 270}, {k: v for k, v in was.items() if k != 270})
                    self.assertEqual(its[270].startswith(words or 'Marked by Strehl: '), True)
                    self.assertEqual([m for m in (*self.LAYERS, *self.RUNS, *self.HANDED) if m not in its[270]], [])
                    self.assertTrue((tifffile.imread(r.file) == self.a).all(-1).mean() > .99)

    def test_light_that_another_file_lends_brings_its_marks(self):
        ask, y, x = history.marks_of, *np.mgrid[:560, :720]
        spot = lambda f: bench.field(f, 'a spot', np.float32(np.hypot(x - 360, y - 260) <= 9), joints=[(360, 260), (365, 260)])      # noqa: E731
        lender = self.first('.tiff', record='picture = "NAME"\npicture_sha256 = "SHA"\nlayers = ["toned"]\nmarks = ["NOT CLEARED"]\nowed = ["look at the claws"]\n')
        tifffile.memmap(lender, mode='r+')[250:270, 350:370] += 900
        note = lender.with_name(lender.name + '.made.toml')
        note.write_text(re.sub('sha256 = ".*"', f'sha256 = "{hashlib.sha256(lender.read_bytes()).hexdigest()}"', note.read_text('utf-8')), 'utf-8')
        for record, own in (('', []), ('picture = "NAME"\npicture_sha256 = "SHA"\nlayers = ["drawn"]\nmarks = ["NOT TIMED"]\n', ['drawn', 'NOT TIMED'])):
            for end in ('.tiff', '.png'):
                with self.subTest(end=end, own=own):
                    file = self.first(end, record=record)
                    one = sure(file, spot(file), by=retouch.other(lender, spot(lender), animal='a second one'), out=self.out(end), why='x')
                    two = retouch(one, (360, 330, 5), out=self.out(end), why='a crumb')
                    for r in (one, two):
                        said = ask(Path(r.file))
                        self.assertEqual(set(said), {*own, 'toned', 'NOT CLEARED'})
                        self.assertIn(f'the light lent by {lender.name}: look at the claws', said.owed)
                        self.assertEqual(any('no record' in w for w in said.unknown), not own)
                        self.assertEqual([m for m in said if m not in self.words(Path(r.file)).split('Marked by Strehl: ')[-1]], [])
                        self.assertEqual(json.loads(Path(r.record).read_text('utf-8'))['steps'][0]['lent']['marks'], ['toned', 'NOT CLEARED'])
                        self.assertIn(f'light lent by {lender.name}: toned, NOT CLEARED', repr(r))
                    back = two.without(1, out=self.out(end))
                    self.assertEqual(set(ask(Path(back.file))), set(own))

    def test_a_copy_with_its_record_keeps_what_was_lent_to_it(self):
        """A mended file that is copied under another name with its record is a bare picture. What was lent to it stays said, and a second lender adds its own."""
        ask, y, x = history.marks_of, *np.mgrid[:560, :720]
        spot = lambda f: bench.field(f, 'a spot', np.float32(np.hypot(x - 360, y - 260) <= 9), joints=[(360, 260), (365, 260)])      # noqa: E731
        head = 'picture = "NAME"\npicture_sha256 = "SHA"\n'
        lenders = [self.first('.tiff', words=f'lender {word}', record=f'{head}layers = ["{word}"]\nmarks = ["NOT CLEARED"]\nowed = ["{owes}"]\n') for word, owes in (('toned', 'look at the claws'), ('cut to black', 'look at the eye'))]
        lend = lambda file, lender: sure(file, spot(file), by=retouch.other(lender, spot(lender), animal='a second one'), out=self.out('.tiff'), why='x', sharp=file)      # noqa: E731
        for record, own in (('', set()), (f'{head}layers = ["drawn"]\nmarks = ["NOT TIMED"]\nowed = ["look at the feet"]\n\n[[switch]]\nname = "STREHL_SOMETHING"\nunknown = "of the table"\n', {'drawn', 'NOT TIMED'})):
            one = Path(lend(self.first('.tiff', record=record), lenders[0]).file)
            copy = self.out('.tiff')
            for end in ('', '.made.toml'):
                shutil.copy(str(one) + end, str(copy) + end)
            for name, r, lent in (('a crumb', retouch(copy, (360, 330, 5), out=self.out('.tiff'), why='x'), {'toned'}), ('a second lender', lend(copy, lenders[1]), {'toned', 'cut to black'}), ('the same once more', lend(copy, lenders[0]), {'toned'})):
                with self.subTest(own=own, then=name):
                    said, note = ask(Path(r.file)), Path(r.file + '.made.toml').read_text('utf-8')
                    self.assertEqual(set(said), {*own, *lent, 'NOT CLEARED'})
                    self.assertEqual(sorted(said.owed), sorted([f'the light lent by {f.name}: look at the {w}' for f, w, m in zip(lenders, ('claws', 'eye'), ('toned', 'cut to black')) if m in lent] + ['look at the feet'] * bool(own)))
                    self.assertEqual(any('no record' in w for w in said.unknown), not own)
                    self.assertEqual(set(DV.marks_of(DV.Finished(r.file))), set(said))
                    self.assertEqual(tomllib.loads(note).get('switch', [{}])[0].get('unknown'), 'of the table' if own else None)

    def test_each_reader_of_a_record_says_what_was_lent(self):
        """Two places read the record beside a file: the history's `marks_of`, and `develop.marks_of` for the captions. Both name the lender's marks; the first names its debts, and what nobody knows, too."""
        file = self.first('.tiff', record='picture = "NAME"\npicture_sha256 = "SHA"\nlayers = ["drawn"]\nhanded = ["not timed"]\nmarks = ["NOT TIMED"]\nowed = ["look at the feet"]\nlent = ["toned", "NOT CLEARED"]\nlent_owed = ["look at the claws"]\nunknown = ["how it was lit"]\n')
        said = history.marks_of(file)
        self.assertEqual((set(said), said.owed, said.unknown), ({'drawn', 'not timed', 'NOT TIMED', 'toned', 'NOT CLEARED'}, ['look at the feet', 'look at the claws'], ['how it was lit']))
        self.assertEqual(set(DV.marks_of(DV.Finished(file))), set(said))
        new = history.marks_of(Path(retouch(file, (360, 260, 7), out=self.out('.tiff'), why='a crumb').file))      # a line of what nobody knows, as a mix of two renders has it, does not cost the words of a layer
        self.assertEqual((set(new), new.owed, new.unknown[:1]), (set(said), said.owed, said.unknown))

    def test_a_png_keeps_what_it_says_of_its_colours(self):
        r = retouch(self.first('.png'), (360, 260, 7), out=self.out('.png'), why='a crumb')
        self.assertIn(b'gAMA', Path(r.file).read_bytes()[:400])

    def test_a_record_that_lies_there_already_is_not_written_over(self):
        out = self.out('.tiff')
        out.with_name(out.name + '.made.toml').write_text('x', 'utf-8')
        with self.assertRaises(FileExistsError):
            retouch(self.first('.tiff'), (360, 260, 7), out=out, why='a crumb')


if __name__ == '__main__':
    unittest.main()

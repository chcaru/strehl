"""outline, crumbs and cover on made pictures: no engine, no capture. `python scripts/test-bench-outline.py`"""
import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded
os.environ.setdefault('OMP_NUM_THREADS', '4')

import cv2
import numpy as np
import tifffile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench
from bench import small
from bench.cover import Covering
from bench.outline import DN, disc

quiet = contextlib.redirect_stdout(io.StringIO())


def finished(wide=300):
    """The made shell as a finished picture: 16 bits, its ground cut to black, room on both sides."""
    a = np.clip(small.light() * 3 - .002, 0, 1)
    a = np.where(a <= .0031308, 12.92 * a, 1.055 * a ** (1 / 2.4) - .055)
    a[a.max(2) < 6 / 255] = 0
    return (np.pad(a, ((wide // 3, wide // 3), (wide, wide), (0, 0))) * 65535).astype(np.uint16)


def shell(wide=300):
    """Where that shell is, from the formula that draws it."""
    h, w = small.HIGH + 2 * (wide // 3), small.WIDE + 2 * wide
    y, x = np.mgrid[0:h, 0:w]
    return np.hypot((x - wide - 300) / 215, (y - wide // 3 - 450) / 380) < 1


def dot(a, x, y, r, code):
    m = np.zeros(a.shape[:2], np.uint8)
    cv2.circle(m, (x, y), r, 1, -1)
    a[m > 0] = code
    return m


class Outlines(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.a = finished()
        cls.o = bench.outline(cls.a)

    def test_the_outline_is_the_shell_and_its_hair(self):
        truth, body = shell(), self.o.body > 0
        self.assertGreater((truth & body).sum() / truth.sum(), .995)
        self.assertGreater(body[100 + 300, 300 + 90], 0)                     # the hair, that touches nothing
        beyond = body & ~cv2.dilate(truth.astype(np.uint8), disc(8)).astype(bool)
        beyond[100 + 200:100 + 400, 300 + 50:300 + 130] = False
        self.assertEqual(int(beyond.sum()), 0)
        self.assertEqual(int(self.o.alpha[:50].max()), 0)

    def test_a_master_gives_the_same(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, mock.patch.dict(os.environ, BENCH_STORE=t), quiet:
            o = bench.outline(bench.stack('made'))
        self.assertEqual(o.body.shape, (small.HIGH, small.WIDE))
        truth = shell()[100:-100, 300:-300]
        self.assertGreater((truth & (o.body > 0)).sum() / truth.sum(), .98)
        self.assertEqual(int(o.body[860, 30]), 0)

    def test_a_hair_that_is_hardly_there_is_followed_from_the_animal_and_named(self):
        """The same line drawn apart from the animal is not: this is what makes the check above it fail."""
        for x0, held in ((300 + 510, True), (300 + 650, False)):
            a = self.a.copy()
            line = np.zeros(a.shape[:2], np.uint8)
            cv2.line(line, (x0, 100 + 450), (x0 + 110, 100 + 410), 1, 2)
            line[a.max(2) > 0] = 0
            a[line > 0] = int(65535 * 12.92 * 8 / DN)                       # eight steps of the sensor
            o = bench.outline(a)
            self.assertEqual(bool(o.body[line > 0].mean() > .8), held, x0)
            self.assertEqual(any(u.name in ('faint hair', 'loose hair') and u.box[0] > 700 for u in o.unsure), held)

    def test_skin_as_black_as_the_ground_is_found_by_its_specks(self):
        r = np.random.default_rng(3)
        for specks in (True, False):
            a = np.zeros((1500, 1200, 3), np.uint16)
            y, x = np.mgrid[0:1500, 0:1200]
            body = np.hypot((x - 600) / 350, (y - 750) / 600) < 1
            lit = body & (y > 900)
            a[lit] = 9000 + (2000 * r.random((int(lit.sum()), 1))).astype(np.uint16)
            if specks:
                ys, xs = np.nonzero(body & ~lit)
                for i in r.choice(len(ys), 5000, replace=False):
                    a[ys[i]:ys[i] + 2, xs[i]:xs[i] + 2] = 9000
            o = bench.outline(a)
            share = (o.body[body & ~lit] > 0).mean()
            self.assertEqual((o.black, share > .9), (specks, specks), share)

    def test_what_it_gives_is_kept_for_a_row_and_never_over_another(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t:
            to = self.o.write(Path(t) / 'masks')
            self.assertTrue(np.array_equal(np.load(to / 'alpha.npy'), self.o.alpha))
            self.assertEqual(set(np.unique(np.load(to / 'body.npy'))), {0, 1})
            self.assertEqual(len(json.loads((to / 'outline.json').read_text('utf-8'))['unsure']), len(self.o.unsure))
            with self.assertRaises(FileExistsError):
                self.o.write(to)
            (Path(t) / 'capture').mkdir()
            (Path(t) / 'capture/a.ARW').write_bytes(b'')
            with self.assertRaisesRegex(ValueError, 'capture'):
                self.o.write(Path(t) / 'capture/masks')

    def test_what_cannot_be_done_is_said(self):
        grey = np.full((400, 400, 3), 20000, np.uint16)
        for what, words in ((grey, 'no dark ground'), (np.zeros((400, 400, 3), np.uint16), 'no animal'), (np.zeros((20, 20, 3), np.uint8), 'too small'),
                            (np.zeros((400, 400, 2), np.uint8), 'rows, columns, 3')):
            with self.assertRaisesRegex(ValueError, words):
                bench.outline(what)
        with self.assertRaises(FileNotFoundError):
            bench.outline('no-such-file.tiff')
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t:
            small.write(Path(t) / 'm.tiff', small.light())
            with self.assertRaisesRegex(ValueError, 'is a master'):
                bench.outline(Path(t) / 'm.tiff')


def flat(a):
    """Steps of the sensor over black as an array of linear light."""
    return np.repeat((a / DN).astype(np.float32)[..., None], 3, 2)


class Edges(unittest.TestCase):
    """What the first draft got wrong, or no test saw. A made plate of 5,000 steps, and what stands beside it."""

    def setUp(self):
        self.y, self.x = np.mgrid[0:900, 0:1200].astype(np.float32)
        r = np.random.default_rng(1)
        self.grain = 1 + .5 * cv2.GaussianBlur(r.normal(0, 1, self.x.shape), (0, 0), 1.5)     # skin is never even; what is, is taken for ground
        self.plate = np.where((self.x > 200) & (self.x < 600) & (self.y > 150) & (self.y < 750), 5000., 0) * self.grain + 2
        self.noise = r.normal(0, .5, self.x.shape)

    def test_dim_skin_beside_bright_skin_is_not_bitten_out(self):
        skin = np.clip((660 - self.x) / 40 + .5, 0, 1) * ((self.x >= 600) & (self.y > 300) & (self.y < 600)) * 30 * (.8 + .2 * self.grain)
        o = bench.outline(flat(cv2.GaussianBlur(self.plate + skin, (0, 0), 1) + self.noise))
        self.assertGreater(o.body[320:580, 605:640].mean(), .97)

    def test_glow_is_peeled_off_and_a_slow_edge_is_named(self):
        glow = np.where(self.x >= 600, 60 * np.exp(-(self.x - 600) / 14), 0) * ((self.y > 150) & (self.y < 750))
        a = cv2.GaussianBlur(self.plate + glow, (0, 0), 1) + self.noise
        o = bench.outline(flat(a))
        self.assertGreater((o.lit[300:600, 612] > 7).mean(), .95)                  # it is over the line that a hair must pass
        self.assertLess(o.body[300:600, 612:].mean(1).max(), .005)
        soft = np.clip((760 - self.x) / 40 + .5, 0, 1) * ((self.x >= 600) & (self.y > 300) & (self.y < 600)) * 40 * self.grain
        o = bench.outline(flat(cv2.GaussianBlur(self.plate + soft, (0, 0), 1) + self.noise))
        self.assertTrue([u for u in o.unsure if u.name == 'slow edge' and u.box[0] + u.box[2] > 700])

    def test_a_gap_that_the_animal_closes_round_is_named_and_left(self):
        a = self.plate.copy()
        a[300:500, 300:480] = 2
        o = bench.outline(flat(a + self.noise))
        self.assertEqual([(u.name, u.inside) for u in o.unsure if u.name == 'gap'], [('gap', False)])
        self.assertEqual(int(o.body[320:480, 320:460].sum()), 0)

    def test_a_lit_claw_beside_black_skin_is_taken_whole(self):
        """A dark gap parts it from skin that shows only as specks. The first draft took of it what lay within 12 px of the gap."""
        r = np.random.default_rng(3)
        y, x = np.mgrid[0:2000, 0:2400].astype(np.float32)
        grain = 1 + .5 * cv2.GaussianBlur(r.normal(0, 1, x.shape), (0, 0), 1.5)
        body, a = np.hypot((x - 900) / 500, (y - 900) / 700) < 1, np.full(x.shape, 2.)
        low, claw = body & (y > 1200), np.hypot((x - 1490) / 60, (y - 880) / 17) < 1
        a[low], a[claw] = 400 * grain[low], 417 * grain[claw]
        ys, xs = np.nonzero(body & ~low)
        for i in r.choice(len(ys), 9000, replace=False):
            a[ys[i]:ys[i] + 2, xs[i]:xs[i] + 2] = 900
        o = bench.outline(flat(cv2.GaussianBlur(a, (0, 0), .8) + r.normal(0, .5, x.shape)))
        self.assertTrue(o.black)
        self.assertGreater(o.body[claw].mean(), .97)

    def test_the_memory_that_it_takes_for_each_pixel(self):
        """60 million px must go under 2.5 GB, so 24 bytes a pixel over the picture itself: a child of its own tells its peak."""
        import subprocess
        code = ("import os, sys; sys.path.insert(0, sys.argv[1]); import numpy as np, psutil; from bench import outline;"
                "a = np.zeros((3600, 3600, 3), np.uint16); a[600:3000, 600:3000] = 30000; p = psutil.Process().memory_info; b = p().pagefile;"
                "outline(a); print((p().peak_pagefile - b) / 3600 ** 2)")
        q = subprocess.run([sys.executable, '-c', code, str(Path(__file__).resolve().parent)], capture_output=True, text=True)
        self.assertEqual(q.returncode, 0, q.stderr)
        self.assertLess(float(q.stdout), 30)


class Pages(unittest.TestCase):
    def test_each_page_says_first_that_it_is_a_draft(self):
        for name in ('outline', 'crumbs', 'cover'):
            self.assertTrue(getattr(bench, name).__doc__.startswith('A draft'), name)


class Dirt(unittest.TestCase):
    def test_planted_crumbs_are_found_and_planted_glints_are_left(self):
        a, r = finished(900), np.random.default_rng(8)
        body = bench.outline(a).body
        off = cv2.distanceTransform(1 - body, cv2.DIST_L2, 5)
        truth, used = [], np.zeros(body.shape, np.uint8)
        edge = body & (1 - cv2.erode(body, disc(1)))
        for kind, where in (('crumb', off > 80), ('on it', cv2.erode(body, disc(20)) > 0), ('at its edge', edge > 0)):
            ys, xs = np.nonzero(where[60:-60, 60:-60])
            done = 0
            while done < 8:
                i = int(r.integers(len(ys)))
                x, y = int(xs[i]) + 60, int(ys[i]) + 60
                if used[y - 30:y + 30, x - 30:x + 30].any():
                    continue
                m = dot(a, x, y, int(r.integers(2, 5 if kind != 'crumb' else 9)), int(r.integers(16, 201)) * 257)
                used |= m
                truth.append((kind, x, y))
                done += 1
        for x, y in ((300, 200), (1900, 700)):                              # and two fibres
            cv2.line(a, (x, y), (x + 120, y + 60), (20000,) * 3, 3)
            truth.append(('fibre', x + 60, y + 30))
        found = bench.crumbs(a)
        mask = cv2.dilate(found.mask, disc(2))
        self.assertEqual([t for t in truth if (t[0] in ('crumb', 'fibre')) != bool(mask[t[2], t[1]])], [])
        self.assertEqual(len(found), 10)
        self.assertEqual(sum(c.kind == 'fibre' for c in found), 2)
        self.assertEqual(found.lit, int(found.mask.sum()))

    def test_a_hair_is_no_crumb_unless_the_outline_lost_it(self):
        a = finished()
        o = bench.outline(a)
        self.assertEqual(len(bench.crumbs(None, animal=o)), 0)
        o.body = o.body.copy()
        o.body[:, :300 + 80] = 0                                            # an outline that lost the hair's lower half
        o.body[100 + 200:100 + 400, 300 + 40:300 + 126] = 0
        self.assertEqual([c.kind for c in bench.crumbs(None, animal=o)], ['fibre'])

    def test_what_is_hardly_over_the_ground_is_no_crumb(self):
        y, x = np.mgrid[0:900, 0:1200]
        for steps, n in ((11, 0), (40, 1)):
            a = np.where((x > 200) & (x < 600) & (y > 150) & (y < 750), 5000., 2)
            a[440:450, 900:910] += steps
            self.assertEqual(len(bench.crumbs(flat(a))), n, steps)

    def test_it_takes_an_outline_and_nothing_else(self):
        with self.assertRaisesRegex(TypeError, 'outline'):
            bench.crumbs(None, animal=np.zeros((9, 9)))


class Covers(unittest.TestCase):
    def setUp(self):
        t = tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(t.cleanup)
        self.t = Path(t.name)
        self.a = finished()
        dot(self.a, 80, 80, 6, 30000)                                       # a crumb on the ground
        dot(self.a, 600, 760, 6, 60000)                                     # and one on the shell
        self.file = self.t / 'picture.tiff'
        self.icc = cv2.imencode('.png', np.zeros((2, 2), np.uint8))[1].tobytes()       # any bytes: they are carried and not read
        tifffile.imwrite(self.file, self.a, photometric='rgb', iccprofile=self.icc, metadata=None, description='a finished picture')

    def test_both_kinds_and_nothing_outside_the_mask(self):
        found = bench.crumbs(self.a)
        self.assertEqual(len(found), 1)
        c = bench.cover(self.file, [found[0], (600, 760, 9)], out=self.t / 'clean.tiff', why='a crumb')
        b = tifffile.imread(c.file)
        other = (b != self.a).any(2)
        self.assertTrue(np.array_equal(b[c.mask == 0], self.a[c.mask == 0]))
        self.assertEqual((int(other.sum()), [q['kind'] for q in c.covers], [q['mark'] for q in c.covers]),
                         (c.changed, ['ground', 'skin'], ['cut to black', 'drawn']))
        self.assertEqual(int(b[60:100, 60:100].max()), 0)
        self.assertGreater(c.ground['before'], 100)
        self.assertEqual(c.ground['after'], 0)
        self.assertLess(b[752:769, 592:609].mean(), 20000)                  # the light crumb is gone, and there is skin
        self.assertGreater(b[752:769, 592:609].std(), 100)
        with tifffile.TiffFile(c.file) as t:
            self.assertEqual((t.pages[0].tags[34675].value, t.pages[0].description), (self.icc, 'a finished picture'))
        note = json.loads(Path(c.record).read_text('utf-8'))
        self.assertEqual((len(note['covers']), note['px changed outside the mask'], note['covers'][0]['why']), (2, 0, 'a crumb'))
        self.assertTrue(np.array_equal(cv2.imread(str(self.t / 'clean.covers.png'), 0) > 0, c.mask > 0))
        again = bench.cover(c.file, (600, 500, 5), out=self.t / 'cleaner.tiff', why='a speck')
        self.assertEqual(len(json.loads(Path(again.record).read_text('utf-8'))['covered before']), 2)

    def test_a_pixel_changed_elsewhere_stops_it_and_leaves_nothing(self):
        true = Covering._write

        def bad(old, new, a, tiff):
            a = a.copy()
            a[5, 5, 0] += 1
            true(old, new, a, tiff)
        before = sorted(p.name for p in self.t.iterdir())
        with mock.patch.object(Covering, '_write', staticmethod(bad)), self.assertRaisesRegex(RuntimeError, '1 pixels outside'):
            bench.cover(self.file, (600, 760, 9), out=self.t / 'clean.tiff', why='a crumb')
        self.assertEqual(sorted(p.name for p in self.t.iterdir()), before)

    def test_a_packed_file_and_a_png(self):
        packed = self.t / 'packed.tif'
        tifffile.imwrite(packed, self.a, photometric='rgb', iccprofile=self.icc, metadata=None, compression='zlib')
        png = self.t / 'eight.png'
        cv2.imwrite(str(png), (self.a >> 8).astype(np.uint8)[..., ::-1])
        for file, read in ((packed, tifffile.imread), (png, lambda f: cv2.imread(str(f), cv2.IMREAD_UNCHANGED))):
            c = bench.cover(file, [(80, 80, 10)], out=self.t / f'clean-{file.name}', why='a crumb')
            old, new = read(file), read(c.file)
            self.assertTrue(np.array_equal(old[c.mask == 0], new[c.mask == 0]))
            self.assertEqual((old.dtype, int(new[70:90, 70:90].max())), (new.dtype, 0))
        with tifffile.TiffFile(self.t / 'clean-packed.tif') as t:
            self.assertEqual(t.pages[0].tags[34675].value, self.icc)

    def test_a_refusal_says_no_figure_that_would_have_passed(self):
        """One patch is strange, the other comes from a place too unlike: neither figure alone says why."""
        def two(self, a, near, *more):
            v = a[near].astype(np.float32) / 65535
            yield np.ones_like(v), (40, 0), .01
            yield v, (0, 40), .3
        with mock.patch.object(sys.modules['bench.cover'].Covering, '_patches', two), self.assertRaisesRegex(ValueError, 'some would bring .* the others'):
            bench.cover(self.file, (450, 550, 6), out=self.t / 'no.tiff', why='a nick')

    def test_ground_stays_black_under_a_patch_across_the_edge(self):
        edge = 300 + 300 - 215                                              # where the shell ends at its middle
        with mock.patch.object(sys.modules['bench.cover'], 'STRANGE', 1):   # over an edge it would refuse
            c = bench.cover(self.file, (edge, 550, 12), out=self.t / 'edge.tiff', why='a nick')
        b = tifffile.imread(c.file)
        self.assertEqual(int(b[self.a.max(2) == 0].max()), 0)

    def test_what_it_refuses(self):
        master = small.write(self.t / 'm.tiff', small.light())
        flat = self.t / 'photo.jpg'
        cv2.imwrite(str(flat), np.zeros((50, 50, 3), np.uint8))
        new = self.t / 'new.tiff'
        for what, fault, more, words in ((master, (300, 400, 5), {}, 'master'), (flat, (9, 9, 2), {}, 'JPEG'), (self.file, [], {}, 'no fault'),
                                         (self.file, (5000, 10, 4), {}, 'circle'), (self.file, np.ones((4, 4)), {}, 'does not fit'),
                                         (self.file, np.zeros(self.a.shape[:2]), {}, 'empty'), (self.file, (600, 760, 5), {'kind': 'hole'}, 'ground'),
                                         (self.file, (600, 760, 5), {'source': (9000, 0)}, 'leads out'), (self.file, (600, 760, 5), {'why': ' '}, 'say what'),
                                         (self.file, (600, 760, 5), {'out': self.t / 'a.png'}, 'same kind')):
            with self.assertRaisesRegex(ValueError, words):
                bench.cover(what, fault, **{'out': new, 'why': 'a crumb', **more})
        with self.assertRaises(FileExistsError):
            bench.cover(self.file, (600, 760, 5), out=self.file, why='a crumb')
        (self.t / 'capture').mkdir()
        (self.t / 'capture/a.ARW').write_bytes(b'')
        with self.assertRaisesRegex(ValueError, 'capture'):
            bench.cover(self.file, (600, 760, 5), out=self.t / 'capture/a.tiff', why='a crumb')
        self.assertFalse(new.exists())

    def field(self, draw):
        """An even skin of 16 bits with its own fine noise, and what `draw` puts on it; as a file."""
        a = np.random.default_rng(2).normal(12000, 300, (400, 500, 3))
        y, x = np.mgrid[0:400, 0:500].astype(np.float64)
        draw(a, x, y)
        file = self.t / 'field.tiff'
        file.unlink(missing_ok=True)
        tifffile.imwrite(file, np.clip(a, 0, 65535).astype(np.uint16), photometric='rgb', metadata=None)
        return file

    def test_the_light_of_a_patch_is_led_over_to_its_place(self):
        def draw(a, x, y):
            a *= (.5 + x / 400)[..., None]
            a[190:211, 240:261] = 60000
        c = bench.cover(self.field(draw), (250, 200, 14), out=self.t / 'led.tiff', why='a spot', source=(-120, 0))
        got = tifffile.imread(c.file)[192:209, 242:259].mean()
        self.assertAlmostEqual(got / (12000 * (.5 + 250 / 400)), 1, delta=.06)

    def test_it_refuses_a_patch_that_brings_a_glint_or_a_colour_and_takes_another(self):
        def draw(a, x, y):
            a[190:211, 240:261] = 20000, 4000, 12000                        # the fault
            a[y > 280] = 9000                                               # so that not all places are alike
            for cx, cy in ((130, 200), (370, 200)):
                a[np.hypot(x - cx, y - cy) < 4] = 60000
        file = self.field(draw)
        for source in ((-120, 0), (120, 0)):
            with self.assertRaisesRegex(ValueError, "glint or a colour.*Nothing was written.*kind='colour'"):
                bench.cover(file, (250, 200, 14), out=self.t / 'no.tiff', why='a spot', source=source)
        self.assertFalse((self.t / 'no.tiff').exists())
        c = bench.cover(file, (250, 200, 14), out=self.t / 'yes.tiff', why='a spot')
        self.assertLess(tifffile.imread(c.file)[180:221, 230:271].max(), 20000)
        self.assertLess(c.covers[0]['strange'], .08)

    def test_the_second_best_place_is_taken_where_the_best_would_bring_a_glint(self):
        def draw(a, x, y):
            a *= (1 + .3 * np.sin(x / 9) * np.sin(y / 7))[..., None]        # so that only a true copy matches at once
            a[170:231, 100:161] = a[170:231, 220:281]                       # the best match, 120 px to the left
            a[197:204, 127:134] = 60000                                     # and a glint in it
            a[193:208, 243:258] = 1000, 9000, 1000                          # the fault
        c = bench.cover(self.field(draw), (250, 200, 14), out=self.t / 'second.tiff', why='a spot')
        self.assertGreater(c.covers[0]['tried'], 1)
        self.assertNotEqual(c.covers[0]['source'], [-120, 0])
        self.assertLess(tifffile.imread(c.file)[186:215, 236:265].max(), 24000)

    def test_a_colour_that_does_not_fit_the_light_is_refused(self):
        def draw(a, x, y):
            a[...] = a * (.1, .1, .3)                                       # dark blue skin
            a[193:208, 243:258] = 60000                                     # and a white glint, which would come out bright blue
        with self.assertRaisesRegex(ValueError, 'does not fit its light.*Nothing was written'):
            bench.cover(self.field(draw), (250, 200, 14), out=self.t / 'blue.tiff', why='a glint', kind='colour')
        self.assertFalse((self.t / 'blue.tiff').exists())

    def test_a_pit_like_no_other_is_refused_and_its_colour_can_be_mended(self):
        def draw(a, x, y):
            r = np.hypot(x - 250, y - 200)
            a[r < 40] = 1500
            ring = (r > 18) & (r < 30)
            a[ring] = (26000 + 24000 * np.sin(5 * np.arctan2(y - 200, x - 250)))[ring][:, None] * (.8, 1, .9)
            a[r < 12] = 40000, 6000, 20000                                  # grains of a wrong colour
        file = self.field(draw)
        with self.assertRaisesRegex(ValueError, "like no other place.*Nothing was written.*kind='colour'"):
            bench.cover(file, (250, 200, 13), out=self.t / 'no.tiff', why='pink grains')
        c = bench.cover(file, (250, 200, 13), out=self.t / 'yes.tiff', why='pink grains', kind='colour')
        old, new = (tifffile.imread(f)[196:205, 246:255].reshape(-1, 3).mean(0) for f in (file, c.file))
        self.assertAlmostEqual(new.mean() / old.mean(), 1, delta=.1)        # its light stays
        self.assertGreater(new[1], new[0])                                  # and it is no longer pink
        self.assertEqual(c.covers[0]['mark'], 'recoloured')

    def test_a_named_source_is_the_one_that_is_taken(self):
        c = bench.cover(self.file, (600, 760, 6), out=self.t / 'clean.tiff', why='a crumb', source=(0, -120))
        self.assertEqual(c.covers[0]['source'], [0, -120])


if __name__ == '__main__':
    unittest.main()

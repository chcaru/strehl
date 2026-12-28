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

    def test_ground_stays_black_under_a_patch_across_the_edge(self):
        edge = 300 + 300 - 215                                              # where the shell ends at its middle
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

    def test_a_named_source_is_the_one_that_is_taken(self):
        c = bench.cover(self.file, (600, 760, 6), out=self.t / 'clean.tiff', why='a crumb', source=(0, -120))
        self.assertEqual(c.covers[0]['source'], [0, -120])


if __name__ == '__main__':
    unittest.main()

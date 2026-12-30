"""stack_from: a stack made of arrays. Most of it runs without an engine: in its place a merge that is the plain average. What the engine itself does with
such a stack is asked at the end, where BENCH_PROGRAM names a built strehl. Run: python scripts/test-bench-arrays.py"""
import contextlib
import gc
import hashlib
import importlib
import io
import json
import os
import re
from pathlib import Path
import shutil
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
from bench import closed, fold, lost, stack_from, window                # noqa: E402

A = sys.modules['bench.arrays']
PROGRAM = os.environ.get('BENCH_PROGRAM')
H, W, N = 200, 320, 8
SPREAD = 30.                                            # steps
WHITE = 14848


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as said:
        out = f(*a, **k)
    quiet.said = said.getvalue()
    return out


def soft(a, s):
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), s) if s else a


def scene(n=N, colours=(0, 1, 2), seed=5, spread=SPREAD, high=H, wide=W):
    """A texture that is sharp in plane n // 2, in these colours, on even ground, and noise."""
    lot = np.random.default_rng(seed)
    drawn = soft(lot.standard_normal((high - 40, high - 40)), 1) * 900
    out = []
    for k in range(n):
        light = np.full((high, wide, 3), (800, 1500, 1000), np.float32)
        for c in colours:
            light[20:-20, 20:high - 20, c] += soft(drawn, 1.2 * abs(k - n // 2))
        out.append(light + (lot.standard_normal(light.shape) * spread).astype(np.float32))
    return out


def averaged(part, about, program, store):
    """In place of the engine: the merge is the plain average, and the master too."""
    n = about['rect'][2] * about['rect'][3]
    w = types.SimpleNamespace(about=about, folder=part, frames=about['frames'], numbers=[f['plane'] for f in about['frames']], _same=lambda *a: None)
    whole = np.mean([bench.Window._read(w, k)[:-1] for k in range(len(w.frames))], 0).astype('<f4').tobytes()
    assert len(whole) == 4 * n * about['planes']
    (part / 'whole.f32').write_bytes(whole)
    (part / 'finish.json').write_text(json.dumps({'from': A.SAYS, 'key': about['key']}))
    (part / 'fill.json').write_text(json.dumps({'refused': A._left_out(about), 'warnings': [], 'stack': None}))
    if len(w.frames) >= A.FINISHED:
        (part / A.FILE).write_bytes(b'a master')
    A._head(about | {'whole_sha256': hashlib.sha256(whole).hexdigest()}, part)


class Case(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory(prefix='bench-arrays-', dir=os.environ.get('STREHL_TEST_TMP'))
        cls.top = Path(cls.room.name)
        cls.store = cls.top / 'store'
        cls.store.mkdir()
        cls.program = cls.top / 'program'
        cls.program.write_bytes(b'one')
        cls.planes = scene()

    @classmethod
    def tearDownClass(cls):
        cls.room.cleanup()

    def setUp(self):
        for name, to in (('_merged', averaged), ('_knows_windows', lambda p, store: None)):
            patch = mock.patch.object(A, name, to)
            patch.start()
            self.addCleanup(patch.stop)

    def make(self, planes=None, **k):
        k = {'white': WHITE, 'noise': SPREAD, 'store': self.store, 'program': self.program} | k
        return quiet(stack_from, self.planes if planes is None else planes, **k)

    def left(self):
        return sorted(p.name for p in self.store.iterdir())


class Refusals(Case):
    def refused(self, says, planes=None, kind=ValueError, **k):
        before = self.left()
        with mock.patch.object(A, '_merged', side_effect=AssertionError('the engine was started')), self.assertRaisesRegex(kind, says):
            self.make(planes, **k)
        self.assertEqual(self.left(), before)

    def test_planes(self):
        p = self.planes
        hole = p[-1].copy()
        hole[7, 11, 1] = np.nan
        ends = p[2].copy()
        ends[0, 0, 0] = np.inf
        for says, planes in (
                ('one plane', p[:1]), ('no plane', []), ('make a new one', iter(())), ('plane 1 is .*one shape', [p[0], p[1][:, :-2]]), ('plane 7 .*NaN.* x 11, y 7', [*p[:-1], hole]),
                ('no numbers', [p[0], ends]), (r'plane\[:200, :318\]', [q[:, :-1] for q in p]), ('128 pixels', [q[:100] for q in p]), (r'plane\[\.\.\., :3\]', [np.dstack([q, q[..., 0]]) for q in p]),
                ('one shape', [p[0], p[1][..., 0]]), ('single plane', p[0]), ('single plane', p[0][..., 0]), ('plane 3 is plane 1, value for value', [*p[:3], p[1]]),
                ('numpy.moveaxis', [np.moveaxis(q, 2, 0) for q in p]), ('read in two ways', [np.moveaxis(q, 2, 0)[:, :, :3] for q in p]),
                ('half of plane 0 is lighter', [q * 20 for q in p]), ('under one step', [q * 1e-6 for q in p]), ('far under black', [q - 5000 for q in p])):
            with self.subTest(says):
                self.refused(says, planes)
        for says, planes in (('8 bits', [np.uint8(np.clip(q / 60, 0, 255)) for q in p]), ('complex', [q.astype(complex) for q in p]), ('bool', [q > 1500 for q in p]),
                             ('object', [q.astype(object) for q in p]), ('<U', [np.full((H, W), 'a') for _ in p]), ('float16', [q.astype(np.float16) for q in p]),
                             ('one path', 'a.tif'), ('a list of arrays', 5)):
            with self.subTest(says):
                self.refused(says, planes, TypeError)

    def test_words(self):
        p = self.planes
        for says, k in (('white=5 is not over', dict(white=5, black=5)), ('are numbers', dict(white='full')), ('are numbers', dict(white=float('nan'))), ('noise once', dict(noise=None)),
                        ('noise once', dict(variance=p)), ('over nought', dict(noise=0)), ('over nought', dict(noise=-1)), ('over nought', dict(noise=float('nan'))), ('neither a spread', dict(noise=(-1, 2))),
                        ('neither a spread', dict(noise=(1, 2, 3))), ('for each pixel', dict(noise=None, variance=[p[0][:-2]] * N)), ('nought everywhere', dict(noise=None, variance=[p[0] * 0] * N)),
                        ('has none for plane 4', dict(noise=None, variance=p[:4])), ('no share', dict(share=[.9, -.1])), ('no share', dict(share=[np.nan, .1])), ('has the shape', dict(share=[.1] * 9)),
                        ('has the shape', dict(share=np.ones((3, 2)))), ('gate= is a list of 3', dict(gate=[])), ('gate= is a list', dict(gate=[{'dominance': [1, 2]}] * 3)), ('step=', dict(step=0)),
                        ('pieces=', dict(pieces=0)), ('a row for each', dict(placement=[(1, 0)] * N)), ('there are 8 planes', dict(placement=[(1, 1, 0)] * (N + 1))), ('more planes', dict(placement=[(1, 1, 0)] * 3)),
                        ('a row for each', dict(placement=[(3, 1, 0)] * N)), ('another colour', dict(placement=[(1, 1, 0)] * N, mosaic=True)), ('leave mosaic= out', dict(mosaic=True)),
                        ('two arrays', dict(noise=None, twice=p[0])), ('guess=True', dict(noise=None, twice=p[:2], guess=True))):
            with self.subTest(says=says, given=list(k)):
                self.refused(says, **k)

    def test_the_noise_that_nobody_said(self):
        with self.assertRaises(ValueError) as why:
            self.make(noise=None)
        for word in ('noise=0.01', 'twice=(a, b)', 'nobody guesses'):
            self.assertIn(word, str(why.exception))

    def test_the_nearest_good_ones_are_taken(self):
        plain = self.make()
        for name, planes in {'float64': [q.astype(np.float64) for q in self.planes], 'big-endian': [q.astype('>f4') for q in self.planes], 'Fortran order': [np.asfortranarray(q) for q in self.planes],
                             'a view': [np.repeat(q, 2, 1)[:, ::2] for q in self.planes], 'one array': np.array(self.planes)}.items():
            with self.subTest(name):
                w = self.make(planes)
                self.assertTrue(all(np.array_equal(w.planes[k], self.planes[k]) for k in range(N)))
                self.assertEqual((w.folder / 'whole.f32').read_bytes(), (plain.folder / 'whole.f32').read_bytes())
        for name in 'npy', 'tif':
            files = []
            for k, q in enumerate(self.planes):
                files.append(self.top / f'{k}.{name}')
                if name == 'npy':
                    np.save(files[-1], q)
                else:
                    import tifffile
                    tifffile.imwrite(files[-1], q, photometric='rgb')
            self.assertEqual(self.make(files).folder, plain.folder)
        shut = [q.copy() for q in self.planes]
        for q in shut:
            q.setflags(write=False)
        self.assertEqual(self.make(shut).folder, plain.folder)
        self.make([np.uint8(np.clip(q / 60, 0, 255)) for q in self.planes], linear=True, white=250, noise=.5)
        self.make(self.planes[:2])

    def test_one_buffer_filled_anew(self):
        def each():
            its = np.empty_like(self.planes[0])
            for q in self.planes:
                its[:] = q
                yield its
        self.assertEqual(self.make(each()).folder, self.make().folder)

    def test_the_store(self):
        shots = self.top / 'captured'
        (shots / 'below').mkdir(parents=True)
        (shots / 'one.ARW').write_bytes(b'')
        (shots / 'events.jsonl').write_text('')
        above = self.top / 'above'
        (above / 'capture').mkdir(parents=True)
        (above / 'capture' / 'one.ARW').write_bytes(b'')
        (above / 'capture' / 'events.jsonl').write_text('')
        for where in (shots, shots / 'below', above):
            before = sorted(shots.rglob('*')) + sorted(above.rglob('*'))
            with self.subTest(where.name), self.assertRaises(closed.Closed):
                self.make(store=where)
            self.assertEqual(sorted(shots.rglob('*')) + sorted(above.rglob('*')), before)

    @unittest.skipUnless(os.name == 'nt', 'a junction is of Windows')
    def test_a_store_that_is_a_capture_by_a_link(self):
        import _winapi
        shots, link = self.top / 'linked', self.top / 'link'
        shots.mkdir()
        (shots / 'one.ARW').write_bytes(b'')
        (shots / 'events.jsonl').write_text('')
        _winapi.CreateJunction(str(shots), str(link))
        try:
            with self.assertRaises(closed.Closed):
                self.make(store=link)
            self.assertEqual(len(list(shots.iterdir())), 2)
        finally:
            os.rmdir(link)                              # the link alone

    def test_shots_that_came_while_it_was_made(self):
        store = self.top / 'later'
        store.mkdir()

        def and_shots_come(part, about, program, to):
            averaged(part, about, program, to)
            (store / 'one.ARW').write_bytes(b'')
            (store / 'events.jsonl').write_text('')
        with mock.patch.object(A, '_merged', and_shots_come), self.assertRaises(closed.Closed):
            self.make(store=store)
        self.assertFalse([p for p in store.iterdir() if re.fullmatch('arrays-[0-9a-f]{24}', p.name)])

    def test_too_little_room(self):
        little = lambda gb: mock.patch.object(A.shutil, 'disk_usage', lambda _: types.SimpleNamespace(free=gb * 1e9))
        with little(.1):
            self.refused(r'8 planes of 320 x 200 px take up to 0.1 GB .* where 0.1 are free, and about 2 GB of memory', kind=OSError)
        asked = []

        class Large:
            shape = 131, 6300, 9500, 3

            def __getitem__(self, k):
                asked.append(k)
        with little(50):
            self.refused('131 planes of 9500 x 6300 px take up to 10[0-9]', Large(), OSError)
        self.assertEqual(asked, [])

        def each():
            for k, q in enumerate(self.planes):
                asked.append(k)
                yield q
        free = iter([.2, .2, .2, .2, .1031, .1031, .1031])
        with mock.patch.object(A.shutil, 'disk_usage', lambda _: types.SimpleNamespace(free=next(free, .1031) * 1e9)):
            self.refused('has no more room after [1-9] planes', each(), OSError)

    def test_a_program_that_is_too_old(self):
        with mock.patch.object(A, '_knows_windows', side_effect=RuntimeError('older than this bench')):
            self.refused('older than this bench', kind=RuntimeError)


class Kept(Case):
    def test_it_is_a_window_like_another(self):
        w = self.make(what='a texture\nthat a program drew', step=5)
        self.assertEqual(w.shape, (H, W))
        self.assertEqual((w.turn, w.is_whole, w.stack, w.numbers), (0, True, None, list(range(N))))
        for k in range(N):
            self.assertTrue(np.array_equal(w.planes[k], self.planes[k]))
        self.assertTrue(np.allclose(w.variance[0], SPREAD ** 2 / 2))
        its = quiet(window, w.folder, store=self.store, program=self.program)
        self.assertTrue(np.array_equal(its.planes[3], self.planes[3]))
        piece = quiet(window, w.folder, at=(100, 100), size=64, store=self.store, program=self.program)
        self.assertTrue(np.array_equal(piece.planes[3], self.planes[3][68:132, 68:132]))
        self.assertIn('a texture that a program drew', repr(w))
        self.assertIn('5 micrometres', repr(w))

    def test_one_channel_and_a_mosaic(self):
        grey = [q[..., 1] for q in self.planes]
        w = self.make(grey)
        self.assertTrue(np.array_equal(w.planes[2], np.dstack([grey[2]] * 3)))
        w = self.make(grey, mosaic=True)
        self.assertEqual((w.planes[2].shape, len(w.about['sites'])), ((H, W), 4))
        self.assertTrue(np.array_equal(w.planes[2], grey[2]))

    def test_light_is_brought_to_steps_and_whole_steps_lie_as_such(self):
        w = self.make([q / WHITE for q in self.planes], white=1, noise=SPREAD / WHITE)
        self.assertLess(abs(w.planes[1] - self.planes[1]).max(), .01)
        self.assertAlmostEqual(w.about['noise'][1][0], SPREAD ** 2, places=3)
        whole = [np.uint16(q.clip(0).round() + 512) for q in self.planes]
        w = self.make(whole, white=15360, black=512)
        self.assertEqual({b[1] for f in w.frames for b in f['blocks'][:-1]}, {0})
        self.assertTrue(np.array_equal(w.planes[1], whole[1].astype(np.float32) - 512))
        some = [q.astype(np.float32) for q in whole]
        some[0][::9, ::7] += .25
        w = self.make(some, white=15360)
        self.assertTrue(np.array_equal(w.planes[0], some[0]))
        self.assertTrue(0 < w.frames[0]['blocks'][0][1] < H * W // 4)

    def test_the_same_arrays_are_the_same_stack(self):
        with mock.patch.object(A, '_merged', side_effect=averaged) as engine:
            planes = scene(seed=9)
            first = self.make(planes)
            self.assertEqual((self.make([q.copy() for q in planes]).folder, engine.call_count), (first.folder, 1))
            other = [q.copy() for q in planes]
            other[4][3, 3, 0] += 1
            folders = {first.folder, self.make(other).folder, self.make(planes, noise=31).folder, self.make(planes, white=14847).folder, self.make([q.astype(np.float64) for q in planes]).folder}
            two = self.top / 'another'
            two.write_bytes(b'two')
            folders.add(self.make(planes, program=two).folder)
            self.assertIn('that folder may go', quiet.said)
        self.assertEqual(len(folders), 6)
        self.assertFalse([n for n in self.left() if '.part-' in n])

    def test_one_that_was_changed_on_the_disk(self):
        w = self.make(scene(seed=10))
        with open(w.folder / 'planes.bin', 'r+b') as f:
            f.seek(w.frames[2]['blocks'][1][0] + 40)
            its = f.read(1)
            f.seek(-1, 1)
            f.write(bytes([its[0] ^ 1]))
        self.assertTrue(np.array_equal(w.planes[1], scene(seed=10)[1]))
        with self.assertRaisesRegex(bench.Damaged, r'stack_from\(\.\.\.\)') as why:
            w.planes[2]
        self.assertNotIn('window(', str(why.exception))
        self.assertNotIn('fills it', str(why.exception))

    def test_one_that_was_cut_off_is_never_opened(self):
        def dies(part, about, program, store):
            A._head(about | {'whole_sha256': '', A.MARK: about[A.MARK] | {'half': True}}, part)
            shutil.copytree(part, self.top / 'half')
            raise KeyboardInterrupt
        with mock.patch.object(A, '_merged', dies), self.assertRaises(KeyboardInterrupt):
            self.make(scene(seed=11))
        with self.assertRaisesRegex(bench.Damaged, 'cut off while it was made'):
            quiet(window, self.top / 'half', store=self.store, program=self.program)
        self.assertFalse([n for n in self.left() if '.part-' in n])


class Mark(Case):
    def altered(self, w, change, seal=True):
        to = Path(tempfile.mkdtemp(dir=self.top)) / 'copy'
        shutil.copytree(w.folder, to)
        about = json.loads((to / 'window.json').read_bytes())
        change(about)
        text = json.dumps(about).encode()
        (to / 'window.json').write_bytes(text)
        if seal:
            (to / 'window.sha256').write_text(hashlib.sha256(text).hexdigest())
        return to

    def open(self, folder):
        return quiet(window, folder, store=self.store, program=self.program)

    def test_it_stands_in_every_print_and_on_every_copy(self):
        w = self.make()
        self.assertIn(A.SAYS, w.marks)
        for v in (w, w.wide, w.inner, self.open(self.altered(w, lambda a: None))):
            self.assertEqual(v.marks[0], A.SAYS)
            self.assertIn('THIS IS NO CAMERA', repr(v))
        copy = bench._copy_of(w, [1, 2, 3], self.top / 'three')
        self.assertEqual(self.open(copy).marks, w.marks)
        a = bench.Folded()
        a.light, a.numbers, a._of, a.same_build, a.warnings, a._filled = w.whole, w.numbers, N, True, [], bench._filled_with(w)
        self.assertIn(A.SAYS, repr(a))
        self.assertIn(A.SAYS, a._source)

    def test_one_that_was_taken_out_is_refused(self):
        w = self.make()
        for name, change in {'the words': lambda a: a.pop(A.MARK), 'the words within': lambda a: a[A.MARK].pop('says'), 'its marks': lambda a: a[A.MARK].pop('marks'),
                             'all but the finish': lambda a: [a.pop(A.MARK), a.update(stack=[], cover='', domain='')]}.items():
            with self.subTest(name), self.assertRaisesRegex(bench.Damaged, 'does not say so any more'):
                self.open(self.altered(w, change))
        with self.assertRaisesRegex(bench.Damaged, 'not as it was kept'):
            self.open(self.altered(w, lambda a: a.pop(A.MARK), seal=False))

    def test_a_list_that_names_no_shots_is_named(self):
        w = self.make()
        to = self.altered(w, lambda a: [a.pop(A.MARK), a.update(stack=[], cover='', domain='', place=[0, 0, W, H])])
        (to / 'finish.json').unlink()
        v = self.open(to)
        self.assertRegex(v.marks[0], 'names no shots')
        self.assertIn('names no shots', repr(v))
        self.assertIn('names no shots', bench._filled_with(v))
        for about in {'stack': ['arrays', 'ab' * 32]}, {'stack': [[]]}, {'stack': None}:
            with self.subTest(about):
                self.assertRegex(A.marks(types.SimpleNamespace(about=about))[0], 'names no shots')

    def test_a_cameras_window_has_none(self):
        """The engine names a plain shot by its size and time, and one in an archive by the SHA-256 of what lies in it, which may begin with a letter."""
        w = self.make()
        plain, letter, digit = '2614048 SystemTime { intervals: 134430426201992204 }', 'ab' * 32, '7c' * 32
        for name, shots in {'plain': [[plain], [plain]], 'in archives': [[letter], [digit]], 'four of a plane, in archives': [[letter] * 4, [digit] * 4], 'both kinds': [[plain], [letter]]}.items():
            with self.subTest(name):
                to = self.altered(w, lambda a: [a.pop(A.MARK), a.update(stack=shots, cover='Some', domain='', place=[0, 0, W, H])])
                (to / 'finish.json').unlink()
                (to / 'fill.json').write_text(json.dumps({'refused': ['the restoration was refused'], 'warnings': []}))
                v = self.open(to)
                self.assertEqual((v.marks, bench._filled_with(v), v.turn), ([], '', 1))
                self.assertNotIn('NO CAMERA', repr(v))
                self.assertIn('In the fill, the restoration was refused.', repr(v))

    def test_smoothed_colours_are_told_where_there_are_three(self):
        one = [p[..., 1] for p in self.planes]
        for name, w, says in (('three', self.make(), 1), ('one channel', self.make(one), 0), ('a mosaic', self.make(one, mosaic=True), 0)):
            with self.subTest(name):
                self.assertEqual(len(A.smoothed(w.about)), says)
        self.assertEqual(A.smoothed({'stack': [['a shot']], 'planes': 12}), [])

    def test_the_words_say_what_is_not_known(self):
        plain = self.make()
        self.assertIn('noise counted as white', plain.marks)
        self.assertTrue(any('none measured on this stack' in m for m in plain.marks))
        self.assertNotIn('noise not measured', plain.marks)
        self.assertIn('noise not measured', self.make(guess=True).marks)
        self.assertEqual(self.make(share=[.8, .05], gate=plain.about['thresholds']).marks, [A.SAYS])
        self.assertIn('at the 2 finest sizes', repr(plain))

    def test_light_of_another_stack(self):
        w, v = self.make(), self.make(scene(seed=12))
        its = types.SimpleNamespace(_place_of=bench._whose(v))
        with self.assertRaisesRegex(ValueError, 'of other arrays'):
            bench._same_place(w, its)
        bench._same_place(w, types.SimpleNamespace(_place_of=bench._whose(w)))
        for name, k in {'white': {'white': 20000}, 'black': {'black': 500}, 'placement': {'placement': [(1, k % 2, 0) for k in range(N)]}}.items():
            its = types.SimpleNamespace(_place_of=bench._whose(self.make(**k)))
            with self.subTest(name), self.assertRaisesRegex(ValueError, f'the same ones under another .*{name}='):
                bench._same_place(w, its)
        one = [p[..., 1] for p in self.planes]                  # one array may be one channel or a mosaic
        its = types.SimpleNamespace(_place_of=bench._whose(self.make(one, mosaic=True)))
        with self.assertRaisesRegex(ValueError, 'mosaic='):
            bench._same_place(self.make(one), its)

    def test_a_bench_from_before_opens_none(self):
        self.assertNotIn('place', json.loads((self.make().folder / 'window.json').read_bytes()))

    def test_lost_asks_the_planes_and_shots_are_refused(self):
        w = self.make()
        got = quiet(lost, w, (100, 100), size=64)
        self.assertEqual(got.arrays['shot'].shape, got.arrays['master'].shape)
        self.assertIn(got.sharpest, w.numbers)
        with self.assertRaisesRegex(ValueError, 'has no shots'):
            lost(w, (100, 100), size=64, shots=True)

    def test_a_stack_of_few_planes(self):
        w = self.make(self.planes[:6])
        self.assertRegex(quiet.said, '6 planes make a stack and no photograph, which takes 7')
        for call in (lambda: bench.finish(w), lambda: bench.finish(w, light=w.whole)):
            with self.assertRaisesRegex(ValueError, '6 planes make a stack and no photograph, which takes 7'):
                quiet(call)
        with mock.patch.dict(os.environ, {'BENCH_STORE': str(self.store)}), self.assertRaisesRegex(LookupError, 'takes 7'):
            bench.stack(w.folder)
        self.make(self.planes[:7])
        self.assertNotIn('no photograph', quiet.said)


class Noise(Case):
    GAIN, READ = .404, 1.334

    def pair(self, seed=1, shape=(640, 1000), light=None):
        lot = np.random.default_rng(seed)
        if light is None:
            light = np.repeat(np.repeat(np.geomspace(150, 9000, 40).reshape(4, 10), shape[0] // 4, 0), shape[1] // 10, 1)[..., None] * np.array([.6, 1, .8])
        return [(light + lot.standard_normal(light.shape) * np.sqrt(self.GAIN * light + self.READ ** 2)).astype(np.float32) for _ in 'ab']

    def test_from_a_pair(self):
        lines, share, *_ = A.measured(*self.pair())
        for light in (300, 2000, 7000):
            for a, b in lines:
                self.assertAlmostEqual((a + b * light) / (self.GAIN * light + self.READ ** 2), 1, delta=.04)
        from bench.replay import noise_gain
        self.assertTrue(np.allclose(share[:4], noise_gain(6)[:4], rtol=.12))

    def test_the_shares_of_a_pair_go_into_the_list(self):
        """Without them the merge takes noise that neighbours share for white."""
        two = [soft(v, .8) for v in self.pair()]
        share = [float(np.float32(v)) for v in A.measured(*two)[1]]
        w = self.make(noise=None, twice=two)
        for frame in w.about['frames']:
            self.assertEqual(frame['beta'], share[:len(frame['beta'])])
            self.assertGreaterEqual(len(frame['beta']), 4)
        self.assertNotIn('noise counted as white', w.marks)

    def test_a_variance_follows_the_measure_of_the_light(self):
        low = [p / WHITE for p in self.planes]
        flat = np.full((H, W), (SPREAD / WHITE) ** 2)
        for name, v in {'a pixel': flat, 'three colours, of which green counts': np.dstack([9 * flat, flat, 4 * flat])}.items():
            with self.subTest(name):
                w = self.make(low, white=1, noise=None, variance=[v] * N)
                self.assertTrue(np.allclose(w.about['white'], WHITE) and np.allclose(w.variance[0], self.make().variance[0], rtol=1e-3), np.unique(w.variance[0])[:4])

    def test_smoothed_noise_has_another_share(self):
        lot = np.random.default_rng(3)
        a, b = (soft(1000 + 40 * lot.standard_normal((600, 800)).astype(np.float32), .8) for _ in 'ab')
        _, share, field, _ = A.measured(a, b)
        from bench.replay import noise_gain
        self.assertLess(share[0] / share[2], .5 * noise_gain(6)[0] / noise_gain(6)[2])
        make, lots = A._like(field, 512), np.random.default_rng(1)
        from bench.replay import differences, gaussian
        its = [np.mean(v[8:-8, 8:-8] ** 2) for v in differences(gaussian(make(lots), 3))[:3]]
        self.assertTrue(np.allclose(its / its[0], np.array(share[:3]) / share[0], rtol=.25), (its, share[:3]))

    def test_a_pair_that_is_none(self):
        lot = np.random.default_rng(4)
        light = 2000 + soft(lot.standard_normal((400, 600)).astype(np.float32), 1.5)[..., None] * 900 * np.ones(3, np.float32)
        a, b = self.pair(light=light.astype(np.float64))
        A.measured(a, b)
        moved = cv2.warpAffine(light, np.float32([[1, 0, .3], [0, 1, 0]]), (600, 400), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
        for says, two in (('value for value', (a, a.copy())), ('more than 1 part in 100', (a, b * 1.02)), ('0.3. px to the side', (a, self.pair(2, light=moved.astype(np.float64))[0]))):
            with self.subTest(says), self.assertRaisesRegex(ValueError, says):
                A.measured(*two)

    def test_the_limits_hang_on_no_picture_and_no_amount(self):
        limits = lambda *a, **k: self.make(*a, **k).about['thresholds']
        first = limits()
        self.assertEqual(first, limits(scene(seed=13)))
        self.assertEqual(first, limits(noise=90))
        self.assertNotEqual(first, limits(share=[.5, .1]))
        self.assertNotEqual(first, limits(self.planes[:7]))
        self.assertEqual([t['measured'] for t in first], [True] * 2 + [False])

    def test_reckoned_as_the_engine_reckons(self):
        # What the engine wrote for 16 planes at the sizes that it does not measure: pyramid.rs, `dominance_null` and `chi2_null`.
        its = A._reckoned(16)
        for name, pair in (('dominance', (2.90163, 3.47666)), ('coherence', (2.11230, 2.62415)), ('wide', (1.23233, 1.31607))):
            self.assertTrue(np.allclose(its[name], pair, rtol=.02), (name, its[name]))

    def test_white_noise_reaches_the_limits_as_often_as_they_say(self):
        from bench.replay import _smooth, differences, gaussian, noise_gain
        white, lot, planes = noise_gain(6), np.random.default_rng(21), 12
        make = A._shaped(white[:6], 640)
        told, most, all_ = A.limits(planes, 6, [white[:6]] * planes, lambda lot, k: make(lot)), None, 0
        for _ in range(planes):
            lv = differences(gaussian(lot.standard_normal((900, 900)).astype(np.float32), 1))[0]
            z = _smooth(lv * lv) / white[0]
            most, all_ = z if most is None else np.maximum(most, z), all_ + z
        over = np.mean(most / ((all_ - most) / (planes - 1)) > told[0]['dominance'][0])
        self.assertAlmostEqual(over, .01, delta=.002)


class Placed(Case):
    def test_nothing_moved_is_the_same_bytes(self):
        a, b = self.make(), self.make(placement=[(1, 0, 0)] * N)
        self.assertEqual(a.folder, b.folder)

    def test_planes_come_to_lie_on_each_other(self):
        lot = np.random.default_rng(6)
        light = 1500 + soft(lot.standard_normal((H, W)).astype(np.float32), 2.5) * 2500
        rows = [(1 + .001 * k, .4 * k, -.7 * k) for k in range(N)]
        mid = np.array([(W - 1) / 2, (H - 1) / 2])
        moved = []
        for g, dx, dy in rows:                          # the plane that this row brings back
            m = np.float32([[g, 0, mid[0] - g * mid[0] + dx], [0, g, mid[1] - g * mid[1] + dy]])
            moved.append(cv2.warpAffine(light, m, (W, H), flags=cv2.INTER_LANCZOS4 | cv2.WARP_INVERSE_MAP, borderMode=cv2.BORDER_REFLECT) + lot.normal(0, .01, light.shape).astype(np.float32))
        w = self.make(moved, placement=rows, noise=5)
        inner = np.s_[20:-20, 20:-20]
        off = lambda a: np.abs(a[inner] - light[inner]).max() / light.std()
        self.assertLess(off(w.planes[7][..., 1]), .08)
        turned = self.make(moved, placement=[(2 - g, -dx, -dy) for g, dx, dy in rows], noise=5)
        self.assertGreater(off(turned.planes[7][..., 1]), 1)
        self.assertRegex(repr(w), r'All of them reach \[\d+:\d+, \d+:\d+\]')

    def test_the_limits_are_those_of_noise_that_was_moved(self):
        """Every plane sampled between its pixels, by another amount across the picture: noise alone reaches the limits as often as they say."""
        from bench.replay import _smooth, differences, gaussian
        rows = [(1 + .002 * (k - 5), .3 * k, -.2 * k) for k in range(12)]
        lot = np.random.default_rng(22)
        planes = [lot.normal(1500, SPREAD, (1000, 1000)).astype(np.float32) for _ in rows]
        w = self.make(planes, placement=rows)
        most, all_ = None, 0
        for k, p in enumerate(w.planes):
            lv = differences(gaussian(A._cells(p[..., 1] - 1500) / (SPREAD / 2 ** .5), 1))[0]
            z = _smooth(lv * lv) / w.noise[k][0]
            most, all_ = z if most is None else np.maximum(most, z), all_ + z
        over = np.mean((most / ((all_ - most) / 11) > w.about['thresholds'][0]['dominance'][0])[16:-16, 16:-16])
        self.assertAlmostEqual(over, .01, delta=.002)

    def test_what_it_leaves_of_the_noise(self):
        w = self.make(placement=[(1, 0, 0)] + [(1, .5, .5)] * (N - 1))
        self.assertTrue(np.isnan(w.noise[0]).all())
        self.assertLess(w.noise[1][0], .7)
        lot = np.random.default_rng(8)
        many = self.make([lot.normal(1500, SPREAD, (512, 512, 3)).astype(np.float32) for _ in range(2)], placement=[(1, .5, .5)] * 2)
        from bench.replay import differences, gaussian
        light = many.planes[0][..., 1]
        cells = .5 * (light[::2, 1::2] + light[1::2, ::2])
        its = [np.mean(v[8:-8, 8:-8] ** 2) / (SPREAD ** 2 / 2) for v in differences(gaussian(cells, 3))[:2]]
        self.assertTrue(np.allclose(its, many.noise[0][:2], rtol=.1), (its, many.noise[0]))


class Colours(Case):
    def test_detail_in_blue_alone_is_warned_of(self):
        for colours, warned in (((2,), True), ((0,), True), ((1,), False), ((0, 1, 2), False), ((), False)):
            w = self.make(scene(colours=colours))
            with self.subTest(colours):
                self.assertEqual('AVERAGES IT AWAY' in repr(w), warned)
                self.assertEqual('AVERAGES IT AWAY' in quiet.said, warned)
                self.assertIn('green alone', repr(w))


class Writes(Case):
    def test_nothing_outside_of_the_store(self):
        apart = Path(tempfile.mkdtemp(dir=self.top))
        kept = apart / 'mine.npy'
        np.save(kept, np.array(self.planes))
        mapped = np.load(kept, mmap_mode='r+')
        before, heard = kept.read_bytes(), []

        def ear(event, args):
            if not ear.on:
                return
            if event == 'open' and isinstance(args[0], (str, bytes, os.PathLike)) and (args[1] and set(str(args[1])) & set('wax+') or args[2] & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)):
                heard.append(args[0])
            elif event in ('os.mkdir', 'os.rename', 'os.remove', 'os.rmdir', 'shutil.rmtree', 'os.link'):
                heard.extend(a for a in args[:2] if isinstance(a, (str, bytes, os.PathLike)))
        ear.on = True
        sys.addaudithook(ear)
        try:
            w = self.make(mapped)
            quiet(lost, w, (100, 100), size=64)
            inside, count = [os.path.realpath(os.fsdecode(p)) for p in heard], len(heard)
            (apart / 'planted').write_text('')
        finally:
            ear.on = False
        self.assertTrue(count)
        self.assertEqual([p for p in inside if not p.startswith(os.path.realpath(self.store)) and os.path.basename(p).lower() != 'nul'], [])
        self.assertEqual(len(heard), count + 1)                 # the listener does hear one
        self.assertEqual(kept.read_bytes(), before)
        self.assertFalse([p for p in inside if closed._shot(os.path.basename(p))])


@unittest.skipUnless(PROGRAM and Path(PROGRAM).is_file(), 'BENCH_PROGRAM names no built strehl')
class Engine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.room = tempfile.TemporaryDirectory(prefix='bench-arrays-', dir=os.environ.get('STREHL_TEST_TMP'))
        cls.store = Path(cls.room.name)
        cls.env = mock.patch.dict(os.environ, {'BENCH_STORE': str(cls.store)})
        cls.env.start()
        cls.planes = scene()
        cls.w = quiet(stack_from, cls.planes, white=WHITE, noise=SPREAD, what='a texture that a program drew')

    @classmethod
    def tearDownClass(cls):
        cls.env.stop()
        cls.room.cleanup()

    def test_it_folds_as_it_was_folded(self):
        self.assertTrue(np.array_equal(quiet(fold, self.w).light, self.w.whole))
        a = quiet(fold, self.w, on='both')
        self.assertTrue(a.equal)
        self.assertIn(A.SAYS, repr(quiet(fold, self.w, planes=range(2, 6))))

    def test_the_sharp_plane_wins_and_the_ground_is_averaged(self):
        drawn = np.s_[60:140, 60:140, 1]
        light = self.w.whole
        its = [np.corrcoef(p[drawn].ravel(), light[drawn].ravel())[0, 1] for p in self.w.planes]
        self.assertEqual(int(np.argmax(its)), N // 2)
        ground = np.s_[30:-30, 220:300, 1]
        self.assertLess(light[ground].std(), 1.3 * np.mean(self.planes, 0)[ground].std())

    def test_a_window_out_and_in_again(self):
        m = quiet(bench.made_stack)
        w = quiet(window, m.stack, at=m.places['pit'], size=200, store=m.store)
        w = quiet(window, w.folder, turn=0).wide
        a = w.about
        v = quiet(stack_from, w.planes, white=a['white'] - a['black'], variance=[q[::2, ::2] for q in w.variance], share=w.noise, gate=a['thresholds'], pieces=a['per_chunk'])
        for name in 'planes.bin', 'whole.f32':
            self.assertEqual(closed.sha(w.folder / name), closed.sha(v.folder / name), name)

    def test_a_window_folded_in_pieces_out_and_in_again(self):
        """Without the restoration the engine folds in pieces and keeps no half-stacks: a list that says both ends its card's fold."""
        m = quiet(bench.made_stack)
        w = quiet(window, m.stack, at=m.places['pit'], size=200, store=m.store, switches={'STREHL_OPTICAL_RESTORE': 'off'})
        w = quiet(window, w.folder, turn=0).wide
        a = w.about
        self.assertLess(a['per_chunk'], len(a['frames']))
        given = dict(white=a['white'] - a['black'], variance=[q[::2, ::2] for q in w.variance], share=w.noise, gate=a['thresholds'])
        v = quiet(stack_from, w.planes, pieces=a['per_chunk'], **given)
        self.assertEqual(v.about['halves'], a['halves'])
        for name in 'planes.bin', 'whole.f32':
            self.assertEqual(closed.sha(w.folder / name), closed.sha(v.folder / name), name)
        five = quiet(stack_from, w.planes, pieces=5, **given)
        self.assertTrue(np.array_equal(quiet(bench.fold, five, on='processor').light, five.whole))

    def test_the_finish_and_the_photograph_say_what_they_are(self):
        from bench.renders import Row
        for a in (quiet(bench.finish, self.w), quiet(bench.finish, self.w, light=self.w.whole), quiet(bench.finish, self.w, light=np.array(self.w.whole))):
            self.assertEqual(a.marks[0], A.SAYS)
            self.assertIn('red and blue are smoothed', repr(a))
        whole, inner = self.w.whole.clip(0), np.s_[8:-8, 8:-8]      # nothing under black; green as it was folded; red and blue as every master has them
        self.assertLess(abs(a.light * WHITE - whole)[..., 1].max(), .01)
        for c in (0, 2):
            made = whole[..., 1] + cv2.GaussianBlur(whole[..., c] - whole[..., 1], (7, 7), 1)
            self.assertLess(abs(a.light[..., c] * WHITE - made)[inner].max(), .01)
            self.assertGreater(abs(a.light[..., c] * WHITE - whole[..., c])[inner].max(), 50)
        S = quiet(bench.stack, self.w.folder)
        self.assertEqual((S.turn, S.size), (0, (W, H)))
        self.assertIn("not a camera's", S.description)
        self.assertIn('NO CAMERA', repr(S))
        self.assertIn('red and blue are smoothed', repr(S))
        file = quiet(bench.develop, S, {'exposure': .3}, out=self.store / 'out' / 'a.tiff').file
        self.assertIn(A.SAYS.upper(), Row(file, S).marks)
        self.assertIn(A.SAYS, quiet(bench.develop, S, {'exposure': .3}).said)
        self.assertIn(A.SAYS, quiet(bench.look, S, at=(100, 100), size=64).said)
        alone = self.store / 'alone' / 'some-name.tiff'         # without its record and its name: the picture itself says it
        alone.parent.mkdir()
        shutil.copyfile(S.master, alone)
        S = quiet(bench.stack, alone)
        self.assertEqual((S.marks, S.turn), ([A.SAYS], 0))
        self.assertIn('red and blue are smoothed', repr(S))
        self.assertIn(A.SAYS.upper(), Row(S.master, S).marks)
        self.assertEqual(quiet(bench.stack, 'made').marks, [])
        self.assertNotIn('smoothed', repr(quiet(bench.stack, 'made')))

    def test_what_is_laid_into_a_finished_picture_says_it(self):
        """Only what a row of the finish would do with the light is left out here: the mark is taken before that."""
        through = importlib.import_module('bench.through')      # the call has the module's name
        held = self.store / 'held'
        held.mkdir()
        np.save(held / through.HELD, np.zeros((H, W), bool))
        (held / 'told.json').write_text(json.dumps({'corner': [0, 0], 'same': True}))
        t = object.__new__(through.Through)
        t.S, t._folder, t._freed, t._matrices, t.finish = quiet(bench.stack, self.w.folder), held, False, {}, types.SimpleNamespace(name='any')
        a = quiet(fold, self.w)
        with mock.patch.object(through.Through, 'run', lambda *a, **k: (np.zeros((H, W, 3), np.uint16), 0)), mock.patch.object(
                through.Through, '_matrix', lambda self, w: np.eye(3, dtype=np.float32)):
            for name, light in {'finished light': quiet(bench.finish, self.w, light=a), 'a bare merge': a, 'one plane': 4}.items():
                with self.subTest(name):
                    self.assertIn(A.SAYS, quiet(t.lay, (self.w, light, (100, 100, 20)), bare=name != 'finished light').marks)

    def test_every_place_of_it_is_asked(self):
        """The grid reads placed planes and never the shots, so it takes this stack, with the word on shots left out."""
        broken = np.array(self.w.whole)
        broken[60:140, 60:140] = np.mean(self.planes, 0)[60:140, 60:140]        # the drawn patch as the average has it
        self.assertEqual(len(quiet(lost, self.w, at='grid')), 0)
        self.assertGreater(len(quiet(lost, self.w, at='grid', master=broken)), 0)
        with self.assertRaisesRegex(ValueError, 'never the shots'):
            quiet(lost, self.w, at='grid', shots=False)

    def test_a_page_and_a_study_say_whose_picture_it_is(self):
        studies = importlib.import_module('bench.studies')      # the call has the module's name
        S = quiet(bench.stack, self.w.folder)
        with quiet(bench.compose, S, 'plate', page=(80, 80)) as c:
            c.pane('photograph', S, box=(10, 10, 60, 60))
        quiet(c.write, self.store / 'plate.png')
        self.assertIn(A.SAYS, repr(c))
        del c
        gc.collect()                                            # a page and its parts hold each other, and one of them the picture's file
        self.assertEqual(A.of_files([S.master]), [A.SAYS])
        self.assertEqual(A.of_files([self.store / 'plate.png', quiet(bench.stack, 'made').master, self.store / 'none.tiff']), [])
        out = self.store / 'study'
        out.mkdir()
        for origin, under in ([A.SAYS], f"{A.SAYS[0].upper()}{A.SAYS[1:]}. A film"), ([], 'A film'):
            (out / 'made.json').write_text(json.dumps({'files': [], 'marks': 'A film'}))
            studies._note(types.SimpleNamespace(name='any', mark='any'), out, .5, origin)
            self.assertEqual(studies.Made('any', folder=out).marks, under)

    def test_a_list_of_windows_and_a_replay_say_what_it_is(self):
        kept = quiet(bench.windows, quiet(bench.stack, self.w.folder), self.w.folder, animal=np.ones((H, W), bool))
        self.assertEqual([q.marks for q in kept.all], [self.w.marks])
        self.assertIn(f"NO CAMERA'S: {A.SAYS}", repr(kept))
        self.assertIn(A.SAYS, quiet(bench.replay, self.w)._source)

    def test_the_engine_itself_refuses_a_finish_of_six(self):
        w = quiet(stack_from, self.planes[:6], white=WHITE, noise=SPREAD)
        with mock.patch.object(A, 'finished', lambda w: None), self.assertRaisesRegex(RuntimeError, 'at least 7'):
            quiet(bench.finish, w)

    def test_a_program_that_folds_no_window(self):
        before, asked = sorted(self.store.iterdir()), []
        with mock.patch.object(A, '_KNOW', set()):
            self.assertIsNone(A._knows_windows(Path(PROGRAM), self.store))      # a real program, asked by the bench's own door
            self.assertEqual(len(A._KNOW), 1)

        def old(cmd, env, log, tell=None):
            asked.append(env['LOCALAPPDATA'])
            raise RuntimeError("window ended with 2; log.txt says:\nerror: unrecognized subcommand 'window'")
        with mock.patch.object(A, '_KNOW', set()), mock.patch.object(bench, '_run', old):
            with self.assertRaisesRegex(RuntimeError, 'older than this bench'):
                A._knows_windows(Path(PROGRAM), self.store)
            self.assertEqual(A._KNOW, set())
        self.assertEqual(asked, [str(self.store / 'settings')])                 # never the person's own settings
        self.assertEqual([p for p in sorted(self.store.iterdir()) if p not in before and p.name.startswith('fold-')], [])


if __name__ == '__main__':
    unittest.main()

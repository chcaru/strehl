"""The bench's Python face, without the engine: a made window of 16 x 16 samples on disk, and
answers made up for the program's runs. Run: python scripts/test-bench.py
"""
import contextlib
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

N, BUILD = 16, '0123456789abcdef'


def sha(data):
    return hashlib.sha256(data).hexdigest()


class BenchTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-test-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        for name in ('store', 'stack'):
            (self.root / name).mkdir()
        (self.root / 'program').write_bytes(b'a program')
        self.made = self.root / 'made'
        self.made.mkdir()
        rng = np.random.default_rng(1)
        data, frames = b'', []
        for k in range(3):
            blocks = []
            for _ in range(5):
                # The middle plane, number 5, has the detail.
                block = rng.integers(*((0, 9000) if k == 1 else (4000, 4100)), N * N).astype('<u2').tobytes()
                block += np.uint32(7).tobytes() + np.float32(k + 0.5).tobytes()
                blocks.append([len(data), 1, sha(block)])
                data += block
            frames.append({'plane': k + 4, 'chunk': 0, 'beta': [], 'blocks': blocks})
        (self.made / 'planes.bin').write_bytes(data)
        self.light = rng.uniform(0, 9000, (4, N, N)).astype('<f4')
        (self.made / 'whole.f32').write_bytes(self.light.tobytes())
        self.seal(self.made, {
            'build': BUILD, 'rect': [0, 0, N, N], 'grid': [2 * N, 2 * N], 'place': [8, 8, 16, 16],
            'sites': [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]], 'thresholds': [1.0, 1.0], 'recipe': {},
            'whole_sha256': sha(self.light.tobytes()), 'frames': frames})
        self.off, self.running, self.runs = 0.0, BUILD, []
        self.unclamped = np.zeros((4, N, N), '<f4')
        self.groups = [('assembled', None)] * 3
        self.said = ('alignment       : ON (solved), reference frame 1, 3 placed / 0 refused, 0.2 s\n'
                     'gpu fold        : ON, a card\n')
        self.chosen, self.winner = [1, 0, 0], [4, 5, -1]
        real = bench._run
        self.addCleanup(setattr, bench, '_run', real)
        bench._run = self.answer

    def seal(self, folder, about):
        text = json.dumps(about).encode()
        (folder / 'window.json').write_bytes(text)
        (folder / 'window.sha256').write_text(sha(text))

    def answer(self, cmd, env, log):
        """What the engine would do for `cmd`, as far as the face can see."""
        cmd = [str(c) for c in cmd]
        self.runs.append(cmd[1])
        if cmd[1] == 'stack':
            kept = self.root / 'store' / 'key'
            shutil.rmtree(kept, ignore_errors=True)                 # as the engine: a damaged one goes
            shutil.copytree(self.made, kept)
            groups = [{'verdict': v, 'reason': r} for v, r in self.groups]
            Path(cmd[cmd.index('--out') + 1]).with_suffix('.four-shot-groups.json').write_text(
                json.dumps({'groups': groups}))
            return self.said + f'kept window     : {kept} (3 planes)\n'
        same = self.running == BUILD
        if not same and '--filled-by' not in cmd:
            raise RuntimeError('another build of the program filled this window')
        out = Path(cmd[cmd.index('--out') + 1])
        out.mkdir()
        light = self.light.copy()
        light[2, 9, 9] += self.off
        if '--without' in cmd:
            light += self.unclamped
        on = cmd[cmd.index('--on') + 1]
        (out / f'light-{on}.f32').write_bytes(light.tobytes())
        levels = [[N, N], [N // 2] * 2, [N // 4] * 2]
        for k, (lw, lh) in enumerate(levels):
            np.full(lw * lh, self.chosen[k], '<f4').tofile(out / f'chosen-{on}-{k}.f32')
            np.full(lw * lh, self.winner[k], '<i4').tofile(out / f'winner-{k}.i32')
            np.full(lw * lh, 0.5, '<f4').tofile(out / f'share-{k}.f32')
        (out / 'fold.json').write_text(json.dumps({
            'at': [0, 0], 'size': [N, N], 'levels': levels, on: {'judged': [True, True, False]},
            'same_build': same}))
        return ''

    def window(self):
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            w = bench.window(self.root / 'stack', at=(16, 16), size=16, turn=0,
                             store=self.root / 'store', program=self.root / 'program')
        return w, said.getvalue()

    def test_a_fill_keeps_its_distance_from_the_whole(self):
        self.off = 0.25
        w, said = self.window()
        self.assertAlmostEqual(w.worst, 0.25, places=2)
        self.assertEqual((self.runs, said), (['stack', 'window'], ''))
        again, _ = self.window()                                    # from the store: no run at all
        self.assertEqual((again.worst, self.runs), (w.worst, ['stack', 'window']))

    def test_a_poor_window_says_so(self):
        self.off = 9.0
        w, said = self.window()
        self.assertGreater(w.worst, 8.9)
        self.assertIn('up to 9.0 DN from the whole render', said)

    def test_a_window_tells_what_the_engine_refused(self):
        w, said = self.window()
        self.assertEqual((w.refused, said), ([], ''))
        self.assertIn('Nothing was refused', repr(w))
        shutil.rmtree(self.root / 'store' / 'asked')
        shutil.rmtree(w.folder)
        reason = 'witness tiles disagree locally by 1.98 px'
        self.groups = [('assembled', None), ('rebuilt', reason), ('one shot', reason)]
        self.said = ('alignment       : ON (solved), reference frame 1, 2 placed / 1 refused, 0.2 s\n'
                     'gpu fold        : off (auto: no memory); CPU fold\n')
        w, said = self.window()
        for told in ('2 of 3 four-shot groups were refused', '1 folded as one shot', reason,
                     '1 of 3 planes could not be placed', 'the card did not fold', 'no memory'):
            self.assertIn(told, said)
            self.assertIn(told, repr(w))
            self.assertIn(told, str(w.why(*w.where(3, 3))))
        w, said = self.window()                                     # and again when the store has it
        self.assertEqual(len(w.refused), 3)
        self.assertIn('2 of 3 four-shot groups', said)
        self.assertIn('2 of 3 four-shot groups', repr(w.wide))
        (w.folder / 'fill.json').unlink()                           # a window nobody can tell about
        self.assertIn('not known', repr(bench.Window(w.folder)))

    def test_planes_laid_without_a_map_are_told(self):
        self.said = 'alignment      : REFUSED -- a tilted subject. Merging unregistered.\ngpu fold        : ON\n'
        self.assertIn('the planes were not laid on each other', self.window()[1])
        shutil.rmtree(self.root / 'store')
        (self.root / 'store').mkdir()
        self.said = 'the engine speaks another way now\n'
        self.assertIn('not known', self.window()[1])

    def test_a_window_of_the_whole_picture_proves_nothing(self):
        about = json.loads((self.made / 'window.json').read_text())
        self.seal(self.made, about | {'grid': [N, N]})
        w, _ = self.window()
        self.assertIsNone(w.worst)
        self.assertIn('nothing was cut off', repr(w))
        self.off = 9.0                                              # but a fold that differs is a fault
        shutil.rmtree(self.root / 'store' / 'asked')
        self.assertGreater(self.window()[0].worst, 8.9)

    def test_a_changed_plane_is_refused(self):
        w, _ = self.window()
        self.assertEqual(w.planes[1].shape, (16, 16))
        self.assertEqual(w.variance[1].shape, (16, 16))
        size = w.frames[1]['blocks'][0][0]
        with open(w.folder / 'planes.bin', 'r+b') as f:
            f.seek(size)
            f.write(bytes(size))                                    # the second plane, noughts
        w.planes[0], w.planes[2]
        with self.assertRaisesRegex(ValueError, 'plane 5 is not as it was kept'):
            w.planes[1]
        (w.folder / 'whole.f32').write_bytes(bytes(self.light.nbytes))
        with self.assertRaisesRegex(ValueError, 'whole.f32 is not as it was kept'):
            w.whole

    def test_an_edited_list_is_refused_and_filled_again(self):
        w, _ = self.window()
        for change in (lambda a: a['frames'].pop(), lambda a: a['frames'].reverse(),
                       lambda a: a['frames'][1].update(beta=[0.5]), lambda a: a.update(thresholds=[3.0])):
            about = json.loads((self.made / 'window.json').read_text())
            change(about)
            (w.folder / 'window.json').write_text(json.dumps(about))
            with self.assertRaisesRegex(ValueError, 'window.json is not as it was kept'):
                bench.Window(w.folder)
            runs = len(self.runs)
            w, said = self.window()
            self.assertEqual(self.runs[runs:], ['stack', 'window'])
            self.assertIn('is damaged and is filled again', said)
            self.assertEqual(len(w.planes), 3)

    def test_planes_cut_short_are_named_and_filled_again(self):
        w, _ = self.window()
        file = w.folder / 'planes.bin'
        file.write_bytes(file.read_bytes()[:w.frames[1]['blocks'][2][0]])
        with self.assertRaisesRegex(ValueError, '2 of 3 planes are cut off, from plane 5 on'):
            bench.Window(w.folder)
        w, said = self.window()
        self.assertIn('is damaged and is filled again', said)
        self.assertEqual(w.planes[2].shape, (16, 16))

    def test_a_changed_plane_is_filled_again_once_it_was_found(self):
        w, _ = self.window()
        with open(w.folder / 'planes.bin', 'r+b') as f:
            f.write(bytes(8))
        self.window()                                               # not found yet: nobody has read it
        with self.assertRaisesRegex(ValueError, 'plane 4 is not as it was kept'):
            w.planes[0]
        w, _ = self.window()
        self.assertEqual(self.runs.count('stack'), 2)
        self.assertEqual(w.planes[0].shape, (16, 16))

    def test_another_builds_window_is_for_a_look(self):
        w, _ = self.window()
        self.assertTrue(bench.fold(w).same_build)
        self.running = 'another'
        with self.assertRaisesRegex(RuntimeError, 'another build'):
            bench.fold(w)
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            a = bench.fold(w, filled_by=w.build)
        self.assertFalse(a.same_build)
        self.assertIn('for a look only', said.getvalue())

    def test_who_wrote_each_value(self):
        w, _ = self.window()
        # In the made window's middle: the sum lies under the hull at one site, over it at another.
        self.unclamped[0, 5, 5], self.unclamped[3, 6, 6] = -9, 9
        a = bench.fold(w)
        self.assertEqual(self.runs.count('window'), 2)              # the window's own check, and this
        by = a.written_by
        self.assertEqual(self.runs.count('window'), 3)
        self.assertEqual({v: int((by == v).sum()) for v in range(4)}, {0: 254, 1: 0, 2: 1, 3: 1})
        i, j = 2 * 5 - 8, 2 * 5 - 8                                 # red's site in the place, from pixel 8 on
        self.assertEqual((by[i, j], a.WRITERS[by[i, j]]), (2, 'the lower clamp'))
        self.assertEqual(by[2 * 6 - 8 + 1, 2 * 6 - 8 + 1], 3)
        self.chosen = [0, 0, 0]
        self.assertEqual(int((bench.fold(w).written_by == 1).sum()), 254)
        with self.assertRaisesRegex(ValueError, 'a part left out'):
            bench.fold(w, without='clamp').written_by

    def test_why_in_words(self):
        w, _ = self.window()
        self.unclamped[0, 5, 5] = -9
        left, top = w.where(0, 0)
        told = w.why(left + 2, top + 2)
        self.assertEqual(told.sharpest, 5)
        self.assertIn('the lower clamp wrote', str(told))
        self.assertIn('Detail of 2 px: most from plane 4, 1 plane from the sharp one, with 50%', str(told))
        self.assertIn('Detail of 4 px: no plane stood out', str(told))
        self.assertIn('no clamp acted: the weights', str(w.why(left + 3, top + 2)))
        self.assertEqual(self.runs.count('window'), 3)              # folded twice, for both places
        with self.assertRaisesRegex(ValueError, 'outside this window'):
            w.why(left - 1, top)

    def test_why_names_no_sharp_plane_where_there_is_none(self):
        why = importlib.import_module('bench.why')
        w, _ = self.window()
        a = bench.fold(w, on='processor')
        tell = lambda detail: str(why.Why(w, a, (0, 0), (0, 0), np.ones((3, 3)), np.array(detail), [0, 0, 0]))
        self.assertIn('No plane has more fine detail', tell([1.0, 1.1, 0.9]))
        self.assertNotIn('sharp', tell([1.0, 1.1, 0.9]))
        self.assertIn('the finest detail is in plane 5', tell([1.0, 9.0, 0.9]))

    def test_planes_cut_open_along_a_line(self):
        # A slope: at column q the surface, one bright line, lies in plane q // 4.
        planes = np.zeros((8, 20, 32), np.float32)
        for q in range(32):
            planes[q // 4, :, q] = 5
        cut = bench.along(planes, [(0, 10), (31, 10)])
        self.assertEqual(cut.light.shape, (8, 32, 1))
        self.assertTrue(np.array_equal(cut.light[..., 0], planes[:, 10]))
        aslant = bench.along(planes, [(4, 2), (20, 14)])
        self.assertEqual(aslant.light.shape[1], 21)
        with self.assertRaisesRegex(ValueError, 'leaves the planes'):
            bench.along(planes, [(0, 10), (40, 10)])
        w, _ = self.window()
        left, top = w.where(0, 0)
        cut = bench.along(w.planes, [(left, top + 3), (left + 15, top + 3)])
        self.assertEqual(cut.numbers, [4, 5, 6])
        self.assertTrue(np.allclose(cut.light[1, :, 0], w.planes[1][3], rtol=1e-6))
        file = cut.save(self.root / 'cut.png', stops=1)
        self.assertEqual(Path(file).read_bytes()[:8], b'\x89PNG\r\n\x1a\n')
        with self.assertRaises(FileExistsError):
            cut.save(self.root / 'cut.png')


if __name__ == '__main__':
    unittest.main()

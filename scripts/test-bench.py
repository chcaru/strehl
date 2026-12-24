"""The bench's Python face, without the engine: a made window of 16 x 16 samples on disk, and
answers made up for the program's runs. Run: python scripts/test-bench.py
"""
import contextlib
import hashlib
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
                block = rng.integers(0, 9000, N * N).astype('<u2').tobytes()
                block += np.uint32(7).tobytes() + np.float32(k + 0.5).tobytes()
                blocks.append([len(data), 1, sha(block)])
                data += block
            frames.append({'plane': k + 4, 'chunk': 0, 'beta': [], 'blocks': blocks})
        (self.made / 'planes.bin').write_bytes(data)
        self.light = rng.uniform(0, 9000, (4, N, N)).astype('<f4')
        (self.made / 'whole.f32').write_bytes(self.light.tobytes())
        (self.made / 'window.json').write_text(json.dumps({
            'build': BUILD, 'rect': [0, 0, N, N], 'grid': [N, N], 'place': [8, 8, 16, 16],
            'sites': [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]], 'thresholds': [], 'recipe': {},
            'whole_sha256': sha(self.light.tobytes()), 'frames': frames}))
        self.off, self.running, self.runs = 0.0, BUILD, []
        real = bench._run
        self.addCleanup(setattr, bench, '_run', real)
        bench._run = self.answer

    def answer(self, cmd, env, log):
        """What the engine would do for `cmd`, as far as the face can see."""
        cmd = [str(c) for c in cmd]
        self.runs.append(cmd[1])
        if cmd[1] == 'stack':
            kept = self.root / 'store' / 'key'
            shutil.copytree(self.made, kept)
            return f'kept window     : {kept} (3 planes)\n'
        same = self.running == BUILD
        if not same and '--filled-by' not in cmd:
            raise RuntimeError('another build of the program filled this window')
        out = Path(cmd[cmd.index('--out') + 1])
        out.mkdir()
        light = self.light.copy()
        light[2, 9, 9] += self.off
        (out / 'light-card.f32').write_bytes(light.tobytes())
        (out / 'fold.json').write_text(json.dumps({
            'at': [0, 0], 'size': [N, N], 'levels': [], 'card': {'judged': []},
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


if __name__ == '__main__':
    unittest.main()

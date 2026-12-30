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
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

N, BUILD = 16, '0123456789abcdef'
# What a real fill says of itself, line for line, shortened: first a small pass that measures the lens's
# colour, then the merge, each with its own lines on the planes and the card.
PASS = ('''strehl stack -- LAPLACIAN MULTI-BAND MERGE (--merge pyramid; THE DEFAULT PATH)
not applied     : photometric gain, clip census, outlier rejection, halo correction, through-focus
alignment       : ON (solved), reference frame 65, 131 placed / 0 refused, 0.0 s
  held-out err  : 0.412 px   resampler: CatmullRom
  coverage      : field of view scaled to 0.9748 so that EVERY frame covers every pixel (2.5% of width dropped).
gpu fold        : ON, NVIDIA GeForce RTX 5090 (5121 MB device memory); bit-identical to the CPU fold
total           : 24.1 s
highlights      : 131 planes fused (0 of them a demoted base group's member 1, 0 with a demoted highlight '''
        '''group's member 1), 0 the base exposure alone; ratio 7.879-8.066; 116761378 sites replaced or blended
''')
LENS = '''CA refinement   : measured red t (+0.101, -0.205) px, scale +100.9 ppm (581 of 585 tiles, rms 0.367 px)
                  measured blue t (-0.093, +0.128) px, scale -129.8 ppm (582 of 586 tiles, rms 0.204 px)
                  APPLIED on top of the profile for the render below
'''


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
            'form': 3, 'build': BUILD, 'rect': [0, 0, N, N], 'grid': [2 * N, 2 * N], 'place': [8, 8, 16, 16],
            'sites': [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]], 'thresholds': [1.0, 1.0], 'recipe': {},
            'whole_sha256': sha(self.light.tobytes()), 'frames': frames})
        self.off, self.running, self.runs, self.folded = 0.0, BUILD, [], ''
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
        return self.folded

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
        self.assertIn("Nothing that help('refused') looks for was seen in the fill", repr(w))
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

    def test_a_warning_of_the_engine_is_printed_and_kept_on_what_a_call_returns(self):
        joined = 'STREHL_HIGHLIGHT_EDGE=long without STREHL_PYRAMID_ONE_EXPOSURE=on dims the core of one glint in five; set both'
        # The forms the engine has: after the step's name, in place of one, and over several lines. A pass says it again.
        self.said += (f'one exposure    : WARNING: {joined}\n' * 2
                      + 'WARNING         : no colour characterisation for this body, so the requested\n'
                        '                  colorimetric space could not be reached. Emitting camera-native\n'
                        'photo           : written\n')
        told = [joined, 'no colour characterisation for this body, so the requested colorimetric space could not be reached. '
                        'Emitting camera-native']
        w, said = self.window()
        self.assertEqual((w.warnings, w.wide.warnings, w.refused), (told, told, []))
        for text in (said, repr(w), str(w.why(*w.where(3, 3)))):
            for line in told:
                self.assertIn(line, text)
        self.assertEqual([self.window()[0].warnings, self.window()[1].count(joined)], [told, 1])    # from the store
        for says, kept in ((f'WARNING: {joined}\nkernels         : no WARNING: here\n', [joined]), ('', [])):
            self.folded, heard = says, io.StringIO()
            with contextlib.redirect_stderr(heard):
                a = bench.fold(w)
            self.assertEqual((a.warnings, heard.getvalue().count(joined)), (kept, len(kept)))
        (w.folder / 'fill.json').write_text('{"refused": []}')      # filled by a bench that kept no warnings
        old = bench.Window(w.folder)
        self.assertIsNone(old.warnings)
        self.assertNotIn('warned', repr(old))

    def test_what_is_said_of_the_merge_is_told_and_not_what_is_said_of_the_pass_before(self):
        real = 'CA refinement   : PREVIEW pass over every 8th of 1056 frames\n' + PASS + LENS + PASS
        told = lambda said: bench._refused(said, [])
        self.assertEqual(told(real), [])

        def turned(line, to, ours):
            """The real log with one line of one pass changed: the merge's, or the pass before."""
            self.assertEqual(real.count(line), 2, line)
            at = real.rindex(line) if ours else real.index(line)
            return real[:at] + to + real[at + len(line):]

        card = 'gpu fold        : ON, NVIDIA GeForce RTX 5090 (5121 MB device memory); bit-identical to the CPU fold'
        fit = '  coverage      : field of view scaled to 0.9748 so that EVERY frame covers every pixel (2.5% of width dropped).'
        for line, to, words in (
                (card, 'gpu fold        : off (auto: the fold needs 9842 MB, 4100 MB free); CPU fold',
                 'the card did not fold, the processor did: off (auto: the fold needs 9842 MB'),
                ('131 placed / 0 refused', '129 placed / 2 refused', '2 of 131 planes could not be placed'),
                (fit, '  coverage      : WARNING -- could not fit a fully covered grid; the render may contain black '
                 'regions where no frame reaches.', 'could not fit a fully covered grid'),
                ('  held-out err  : 0.412 px', '  WARNING       : this solve could not certify itself. The held-out',
                 'how well the planes were placed'),
                ('0 with a demoted highlight', '80 with a demoted highlight', '80 planes the short exposures'),
                ('0 the base exposure alone', '9 the base exposure alone', '9 planes the short exposures were given up')):
            self.assertEqual(len(told(turned(line, to, True))), 1, words)
            self.assertIn(words, told(turned(line, to, True))[0])
            self.assertEqual(told(turned(line, to, False)), [], words)
        # The card lost in the middle, and the pass begun again on the processor.
        lost = ('gpu lost        : device lost; the pass stopped 1.0 s after the loss (9.0 s into it)\n'
                'gpu lost        : this pass again on the CPU fold (identical pixels, more slowly)\n')
        off = PASS.replace(card, 'gpu fold        : off (the graphics device was lost twice in this render (lost)); '
                                 'CPU fold, identical pixels')
        self.assertEqual(len(told(real + lost + off)), 1)
        self.assertIn('lost twice in this render', told(real + lost + off)[0])
        self.assertIn('begun again on the processor', told(real + lost)[0])
        # The lens's colour, which stands between the two passes, and any other step that says so.
        self.assertIn('CA refinement was not applied: beyond the bounds', told(real.replace(
            '                  APPLIED on top of the profile for the render below',
            '                  NOT APPLIED -- beyond the bounds (400 ppm, 1 px)'))[0])
        self.assertIn('CA refinement was not applied: the preview gave no fit', told(
            PASS + 'CA refinement   : NOT APPLIED -- the preview gave no fit (too little structure)\n' + PASS)[0])
        self.assertIn('hot sites was not applied', told(real + 'hot sites       : NOT APPLIED -- no map\n')[0])
        self.assertEqual(told(PASS), [])                            # no pass before: --refine-ca=off
        self.assertEqual(told(real.replace('0.412 px', 'NOT MEASURED')), [])        # so says every real render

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

    def test_a_kept_window_opens_by_its_folder(self):
        kept, mine = self.root / 'somebody' / 'pit', self.root / 'mine'
        shutil.copytree(self.made, kept)
        mine.mkdir()
        before = sorted((p, p.stat().st_mtime_ns) for p in kept.parent.rglob('*'))
        said = io.StringIO()
        with contextlib.redirect_stderr(said):
            w = bench.window(kept, turn=0, store=mine, program=self.root / 'program')
        self.assertEqual((self.runs, w.where(0, 0), w.shape), ([], (8, 8), (16, 16)))      # no render, its own place
        self.assertIn(f"filled_by='{BUILD[:12]}'", said.getvalue())
        self.assertTrue(np.array_equal(bench.fold(w, filled_by=BUILD).light, w.whole))
        with contextlib.redirect_stderr(io.StringIO()):
            for turn in range(4):                                   # another place of it, whichever way is up
                wide = bench.window(kept, turn=turn, store=mine).wide
                x, y = wide.where(0, 0)
                there = bench.window(kept, at=(x + 12, y + 20), size=8, turn=turn, store=mine)
                self.assertEqual((there.where(0, 0), there.shape), ((x + 8, y + 16), (8, 8)))
                self.assertTrue(np.array_equal(there.whole, wide.whole[16:24, 8:16]))
        self.assertEqual(sorted((p, p.stat().st_mtime_ns) for p in kept.parent.rglob('*')), before)
        with self.assertRaisesRegex(ValueError, 'keeps x 0 to 32 and y 0 to 32'):
            bench.window(kept, at=(30, 16), size=8, turn=0, store=mine)
        with self.assertRaisesRegex(ValueError, 'switches= would need a new fill'):
            bench.window(kept, turn=0, store=mine, switches={'STREHL_HULL': 'off'})
        with self.assertRaisesRegex(ValueError, 'give at='):
            bench.window(kept, size=8, turn=0, store=mine)
        with open(kept / 'planes.bin', 'r+b') as f:
            f.write(b'\xff\xff')
        with contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(bench.Damaged, 'nothing fills it again'):
            bench.window(kept, turn=0, store=mine).planes[0]
        with self.assertRaisesRegex(TypeError, "missing 'at'"):
            bench.window(self.root / 'stack', store=mine, program=self.root / 'program')

    def test_planes_cut_short_are_named_and_filled_again(self):
        w, _ = self.window()
        file = w.folder / 'planes.bin'
        file.write_bytes(file.read_bytes()[:w.frames[1]['blocks'][2][0]])
        with self.assertRaisesRegex(ValueError, '2 of 3 planes are cut off, from plane 5 on'):
            bench.Window(w.folder)
        w, said = self.window()
        self.assertIn('is damaged and is filled again', said)
        self.assertEqual(w.planes[2].shape, (16, 16))

    def test_a_file_of_planes_that_is_too_long_is_refused(self):
        w, _ = self.window()
        with open(w.folder / 'planes.bin', 'ab') as f:
            f.write(b'more')
        with self.assertRaisesRegex(ValueError, 'is longer than what was kept'):
            bench.Window(w.folder)
        self.assertIn('is damaged and is filled again', self.window()[1])

    def test_a_window_of_an_older_form_is_named_as_that(self):
        old = self.root / 'store' / 'old'
        shutil.copytree(self.made, old)
        (old / 'window.sha256').unlink()                            # form 2 had none
        about = json.loads((old / 'window.json').read_text())
        (old / 'window.json').write_text(json.dumps(about | {'form': 2}))
        with self.assertRaises(ValueError) as why:
            bench.Window(old)
        for words in ('older form, 2', 'fill', 'still lies there', 'GB'):
            self.assertIn(words, str(why.exception))
        self.assertNotIn('missing', str(why.exception))
        _, said = self.window()                                     # and a fill says that it is left over
        self.assertIn('older form', said)
        self.assertIn(str(old), said)
        self.assertEqual(self.window()[1], '')
        self.assertTrue(old.is_dir())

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
        left, top = w.where(0, 0)
        with self.assertRaisesRegex(RuntimeError, 'another build'):
            w.why(left + 2, top + 2)
        with contextlib.redirect_stderr(io.StringIO()):
            told = w.why(left + 2, top + 2, filled_by=w.build)
        self.assertIn('For a look only: another build filled this window.', str(told))
        self.running = BUILD
        self.assertNotIn('For a look only', str(w.why(left + 2, top + 2)))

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
        for ask in ('written_by', 'moved', 'clamped_to'):
            with self.assertRaisesRegex(ValueError, 'a part left out'):
                getattr(bench.fold(w, without='clamp'), ask)

    def test_how_far_the_clamp_moved_and_to_which_plane(self):
        w, _ = self.window()
        # In the made window the plane 5 is the darkest at some sites; let the clamp write there.
        values = np.array([w._read(k)[0] for k in range(3)])
        low, high = np.argwhere(values.argmin(0) == 1)[40], np.argwhere(values.argmax(0) == 1)[40]
        low, high = (next(p for p in np.argwhere(at) if 4 <= p.min() and p.max() < 12)
                     for at in (values.argmin(0) == 1, values.argmax(0) == 1))
        self.unclamped[0][tuple(low)], self.unclamped[0][tuple(high)] = -46, 12
        a = bench.fold(w)
        at = [tuple(2 * p - 8) for p in (low, high)]
        self.assertEqual([round(float(a.moved[p]), 2) for p in at], [46, -12])
        self.assertEqual([int(a.clamped_to[p]) for p in at], [5, 5])
        self.assertEqual(int((a.moved != 0).sum()), 2)
        self.assertEqual(int((a.clamped_to >= 0).sum()), 2)
        self.assertEqual(self.runs.count('window'), 3)              # one more fold for all three
        told = str(w.why(*w.where(*at[0])))
        self.assertIn('46.0 DN below every plane', told)
        self.assertIn('the darkest, plane 5', told)
        self.assertIn('12.0 DN above every plane', str(w.why(*w.where(*at[1]))))
        why = importlib.import_module('bench.why')                  # each colour from a plane of its own
        several = np.array([[1, 9, 9], [9, 1, 9], [9, 9, 1]], float)
        told = str(why.Why(w, w._told[0], (0, 0), (0, 0), several, why.Sharp([(1, 1)] * 3, w.numbers), [2, 2, 2],
                           np.array([3, 4, 5.0])))
        self.assertIn('fell 3.0, 4.0, 5.0 DN below every plane, so the lower clamp wrote the value of '
                      'the darkest of each, planes 4, 5 and 6.', told)

    def test_nobody_is_named_where_the_clamp_acts_elsewhere(self):
        w, _ = self.window()
        for hull in ('per-level', 'unclamped'):
            a = bench.fold(w, {'STREHL_HULL': hull})
            for ask in ('written_by', 'moved', 'clamped_to'):
                with self.assertRaisesRegex(ValueError, f'STREHL_HULL={hull}'):
                    getattr(a, ask)
        self.assertEqual(bench.fold(w, {'STREHL_HULL': ' input-range '}).written_by.shape, (16, 16))
        w.recipe['STREHL_HULL'] = 'per-level'                       # the window's own recipe
        with self.assertRaisesRegex(ValueError, 'STREHL_HULL=per-level'):
            bench.fold(w).written_by
        told = str(w.why(*w.where(3, 3)))
        self.assertIn('Who wrote the value cannot be told', told)
        self.assertIn('the finest detail is in plane 5', told)

    def test_why_in_words(self):
        w, _ = self.window()
        self.unclamped[0, 5, 5] = -9
        left, top = w.where(0, 0)
        told = w.why(left + 2, top + 2)
        self.assertEqual(told.sharpest, 5)
        self.assertIn('the lower clamp wrote', str(told))
        self.assertIn('Detail of 2 px: most from plane 4, 1 plane from the sharp one, with 50%', str(told))
        self.assertNotIn('flat fill', str(told))
        self.assertIn('Detail of 4 px: no plane stood out', str(told))
        # The last size holds all that is larger, also where it was judged as the others are.
        told.took[-1] = (8, 5, 0.5, True)
        self.assertIn('Detail larger than 4 px: most from plane 5, the sharp one', str(told))
        told.took[-1] = (8, 5, 0.5, False)
        self.assertIn('Detail of 4 px and larger: no plane stood out', str(told))
        self.assertIn('no clamp acted: the weights', str(w.why(left + 3, top + 2)))
        self.assertEqual(self.runs.count('window'), 3)              # folded twice, for both places
        with self.assertRaisesRegex(ValueError, 'outside this window'):
            w.why(left - 1, top)

    def look(self, planes):
        """What `w.why` says of the middle of made planes, each with the variance of its noise."""
        why = importlib.import_module('bench.why')
        return why.Sharp([why.fine(p, v, (32, 32)) for p, v in planes], list(range(100, 100 + len(planes))))

    @staticmethod
    def shot(light, rng, variance=None):
        """Light with noise, and the variance of that."""
        variance = 1.8 + 0.4 * np.maximum(light, 0) if variance is None else variance
        return light + rng.normal(0, 1, light.shape) * np.sqrt(variance), variance

    def test_no_plane_is_sharp_where_there_is_only_noise(self):
        rng = np.random.default_rng(1)
        named = 0
        for light in (20, 160, 3000):
            for n in (3, 12, 131):
                for _ in range(4):
                    named += self.look([self.shot(np.full((65, 65), float(light)), rng) for _ in range(n)]).plane is not None
        # Planes of one light whose noise is not the same: half of a shot's, and some with far more.
        for _ in range(6):
            noise = 0.5 * (1.8 + 0.4 * 90) * np.where(rng.random(131) < 0.1, 8.0, 1.0)
            named += self.look([self.shot(np.full((65, 65), 90.0), rng, np.full((65, 65), v)) for v in noise]).plane is not None
        self.assertEqual(named, 0)

    def test_the_blurred_rim_of_something_bright_is_not_the_sharp_plane(self):
        # A pit's floor, sharp in plane 109 of 13 and dim; beside it a mirror whose soft rim draws in.
        i, j = np.indices((65, 65))
        for seed in range(6):
            rng = np.random.default_rng(seed)
            grain = bench.detail.blur(rng.standard_normal((65, 65)), 1.0)
            floor = 170 * (1 + 0.2 * grain / grain.std())
            planes = []
            for k in range(13):
                rim = 5000 / (1 + np.exp(-(j - 41 - 1.5 * k + 0.02 * (i - 32) ** 2) / 1.6))
                planes.append(self.shot(bench.detail.blur(floor, 0.4 + 0.9 * abs(k - 9)) + rim, rng))
            found = self.look(planes)
            self.assertLessEqual(abs(found.plane - 109), 1, found.detail)
            self.assertIsNotNone(found.beside)                      # and the rim is told of
            self.assertLess(found.beside, 106)

    def test_a_hair_is_detail_though_it_runs_one_way(self):
        i, j = np.indices((65, 65))
        for seed in range(6):
            rng = np.random.default_rng(seed)
            hair = 200 * np.exp(-((i - 32 - 0.3 * (j - 32)) / 1.5) ** 2 / 2)
            found = self.look([self.shot(300 + bench.detail.blur(hair, 0.8 + 0.8 * abs(k - 6)), rng) for k in range(13)])
            self.assertLessEqual(abs(found.plane - 106), 1)
            self.assertTrue(found.one_way)

    def test_why_on_plain_skin_says_so_and_names_no_plane(self):
        rng = np.random.default_rng(3)
        w, _ = self.window()
        a = bench.fold(w, on='processor')
        why = importlib.import_module('bench.why')
        flat = why.Sharp([why.fine(*self.shot(np.full((65, 65), 90.0), rng), (32, 32)) for _ in range(3)], w.numbers)
        for size in a.winner:
            size[:] = -1
        for size in a.sure:
            size[:] = np.nan
        told = str(why.Why(w, a, (0, 0), (0, 0), np.ones((3, 3)), flat, [1, 1, 1], np.zeros(3)))
        self.assertIn('no plane is clearly sharp here', told)
        for word in ('-1', 'nan', 'the sharp', 'flat fill'):
            self.assertNotIn(word, told)
        self.assertIn('no plane had any weight', told)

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

    def test_a_tool_that_waits_reserves_little(self):
        # Seen from outside: numpy and scipy each reserve for as many threads as they are told of, 1.5 GB for 32.
        import psutil
        names = ('OPENBLAS_NUM_THREADS', 'OMP_NUM_THREADS')
        code = ("import os, sys; sys.path.insert(0, sys.argv[1]); import bench, bench.render, scipy.ndimage; "
                "print(*map(os.environ.get, sys.argv[2:]), flush=True); sys.stdin.readline()")

        def started(threads):
            env = {k: v for k, v in os.environ.items() if k not in names}
            env |= dict.fromkeys(names, threads) if threads else {}
            child = subprocess.Popen([sys.executable, '-B', '-c', code, str(Path(__file__).resolve().parent), *names],
                                     env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
            try:
                said = child.stdout.readline().split()
                held = psutil.Process(child.pid).memory_info()
            finally:
                child.communicate('\n')
            return said, getattr(held, 'private', held.rss) / 2**20

        said, held = started(None)
        self.assertLess(held, 400)
        self.assertEqual(said, ['4', '4'])
        said, least = started('1')
        self.assertEqual(said, ['1', '1'], "the caller's own number stands")
        self.assertLess(least, held)
        if os.name == 'nt' and (os.cpu_count() or 1) >= 24:
            said, most = started('24')
            self.assertEqual(said, ['24', '24'])
            self.assertGreater(most, 400, 'this measure cannot see what the setting saves')


class Told(unittest.TestCase):
    """What a refusal and a finished picture say, without the engine."""

    def bright(self, level, doubt=''):
        look = importlib.import_module('bench.look')
        a = np.zeros((400, 400, 3), np.uint16)                      # black ground, and an animal in the midst
        a[100:300, 100:300] = level * 257
        a[100:140, 100:300] = 200 * 257                             # a fifth of it is bright
        mask = (a.max(2) > 0).astype(np.float32).view(importlib.import_module('bench.field').Field)
        mask.step, mask.at = 1, (0, 0)
        with mock.patch.object(look, 'outline', lambda S: (mask, mask, doubt)):
            return ''.join(look.how_bright(types.SimpleNamespace(whole=lambda: a, S=None)))

    def test_a_picture_that_came_out_black_is_told(self):
        self.assertIn('half of it at 2 of 255 or darker, the brightest tenth at 200', self.bright(2))
        self.assertIn('AS GOOD AS BLACK', self.bright(2))
        self.assertIn('half of it at 60 of 255', self.bright(60))
        self.assertNotIn('BLACK', self.bright(60))
        self.assertEqual(self.bright(2, 'no ground was found'), '')

    def test_a_kept_word_is_refused_with_a_way_on(self):
        S = types.SimpleNamespace(state={})
        with self.assertRaisesRegex(ValueError, "keeps for itself.*'my glints'"):
            bench.field(S, 'glints', [(0, 0), (9, 0), (9, 9)])


if __name__ == '__main__':
    unittest.main()

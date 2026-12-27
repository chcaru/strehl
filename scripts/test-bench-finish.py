"""The bench's `finish` without the engine: where a finished place lies, and what is handed over. That the engine's own
work is the whole render's is tested in crates/strehl-cli/tests/pits-whole.rs. Run: python scripts/test-bench-finish.py
"""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import tempfile
import tomllib
import types
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

import numpy as np
import tifffile

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench

F = sys.modules['bench.finish']
SITES = [(x, y, c) for c in range(3) for y in (0, 1) for x in (0, 1)]
GRID, RECT, EDGE = (60, 50), (0, 6, 40, 30), 8              # merge samples, lying: cut on three sides. EDGE in pixels
ANEW = 20                                                   # and where a merge folded anew is true from
PLACE = (4, 24, 40, 22)                                     # pixels, lying


class FinishTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-finish-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.folder = self.root / 'key'
        self.folder.mkdir()
        rng = np.random.default_rng(3)
        _, _, w, h = RECT
        self.whole = rng.uniform(0, 9000, (12, h, w)).astype('<f4')
        self.whole.tofile(self.folder / 'whole.f32')
        (self.root / 'program').write_bytes(b'a program')
        width, height = (2 * n for n in GRID)
        self.master = rng.uniform(0, 1, (height, width, 3)).astype(np.float32)
        x, y, w, h = (2 * n for n in RECT)
        self.made = rng.uniform(2, 3, (h, w, 3)).astype(np.float32)
        self.shown = self.master.copy()
        self.shown[y + EDGE:y + h - EDGE, x:x + w - EDGE] = self.made[EDGE:h - EDGE, :w - EDGE]
        self.ran, self.given, self.refuses, self.says = None, None, None, 'said'
        about = {'rect': RECT, 'grid': GRID, 'place': PLACE, 'sites': SITES, 'frames': [], 'thresholds': [1.0],
                 'recipe': {}, 'build': 'b', 'whole_sha256': bench._sha(self.whole.tobytes())}
        for patch in (mock.patch.object(F, '_run', self.answer), mock.patch.object(bench.Window, '_list', lambda _: about)):
            patch.start()
            self.addCleanup(patch.stop)

    def answer(self, cmd, env, log):
        self.ran = [str(c) for c in cmd]
        out = Path(self.ran[self.ran.index('--out') + 1])
        if self.refuses:
            raise RuntimeError(self.refuses)
        out.mkdir()
        told = {'file': 'finished.tiff', 'measured': 'the render that filled the window', 'true_from_border': EDGE if '--light' in self.ran else ANEW, 'left_out': EDGE,
                'measured_from': 'a render'}
        if '--measured' in self.ran:
            file = json.loads(Path(self.ran[self.ran.index('--measured') + 1]).read_text())
            told |= {'measured': 'a file handed in', 'measured_from': file['from']}
        tifffile.imwrite(out / 'finished.tiff', self.made)
        if '--light' in self.ran:
            self.given = np.fromfile(self.ran[self.ran.index('--light') + 1], '<f4').reshape(self.whole.shape)
            told = {'finished': told}
        else:
            on = self.ran[self.ran.index('--on') + 1]
            self.whole.tofile(out / f'light-{on}.f32')
            told = {on: {'finished': told}}
        (out / 'fold.json').write_text(json.dumps(told | {'same_build': True}))
        return self.says

    def window(self, turn, place=PLACE):
        """A window as `bench.window` gives it, of 12 site planes."""
        return bench.Window(self.folder, self.root / 'program', self.root, turn, place)

    def test_a_place_lies_where_the_master_has_it(self):
        x, y, wide, high = PLACE
        for turn in range(4):
            w = self.window(turn)
            a = bench.finish(w)
            np.testing.assert_array_equal(a.light, np.rot90(self.shown[y:y + high, x:x + wide], turn))
            np.testing.assert_array_equal(a.merge, w.whole)
            # As a function of a place: the photograph's light, and the window's laid into it.
            stood, base = np.rot90(self.shown, turn), np.rot90(self.master, turn)
            S = types.SimpleNamespace(size=base.shape[1::-1])
            for at in ((0, 0, *S.size), (30, 20, 50, 60), (70, 70, 20, 20)):
                px, py, pw, ph = at
                cut = np.s_[py:py + ph, px:px + pw]
                p = types.SimpleNamespace(at=(px, py), light=base[cut].copy(), _code=types.SimpleNamespace(S=S))
                np.testing.assert_array_equal(a(p), stood[cut])
            S.size = (10, 10)
            with self.assertRaisesRegex(ValueError, 'the window is of a picture of'):
                a(p)

    def test_a_place_too_near_a_cut_edge_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'cut edge'):
            bench.finish(self.window(0, (4, 14, 40, 22)))
        bench.finish(self.window(0, (0, 24, 40, 22)))               # the picture's own edge is no cut

    def test_a_merge_folded_anew_is_trusted_less_near_a_cut_edge(self):
        with mock.patch.object(F, '_aloud') as aloud:
            w = self.window(1)
            self.assertEqual(bench.finish(w, light=w.whole).edge, EDGE)
            aloud.assert_not_called()
            self.assertEqual(bench.finish(w).edge, ANEW)
            self.assertIn('lies 12 pixels from a cut edge', aloud.call_args[0][0])
            aloud.reset_mock()
            bench.finish(self.window(1, (4, 32, 40, 20)))           # 20 from the nearest cut
            aloud.assert_not_called()

    def test_a_file_handed_in_is_named_with_what_it_says_of_itself(self):
        file = self.root / 'numbers.json'
        file.write_text(json.dumps({'from': 'recovered by a fit to a master'}))
        said = repr(bench.finish(self.window(1), measured=file))
        self.assertIn('come from a file handed in, which says: recovered by a fit to a master.', said)
        self.assertIn('come from the render that filled the window.', repr(bench.finish(self.window(1))))

    def test_a_restoration_from_a_file_is_handed_on_and_not_beside_one_that_is_left_out(self):
        recipe = {'STREHL_RESTORE_FROM': 'given.json'}
        bench.finish(self.window(0), recipe)
        self.assertIn('STREHL_RESTORE_FROM=given.json', self.ran)
        self.ran = None
        with self.assertRaisesRegex(ValueError, 'take one of the two'):
            bench.finish(self.window(0), recipe, without='restoration')
        self.assertIsNone(self.ran)

    def test_a_window_without_its_numbers_is_filled_again_only_when_that_is_asked_for(self):
        w = self.window(1)
        self.refuses = 'KEPT holds no finish.json: Fill it again'
        with self.assertRaisesRegex(RuntimeError, 'was opened by its folder'):
            bench.finish(w)
        w._note = self.root / 'note.json'
        w._note.write_text('{}')
        with self.assertRaisesRegex(RuntimeError, 'window\\(\\.\\.\\., again=True\\) renders the whole stack once more'):
            bench.finish(w)
        self.assertTrue(w._note.exists())                           # so window(...) opens it, and renders nothing
        self.refuses = 'plane 3 is not as it was kept. Fill the window again: a fill takes the place of a damaged one'
        with self.assertRaisesRegex(RuntimeError, 'plane 3'):
            bench.finish(w)
        self.assertFalse(w._note.exists())                          # a damaged one is filled by the next call

    def test_the_page_says_on_what_conditions_it_is_a_masters_light(self):
        page = ' '.join(bench.finish.__doc__.split())
        for words in ("the merge is that render's own (light=w.whole), and so are the numbers", 'recovered from a master by a fit',
                      'within 0.3 of 65535 on stacks that a program drew'):
            self.assertIn(words, page)

    def test_a_merge_of_your_own_is_handed_over_as_the_engine_has_it(self):
        for turn in range(4):
            w = self.window(turn)
            a = bench.finish(w, light=w.whole)
            np.testing.assert_array_equal(self.given, self.whole)
            self.assertIsNone(a.merge)
            bench.finish(w, light=w.wide.whole)
            np.testing.assert_array_equal(self.given, self.whole)
            bench.finish(w, light=w.whole + 1)                      # the place alone, and round it the whole's
            self.assertEqual(int((self.given != self.whole).sum()), 3 * PLACE[2] * PLACE[3])
            with self.assertRaisesRegex(ValueError, 'the merge of this place'):
                bench.finish(w, light=np.zeros((3, 3, 3)))

    def test_a_finished_place_says_whose_merge_it_was_made_of(self):
        w = self.window(1)
        rule = {'functions': ['bounds'], 'sha256': 'c0ffee' * 10, 'placebo': None, 'marks': ['not timed', 'not cleared']}
        ruled = types.SimpleNamespace(light=w.whole + 1, rule=rule)
        wrong = types.SimpleNamespace(light=w.whole + 1, rule=rule | {'placebo': 24})
        handed = ['a merge handed in', 'not timed', 'not cleared']
        for light, marks in (
                (None, []), (w.whole, []), (types.SimpleNamespace(light=w.whole, rule=None), []),
                (w.whole + 1, handed), (ruled.light, handed), (types.SimpleNamespace(light=w.whole + 1), handed),
                (ruled, ['a merge by a rule, bounds c0ffeec0ffee', 'not timed', 'not cleared']),
                (wrong, ['a merge by a rule, bounds c0ffeec0ffee, a placebo 24 planes on', 'not timed', 'not cleared']),
                # A rule that changed nothing here is a rule all the same.
                (types.SimpleNamespace(light=w.whole, rule=rule), ['a merge by a rule, bounds c0ffeec0ffee', 'not timed', 'not cleared'])):
            a = bench.finish(w, light=light)
            self.assertEqual(a.marks, marks)
            self.assertEqual('not cleared' in repr(a), bool(marks))
            # And the picture that it goes into is told, also by way of a function of one's own.
            p = types.SimpleNamespace(at=(0, 0), light=np.rot90(self.master, 1).copy(),
                                      _code=types.SimpleNamespace(S=types.SimpleNamespace(size=np.rot90(self.master, 1).shape[1::-1]),
                                                                  marks=['mine']))
            a(p), a(p)
            self.assertEqual(p._code.marks, ['mine', *marks])

    def test_the_mark_is_written_once(self):
        picture, D = self.root / 'a.png', sys.modules['bench.develop']
        picture.write_bytes(b'a picture')
        note = self.root / 'a.png.made.toml'
        for before in ('', 'marks = ["NOT TIMED"]\n\n[[switch]]\nname = "A"\n'):
            note.write_text(before, 'utf-8')
            before or note.unlink()
            for marks, all_ in ((['by a rule'],) * 2, (['a merge'], ['by a rule', 'a merge']), (['by a rule'], ['by a rule', 'a merge'])):
                D._say_handed(picture, types.SimpleNamespace(marks=marks))
                said = tomllib.loads(note.read_text('utf-8'))
                self.assertEqual(said['handed'], all_)
                self.assertEqual(said.get('switch'), [{'name': 'A'}] if before else None)
                self.assertEqual('picture_sha256' in said, not before)

    def test_a_long_rule_is_told_while_it_runs(self):
        from bench.rule import long
        log, line = self.root / 'log.txt', "the rule's time : about {} s by its trial, 0.050 s for each of 200 planes, and more"
        for said, more, aloud in (('reading', True, ''), (line.format(9), False, ''), (line.format(10), False, 'about 10 s')):
            log.write_text(f'BY A RULE\n{said}\nlast')
            with contextlib.redirect_stderr(io.StringIO()) as heard:
                self.assertEqual(long(log), long if more else None)
            self.assertEqual((aloud in heard.getvalue(), bool(heard.getvalue())), (True, bool(aloud)))

    def test_a_warning_of_the_engine_is_printed_and_kept(self):
        self.assertEqual(bench.finish(self.window(1)).warnings, [])
        self.says, heard = 'reading\nWARNING: this dims a glint\ndone\n', io.StringIO()
        with contextlib.redirect_stderr(heard):
            self.assertEqual(bench.finish(self.window(1)).warnings, ['this dims a glint'])
        self.assertIn('WARNING: this dims a glint', heard.getvalue())

    def test_what_is_asked_reaches_the_engine(self):
        w = self.window(1)
        bench.finish(w)
        self.assertIn('--as-filled', self.ran)
        bench.finish(w, {'STREHL_GLINT_LAYER_RADIUS': 8}, on='processor', alone=True, camera='A:100', filled_by='b' * 8)
        words = ' '.join(self.ran)
        self.assertNotIn('--as-filled', words)
        for word in ('--set STREHL_GLINT_LAYER_RADIUS=8', '--on processor', '--alone', '--camera A:100', '--filled-by bbbbbbbb',
                     '--finish'):
            self.assertIn(word, words)
        self.assertEqual([f.name for f in self.root.iterdir() if f.name.startswith('finish-')], [])


@unittest.skipUnless(os.environ.get('BENCH_PROGRAM'), 'NOT RUN: BENCH_PROGRAM names no strehl')
class EngineTests(unittest.TestCase):
    """With the engine, on a stack that a program drew. It renders twice, on the graphics card."""

    def test_a_lost_record_comes_back_by_the_way_the_refusal_names(self):
        temp = tempfile.TemporaryDirectory(prefix='bench-finish-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        m = bench.made_stack(Path(temp.name))
        opened = lambda **more: bench.window(m.stack, at=m.places['pit'], size=200, store=m.store, **more)
        w = opened()
        first = bench.finish(w)
        self.assertEqual((first.edge, bench.finish(w, light=w.whole).edge), (896, 256))
        fills = lambda: (m.store / 'last-fill.log').stat().st_mtime_ns
        filled, mine = fills(), Path(temp.name) / 'mine.json'
        (w.folder / 'finish.json').rename(mine)
        for _ in range(2):
            with self.assertRaisesRegex(RuntimeError, 'again=True'):
                bench.finish(opened())
            np.testing.assert_array_equal(bench.finish(opened(), measured=mine).light, first.light)
        self.assertEqual(fills(), filled)                           # nobody asked for a render, and none was made
        np.testing.assert_array_equal(bench.finish(opened(again=True)).light, first.light)
        self.assertGreater(fills(), filled)

    @unittest.skipUnless(os.environ.get('BENCH_JOINED'), 'NOT RUN: BENCH_JOINED names no joined window')
    def test_a_join_without_its_rule_warns_through_fold_and_finish(self):
        """BENCH_JOINED: a kept window of a real stack that STREHL_HIGHLIGHT_EDGE=long joined, `;`, a finish.json for it."""
        folder, measured = map(Path, os.environ['BENCH_JOINED'].split(';'))
        temp = tempfile.TemporaryDirectory(prefix='bench-joined-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        x, y = bench.Window(folder)._rect[:2]
        w = bench.Window(folder, os.environ['BENCH_PROGRAM'], temp.name, 1, [x + 300, y + 300, 200, 200])
        given = {'measured': measured, 'camera': 'ILCE-7CR:100', 'filled_by': w.build}
        for call, warns in ((lambda: bench.fold(w, {}, filled_by=w.build), 1), (lambda: bench.finish(w, {}, **given), 1),
                            (lambda: bench.finish(w, {'STREHL_PYRAMID_ONE_EXPOSURE': 'on'}, **given), 0)):
            with contextlib.redirect_stderr(io.StringIO()) as heard:
                a = call()
            self.assertEqual((len(a.warnings), heard.getvalue().count('WARNING')), (warns, warns), heard.getvalue())
            self.assertTrue(all('STREHL_HIGHLIGHT_EDGE=long without STREHL_PYRAMID_ONE_EXPOSURE=on' in t for t in a.warnings))


if __name__ == '__main__':
    unittest.main()

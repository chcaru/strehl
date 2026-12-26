"""Checks of a rule in the merge of one kept window: `fold(w, rule=..., fields=..., placebo=...)`.

    BENCH_PROGRAM=<a built strehl> python -B scripts/test-bench-rule.py

It fills one window of the made stack and folds it on the graphics card some thirty times. What the card gives is held
against the same merge without its clamp, clamped here in numpy to the planes that the rule lets.
"""
import os
import pathlib
import sys
import tempfile
import tomllib
import unittest

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import bench                                                       # noqa: E402

PROGRAM = os.environ.get('BENCH_PROGRAM')
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
EMPTY = 'fn bounds(h: Here) -> vec2f { return vec2f(1.0); }'
NEAR = """// the design's own example, with a narrower reach
fn bounds(h: Here) -> vec2f {
    let off = abs(f32(h.plane) - field(NEAR, h));
    return vec2f(step(off, 2.0), 1.0);
}
"""


def same(a, b):
    return a.light.tobytes() == b.light.tobytes()


@unittest.skipUnless(PROGRAM, 'NOT RUN: name a built strehl in BENCH_PROGRAM')
class Rules(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        os.environ['BENCH_STORE'] = cls.temp.name
        cls.made = bench.made_stack()
        cls.w = bench.window(cls.made.stack, at=cls.made.places['pit'], size=300, store=cls.made.store)
        cls.planes = np.array([p for p in cls.w.planes])
        rows, cols = np.indices(cls.w.shape)
        # Not the same turned, nor mirrored, nor one pixel on: planes in slanting bands.
        cls.near = np.array(cls.w.numbers, np.float32)[(rows * 3 + cols) // 7 % len(cls.w.numbers)]

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def by_hand(self, recipe, let):
        """The merge without its clamp, clamped to the planes that let(number) names, (lowest, highest), each [i, j]."""
        light = bench.fold(self.w, recipe, without='clamp').light
        low, high = np.full(light.shape, np.inf, 'f4'), np.full(light.shape, -np.inf, 'f4')
        for number, p in zip(self.w.numbers, self.planes):
            may = [np.broadcast_to(m, self.w.shape)[..., None] for m in let(number)]
            low, high = np.where(may[0], np.minimum(low, p), low), np.where(may[1], np.maximum(high, p), high)
        low = np.where(np.isinf(low), self.planes.min(0), low)
        high = np.where(np.isinf(high), self.planes.max(0), high)
        return np.minimum(np.maximum(light, low), high)

    def test_a_rule_that_lets_every_plane_is_the_merge_as_it_stands(self):
        for recipe in ({}, HAZE):
            plain, empty = bench.fold(self.w, recipe), bench.fold(self.w, recipe, rule=EMPTY)
            self.assertTrue(same(plain, empty))
            self.assertIsNone(plain.rule)
            self.assertEqual(empty.rule['did']['changed_values'], 0)
            self.assertIn('it changed no value', ' '.join(empty.warnings))
            # The comparison sees a rule that leaves one plane out.
            one = EMPTY.replace('1.0', f'f32(h.plane != {self.w.numbers[4]}), 1.0')
            other = bench.fold(self.w, recipe, rule=one)
            self.assertFalse(same(plain, other))
            self.assertEqual(other.warnings, [])

    def test_the_clamp_goes_by_the_planes_that_the_rule_lets(self):
        w = self.w
        for recipe in ({}, HAZE):
            a = bench.fold(w, recipe, rule=NEAR, fields={'near': self.near})
            want = self.by_hand(recipe, lambda n: (abs(n - self.near) <= 2, True))
            np.testing.assert_array_equal(a.light, want)
            self.assertGreater(a.rule['did']['changed'], 0.05)
            for wrong in (np.roll(self.near, 1, 0), self.near[::-1], self.near[:, ::-1], self.near + 1):
                self.assertFalse(np.array_equal(bench.fold(w, recipe, rule=NEAR, fields={'near': wrong}).light, want))

    def test_the_haze_switch_and_a_rule_work_in_one_merge(self):
        """Each does its part beside the other: four merges, no two the same."""
        lights = [bench.fold(self.w, recipe, **rule).light for recipe in ({}, HAZE)
                  for rule in ({}, dict(rule=NEAR, fields={'near': self.near}))]
        for i, a in enumerate(lights):
            for b in lights[:i]:
                self.assertGreater(np.abs(a - b).max(), 1)

    def test_the_placebo_shows_other_planes_and_nothing_else(self):
        numbers, on = self.w.numbers, 5
        real = bench.fold(self.w, HAZE, rule=NEAR, fields={'near': self.near})
        a = bench.fold(self.w, HAZE, rule=NEAR, fields={'near': self.near}, placebo=on)
        shown = {n: numbers[(k + on) % len(numbers)] for k, n in enumerate(numbers)}
        np.testing.assert_array_equal(a.light, self.by_hand(HAZE, lambda n: (abs(shown[n] - self.near) <= 2, True)))
        self.assertFalse(same(a, real))
        # At every pixel it lets as many planes as the rule itself.
        self.assertEqual(a.rule['did']['kept_from_lowest'], real.rule['did']['kept_from_lowest'])
        self.assertEqual((a.rule['placebo'], real.rule['placebo']), (on, None))
        self.assertIn('A PLACEBO', repr(a))
        with self.assertRaisesRegex(ValueError, 'never asks for h.plane'):
            bench.fold(self.w, rule=EMPTY, placebo=on)
        with self.assertRaisesRegex(ValueError, 'shows every plane as itself'):
            bench.fold(self.w, rule=NEAR, fields={'near': self.near}, placebo=len(numbers))

    def test_x_and_y_are_the_place_in_the_upright_picture(self):
        w = self.w
        (x, y), sharp = w.where(120, 70), w.numbers[4]
        rule = f'''fn bounds(h: Here) -> vec2f {{
            if h.x == {x} || h.y >= {y} {{ return vec2f(f32(h.plane == {sharp})); }}
            return vec2f(1.0);
        }}'''
        rows, cols = np.indices(w.shape)
        there = (cols == 70) | (rows >= 120)
        one = lambda n: ((n == sharp) | ~there,) * 2
        np.testing.assert_array_equal(bench.fold(w, {}, rule=rule).light, self.by_hand({}, one))

    def test_an_array_lies_over_the_place_or_over_all_that_was_kept(self):
        wide = np.zeros(self.w.wide.shape, 'f4') + self.w.numbers[0]
        here = self.w.wide.where(0, 0)
        x, y = (p - q for p, q in zip(self.w.where(0, 0), here))
        h, w = self.w.shape
        wide[y:y + h, x:x + w] = self.near
        both = [bench.fold(self.w, {}, rule=NEAR, fields={'near': a}) for a in (self.near, wide)]
        self.assertTrue(same(*both))
        self.assertNotEqual(*(a.rule['arrays'][0]['sha256'] for a in both))
        text = NEAR.replace('field(NEAR, h)', 'select(field(NEAR, h), field(FAR, h), h.x > 3e4)')
        two = bench.fold(self.w, {}, rule=text, fields={'near': self.near, 'far': wide})
        self.assertTrue(same(two, both[0]))

    def test_a_wrong_rule_is_refused_in_words_with_its_line(self):
        fold = lambda rule=NEAR, **more: bench.fold(self.w, {}, rule=rule, **more)
        fields = {'near': self.near}
        for call, says in (
                (lambda: fold(NEAR.replace('step(', 'stpe('), fields=fields), 'line 4: .*stpe'),
                (lambda: fold(NEAR), 'line 3: .*no array was handed in'),
                (lambda: fold(fields={'far': self.near}), 'line 3: .*handed in: FAR'),
                (lambda: fold(EMPTY, fields=fields), 'never reads it'),
                (lambda: fold('fn bound(h: Here) -> vec2f { return vec2f(1.0); }'), 'no `bounds`'),
                (lambda: fold(EMPTY.replace('return', 'loop {} return')), 'line 1: a rule has no loop'),
                (lambda: fold(fields={'near': self.near * np.nan}), 'no number'),
                (lambda: fold(fields={'near': self.near[:, :-10]}), 'a number for each pixel'),
                (lambda: fold(fields=fields, on='both'), 'the processor cannot'),
                (lambda: fold(fields=fields, without='clamp'), 'no such clamp'),
                (lambda: fold(fields=fields, placebo=2.5), 'a whole number'),
                (lambda: bench.fold(self.w, fields=fields), 'only a rule reads that'),
                (lambda: bench.fold(self.w, placebo=3), 'only a rule reads that'),
                (lambda: bench.fold(self.w, minutes=3), 'only a rule reads that'),
                (lambda: fold(fields=fields, minutes=0), 'minutes: 0: more than none, and 180 at most'),
                (lambda: fold(fields=fields, minutes=181), 'more than none, and 180 at most'),
                (lambda: fold(fields=fields, minutes=1e-8), 'by its trial it takes about .* for .* planes, and minutes= gives'),
                (lambda: bench.fold(self.w, {'STREHL_PYRAMID_PITS': 'two-reads', **HAZE}, rule=EMPTY),
                 'a rule was never tried beside it')):
            with self.assertRaisesRegex(ValueError, says) as caught:
                call()
            self.assertNotIn(self.temp.name, str(caught.exception))
        with self.assertRaisesRegex(RuntimeError, r'finish\(w, w.recipe \| \{.*\}, light=a\)'):
            bench.fold(self.w, {'STREHL_GLINT_LAYER_SPARE': 'vouched'}, rule=EMPTY)
        # A twentieth of a second, over with the first planes: the merge ends and says so.
        with self.assertRaisesRegex(RuntimeError, 'not done after 0.001 minutes, the most it was given'):
            fold(fields=fields, minutes=1e-3)
        with self.assertRaisesRegex(FileNotFoundError, 'neither a file nor lines'):
            fold('no-such-rule.wgsl')
        with self.assertRaisesRegex(TypeError, 'withuot'):
            fold(fields=fields, withuot='gate')

    def test_the_mark_holds_what_made_it(self):
        file = pathlib.Path(self.temp.name, 'mine.wgsl')
        file.write_text(NEAR, 'utf-8', newline='\n')
        a = bench.fold(self.w, HAZE, rule=file, fields={'near': self.near})
        self.assertTrue(same(a, bench.fold(self.w, HAZE, rule=str(file), fields={'near': self.near})))
        self.assertEqual((a.rule['text'], a.rule['sha256']), (NEAR, bench._sha(NEAR.encode())))
        self.assertEqual(a.rule['arrays'][0]['sha256'], bench._sha(self.near.astype('<f4').tobytes()))
        self.assertEqual(a.rule['marks'], ['not timed', 'not cleared'])
        self.assertRegex(repr(a), r'BY A RULE, bounds, \w{12}: not timed, not cleared')
        self.assertNotIn('RULE', repr(bench.fold(self.w, HAZE)))
        self.assertNotIn('bit-identical', a.said)
        # Who wrote what is told against the merge without a clamp; which plane, not of a rule's merge.
        self.assertGreater((a.written_by == 2).mean(), (bench.fold(self.w, HAZE).written_by == 2).mean())
        with self.assertRaisesRegex(bench.NotTold, 'by a rule'):
            a.clamped_to

    def test_the_mark_goes_on_through_finish_and_develop_to_the_file(self):
        from bench import small
        w, folder = self.w, pathlib.Path(self.temp.name, 'photograph')
        wide, high = w._size if w.turn % 2 == 0 else w._size[::-1]
        ramp = np.linspace(.02, .6, wide, dtype=np.float32) * np.linspace(.5, 1, high, dtype=np.float32)[:, None]
        master = small.write(folder / 'master.tiff', np.repeat(ramp[..., None], 3, 2), turn=w.turn)
        S = bench.stack(master)
        S.turn = w.turn
        a = bench.fold(w, w.recipe, rule=NEAR, fields={'near': self.near})
        rule = [f'a merge by a rule, bounds {a.rule["sha256"][:12]}', 'not timed', 'not cleared']
        handed = ['a merge handed in', 'not timed', 'not cleared']
        out = pathlib.Path(self.temp.name, 'files')

        def beside(p):
            file = pathlib.Path(p.file)
            note = file.with_name(file.name + '.made.toml')
            if not note.is_file():
                return None
            said = tomllib.loads(note.read_text('utf-8'))
            self.assertEqual(said['picture_sha256'], bench._sha(file.read_bytes()))
            return said
        ruled, bare, own = bench.finish(w, light=a), bench.finish(w, light=a.light), bench.finish(w, light=w.whole)
        self.assertEqual((ruled.marks, bare.marks, own.marks), (rule, handed, []))
        for name, f, marks in (('rule', ruled, rule), ('bare', bare, handed), ('own', own, None)):
            for end in ('.png', '.tiff'):
                p = bench.develop(f, like=S, out=out / (name + end))
                said = beside(p)
                self.assertEqual(said and said['handed'], marks)
                self.assertEqual('its light: ' in p.said, marks is not None)
        # By way of a function that calls it, and of a picture that was made before.
        def mine(p, f=ruled):
            return f(p) * np.float32(1.01)
        first = bench.develop(mine, like=S)
        first.whole()
        again = bench.develop(mine, like=S)
        again.whole()
        self.assertIn(rule[0], again.said)
        file, _ = again.finished()
        self.assertEqual(tomllib.loads(file.with_name(file.name + '.made.toml').read_text('utf-8'))['handed'], rule)
        # What the master's own record says goes on too, and neither hides the other.
        master.with_name('master.tiff.made.toml').write_text('marks = ["NOT TIMED"]\nowed = []\n', 'utf-8')
        said = beside(bench.develop(mine, like=S, out=out / 'both.png', settings={'exposure': .2}))
        self.assertEqual(said['handed'], rule)
        self.assertIn('NOT TIMED', said['marks'])            # beside it the engine's own word on a master that was changed


if __name__ == '__main__':
    unittest.main()

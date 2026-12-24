"""The shelf's checks. Each names the sentence it holds, and shows an input that makes it fail.

Run: python scripts/test-shelf.py        (STREHL_TEST_TMP names a scratch folder; no engine, no capture, no network)
"""
import contextlib
import importlib
import io
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import textwrap
import tomllib
import unittest

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parent
sys.path.insert(0, str(HERE))
sys.dont_write_bytecode = True
S = importlib.import_module('bench.shelf')
L = importlib.import_module('bench.loosen')

LOOSE = ['haze', 'look-b-deep', 'pure', 'soft-floor', 'split']
OPENED, LISTEN = [], []


def _listener(event, args):
    if event == 'open' and LISTEN and isinstance(args[0], (str, bytes, os.PathLike)):
        OPENED.append(os.path.abspath(os.fsdecode(args[0])))


sys.addaudithook(_listener)


@contextlib.contextmanager
def listening():
    """Every file that this process opens inside the block."""
    OPENED.clear()
    LISTEN.append(1)
    try:
        yield OPENED
    finally:
        LISTEN.clear()


def said(call, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        got = call(*a, **k)
    return got, out.getvalue()


def shelf_lines(text):
    return [row for row in text.splitlines() if re.match(r'(tool|study|switch) \| ', row)]


class Shelf(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='shelf-test-', dir=os.environ.get('STREHL_TEST_TMP'))
        self.addCleanup(temp.cleanup)
        self.temp = Path(temp.name)
        self.own = self.temp / 'own'
        self.own.mkdir()
        self.addCleanup(setattr, S, 'ROOT', S.ROOT)
        before = {k: os.environ.get(k) for k in ('BENCH_SHELF', 'BENCH_AUTHOR')}
        self.addCleanup(lambda: [os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
                                 for k, v in before.items()])
        os.environ['BENCH_SHELF'] = str(self.own)
        os.environ.pop('BENCH_AUTHOR', None)

    def copy(self):
        """The repository's shelf, copied, so that a check can spoil it."""
        root = self.temp / 'repo'
        shutil.copytree(REPO / 'shelf', root / 'shelf')
        S.ROOT = root
        return root / 'shelf'

    # --- the card and the index ------------------------------------------------------------------

    def test_the_index_is_what_the_cards_give(self):
        self.assertEqual(S.check(), [])

    def test_a_changed_card_a_typed_line_and_a_lost_card_each_fail_the_check(self):
        for spoil in ('card', 'line', 'folder', 'page'):
            with self.subTest(spoil):
                shelf = self.copy()
                if spoil == 'card':
                    f = shelf / 'pure/card.toml'
                    f.write_text(f.read_text('utf-8').replace('answers = "', 'answers = "Also ', 1), 'utf-8')
                elif spoil == 'line':
                    f = shelf / 'index.txt'
                    f.write_text(f.read_text('utf-8') + 'tool | mine | typed by hand | new | - | - | - | shelf/mine\n', 'utf-8')
                elif spoil == 'folder':
                    (shelf / 'lost').mkdir()
                else:
                    f = shelf / 'README.md'
                    f.write_text(f.read_text('utf-8').replace('`pure`', '`purer`', 1), 'utf-8')
                self.assertNotEqual(S.check(), [])
                shutil.rmtree(shelf.parent)

    def test_the_index_has_one_line_for_each_tool_and_each_switch_that_changes_pixels(self):
        rows = (REPO / 'shelf/index.txt').read_text('utf-8').splitlines()
        cards = sorted(p.parent.name for p in (REPO / 'shelf').glob('*/card.toml'))
        self.assertEqual([r.split(' | ')[1] for r in rows if r.startswith('tool')], cards)
        self.assertGreaterEqual(len(cards), 28)
        reg = tomllib.loads(S.register().read_text('utf-8'))
        want = {k for k, v in reg.items() if isinstance(v, dict) and v.get('stage') in ('before', 'merge', 'after')}
        self.assertEqual({r.split(' | ')[1].split(' ')[0] for r in rows if r.startswith('switch')}, want)
        self.assertTrue(all(len(r.split(' | ')) == 8 for r in rows))

    def test_the_page_is_short(self):
        self.assertLessEqual(len((REPO / 'shelf/README.md').read_text('utf-8').splitlines()), 60)

    def test_only_answers_is_needed_and_a_missing_key_is_printed_as_missing(self):
        shelf = self.copy()
        (shelf / 'bare').mkdir()
        (shelf / 'bare/card.toml').write_text('answers = "A bare thing."\nlater = "a key of a newer Strehl"\n', 'utf-8')
        (shelf / 'bare/bare.py').write_text('def bare(light):\n    return light\n', 'utf-8')
        S.write()
        self.assertEqual(S.check(), [])
        row = next(r for r in (shelf / 'index.txt').read_text('utf-8').splitlines() if '| bare |' in r)
        self.assertIn('nobody has looked for its harm', row)
        self.assertEqual(S.card_text(S.read_card(shelf / 'bare/card.toml')).count('later = "a key of a newer Strehl"'), 1)
        (shelf / 'bare/card.toml').write_text('kind = "tool"\n', 'utf-8')
        self.assertTrue(any('answers' in x for x in S.check()))

    def test_a_card_with_a_private_path_or_a_place_fails_the_check(self):
        for words in (r'It lies in D:\captures\one.', 'Look at x 3168, y 6575.', 'From (3168, 6575) on.',
                      'Shot DSC04711.ARW shows it.', 'Ask someone@example.org.', '/home/somebody/masters'):
            with self.subTest(words):
                shelf = self.copy()
                f = shelf / 'pure/card.toml'
                f.write_text(re.sub(r'(?m)^unsure = .*$', lambda _: f"unsure = '{words}'", f.read_text('utf-8')), 'utf-8')
                S.write()
                self.assertTrue(any('pure' in x and 'private' in x or 'place' in x for x in S.check()), S.check())
                shutil.rmtree(shelf.parent)

    # --- the search ------------------------------------------------------------------------------

    def test_plain_text_search_gives_the_lines_that_shelf_prints(self):
        rows = (REPO / 'shelf/index.txt').read_text('utf-8').splitlines()
        for word in ('pale', 'plaster', 'hairs', 'dust', 'veil', 'glints', 'wing'):
            with self.subTest(word):
                plain = {r for r in rows if r.startswith('tool') and re.search(rf'\b{word}\b', r, re.I)}
                self.assertTrue(plain)
                got = set(shelf_lines(said(S.shelf, word, kind='tool', n=99)[1]))
                self.assertLessEqual(got, set(rows))                 # what it prints stands in the file, letter for letter
                self.assertLessEqual(plain, got)                     # and what plain search finds is printed
        self.assertFalse(set(shelf_lines('tool | pure | a line that is not in the file')) <= set(rows))

    def test_a_tool_that_did_the_harm_comes_last_and_says_so(self):
        got, text = said(S.shelf, 'mirrors turn pale like plaster')
        self.assertEqual(got[0].name, 'pure')
        names = [x.name for x in got if x.kind == 'tool']
        self.assertEqual(names[-1], 'roll-off')
        self.assertIn('MADE THIS WORSE', text.split('| roll-off |')[1])
        self.assertNotIn('MADE THIS WORSE', text.split('| roll-off |')[0])
        free = S.rank('mirrors turn pale like plaster', demote=False)
        self.assertLess([x.name for x in free].index('roll-off'), 3)            # without the rule it stands among the first
        self.assertFalse(any(x.worse for x in free))

    def test_a_search_says_nearest_and_never_found_and_gives_no_score(self):
        for words in ('dark holes in the brightest scales', 'a teapot on the moon', ''):
            text = said(S.shelf, words)[1]
            self.assertNotRegex(text.lower(), r'\bfound\b|score')
        self.assertIn('nearest', said(S.shelf, 'dark holes in the brightest scales')[1])
        self.assertIn('nothing on the shelf has any of these words', said(S.shelf, 'zzqx')[1])

    def test_a_switch_is_searched_too(self):
        got = S.shelf_search('particle strike one photosite bright in one shot', n=3)
        self.assertIn('STREHL_SITE_HITS', [x.name for x in got if x.kind == 'switch'])

    def test_kind_narrows_and_a_study_is_a_card_like_any_other(self):
        shelf = self.copy()
        d = shelf.parent / 'studies/two-lights'
        d.mkdir(parents=True)
        (d / 'card.toml').write_text('answers = "Turn the polariser after the capture."\nkind = "study"\n'
                                     'leaves_as = "page"\nshows = "a dial"\nrights = "look only"\n', 'utf-8')
        S.write()
        self.assertEqual(S.check(), [])
        got = S.shelf_search('turn the polariser afterwards', kind='study')
        self.assertEqual([x.name for x in got], ['two-lights'])
        self.assertIn('study | two-lights | ', (shelf / 'index.txt').read_text('utf-8'))

    # --- the pointer that look, w.why and offer end with -----------------------------------------

    def test_the_pointer_is_one_line_of_the_index_and_never_breaks_its_caller(self):
        rows = (REPO / 'shelf/index.txt').read_text('utf-8').splitlines()
        line = S.pointer('flat patches in dark skin')
        self.assertTrue(line.startswith('On the shelf: '))
        self.assertEqual(line.count('\n'), 0)
        self.assertTrue(any(line[14:].startswith(r.split(' | ')[1]) for r in rows), line)
        self.assertEqual(S.pointer('zzqx'), '')
        self.assertIn("put(skin, '", S.pointer(code=skin))
        self.assertEqual(S.pointer(code=S.use('pure')), '')            # it is on the shelf already
        S.ROOT = self.temp / 'no such folder'
        self.assertIn('cannot be read', S.pointer('flat patches'))     # it says so, and raises nothing

    # --- use -------------------------------------------------------------------------------------

    def test_five_tools_are_loose_and_each_passes_its_own_small_test(self):
        self.assertEqual(sorted(n for n, c in S.cards().items() if c.loose), LOOSE)
        for name in LOOSE:
            with self.subTest(name):
                t = said(S.use, name)[0]
                if t.form == 'python':
                    t.module.small()
                    self.assertTrue(t.card['fails_on'].startswith('harm()'))
                    t.module.harm()                                    # the input that shows its harm, asserted inside

    def test_a_loose_tool_on_a_place_equals_the_same_tool_on_the_whole(self):
        y, x = np.mgrid[0:2400, 0:2400].astype(np.float32)
        light = (.02 + .015 * np.sin(x / 90) * np.cos(y / 70))[..., None] * np.float32([1, .8, .6])
        light[1200:1230, 1190:1200] = .6
        for name in ('split', 'pure', 'soft-floor'):
            t = said(S.use, name)[0]
            m = t.card['needs']['margin']
            at = np.s_[1100:1300, 1100:1300]
            cut = np.s_[1100 - m:1300 + m, 1100 - m:1300 + m]
            one = lambda got: got[0] if isinstance(got, tuple) else got
            whole = one(t(S.Place(light)) if name != 'split' else t(light))[at]
            place = one(t(S.Place(light[cut], whole=light)) if name != 'split' else t(light[cut]))[m:-m, m:-m]
            self.assertLess(np.abs(np.asarray(whole) - np.asarray(place)).max(), 2e-4, name)

    def test_what_is_not_loose_is_shown_and_cannot_be_run(self):
        t, text = said(S.use, 'mend')
        self.assertIn('not loose', text)
        with self.assertRaisesRegex(S.Refused, 'not loose'):
            t(np.ones((4, 4, 3)))
        with self.assertRaisesRegex(S.Refused, 'not loose'):
            S.use('mend', mine=True)

    def test_a_name_that_is_not_there_names_the_nearest(self):
        with self.assertRaisesRegex(S.Refused, 'pure'):
            S.use('purr')

    def test_a_recipe_goes_into_fold_as_it_is(self):
        t = said(S.use, 'haze')[0]
        self.assertEqual(dict(t), {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})
        self.assertEqual((lambda **k: k)(**t), dict(t))

    def test_your_own_is_read_first(self):
        d = self.own / 'pure'
        d.mkdir()
        (d / 'card.toml').write_text('answers = "My own."\n', 'utf-8')
        (d / 'pure.py').write_text('def pure(light):\n    return light * 0\n', 'utf-8')
        t, text = said(S.use, 'pure')
        self.assertEqual(t(np.ones(3)).sum(), 0)
        self.assertIn('your own', text)
        self.assertEqual(S.check(), [])                                 # and the repository's index does not know it

    # --- put -------------------------------------------------------------------------------------

    def test_take_change_put_back(self):
        t, text = said(S.use, 'pure', mine=True)
        self.assertTrue(Path(t.file).is_relative_to(self.own))
        with self.assertRaisesRegex(S.Refused, 'nothing is changed'):
            S.put(t, 'the same again')
        f = Path(t.file)
        f.write_text(f.read_text('utf-8').replace('hold=.5', 'hold=.25'), 'utf-8')
        t = said(S.use, 'pure', mine=True)[0]                           # what was changed is not written over
        self.assertEqual(t.handles['hold'], .25)
        self.assertEqual(said(S.use, 'pure')[0].handles['hold'], .5)    # and the shelf's own stands as it was
        new, text = said(S.put, t, 'Blue sheets of a clear wing that turn pale.')
        self.assertEqual(new.name, 'pure-2')
        self.assertEqual(new.card['from']['tool'], 'pure')
        self.assertIn('nearest', text)
        got = said(S.shelf, 'blue sheets on a wing are pale')[1]
        self.assertIn('| pure-2 |', got)
        self.assertEqual(said(S.use, 'pure-2')[0].handles['hold'], .25)
        again = said(S.put, t, 'Blue sheets of a clear wing that turn pale.')[0]
        self.assertEqual(again.name, 'pure-3')                          # nothing is written over
        self.assertEqual(S.check(), [])                                 # nothing went into the repository

    def test_put_takes_out_places_paths_and_names_and_says_so(self):
        f = self.temp / 'mirror_hold.py'
        f.write_text(textwrap.dedent('''\
            """Holds the mirrors. Made at x 3168, y 6575 of D:\\\\captures\\\\2026-01-02_1122."""
            import numpy
            EYE = (2300, 5200)
            def mirror_hold(light, at=(3168, 6575)):
                # the file is C:\\\\Users\\\\somebody\\\\master.tiff
                ceiling = 0.8
                seam = [(2300, 5200), (3150, 5120), (3150, 6950)]
                table = numpy.load('D:/captures/2026-01-02_1122/table.npy')
                return numpy.minimum(light, ceiling) * 1.5 + light[7400:7401].sum() * 0 + table * 0
            '''), 'utf-8')
        t, text = said(S.put, f, 'Mirrors that burn, as on C:\\Users\\somebody\\one.tiff.')
        everything = t.text + S.card_text(t.card)
        for gone in ('3168', '6575', '2300', '5200', '3150', '7400', 'captures', 'somebody', '1122'):
            self.assertNotIn(gone, everything)
        self.assertEqual(L.private(everything), [])
        self.assertNotEqual(L.private(f.read_text('utf-8')), [])        # the original fails that
        self.assertEqual(t.handles['ceiling'], .8)
        self.assertIn('taken out', text)
        self.assertGreaterEqual(len(t.card['needs']['places']), 3)
        with self.assertRaisesRegex(S.Refused, 'seam'):
            t(np.ones((8, 8, 3)))

    def test_numbers_become_handles_and_the_picture_stays_the_same(self):
        t = said(S.put, skin, 'A dark shell that should look deeper.')[0]
        light = np.random.default_rng(1).uniform(0, 1, (40, 40, 3)).astype(np.float32)
        np.testing.assert_array_equal(t(light), skin(S.Place(light)))
        self.assertIn(.25, t.handles.values())
        name = next(k for k, v in t.handles.items() if v == .25)
        self.assertGreater(np.abs(t(light, **{name: .9}) - skin(S.Place(light))).max(), .01)    # the handle is alive

    def test_put_needs_a_sentence_and_a_folder_of_your_own(self):
        with self.assertRaisesRegex(S.Refused, 'sentence'):
            S.put(skin, ' ')
        os.environ.pop('BENCH_SHELF')
        with self.assertRaisesRegex(S.Refused, 'BENCH_SHELF'):
            S.put(skin, 'A dark shell that should look deeper.')

    def test_put_takes_switches_and_a_page_too(self):
        t = said(S.put, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}, 'The older haze rule.', name='old-haze')[0]
        self.assertEqual(dict(said(S.use, 'old-haze')[0]), {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'})
        with self.assertRaisesRegex(S.Refused, 'STREHL_NO_SUCH'):
            S.put({'STREHL_NO_SUCH': 'on'}, 'nothing')
        page = self.temp / 'my-look.md'
        page.write_text('# My look\n\nBegin at (3168, 6575).\n', 'utf-8')
        t = said(S.put, page, 'A look for wings.')[0]
        self.assertEqual((t.form, '3168' in t.text), ('page', False))

    def test_a_use_is_a_row_in_your_own_folder_and_is_joined_to_the_card(self):
        t = said(S.use, 'soft-floor')[0]
        n = len(t.uses)
        t(np.random.default_rng(1).uniform(0, .3, (400, 400, 3)).astype(np.float32))
        t.used('a moth', 'taken out', why='it ate the thin hairs')
        t = said(S.use, 'soft-floor')[0]
        self.assertEqual(len(t.uses), n + 1)
        self.assertIn('pixels', t.uses[-1]['did'])                      # the run wrote that, not the caller
        self.assertIn('1 use of your own', said(S.shelf, 'black ground behind hairs')[1])
        self.assertEqual(S.check(), [])
        with self.assertRaisesRegex(S.Refused, 'carried'):
            t.used('a moth', 'splendid')

    # --- trying ----------------------------------------------------------------------------------

    def test_try_every_tool_on_a_picture_and_name_what_could_not_run(self):
        light = np.random.default_rng(1).uniform(0, .9, (300, 300, 3)).astype(np.float32)
        sheet, text = said(S.shelf, light)
        self.assertIn('pure', sheet.arrays)
        self.assertIn('haze', sheet.could_not)
        self.assertTrue(Path(sheet.file).is_file())
        self.assertIn('picks none', text)

    def test_try_the_recipes_on_a_window(self):
        class W:
            recipe, calls = {'A': '1'}, []

            def fold(self, recipe=None):
                self.calls.append(recipe)
                got = type('F', (), {})()
                got.light = np.full((50, 50, 3), 900. if recipe else 1000., np.float32)
                return got
        w = W()
        self.addCleanup(setattr, S, '_fold', S._fold)
        S._fold = lambda w, recipe=None: w.fold(recipe)
        S._is_window = lambda x, real=S._is_window: isinstance(x, W) or real(x)
        sheet, _ = said(S.shelf, w)
        self.assertEqual(list(sheet.arrays), ['as it is', 'haze'])
        self.assertEqual(w.calls[1], {'A': '1', 'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})
        self.assertIn('pure', sheet.could_not)

    # --- the cost of nothing, and the help -------------------------------------------------------

    def test_with_no_tool_named_a_render_reads_no_file_of_the_shelf(self):
        made = importlib.util.spec_from_file_location('test_bench', HERE / 'test-bench.py')
        other = importlib.util.module_from_spec(made)
        made.loader.exec_module(other)
        case = other.BenchTests('window')
        case.setUp()
        try:
            shelf = str(REPO / 'shelf')
            with listening() as opened:
                w = case.window()                                      # a render, a window and a fold: made answers
                importlib.import_module('bench').fold(w)
            self.assertTrue(opened)
            self.assertEqual([f for f in opened if f.startswith(shelf)], [])
            with listening() as opened:
                said(S.use, 'haze')
            self.assertTrue([f for f in opened if f.startswith(shelf)])   # a tool named: the listener hears it
        finally:
            case.doCleanups()

    def test_the_engine_does_not_know_the_shelf(self):
        names = [n for n in S.cards() if len(n) > 6]
        self.assertTrue(names)
        for f in (REPO / 'crates').rglob('*.rs'):
            text = f.read_text('utf-8', errors='replace')
            self.assertNotRegex(text, r'BENCH_SHELF|shelf/index|card\.toml', f)

    def test_every_example_of_the_help_runs(self):
        for call in (S.shelf, S.use, S.put, S.Tool.used, S.pointer):
            with self.subTest(call.__name__):
                code = S.example(call)
                self.assertTrue(code)
                said(exec, code, {})
        with self.assertRaises(TypeError):                              # an argument renamed and not in its example fails
            exec(S.example(S.use).replace('mine=', 'own='), {})

    def test_the_command_line_prints_the_same_lines(self):
        run = lambda *a: subprocess.run([sys.executable, '-B', str(HERE / 'shelf.py'), *a], capture_output=True,
                                        text=True, encoding='utf-8', env=os.environ)
        self.assertEqual(run('--check').returncode, 0)
        got = shelf_lines(run('mirrors turn pale').stdout)
        self.assertEqual(got, shelf_lines(said(S.shelf, 'mirrors turn pale')[1]))
        self.assertTrue(got)


def skin(p):
    """A dark shell that should look deeper."""
    usual = p.once('usual', np.median)
    return p.light * np.clip(p.light / usual, 0.25, 1) ** 0.5


if __name__ == '__main__':
    unittest.main()

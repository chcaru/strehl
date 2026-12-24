"""The help tells the truth: every public name has a whole page, every example runs, and the made
stack is the same bytes everywhere. Run: python scripts/test-help.py

The examples that merge need BENCH_PROGRAM, a strehl built from this source; without it they are
skipped and say so, and what is read from the code alone is still checked. They take the graphics
card: follow the machine's own rules about sharing it. About a minute, and 400 MB in STREHL_TEST_TMP.
"""
import contextlib
import inspect
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bench
H = sys.modules['bench.help']

# The shots of `stack` and `crossed`. A change of the made stack changes them, and is meant to.
SHOTS = 'd7c080c68c75e04a957b7db6b1ef3b39e15aebdd117b976eb6df20294eb88650'
CROSSED = '7cebdb9c2dec31c062551fb53a75f33cdf712bc196f835ab8741854d0b5ebe0b'
PROGRAM = os.environ.get('BENCH_PROGRAM')


def said(what, **more):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        bench.help(what, **more)
    return out.getvalue()


def strays():
    """Public names that the import brings in, or that the package defines, without a page."""
    out = [n for n in bench.__all__ if n not in H.CALLS]
    for name, it in vars(bench).items():
        if name[0] == '_' or getattr(it, '__module__', '').split('.')[0] != 'bench':
            continue
        if inspect.isclass(it) and not it.__doc__ or inspect.isfunction(it) and name not in (*H.CALLS, 'call'):
            out.append(name)
    return out


def bare(kind):
    """Public properties and methods of a class that is handed out, without a word on them."""
    return [f'{kind.__name__}.{n}' for n, m in vars(kind).items() if n[0] != '_' and not n.isupper()
            and (isinstance(m, property) or inspect.isfunction(m)) and not m.__doc__
            and not re.search(rf'`{n}`', kind.__doc__ or '')]


class Pages(unittest.TestCase):
    """What the code alone tells. No engine."""

    def test_every_public_name_has_a_whole_page(self):
        self.assertEqual(strays(), [])
        self.assertEqual([f for name in H.CALLS for f in H.faults(name)], [])
        self.assertEqual([b for k in (bench.Window, bench.Folded, H.sys.modules['bench.made'].Made)
                          for b in bare(k)], [])

    def test_a_name_without_a_page_fails(self):
        def peep(folder):
            pass
        peep.__module__ = 'bench'
        with mock.patch.object(bench, 'peep', peep, create=True):
            self.assertEqual(strays(), ['peep'])                    # public, and not under @call
        with mock.patch.dict(H.CALLS):
            H.call(peep)                                            # under @call, and without a docstring
            self.assertIn('peep: no For', H.faults('peep'))
            self.assertIn('peep: argument folder is not on its page', H.faults('peep'))

    def test_an_argument_renamed_in_the_code_alone_fails(self):
        text = inspect.getsource(bench.window.__wrapped__)
        self.assertEqual(text.count('size=800,'), 1)
        names = dict(vars(bench))
        with mock.patch.dict(H.CALLS):
            exec(text.replace('size=800,', 'side=800,'), names)     # its page still says size
            found = H.faults('window')
            self.assertIn('window: argument side is not on its page', found)
            self.assertIn('window: its page has an argument size that the code lacks', found)
            wrongly = "its example calls window wrongly: got an unexpected keyword argument 'size'"
            self.assertIn(f'window: {wrongly}', found)
            self.assertIn(f'fold: {wrongly}', H.faults('fold'))     # and so does everybody who calls it

    def test_the_first_screen_is_one_screen_and_true(self):
        text = said(None)
        self.assertLessEqual(len(text.splitlines()), 45)
        self.assertLessEqual(max(map(len, text.splitlines())), 110)
        runs, _, rest = text.partition('Not built yet:')
        others = rest.partition('Other words, each with a page:')[2].splitlines()[0]
        for name in bench.__all__:
            if H.parts(name)['Group'] == H.GROUPS[-1]:
                self.assertIn(name, others)
            else:
                self.assertRegex(runs, rf'\n  {name} ')
        for name in H._planned():
            self.assertNotRegex(runs, rf'\n  {name} ')
            self.assertIn(name, rest)
            self.assertIn('NOT BUILT', said(name))
            self.assertNotIn('nobody has written', said(name))
        with mock.patch.dict(H.CALLS, look=H.CALLS['fold']):        # a call that comes leaves the line by itself
            self.assertNotIn('look', said(None).partition('Not built yet:')[2].partition('Each')[0])

    def test_the_guards_are_those_of_the_design(self):
        text = (H.ROOT / H.DESIGN).read_text(encoding='utf-8')
        names = re.findall(r'^\| \*\*\d\. (.*?)\*\* \|', text.partition('**Seven guards')[2], re.M)[:7]
        self.assertEqual([g[0] for g in H.GUARDS], names)
        self.assertIn('The rig', said('guards'))

    def test_a_refusal_names_the_argument_that_would_work(self):
        for call, words in ((lambda: bench.window('x', at=(1, 1), side=3), ['no side=', 'It has size=']),
                            (lambda: bench.fold(1, mask=2), ['no mask= yet', 'with your mask']),
                            (lambda: bench.fold(1, quux=2), ['no quux=', 'It takes w, recipe']),
                            (lambda: bench.window('x'), ["'at'"])):
            with self.assertRaises(TypeError) as why:
                call()
            for word in (*words, 'Its page: help('):
                self.assertIn(word, str(why.exception))
            for name in H._planned():
                self.assertNotRegex(str(why.exception), rf'\b{name}\(')

    def test_the_search_finds_and_says_when_it_does_not(self):
        with tempfile.TemporaryDirectory(dir=os.environ.get('STREHL_TEST_TMP')) as t, \
                mock.patch.dict(os.environ, BENCH_STORE=t):
            self.assertRegex(said('this pit looks painted'), r'to ".*":\s+window \(a call\)')
            crumb = said('I want to take a crumb off an eye')
            self.assertRegex(crumb, r'to ".*":\s+retouch \(not built yet\)')
            self.assertIn('retouch is not built, and by hand it goes so', crumb)
            self.assertRegex(said('delete the old shots'), r'to ".*":\s+guards \(what cannot be taken back\)')
            self.assertIn('Nothing here answers', said('zymurgy'))
            self.assertEqual((Path(t) / 'help-found-nothing.txt').read_text(), 'zymurgy\n')

    def test_the_shelf_answers_too_where_there_is_one(self):
        # Without `shelf/` this copy must help all the same, and with it both answers stand in one list.
        said_ = said('the metal turned pale like plaster')
        self.assertIn('The whole page of ', said_)
        self.assertEqual('On the shelf of shared tools:' in said_, (H.ROOT / 'shelf/index.txt').is_file())

    def test_a_bare_shell_reaches_it(self):
        def shell(*words):
            done = subprocess.run([sys.executable, 'scripts/bench', *words], cwd=H.ROOT, capture_output=True, text=True)
            return done.returncode, done.stdout + done.stderr
        code, text = shell()
        self.assertEqual((code, 'Not built yet' in text), (0, True), text)
        code, text = shell('take a crumb off an eye')
        self.assertEqual((code, 'retouch' in text), (0, True), text)


class Examples(unittest.TestCase):
    """The made stack, and every example on it."""

    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(prefix='help-test-', dir=os.environ.get('STREHL_TEST_TMP'))
        cls.addClassCleanup(cls.temp.cleanup)
        env = mock.patch.dict(os.environ, BENCH_STORE=cls.temp.name)
        env.start()
        cls.addClassCleanup(env.stop)

    def test_the_made_stack_is_the_same_bytes(self):
        m = bench.made_stack()
        for folder, sha in ((m.stack, SHOTS), (m.crossed, CROSSED)):
            truth = json.loads((folder / 'made.json').read_text())
            self.assertEqual(truth['shots'], sha)
        self.assertEqual(len(list(m.single.glob('*.ARW'))), m.planes)
        for name, (x, y) in m.places.items():
            self.assertTrue(0 <= x < 1000 and 0 <= y < 1250, name)
        self.assertIn('.places', said(m).replace('`places`', '.places'))

    def test_every_example_runs(self):
        for name in H.CALLS:
            needs = 'window(' in H.parts(name)['Example']
            with self.subTest(name):
                if needs and not PROGRAM:
                    self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
                gave = None
                with contextlib.redirect_stdout(io.StringIO()):
                    gave = H.run_example(name)
                if needs:
                    self.assertTrue(np.isfinite(gave).all() and gave.std() > 0)
                    picture = Path(H._ran(name)['picture'])
                    self.assertTrue(picture.is_file())
                    self.assertIn(str(picture), H.page(name))       # the page shows what the example drew

    def test_an_attribute_renamed_in_the_code_alone_fails(self):
        made = type(bench.made_stack())
        places = made.places
        del made.places
        made.spots = places
        try:
            with self.assertRaisesRegex(AttributeError, 'places'), contextlib.redirect_stdout(io.StringIO()):
                H.run_example('made_stack')
        finally:
            made.places = places
            del made.spots

    def test_a_named_place_is_where_the_picture_has_it(self):
        if not PROGRAM:
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
        m = bench.made_stack()
        y, x = np.mgrid[:200, :200]
        far = np.hypot(y - 100, x - 100)
        for name, much in (('pit', 0.2), ('crumb', 5)):             # a dark floor, 12 px wide; a bright crumb
            green = bench.window(m.stack, at=m.places[name], size=200, store=m.store).whole[..., 1]
            here, round_it = green[far < 6].mean(), green[(far > 25) & (far < 35)].mean()
            self.assertTrue(here > much * round_it if much > 1 else here < much * round_it, (name, here, round_it))

    def test_what_a_call_hands_out_is_on_its_page(self):
        if not PROGRAM:
            self.skipTest('NOT RUN: name a built strehl in BENCH_PROGRAM')
        m = bench.made_stack()
        w = bench.window(m.stack, at=m.places['pit'], size=200, store=m.store)
        for it in (w, bench.fold(w, on='both')):
            text = said(it)
            self.assertEqual([n for n in vars(it) if n[0] != '_' and f'`{n}' not in text], [])


if __name__ == '__main__':
    if not PROGRAM:
        print('BENCH_PROGRAM names no strehl: the examples that merge will NOT run.', file=sys.stderr)
    unittest.main()

"""What the bench needs of Python: the list, the sentence where something lacks, the page. Run: python scripts/test-bench-env.py

No engine, no picture, and nothing is installed. What lacks here is made to lack, in a program of its own.
"""
import ast
import contextlib
from importlib import metadata
import io
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import tokenize
import types
import unittest
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')      # before numpy is loaded: README.md of the bench, last section
os.environ.setdefault('OMP_NUM_THREADS', '4')

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import bench                                                       # noqa: E402

P, H = sys.modules['bench.pins'], sys.modules['bench.help']
FOLDERS = 'scripts', 'shelf', 'studies', 'finishes'
# The line that a person types, and a script that imports the bench. What stands before it takes something away.
TYPED = "import runpy, sys; {0}; sys.argv = ['scripts/bench', *{1!r}]; runpy.run_path('scripts/bench', run_name='__main__')"
IMPORTED = "import runpy, sys; sys.path.insert(0, 'scripts'); {0}; import bench; print('it went on')"
MADE = "sys.version_info = ({}, {}, 4, 'final', 0)"                 # a Python that says it is another


def child(code, **env):
    done = subprocess.run([sys.executable, '-B', '-c', code], cwd=ROOT, capture_output=True, text=True, encoding='utf-8',
                          env={**os.environ, 'PYTHONIOENCODING': 'utf-8', **env})
    return done.returncode, done.stdout, done.stderr.strip()


def imported(root, folders=FOLDERS):
    """{name: the files that import it}, of what is neither Python's own nor a file of the repository. Every import counts,
    in a function and under `try` too, and import_module('a name'). A name that begins with a dot is the package's own, as
    `from . import` is. Not seen: one inside a text that another Python runs."""
    out = {}
    for file in (f for folder in folders for f in sorted((root / folder).rglob('*.py'))):
        for n in ast.walk(ast.parse(file.read_text(encoding='utf-8'))):
            names = ([a.name for a in n.names] if isinstance(n, ast.Import) else
                     [n.module] if isinstance(n, ast.ImportFrom) and not n.level else
                     [n.args[0].value] if isinstance(n, ast.Call) and n.args and isinstance(n.args[0], ast.Constant)
                     and getattr(n.func, 'attr', getattr(n.func, 'id', '')) in ('import_module', '__import__') else [])
            for name in {str(m).split('.')[0] for m in names if not str(m).startswith('.')} - sys.stdlib_module_names:
                own = [d / f for d in (file.parent, file.parent.parent, root / 'scripts') for f in (f'{name}.py', f'{name}/__init__.py')]
                if not any(f.is_file() for f in own):
                    out.setdefault(name, []).append(file.relative_to(root).as_posix())
    return out


def only_since_312(text):
    """The lines whose f-string no Python before 3.12 reads: its own quote, a backslash, a comment or a new line in its braces.
    The parser says nothing of them, even when it is told an older grammar."""
    open_, found = [], set()
    for t in tokenize.generate_tokens(io.StringIO(text).readline):
        if t.type == tokenize.FSTRING_END:
            open_.pop()
        elif t.type != tokenize.FSTRING_MIDDLE:
            quote = re.sub(r'^\w*', '', t.string) if t.type == tokenize.FSTRING_START else ''
            if any(t.type == tokenize.COMMENT or '\\' in t.string or t.type == tokenize.NL and len(q) == 1
                   or t.type in (tokenize.STRING, tokenize.FSTRING_START) and q in t.string for q in open_):
                found.add(t.start[0])
            if quote:
                open_.append(quote)
    return sorted(found)


class TheList(unittest.TestCase):
    def test_it_holds_what_is_imported_and_nothing_else(self):
        _, needs, rest = P.listed()
        if not all((ROOT / f).is_dir() for f in FOLDERS):
            self.skipTest('NOT RUN: this copy lacks one of the folders, so nobody can say what is imported')
        found = imported(ROOT)
        self.assertEqual({n: files[:3] for n, files in found.items() if n not in needs | rest}, {}, 'imported, and not in the list')
        self.assertEqual(set(needs | rest) - set(found), set(), 'in the list, and not imported')
        self.assertEqual(set(needs), set(imported(ROOT, ['scripts/bench'])), 'what the bench does not start without')
        self.assertFalse({'fitz', 'pymupdf'} & {n.lower() for n in found}, 'its licence is the AGPL')

    def test_every_line_of_it_is_read(self):
        """A line that `listed` cannot read would be a package that nobody asks for."""
        _, needs, rest = P.listed()
        lines = [line for line in Path(P.FILE).read_text(encoding='utf-8').splitlines() if line.strip() and line[0] != '#']
        self.assertEqual(len(lines), len(needs) + len(rest))

    def test_a_new_import_is_seen_wherever_it_stands(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            for file, text in {'scripts/bench/a.py': 'def f():\n    from skimage.filters import sobel', 'scripts/b.py': 'try:\n    import torch, os\nexcept '
                               'ImportError:\n    pass', 'shelf/x/c.py': "importlib.import_module('zarr.core')", 'studies/kit.py': '',
                               'studies/y/d.py': 'import kit, bench', 'finishes/z/e.py': 'from . import near\nimport hands', 'finishes/z/hands.py': '',
                               'finishes/z/f.py': "importlib.import_module('.near', __package__)",
                               'scripts/bench/__init__.py': ''}.items():
                (root / file).parent.mkdir(parents=True, exist_ok=True)
                (root / file).write_text(text, encoding='utf-8')
            self.assertEqual(imported(root), {'skimage': ['scripts/bench/a.py'], 'torch': ['scripts/b.py'], 'zarr': ['shelf/x/c.py']})

    def pinned(self):
        """{package: its own data}, of those that are here in the version of the list."""
        out = {}
        for package, version in (P.listed()[1] | P.listed()[2]).values():
            with contextlib.suppress(metadata.PackageNotFoundError):
                if metadata.version(package) == version:
                    out[package] = metadata.distribution(package)
        return out

    def test_the_pythons_of_the_list_are_those_of_the_packages(self):
        """The oldest is the newest that any package asks for. The newest is what every package names whose wheel is built for
        one Python alone (cp312-cp312, and not abi3 or py3): on the next Python there is no such wheel."""
        (oldest, newest, tried), needs, _ = P.listed()
        number, asked, named = lambda text: tuple(map(int, re.search(r'(\d+)\.(\d+)', text).groups())), {}, {}
        for package, about in self.pinned().items():
            if wants := about.metadata['Requires-Python']:
                asked[package] = number(wants)
            if re.search(r'^Tag: (cp3\d+)-\1', about.read_text('WHEEL') or '', re.M):
                named[package] = max(number(c) for c in about.metadata.get_all('Classifier') if re.search(r'Python :: 3\.\d+$', c))
        if not {'numpy', 'scipy', 'tifffile'} <= set(asked):
            self.skipTest('NOT RUN: the packages here are not those of the list, so they cannot speak for it')
        self.assertEqual(max(asked.values()), oldest, asked)
        self.assertEqual(min(named.values()), newest, named)
        self.assertTrue(oldest <= number(tried) <= newest)

    def test_the_sets_run_with_the_versions_of_the_list(self):
        """Another version stops nobody's work. But where this fails, what the sets say here is not said of the list."""
        here = {package: P.here(name, package) for name, (package, _) in (P.listed()[1] | P.listed()[2]).items()}
        wrong = {package: (here[package], version) for package, version in (P.listed()[1] | P.listed()[2]).values()
                 if here[package] not in (None, version)}
        self.assertEqual(wrong, {}, '{package: (here, in the list)}')


class WhatLacks(unittest.TestCase):
    def test_a_missing_package_is_named_with_the_line_to_type(self):
        for gone, words in ((['numpy'], ['The bench needs numpy, which', 'pip install numpy==' + P.listed()[1]['numpy'][1]]),
                            (['tifffile'], ['The bench needs tifffile, which', 'pip install tifffile==' + P.listed()[1]['tifffile'][1]]),
                            (['cv2', 'PIL', 'scipy'], ['opencv-python (import cv2), pillow (import PIL) and scipy', *(
                                '{}=={}'.format(*P.listed()[1][n]) for n in ('cv2', 'PIL', 'scipy'))])):
            away = '; '.join(f'sys.modules[{n!r}] = None' for n in gone)
            code, out, err = child(TYPED.format(away, []))
            self.assertEqual((code, out, len(err.splitlines())), (1, '', 1), err)
            for word in words:
                self.assertIn(word, err)
            code, out, err = child(IMPORTED.format(away))
            self.assertEqual((code, out), (1, ''), err)
            self.assertTrue(err.splitlines()[-1].startswith('bench.pins.Missing: The bench needs '), err)

    def test_a_python_that_does_not_fit_is_told_so_at_both_ends(self):
        oldest, newest, tried = P.listed()[0]
        start = ('py -' if os.name == 'nt' else 'python') + re.match(r'\d+\.\d+', tried)[0]
        for one in ((3, 10), (3, oldest[1] - 1), (3, newest[1] + 1), (4, 0)):
            made = MADE.format(*one)
            code, out, err = child(TYPED.format(made, []))
            self.assertEqual((code, out, err), (1, '', (
                'The bench runs on Python {}.{} to {}.{}, and this one is {}.{} ({}). Get Python {} from python.org and type once  {} -m pip install '
                '-r {}  and then always {} in place of python:  {} scripts/bench').format(
                    *oldest, *newest, *one, sys.executable, tried, start, P.TYPED, start, start)))
            code, out, err = child(IMPORTED.format(made))
            self.assertEqual((code, out), (1, ''), err)
            self.assertIn('bench.pins.Missing: The bench runs on Python', err.splitlines()[-1])
        for one in (oldest, newest):                                # and the ends themselves fit
            code, _, err = child("import sys; sys.path.insert(0, 'scripts/bench'); import pins; " + MADE.format(*one) + '; pins.ready()')
            self.assertEqual((code, err), (0, ''))

    def test_the_line_to_type_is_for_the_python_that_runs(self):
        other, spaced = os.path.abspath('elsewhere/python.exe'), os.path.abspath('a folder/python.exe')
        for runs, found, nt, line in ((other, other, True, 'python -m pip install x'), (other, sys.executable, True, f'{other} -m pip install x'),
                                      (other, None, True, f'{other} -m pip install x'), (spaced, spaced, True, 'python -m pip install x'),
                                      (spaced, other, True, f'& "{spaced}" -m pip install x  (in cmd without the &)'),
                                      (spaced, other, False, f'"{spaced}" -m pip install x')):
            with mock.patch.object(sys, 'executable', runs), mock.patch.object(P.shutil, 'which', lambda name: found), \
                    mock.patch.object(P, 'os', types.SimpleNamespace(path=os.path, name='nt' if nt else 'posix')):
                self.assertEqual(P.pip('x'), line)
                self.assertEqual(P.start('3.12.10'), 'py -3.12' if nt else 'python3.12')

    def test_an_old_python_can_read_that_far(self):
        """As far as this Python can tell: a `with` in brackets is not seen."""
        for name in ('__main__.py', '__init__.py', 'pins.py'):
            text = (HERE / 'bench' / name).read_text(encoding='utf-8')
            ast.parse(text, feature_version=(3, 8))
            self.assertEqual(only_since_312(text), [], name)
        for text, lines in (("f'{a['b']}'", [1]), ("f'{f'{a}'}'", [1]), ("f'{\"\\n\".join(a)}'", [1]), ("x = 1\nf'{a[\n0]}'", [2]),
                            ("f'{a[\"b\"]}' + f\"{f'{c}'}\" + '\\n'", []), ("f\"\"\"{a['b']\n}\"\"\"", [])):
            self.assertEqual(only_since_312(text), lines, text)
        first = (HERE / 'bench/__init__.py').read_text(encoding='utf-8').partition('_pins.ready()')[0]
        names = {a.name for n in ast.parse(first).body if isinstance(n, ast.Import) for a in n.names}
        self.assertFalse(names - sys.stdlib_module_names | names & {'tomllib', 'zoneinfo', 'graphlib'})

    def test_any_other_fault_of_an_import_is_shown_whole(self):
        code, _, err = child(TYPED.format("sys.modules['bench.closed'] = None", []))
        self.assertEqual(code, 1)
        self.assertIn('Traceback', err)

    def test_a_folder_that_a_package_left_behind_is_not_the_package(self):
        with tempfile.TemporaryDirectory() as t, mock.patch.object(sys, 'path', [t, *sys.path]):
            Path(t, 'left_behind').mkdir()
            self.assertFalse(P.there('left_behind'))
            self.assertFalse(P.there('never_was_here'))
            self.assertTrue(P.there('numpy'))
            with mock.patch.dict(sys.modules, given=mock.Mock(__spec__=None)):       # loaded, and nobody says from where
                self.assertTrue(P.there('given'))

    def test_what_is_here_is_told_by_its_version(self):
        self.assertEqual(P.here('numpy', 'numpy'), metadata.version('numpy'))
        self.assertIsNone(P.here('never_was_here', 'numpy'))
        self.assertEqual(P.here('numpy', 'a package that has not brought it'), 'another package')

    def test_what_only_some_programs_want_and_another_version_stop_nothing(self):
        code, _, err = child(IMPORTED.format("sys.modules['rawpy'] = None; from importlib import metadata; metadata.version = lambda p: '0.1'"))
        self.assertEqual((code, err), (0, ''))

    def test_the_check_loads_nothing_heavy(self):
        code, out, err = child("import sys; sys.path.insert(0, 'scripts/bench'); import pins; pins.ready(); "
                               "print([n for n in [*pins.listed()[1], 'importlib.metadata'] if n in sys.modules])")
        self.assertEqual((code, out.strip()), (0, '[]'), err)


class ThePage(unittest.TestCase):
    def said(self, words):
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as t, mock.patch.dict(os.environ, BENCH_STORE=t), contextlib.redirect_stdout(out):
            bench.help(words)
        return out.getvalue()

    def test_plain_words_open_it(self):
        for words in ('python', 'install', 'numpy', 'requirements', 'what do I need', 'What do I need?', 'cv2', 'opencv-python', 'Pillow', 'set up', 'setup', 'which versions',
                      'imagecodecs'):
            self.assertTrue(self.said(words).startswith('WHAT TO INSTALL FOR THE BENCH'), words)
        for words in ('how do I set up the bench', 'no module named cv2', 'how do I install opencv', 'which version of python', 'pip install the packages'):
            self.assertRegex(self.said(words), r'to ".*":\s+python \(a page\)', words)

    def test_it_says_what_is_here(self):
        has = {'numpy': '1.0', 'cv2': None, 'PIL': 'another package'}
        with mock.patch.object(P, 'here', lambda name, package: has.get(name, (P.listed()[1] | P.listed()[2])[name][1])):
            text = self.said('python')
        for package, state in (('numpy', 'here: 1.0'), ('opencv-python', 'not here'), ('pillow', 'here: another package'), ('scipy', 'here'),
                               ('playwright', 'here')):
            self.assertRegex(text, rf'(?m)^    {package} +[\d.]+ +{state}$')
        self.assertIn(f'-m pip install -r {P.TYPED}\n', text)
        self.assertTrue((ROOT / P.TYPED).samefile(P.FILE))
        oldest, newest, tried = P.listed()[0]
        self.assertIn('  Python {}.{} to {}.{}; the tests ran on {}. Here: {}'.format(*oldest, *newest, tried, sys.version.split()[0]), text)
        self.assertIn(f'{P.start(tried)} scripts/bench starts one that fits', ' '.join(text.split()))

    def test_it_says_which_of_them_a_start_loads(self):
        """The bench asks for three more than it loads. The page names these three, and why."""
        needs = P.listed()[1]
        code, out, err = child(f"import sys; sys.path.insert(0, 'scripts'); import bench; print(*[n for n in {list(needs)} if n not in sys.modules])")
        self.assertEqual(code, 0, err)
        late = [needs[n][0] for n in out.split()]
        text = ' '.join(self.said('python').split())
        self.assertIn(f'Why a start asks for all seven: every start loads four of them. {", ".join(late[:-1])} and {late[-1]} are loaded only by some calls', text)
        self.assertEqual((len(needs), len(late)), (7, 3))

    def test_the_first_screen_is_still_one_screen(self):
        for env in ({'BENCH_PROGRAM': '', 'BENCH_STORE': ''}, {'BENCH_PROGRAM': 'a program', 'BENCH_STORE': 'a folder'}):
            code, out, err = child(TYPED.format('pass', []), **env)
            self.assertEqual((code, err), (0, ''))
            self.assertLessEqual(len(out.splitlines()), 45)
            self.assertIn('python (what to install)', ' '.join(out.split()))


if __name__ == '__main__':
    unittest.main()

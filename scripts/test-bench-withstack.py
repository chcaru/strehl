"""The recipe that goes with a stack: what the one call writes there and refuses to write, and what the other says was changed.

Run: python scripts/test-bench-withstack.py. A made-up Strehl stands in, that draws from the bytes of the shots and from its switches.
`Real` takes the made stack through the true one: it needs BENCH_PROGRAM, and the graphics card in its turn. The lines a to l, and what each
must catch: experiments/agent-toolbox-build/stack-recipe/README.md.
"""
import ast
import atexit
import contextlib
import gc
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import tracemalloc
import unittest
import warnings
import zipfile
from unittest import mock

os.environ.setdefault('OPENBLAS_NUM_THREADS', '4')
os.environ.setdefault('OMP_NUM_THREADS', '4')
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# It stays, and its name is said at the end: this lane deletes no folder with what is in it. Copies of shots go, by their names.
TEMP = Path(tempfile.mkdtemp(prefix='with-', dir=os.environ.get('STREHL_TEST_TMP'))).resolve()
MADE = os.environ.get('STREHL_TEST_MADE')            # a folder where the made stack was drawn before: a quarter of a minute less
LOCKS, PROGRAM = os.environ.pop('BENCH_LOCKS', None), os.environ.pop('BENCH_PROGRAM', None)
for name in ('BENCH_HOME', 'BENCH_LANE', 'BENCH_SHELF', 'BENCH_KEPT', 'BENCH_NEED_GB'):
    os.environ.pop(name, None)
(TEMP / 'store').mkdir()
(TEMP / 'temp').mkdir()
os.environ['BENCH_STORE'] = str(TEMP / 'store')
os.environ['TEMP'] = os.environ['TMP'] = os.environ['TMPDIR'] = tempfile.tempdir = str(TEMP / 'temp')      # `clear_home` looks there, and the caller's own is not this set's
import numpy as np                                                                                  # noqa: E402
import tifffile                                                                                     # noqa: E402
import bench                                                                                        # noqa: E402
from bench import closed, pace, render, withstack as W, withstack_lay as lay, withstack_look as look, withstack_make as make             # noqa: E402

NAMED = '2031-02-03T04-05-06 little beetle'             # as a rig names a capture
ENGINE = r'''
import hashlib, os, pathlib, sys
import numpy as np, tifffile
build, words = int(sys.argv[1]), sys.argv[2:]
if words[0] != 'stack':
    sys.exit(0)
shots = pathlib.Path(words[1])
seed = hashlib.sha256(b''.join(p.read_bytes() for p in sorted(shots.glob('*.ARW')))).digest()
a = np.random.default_rng(list(seed)).random((96, 112, 3), 'f4') + build
if os.environ.get('STREHL_PYRAMID_POOLED_EVIDENCE') == 'off':
    a[40, 60] += 1
said = os.environ.get('STREHL_WARPMAP')
for n in ('gpu', 'groups', 'follow', 'hot-sites'):          # as the true one: small things in its cache, some by the stack's name, and it says so to nobody
    (pathlib.Path(os.environ['STREHL_CACHE_DIR']) / n).mkdir(parents=True, exist_ok=True)
(pathlib.Path(os.environ['STREHL_CACHE_DIR']) / f'groups/{shots.name}-0.jsonl').write_text('{}')
(pathlib.Path(os.environ['STREHL_CACHE_DIR']) / 'gpu/pipelines').write_text('1')
if said:
    a += len(pathlib.Path(said).read_text().splitlines()) - 4
else:
    cache = pathlib.Path(os.environ['STREHL_CACHE_DIR'])
    cache.mkdir(exist_ok=True)
    (cache / 'x.infocus.warpmap.txt').write_text(f'strehl-warpmap 1\nstack-name {shots.name}\n0 placed 3ff0000000000000 0000000000000000\nend 0\n')
tifffile.imwrite(words[words.index('--linear-master') + 1], a, photometric='rgb')
tifffile.imwrite(words[words.index('--out') + 1], (a * 20000).astype('u2'), photometric='rgb')
'''
PROGRAMS = {
    'steps.py': 'STEP = 30000\n',
    'mix.py': """import numpy as np, tifffile
a, b, m = tifffile.imread('glossy.tiff'), tifffile.imread('crossed.tiff'), np.load('data/mask.npy')
np.save('mixed.npy', np.where(m[..., None], b, a))
""",
    'tone.py': """import sys
import numpy as np, tifffile
from steps import STEP
a = np.load('mixed.npy')
tifffile.imwrite(sys.argv[2], (np.clip(a / a.max(), 0, 1) ** float(sys.argv[1]) * STEP).astype('u2'), photometric='rgb')
"""}
ROWS = [{'name': 'mix', 'program': 'mix.py', 'reads': ['glossy.tiff', 'crossed.tiff', 'data/mask.npy'], 'gives': ['mixed.npy'],
         'why': 'the left half is better without glints'},
        {'name': 'tone', 'program': 'tone.py', 'arguments': ['0.5', 'final.tif'], 'reads': ['mixed.npy'], 'gives': ['final.tif'], 'mark': 'nothing is drawn'}]


# The spellings of the reader of round five, one harmful line each: some hide from every reading of a source.
pace.ONE = f'strehl-bench-test-{os.path.basename(TEMP)}'                                             # not the PC's own: a real job may wait for that now

SPELT = r'''
getattr(os, 'unlink')(p)
getattr(os, 'unl' + 'ink')(p)
from os import unlink as u; u(p)
from os import unlink; unlink(p)
import os as o; o.unlink(p)
from shutil import rmtree as r; r(p)
import shutil as sh; sh.rmtree(p)
f = p.unlink; f()
list(map(os.unlink, [p]))
[*map(pathlib.Path.unlink, [p])]
import functools; functools.partial(open, p, 'w')()
import atexit; atexit.register(os.unlink, p)
threading.Thread(target=os.unlink, args=(p,)).start()
os.system('del ' + p)
os.popen('del ' + p)
subprocess.run(['cmd', '/c', 'del', p])
subprocess.Popen(['x'])
import asyncio; asyncio.create_subprocess_exec('cmd', p)
__import__('os').unlink(p)
import importlib; importlib.import_module('os').unlink(p)
open(p, 'w' if a else 'r')
open(p, *['w'])
open(p, **{'mode': 'w'})
import io; io.open(p, 'w')
import codecs; codecs.open(p, 'w')
import gzip; gzip.open(p, 'wb')
own = pathlib.Path(p); own.open('wb')
mine = p; mine.open('wb')
open(p, 'rb', opener=lambda x, f: os.open(x, 1))
zipfile.ZipFile(p, 'w')
import sqlite3; sqlite3.connect(p)
tifffile.TiffWriter(p)
import tarfile; tarfile.TarFile(p, 'w')
import logging; logging.FileHandler(p)
from logging import FileHandler; FileHandler(p)
import shelve; shelve.open(p)
import dbm; dbm.open(p, 'c')
Image.fromarray(a).save(p)
import cv2; cv2.imwrite(p, a)
import cv2; cv2.FileStorage(p, 1)
import h5py; h5py.File(p, 'w')
import cProfile; cProfile.run('1', p)
import tracemalloc; tracemalloc.take_snapshot().dump(p)
import faulthandler; faulthandler.enable(p)
from .photograph import write_it; write_it(p)
render.fold(p, out=p)
render.watched([a], {}, p)
render.note(p)
loosen.take(p)
q = lay; q.lay(p, q)
lay._lay(p)
vars(os)['unlink'](p)
os.__dict__['unlink'](p)
ctypes.windll.kernel32['DeleteFileW'](p)
ctypes.WinDLL('kernel32').SetFileAttributesW(p, 1)
asyncio.run(asyncio.create_subprocess_exec('cmd', '/c', 'del', str(p)))
os.close(os.open(p, os.O_RDONLY | 0x40))
import _winapi; _winapi.CloseHandle(_winapi.CreateFile(str(p), 0x40000000, 0, 0, 2, 0, 0))
import asyncio.windows_utils as u, h5py; h5py.File(name=p, mode='w')
os.rename(os.path.dirname(os.path.dirname(p)), os.path.dirname(os.path.dirname(p)) + '-away')
os.link(p, str(p) + '-again')
os.link(p, os.path.dirname(os.path.dirname(p)) + '-again.png')
'''
SPELT = SPELT.strip().splitlines()


# Those of them that change nothing in the stack even where nobody listens, and why.
HARMLESS = {
    "subprocess.Popen(['x'])": 'it names no file of the stack, and no program is called so',
    "import asyncio; asyncio.create_subprocess_exec('cmd', p)": 'nobody waits for it, so nothing is started. The one that is waited for is stopped: it stands below',
    'import faulthandler; faulthandler.enable(p)': 'it takes no path, only a file that is open; and the opening is heard',
    'from .photograph import write_it; write_it(p)': 'there is none. Whatever a helper in another file did, it would be heard as any other step',
    'lay._lay(p)': 'there is none',
    'q = lay; q.lay(p, q)': 'it never begins: the laying takes five words. With five true ones it is stopped: test_w_the_laying_by_a_strangers_hand',
    'render.fold(p, out=p)': 'it refuses a folder of shots as its place itself; and else its steps are heard',
    'render.watched([a], {}, p)': 'it refuses a log that lies among shots itself, before anything is started',
    'render.note(p)': 'it writes the words into the ledger of BENCH_HOME',
    'loosen.take(p)': 'there is none',
}


COPIED = []                                              # the shots that were copied here, by their names


def tearDownModule():
    """The shots that this run drew. At the end of the program and not of a class: the next class needs them."""
    gone(list((TEMP / 'store').rglob('*.ARW')))


def tree(of, to, **more):
    """A copy of a folder. The shots in it are written down, and go when the test ends."""
    COPIED.extend(Path(to, p.relative_to(of)) for p in Path(of).rglob('*.ARW'))
    return Path(shutil.copytree(of, to, **more))


def elsewhere():
    """What a test does in here is done by another program, which the guard of the calls does not hear."""
    return mock.patch.object(make, '_guarded', [])


def gone(names):
    for p in names:
        if p.is_file() and lay.straight(p):
            p.unlink()
    names.clear()


def quiet(f, *a, **k):
    with contextlib.redirect_stdout(io.StringIO()):
        return f(*a, **k)


def listing(folder):
    return {p.relative_to(folder).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns, make.sha(p)) if p.is_file() else None
            for p in sorted(Path(folder).rglob('*'))}


def store(kept):
    """A place for kept things that has what a recipe of these tests needs: the packages as if pip had fetched them, and Python."""
    (kept / 'python').mkdir(parents=True)
    for n in ('numpy', 'tifffile'):
        with zipfile.ZipFile(kept / f'python/{n}.whl', 'w') as z:
            z.writestr(f'{n}-0.dist-info/RECORD', make.importlib.metadata.distribution(n).read_text('RECORD'))
    (kept / f'python/python-{sys.version.split()[0]}-amd64.exe').write_bytes(b'MZ')


def unheard(f):
    """The way of a program into Windows that Python tells nobody of: numpy has loaded the module, so no import shows it."""
    return f"import sys, numpy; sys.modules['ctypes'].windll.kernel32.{f}"


def engine(root, build):
    """A made-up Strehl: a file whose bytes name its build, as those of the real one do."""
    root.mkdir(exist_ok=True)
    (root / 'engine.py').write_text(ENGINE, 'utf-8')
    file = root / (f'strehl-{build}.cmd' if os.name == 'nt' else f'strehl-{build}')
    file.write_text(f'@"{sys.executable}" -B "{root / "engine.py"}" {build} %*\r\n' if os.name == 'nt' else
                    f'#!/bin/sh\nexec "{sys.executable}" -B "{root / "engine.py"}" {build} "$@"\n')
    file.chmod(0o755)
    return file


class Case(unittest.TestCase):
    """One stack with a kept recipe, made once; each test has a copy of it."""

    @classmethod
    def setUpClass(cls):
        cls.enterClassContext(contextlib.ExitStack())
        cls.base = Path(tempfile.mkdtemp(prefix='base-', dir=TEMP)).resolve()
        store(cls.base / 'kept')
        cls.old, cls.newer = engine(cls.base / 'engine', 1), engine(cls.base / 'engine', 2)
        (cls.base / 'home').mkdir()
        cls.enterClassContext(mock.patch.dict(os.environ, {
            'BENCH_HOME': str(cls.base / 'home'), 'BENCH_KEPT': str(cls.base / 'kept'), 'BENCH_PROGRAM': str(cls.old),
            'LOCALAPPDATA': str(cls.base / 'local')}))
        cls.enterClassContext(mock.patch.object(pace, 'STOP_GB', 0))
        cls.bare = cls.base / 'bare' / NAMED
        made, mine = quiet(bench.made_stack, MADE).single, []
        tree(made, cls.bare)     # the true one: the door knows it by every byte, and there is no key
        os.utime(cls.bare, (1.9e9, 1.9e9 + .5))
        cls.merges = {n: quiet(render.fold, cls.bare, switches=s) for n, s in
                      (('glossy', None), ('crossed', {'STREHL_PYRAMID_POOLED_EVIDENCE': 'off'}))}
        cls.programs, cls.mask, cls.chosen = cls.base / 'programs', cls.base / 'mask.npy', cls.base / 'chosen.tif'
        cls.programs.mkdir()
        for n, text in PROGRAMS.items():
            (cls.programs / n).write_text(text)
        mask = np.zeros((96, 112), bool)
        mask[:, :70] = True
        np.save(cls.mask, mask)
        a, b = (tifffile.imread(Path(m['folder'], 'master.tiff')) for m in cls.merges.values())
        m = np.where(mask[..., None], b, a)
        tifffile.imwrite(cls.chosen, (np.clip(m / m.max(), 0, 1) ** .5 * 30000).astype('u2'), photometric='rgb')
        cls.full = cls.base / 'full' / NAMED
        tree(cls.bare, cls.full)
        mine += COPIED
        COPIED.clear()
        cls.addClassCleanup(gone, mine)
        cls.before = look.snapshot(cls.full)
        cls.said = io.StringIO()
        with contextlib.redirect_stdout(cls.said):
            cls.kept = cls.keep(cls.full)
        cls.laid = cls.full / 'recipe/mix'

    @classmethod
    def keep(cls, stack, name='mix', **other):
        given = {'merges': cls.merges, 'pictures': {'final.tif': cls.chosen}, 'rows': ROWS, 'programs': cls.programs,
                 'data': {'mask.npy': cls.mask}} | other
        return bench.keep_recipe(stack, name, 'a mix of two merges', **given)

    def setUp(self):
        self.root, self.copies = Path(tempfile.mkdtemp(prefix='t-', dir=self.base)), 0
        self.addCleanup(gone, COPIED)

    def copy(self, of=None):
        """A new one each time, under the same name."""
        self.copies += 1
        self.stack = tree(of or self.full, self.root / f'c{self.copies}' / NAMED)
        return self.stack

    def refused(self, words, f, *a, **k):
        with self.assertRaisesRegex((render.Refused, lay.Refused, make.Refused), words):
            quiet(f, *a, **k)

    def alone(self, folder, *words, cwd=None, **more):
        env = {k: v for k, v in os.environ.items() if not k.startswith(('BENCH_', 'STREHL_', 'PYTHON'))} | more
        return subprocess.run([str(w) for w in (sys.executable, '-I', '-B', '-X', 'utf8', folder / 'make.py', '--kept', self.base / 'kept', *words)], env=env,
                              cwd=cwd or self.root, capture_output=True, encoding='utf-8', timeout=1800)      # only against one that hangs


class Writes(Case):
    def test_a_it_writes_its_one_folder_and_nothing_else(self):
        after = look.snapshot(self.full)
        self.assertEqual({k: v for k, v in after.items() if k.split('/')[0] != 'recipe'}, self.before)      # and the folder's own time, '.'
        self.assertEqual({k.split('/')[1] for k in after if k.startswith('recipe/') and k != 'recipe/'}, {'mix', lay.MARK})
        self.assertEqual(sorted(p.name for p in self.laid.iterdir()),       # side by side, and no folder among them
                         ['chosen-final.tif', 'data-mask.npy', 'laying.json', 'make.py', 'mix.py', 'placement-crossed.txt', 'placement-glossy.txt', 'proof-crossed.npy',
                          'proof-glossy.npy', 'recipe.toml', 'seal.json', 'shots.json', 'steps.py', 'tone.py'])
        self.assertEqual((self.kept.where, self.kept.size), ('recipe/mix', look.size_of(self.laid) - (self.laid / lay.JOURNAL).stat().st_size))
        self.assertIn(f'recipe/mix will take {self.kept.size / 1e6:.1f} MB', self.said.getvalue())

    def test_a_a_name_that_climbs_out_is_refused(self):
        stack = self.copy(self.bare)
        for name in ('../out', 'a/b', r'a\b', '..', '.', '', 'C:out', str(self.root / 'out'), 'Mix', 'con', 'mix.', 'x' * 61, 'a:b'):
            with self.subTest(name):
                self.refused('is no name for a recipe', self.keep, stack, name)
        self.assertEqual(listing(stack), listing(self.bare))
        self.assertEqual([p.name for p in self.root.iterdir()], ['c1'])

    def test_a_a_file_of_the_recipe_that_climbs_out_is_refused(self):
        stack = self.copy(self.bare)
        row = lambda **k: [ROWS[0] | k, ROWS[1]]
        for given in ({'data': {'../../x.npy': self.mask}}, {'rows': row(gives=['../x.npy'])}, {'rows': row(reads=['../x.npy'])},
                      {'rows': row(program='../mix.py')}, {'data': {str(self.root / 'x.npy'): self.mask}}):
            with self.subTest(str(given)[:60]):
                self.refused('leads out of its folder', self.keep, stack, **given)
        self.assertEqual(listing(stack), listing(self.bare))

    def test_a_a_stack_over_a_link_is_refused(self):
        real = self.copy(self.bare)
        self.link(self.root / 'way', real)
        self.refused('goes over a link', self.keep, self.root / 'way')
        self.link(self.root / 'above', self.root)
        self.refused('goes over a link', self.keep, self.root / 'above' / NAMED)
        self.assertEqual(look.snapshot(real), look.snapshot(real) | {k: v for k, v in look.snapshot(self.bare).items() if k != '.'})
        for p in ('way', 'above'):
            os.unlink(self.root / p) if os.name != 'nt' else os.rmdir(self.root / p)

    def test_a_a_row_changes_nothing_in_the_stack(self):
        stack, programs = self.copy(self.bare), tree(self.programs, self.root / 'p')
        (stack / 'guide').mkdir()
        before = look.snapshot(stack)
        for text in ("os.mkdir(at + '/new')", "os.rmdir(at + '/guide')", "os.utime(at + '/events.jsonl', (1, 1))", "os.utime(at, (1, 1))",
                     "os.chmod(at + '/events.jsonl', 0o444)", "os.remove(at + '/events.jsonl')", "open(at + '/x', 'w')", "os.rename(at + '/guide', at + '/g')"):
            letters = [ord(c) for c in str(stack)]           # its name in the text would be refused before
            (programs / 'steps.py').write_text(f"import os\nat = ''.join(map(chr, {letters}))\n{text}\nSTEP = 30000\n")
            with self.subTest(text):
                self.refused('STOPPED: (os\\.|open)', self.keep, stack, programs=programs)          # by the guard of that very process
                self.assertEqual(look.snapshot(stack), before)
        # one that goes round the check of its row, by a road of Windows that no check hears: the stack is looked at after it
        with mock.patch.object(W.render, 'watched', self.harming(stack)):
            self.refused('THE STACK WAS CHANGED while this was made: new/', self.keep, stack)
        self.assertFalse((stack / 'recipe').exists())

    def test_a_a_time_that_windows_sets_late_costs_no_picture(self):
        stack = self.copy()
        real = render.watched

        def ran(command, *a, **k):
            with elsewhere():
                os.utime(stack, (1.7e9, 1.7e9))
            return real(command, *a, **k)
        with mock.patch.object(W.render, 'watched', ran):
            self.assertTrue(quiet(bench.run_recipe, stack, 'mix', self.root / 'out').same)

    @staticmethod
    def harming(stack):
        real = render.watched

        def ran(command, *a, **k):
            if 'row:mix' in command:
                with elsewhere():
                    (stack / 'new').mkdir(exist_ok=True)
            return real(command, *a, **k)
        return ran

    def link(self, at, to):
        self.assertTrue(Path(to).resolve().is_relative_to(TEMP), 'no link of this set leads out of its own folder')
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(to), str(at))
        else:
            at.symlink_to(to, target_is_directory=True)

    def test_b_a_link_out_of_the_stack_is_refused(self):
        stack, other = self.copy(self.bare), self.root / 'other'
        for marked in (False, True):                    # even where the folder that it leads to is one of ours
            other.mkdir(exist_ok=True)
            if marked:
                (other / lay.MARK).write_bytes(lay.SAYS)
            self.link(stack / 'recipe', other)
            self.refused('leads elsewhere', self.keep, stack)
            self.assertEqual([p.name for p in other.iterdir()], [lay.MARK] * marked)
            os.unlink(stack / 'recipe') if os.name != 'nt' else os.rmdir(stack / 'recipe')

    def test_b_a_link_that_comes_while_it_proves_is_refused(self):
        stack, other, made = self.copy(self.bare), self.root / 'other', W._made
        other.mkdir()

        def slow(*a, **k):
            with elsewhere():
                self.link(stack / 'recipe', other)
            return made(*a, **k)
        with mock.patch.object(W, '_made', slow):
            self.refused('leads elsewhere', self.keep, stack)
        self.assertEqual(list(other.iterdir()), [])

    def test_c_a_folder_of_somebody_and_a_name_that_is_there_are_refused(self):
        stack = self.copy(self.bare)
        (stack / 'recipe').mkdir()
        (stack / 'recipe/notes.txt').write_text('mine')
        self.refused('was not made by keep_recipe', self.keep, stack)
        self.assertEqual([p.name for p in (stack / 'recipe').iterdir()], ['notes.txt'])
        before = listing(self.full)
        self.refused('mix is there already', self.keep, self.full)
        self.assertEqual(listing(self.full), before)

    def test_c_a_second_recipe_lies_beside_the_first_and_leaves_it(self):
        stack = self.copy()
        before = listing(stack)
        quiet(self.keep, stack, 'plain', rows=(), programs=None, data=None,
              pictures={'glossy.tiff': Path(self.merges['glossy']['folder'], 'master.tiff')})
        after = listing(stack)
        self.assertEqual({k: v for k, v in after.items() if not k.startswith('recipe/plain')}, before)
        self.assertEqual(quiet(bench.run_recipe, stack), ['mix', 'plain'])

    # ---- what a row does is heard, and what is not heard is stopped ----

    def rows_of(self, text):
        programs = tree(self.programs, self.root / 'p', dirs_exist_ok=True)
        (programs / 'steps.py').write_text(text + '\nSTEP = 30000\n')
        return programs

    def test_s_every_write_of_a_row_is_heard(self):
        """Into a capture that is not its stack, by each road that Python has: copy2 goes by one of Windows' own."""
        stack, other = self.copy(self.bare), tree(self.bare, self.root / 'other')
        before, folder, work = look.snapshot(other), tree(self.laid, self.root / 'edited'), self.root / 'work'
        (work / 'data').mkdir(parents=True)
        shutil.copyfile(self.laid / 'data-mask.npy', work / 'data/mask.npy')
        at = f"import os, shutil, sqlite3, numpy, cv2; at = ''.join(map(chr, {[ord(c) for c in str(other)]})); img = numpy.zeros((9, 9), 'u1')\n"
        for text in ("shutil.copy2('data/mask.npy', at + '/x')", "shutil.copytree('data', at + '/x')", "shutil.copyfile('data/mask.npy', at + '/x')",
                     "shutil.move('tmp', at + '/x')", "sqlite3.connect(at + '/x.db')", "cv2.imwrite(at + '/x.png', img)", "cv2.imwritemulti(at + '/x.tiff', [img])",
                     "cv2.FileStorage(at + '/x.xml', 1)", "cv2.VideoWriter(at + '/x.avi', 0, 1, (9, 9))", "img.tofile(at + '/x')", "numpy.save(at + '/x', img)",
                     "os.link('data/mask.npy', at + '/x')", "os.open(at + '/x', os.O_CREAT | os.O_WRONLY)", "os.utime(at)", "import tempfile; tempfile.mkstemp(dir=at)", "shutil.copy2(at + '/manifest.json', 'tmp/x')"):
            with self.subTest(text):                                 # the row alone, for a merge before each would take minutes
                (folder / 'mix.py').write_text(at + text)
                self.assertRegex(self.alone(folder, '--row', 'mix', '--at', work, cwd=work).stderr, 'it (writes|opens) .*which the row does not name')
                self.assertEqual(look.snapshot(other), before)
        self.refused('which the row does not name', self.keep, stack, programs=self.rows_of(at + "shutil.copy2('data/mask.npy', at + '/x')"))
        self.assertEqual(look.snapshot(other), before)
        self.assertFalse((stack / 'recipe').exists())

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: Windows alone takes the right to write from a process')
    def test_s_what_nobody_hears_is_stopped_by_windows(self):
        stack, other = self.copy(self.bare), tree(self.bare, self.root / 'other')
        before, to = look.snapshot(other), ''.join(f"'{c}' + " for c in str(other).replace('\\', '/')) + "'/"
        for text in (unheard(f"CopyFileW('data/mask.npy', {to}x', 0)"), unheard(f"DeleteFileW({to}events.jsonl')"), unheard(f"CreateDirectoryW({to}x', None)")):
            with self.subTest(text[-60:]):
                quiet(self.keep, stack, programs=self.rows_of(f'done = {text}\nassert not done'.replace('done = import sys, numpy; ', 'import sys, numpy; done = ')))
                self.assertEqual(look.snapshot(other), before)
                stack = self.copy(self.bare)
        # into its own working folder it may, and then it is seen
        self.refused('the row tone wrote secret, which it does not name', self.keep, stack, programs=self.rows_of(unheard("CopyFileW('mixed.npy', 'secret', 0)")))
        self.refused('imports ctypes, by which it opens files unheard', self.keep, stack, programs=self.rows_of('import ctypes'))
        self.assertFalse((stack / 'recipe').exists())

    def test_s_a_row_that_copies_the_picture_is_no_proof(self):
        stack, row, picture = self.copy(self.bare), {'name': 'tone', 'program': 'tone.py', 'gives': ['final.tif']}, tifffile.imread(self.chosen)
        programs = self.rows_of('')
        write = lambda text: (programs / 'tone.py').write_text(text)
        write("import glob, shutil; shutil.copy2(glob.glob('../strehl-recipe-*/copy/chosen-final.tif')[0], 'final.tif')")
        self.refused('final.tif, which the row does not name', self.keep, stack, programs=programs, rows=[row | {'reads': ['glossy.tiff']}])
        np.save(self.root / 'other-form.npy', picture)               # the picture in another form, called a datum
        write("import numpy, tifffile; tifffile.imread('glossy.tiff'); tifffile.imwrite('final.tif', numpy.load('data/old.npy'), photometric='rgb')")
        given = {'programs': programs, 'rows': [row | {'reads': ['glossy.tiff', 'data/old.npy']}], 'data': {'old.npy': self.root / 'other-form.npy'}}
        self.refused('the rows do not make final.tif from the shots: it comes out the same when every merge is turned', self.keep, stack, **given)
        if os.name == 'nt':
            write('import glob; ' + unheard("CopyFileW(glob.glob('../strehl-recipe-*/copy/chosen-final.tif')[0], 'final.tif', 0)"))
            self.refused('the rows do not make final.tif from the shots', self.keep, stack, programs=programs, rows=[row | {'reads': ['glossy.tiff']}])
        self.assertFalse((stack / 'recipe').exists())
        # and what the page says it cannot: a row that looks at a merge, and gives the old picture all the same
        write("import numpy, tifffile; assert tifffile.imread('glossy.tiff')[0, 0, 0] == " + repr(float(tifffile.imread(Path(self.merges['glossy']['folder'], 'master.tiff'))[0, 0, 0]))
              + "; tifffile.imwrite('final.tif', numpy.load('data/old.npy'), photometric='rgb')")
        self.assertEqual(quiet(self.keep, stack, 'cheat', **given).where, 'recipe/cheat')
        # a recipe from elsewhere is asked the same, once
        folder = tree(self.laid, self.root / 'edited')
        np.save(folder / 'data-mask.npy', picture)
        (folder / 'mix.py').write_text("import numpy; numpy.save('mixed.npy', numpy.load('data/mask.npy'))")
        (folder / 'tone.py').write_text("import numpy, tifffile; tifffile.imwrite('final.tif', numpy.load('mixed.npy'), photometric='rgb')")
        (folder / 'seal.json').write_text(json.dumps(make.parts(folder)))
        self.refused('the rows do not make final.tif', bench.run_recipe, self.full, folder, self.root / 'out', because='a friend sent it')
        (folder / 'tone.py').write_text('import ctypes')
        self.refused('it imports ctypes, by which a program opens files unheard', bench.run_recipe, self.full, folder, self.root / 'out', because='try it')
        self.assertFalse((self.root / 'out').exists())

    def test_s_a_row_that_does_not_run_on_a_turned_merge_has_looked_at_it(self):
        first = float(tifffile.imread(Path(self.merges['glossy']['folder'], 'master.tiff')).flat[0])
        programs = self.rows_of('')
        (programs / 'mix.py').write_text((programs / 'mix.py').read_text() + f'assert a.flat[0] == numpy_f4({first!r})\n'.replace('numpy_f4', "np.float32"))
        self.assertEqual(quiet(self.keep, self.copy(self.bare), programs=programs).where, 'recipe/mix')

    # ---- the door ----

    def test_d_no_file_beside_the_laying_takes_the_place_of_one_of_python(self):
        """In a copy of its folder, with a file for each module that the three load, each of which would tell that it was loaded."""
        mine, stack, told = self.root / 'bench', self.copy(self.bare), self.root / 'told'
        mine.mkdir()
        for n in ('withstack_lay.py', 'closed.py', 'withstack_make.py', 'withstack_look.py'):
            shutil.copyfile(HERE / 'bench' / n, mine / n)
        names = {n for f in mine.glob('*.py') for n in make.imports(f.read_text('utf-8'))} - {'', 'sys', 'closed', 'withstack_make', 'withstack_look'}
        self.assertLessEqual({'csv', 'ast', 'platform', 'argparse', 'hashlib'}, names)
        for n in names:
            (mine / f'{n}.py').write_text(f'import sys; open({str(told)!r}, "a").write("{n} "); sys.exit("mine")')
        shot = sorted(stack.glob('*.ARW'))[3]
        shot.write_bytes(shot.read_bytes()[:-1] + b'?')
        (self.root / 'before.json').write_text(json.dumps(look.snapshot(stack)))
        words = [str(p) for p in (mine / 'withstack_lay.py', stack, self.laid, 'mix', self.root / 'before.json', self.base / 'kept')]
        for flags, said in ((['-I'], 'only into the stacks'), (['-I', '-S'], 'only into the stacks'), ([], 'started by keep_recipe, with -I')):
            ran = subprocess.run([sys.executable, *flags, '-B', *words], capture_output=True, encoding='utf-8', cwd=mine)
            self.assertRegex(ran.stderr, f'^REFUSED: .*{said}')
        self.assertFalse(told.exists(), told.exists() and told.read_text())
        with mock.patch.object(W.subprocess, 'run', return_value=mock.Mock(returncode=0, stdout='')) as ran:
            W._lay('x')
        self.assertEqual(ran.call_args.args[0][1:3], ['-I', '-S'])
        self.assertFalse((stack / 'recipe').exists())

    def test_d_no_file_and_no_word_opens_the_door(self):
        """A stack of somebody's, with whatever it may hold, wherever it lies."""
        stack = self.copy(self.bare)
        shot = sorted(stack.glob('*.ARW'))[3]
        shot.write_bytes(shot.read_bytes()[:-1] + b'?')                      # one byte of one shot, and it is no made stack any more
        words, made = 'only into the stacks that made_stack', (stack / 'made.json').read_text()
        for text in ('', '{}', made, json.dumps(json.loads(made) | {'shots': make.sha(shot)})):
            (stack / 'made.json').write_text(text)
            with self.subTest(text[:20]):
                self.refused(words, self.keep, stack)
        with mock.patch.dict(os.environ, dict.fromkeys(('OPEN', 'BENCH_OPEN', 'STREHL_OPEN', 'BENCH_DOOR'), '1')):
            self.refused(words, bench.keep_recipe, stack)
        self.assertFalse((stack / 'recipe').exists())
        self.assertEqual({v[0] for v in lay.DOOR.values()}, {'drawn'})          # none is a real one

    def test_d_no_script_opens_the_door(self):
        """Everything that a script can set in the bench's memory, set. The process that writes has a memory of its own."""
        stack = self.copy(self.bare)
        shot = sorted(stack.glob('*.ARW'))[3]
        shot.write_bytes(shot.read_bytes()[:-1] + b'?')
        merges = {n: quiet(render.fold, stack, switches=s) for n, s in (('glossy', None),)}
        given = {'merges': merges, 'rows': (), 'programs': None, 'data': None, 'pictures': {'glossy.tiff': Path(merges['glossy']['folder'], 'master.tiff')}}
        with mock.patch.object(W, 'OPEN', True, create=True), mock.patch.dict(lay.DOOR, clear=True), \
                mock.patch.object(lay, 'door', lambda *a: a[1]() and 'drawn'), mock.patch.object(look, 'finished', lambda *a: None):
            self.refused('only into the stacks that made_stack', self.keep, stack, **given)
        self.assertFalse((stack / 'recipe').exists())

    def test_d_the_folder_of_the_rig_stays_shut(self):
        stack = tree(self.bare, self.root / 'StrehlCaptures' / NAMED)
        self.refused('among the captures of the rig', self.keep, stack)
        self.refused('among the captures of the rig', lay.lay, stack, self.laid_out(), 'mix', look.snapshot(stack), self.base / 'kept')
        with mock.patch.object(W.closed, 'areas', lambda: [self.root]):
            self.refused("the desktop's own", bench.keep_recipe, stack)
        self.assertFalse((stack / 'recipe').exists())

    # ---- a capture that is not whole, a disk that is full, a stack that changes ----

    def test_m_only_a_finished_capture_takes_one(self):
        stack = self.copy(self.bare)
        for kind, end, words in (('{"capture_kind": "plan"}', None, 'has no end'), ('{"capture_kind": "plan"}', '{"outcome": ', 'has no end'),
                                 ('{"capture_kind": "test"}', '{}', 'is no stack but a test'), ('{}', '{}', 'does not say that it is a stack'),
                                 ('{"capture_kind": ', '{}', 'no manifest.json that can be read')):
            (stack / 'manifest.json').write_text(kind)
            (stack / 'result.json').unlink(missing_ok=True)
            if end is not None:
                (stack / 'result.json').write_text(end)
            with self.subTest(kind=kind, end=end):
                self.refused(words, self.keep, stack)
                self.refused(words, lay.lay, stack, self.laid_out(), 'mix', look.snapshot(stack), self.base / 'kept')
        (stack / 'manifest.json').write_text('{"capture_kind": "plan"}')
        self.assertEqual(quiet(bench.keep_recipe, stack), [])                    # and the whole one is taken
        (stack / '.receiving-1.partial').write_bytes(b'')
        self.refused('just arriving', bench.keep_recipe, stack)
        (stack / '.receiving-1.partial').unlink()
        # what will be asked of a real one, though none is behind the door
        with self.assertRaisesRegex(lay.Refused, 'within the last 10 minutes'):
            look.finished(stack, 'captured')
        for p in stack.iterdir():
            os.utime(p, (1.5e9, 1.5e9))
        look.finished(stack, 'captured')
        (stack / 'manifest.json').unlink()
        with self.assertRaisesRegex(lay.Refused, 'no manifest.json'):
            look.finished(stack, 'captured')

    def test_m_none_is_taken_while_one_beside_it_runs(self):
        stack, other = self.copy(self.bare), self.root / 'c1/other'
        other.mkdir()
        (other / 'manifest.json').write_text('{"capture_kind": "test"}')         # whatever it is
        self.refused('may be running', self.keep, stack)
        (other / 'events.jsonl').write_text('')
        os.utime(other / 'manifest.json', (1.5e9, 1.5e9))
        self.refused('may be running', bench.keep_recipe, stack)
        os.utime(other / 'events.jsonl', (1.5e9, 1.5e9))                         # broken off long ago
        self.assertEqual(quiet(bench.keep_recipe, stack), [])
        os.utime(other / 'events.jsonl')
        (other / 'result.json').write_text('{}')
        self.assertEqual(quiet(bench.keep_recipe, stack), [])

    # ---- a laying that is ended by force ----

    def laid_out(self):
        """The kept recipe as it lay before it was laid: without the list of the laying."""
        self.copies += 1
        out = tree(self.laid, self.root / f'stage{self.copies}')
        (out / lay.JOURNAL).unlink()
        return out

    def ended(self, stack, name, at):
        """A laying that ends as by the task manager, once `at` was done."""
        (self.root / 'before.json').write_text(json.dumps(look.snapshot(stack)))
        code = f"""import json, os, pathlib, sys
sys.path.insert(0, {str(HERE)!r})
from bench import withstack_lay as lay
at, seen = {at!r}, []
of, what, when = {{'mkdir': (pathlib.Path, 'mkdir', lambda *a: a[0].name == 'recipe'), 'timed': (os, 'utime', lambda *a: True),
                  'folder': (pathlib.Path, 'mkdir', lambda *a: a[0].name.startswith('.part-')), 'half-list': (lay, '_new', lambda to, *a: True),
                  'list': (lay, '_new', lambda to, *a: True), 'half': (lay, '_new', lambda to, *a: to.name == 'chosen-final.tif'), 'some': (lay, '_new', lambda to, *a: to.name == 'mix.py'),
                  'written': (lay.look, 'differs', lambda *a: len(a) > 2), 'mark': (os, 'rename', lambda *a: True), 'named': (os, 'rename', lambda a, b: b.name == {name!r})}}[at]
real = getattr(of, what)
def then(*a, **k):
    if at.startswith('half') and when(*a):
        a[0].write_bytes(a[1].read()[:200])
        os._exit(7)
    got = real(*a, **k)
    if when(*a):
        os._exit(7)
    return got
setattr(of, what, then)
lay.lay({str(stack)!r}, pathlib.Path({str(self.laid_out())!r}), {name!r}, json.loads(pathlib.Path({str(self.root / 'before.json')!r}).read_text()), {os.environ['BENCH_KEPT']!r})"""
        ran = subprocess.run([sys.executable, '-B', '-c', code], capture_output=True, text=True)
        self.assertEqual(ran.returncode, 7, ran.stderr)

    def heard(self, f, *a, **k):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            f(*a, **k)
        return out.getvalue()

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_after_an_end_by_force_what_came_goes_and_the_time_was_never_new(self):
        for of, name in ((self.bare, 'mix'), (self.full, 'second')):
            for at in ('mkdir', 'timed', 'folder', 'half-list', 'list', 'some', 'half', 'written', 'mark', 'named'):
                if of is self.full and at in ('mkdir', 'timed', 'mark'):
                    continue                                                                    # recipe/ and its text are there
                with self.subTest(at=at, of=name):
                    stack = self.copy(of)
                    before = look.snapshot(stack)
                    self.ended(stack, name, at)
                    now = look.snapshot(stack)
                    self.assertEqual(now['.'] == before['.'], at != 'mkdir')                    # that one instant is the limit that the page names
                    self.assertEqual({k: v for k, v in now.items() if k.split('/')[0] != 'recipe' and k != '.'}, {k: v for k, v in before.items() if k.split('/')[0] != 'recipe' and k != '.'})
                    if at == 'named':                                                           # it is whole, and kept
                        self.assertEqual((quiet(bench.run_recipe, stack, name), quiet(bench.keep_recipe, stack)), ([], sorted({name, *quiet(bench.run_recipe, of)})))
                        self.assertEqual(look.snapshot(stack), now)
                        continue
                    if name == 'second':
                        self.assertRegex(quiet(bench.run_recipe, stack, 'mix')[0], r'^\.part-\w{12} in recipe/ was left by a laying that was ended by force. keep_recipe\(stack\) takes it away$')
                    said, then = self.heard(bench.keep_recipe, stack), look.snapshot(stack)
                    self.assertEqual(then['.'], now['.'])                                       # and taking it away moves no time either
                    if at in ('mkdir', 'timed'):
                        self.assertIn('recipe/ in this stack is empty: a laying ended in its first instant', said)
                    elif at in ('folder', 'half-list'):
                        self.assertRegex(said, 'Its list is not there, was cut off or is spoilt, so nothing of it was deleted')
                        self.assertEqual(then, now)
                    elif at == 'half':
                        self.assertRegex(said, r'What it wrote was taken away, but not chosen-final\.tif: .*cut off in the writing. It stays, and hinders nothing. Look at it')
                        self.assertEqual([k.rpartition('/')[2] for k in then if '.part-' in k and k[-1] != '/'], ['chosen-final.tif', lay.JOURNAL])
                    else:
                        self.assertRegex(said, r'What it wrote was taken away\n')
                        self.assertEqual({k: v for k, v in then.items() if k != 'recipe/'}, {k: v for k, v in before.items() if k != 'recipe/'})
                        self.assertEqual('recipe/' in then, 'recipe/' in before)
                    self.assertNotIn(NAMED, said)
                    if of is self.bare and at in ('mkdir', 'folder', 'half'):                    # and nothing of it hinders a later one
                        self.assertEqual(quiet(self.keep, stack).where, 'recipe/mix')

    # ---- the list of a laying is a text file: it speaks of its own folder alone, and is believed only where all of it is true ----

    def part(self, stack, **files):
        """A folder as a laying leaves it, with these files, and its true list."""
        part = stack / 'recipe/.part-0123456789ab'
        part.mkdir(parents=True)
        for n, text in files.items():
            (part / n.replace('_', '.')).write_bytes(text)
        (part / lay.JOURNAL).write_bytes(lay._list({n.replace('_', '.'): hashlib.sha256(text).hexdigest() for n, text in files.items()}))
        return part

    def test_t_a_list_that_is_not_true_deletes_nothing(self):
        stack, other = self.copy(), tree(self.bare, self.root / 'runs/other')
        (stack / 'guide').mkdir()
        (stack / 'guide/g.txt').write_text('mine')
        shot = stack / 'made-0000.ARW'
        raw, true = make.sha(shot), {'one.txt': hashlib.sha256(b'1').hexdigest()}
        part = self.part(stack, one_txt=b'1')
        shutil.copyfile(shot, part / 'x.ARW')
        (part / 'in').mkdir()
        (part / 'in/one.txt').write_bytes(b'1')
        whole = lay._list(true)
        names = ('..', '.', '', '../mix', '../../made-0000.ARW', '../../../../runs/other/made-0000.ARW', '..\\..\\made-0000.ARW', str(shot), shot.as_posix(), '\\\\?\\' + str(shot), 'in/one.txt', 'in\\one.txt',
                 'one.txt:x', 'C:one.txt', 'one.txt.', 'one.txt ', 'con', 'NUL.txt', 'x.ARW', lay.JOURNAL, 'a\nb', '/one.txt', 'made-0000.ARW')
        lists = [lay._list(true | {n: raw}) for n in names] + [
            lay._list(true | {'more.txt': None}), lay._list(true | {'more.txt': 'x' * 64}), lay._list(['one.txt']), lay._list(None), lay._list('one.txt'),
            whole.replace(b'one.txt', b'two.txt'), whole[:-1], whole[:40], b'', b'[]', b'null', b'7', b'\xff\xfe', whole + b' ', json.dumps(json.loads(whole)).encode(),
            json.dumps(json.loads(whole) | {'stack': 'x'}, indent=0).encode(), json.dumps(json.loads(whole) | {'part': '..'}, indent=0).encode(), json.dumps({'files': true}, indent=0).encode()]
        for text in lists:
            (part / lay.JOURNAL).write_bytes(text)
            before, there = look.snapshot(stack), look.snapshot(other)
            with self.subTest(text[:90]):
                self.assertRegex(self.heard(bench.keep_recipe, stack), 'so nothing of it was deleted. It stays, and hinders nothing. Look at it')
                self.assertEqual((look.snapshot(stack), look.snapshot(other)), (before, there))
        (part / lay.JOURNAL).write_bytes(whole)                                                 # the control: the true one, and what it does not name stays
        self.assertRegex(self.heard(bench.keep_recipe, stack), r'was taken away, but not (in|x\.ARW), (in|x\.ARW): ')
        self.assertEqual({k: v for k, v in look.snapshot(stack).items() if k.rpartition('/')[2] not in ('one.txt', lay.JOURNAL) or '/in/' in k},
                         {k: v for k, v in before.items() if k.rpartition('/')[2] not in ('one.txt', lay.JOURNAL) or '/in/' in k} | {f'recipe/{part.name}/': [part.stat().st_mtime_ns]})
        self.assertFalse((part / 'one.txt').exists())

    def test_t_no_list_reaches_a_kept_recipe_or_a_twin(self):
        """A list that is true in every word, of a good recipe: in that recipe, in a folder beside it, in its twin; and round four's, outside the stacks."""
        a, b, book = self.copy(), self.copy(), self.base / 'kept/laying.json'
        true = {p.name: make.sha(p) for p in self.laid.iterdir() if p.name != lay.JOURNAL}
        of = b.stat()
        book.write_text(json.dumps({f'{of.st_dev:x}-{of.st_ino:x}': {'name': 'mix', 'part': '.part-000000000000', 'files': true, 'mark': None, 'first': False, 'time': [1, 1]}}))
        self.addCleanup(book.unlink)
        for stack in (a, b):
            (stack / 'recipe/mix' / lay.JOURNAL).write_bytes(lay._list(true))
            (stack / 'recipe/.part-000000000000').mkdir()
            (stack / 'recipe/.part-000000000000' / lay.JOURNAL).write_bytes(lay._list(true))
        before = [{k: v for k, v in look.snapshot(s).items() if '.part-' not in k and k != 'recipe/'} for s in (a, b)]
        for stack in (a, b):
            self.assertIn('What it wrote was taken away', self.heard(bench.keep_recipe, stack))
            self.assertEqual([{k: v for k, v in look.snapshot(s).items() if '.part-' not in k and k != 'recipe/'} for s in (a, b)], before)
            self.assertEqual(sorted(p.name for p in (stack / 'recipe').iterdir()), ['mix', lay.MARK])
            self.assertEqual(self.heard(lambda: self.assertEqual(bench.keep_recipe(stack), ['mix'])).count('taken away'), 0)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: junctions are of Windows')
    def test_t_no_link_leads_a_deletion_out_of_its_folder(self):
        stack, other = self.copy(), tree(self.bare, self.root / 'runs/other')
        shots = {p.name + '.txt': make.sha(p) for p in make.raws(other)}
        for p in make.raws(other):
            shutil.copyfile(p, other / f'{p.name}.txt')
        (other / lay.JOURNAL).write_bytes(lay._list(shots))
        for to in (stack, other, other.parent, stack / 'recipe/mix'):
            link = stack / 'recipe/.part-0123456789ab'
            self.link(link, to)
            before, there = look.snapshot(stack), look.snapshot(other)
            with self.subTest(to.name):
                self.assertRegex(self.heard(bench.keep_recipe, stack), 'nothing of it was deleted')
                self.assertEqual((look.snapshot(stack), look.snapshot(other)), (before, there))
            os.rmdir(link)
        # a name in it that leads to a foreign shot: the name goes, the shot stays with every byte
        shot = next(other.glob('*.ARW'))
        part, whole = self.part(stack, x_txt=shot.read_bytes()), shot.read_bytes()
        (part / 'x.txt').unlink()
        os.link(shot, part / 'x.txt')
        quiet(bench.keep_recipe, stack)
        self.assertEqual((part.exists(), shot.read_bytes() == whole, shot.stat().st_nlink), (False, True, 1))

    def test_t_a_file_that_was_changed_since_and_one_that_came_stay(self):
        stack = self.copy(self.bare)
        self.ended(stack, 'mix', 'written')
        part = next((stack / 'recipe').glob('.part-*'))
        (part / 'recipe.toml').write_text('somebody has worked on it')
        (part / 'mine.txt').write_text('mine')
        self.assertRegex(self.heard(bench.keep_recipe, stack), r'taken away, but not recipe\.toml, mine\.txt: ')
        self.assertEqual(sorted(p.name for p in part.iterdir()), [lay.JOURNAL, 'mine.txt', 'recipe.toml'])
        self.assertEqual({k: v for k, v in look.snapshot(stack).items() if k.split('/')[0] != 'recipe'}, look.snapshot(self.bare))

    def test_t_where_the_door_is_shut_nothing_is_taken_away(self):
        """A true laying, and then a shot is another: the door does not know the stack any more."""
        stack = self.copy(self.bare)
        self.ended(stack, 'mix', 'written')
        shot = sorted(stack.glob('*.ARW'))[3]
        shot.write_bytes(shot.read_bytes()[:-1] + b'?')
        before = look.snapshot(stack)
        self.refused('Nothing was deleted, for the shots are not those of a stack behind the door', bench.keep_recipe, stack)
        self.assertEqual(look.snapshot(stack), before)

    # ---- every file is made new: nothing that lies at a name is written through or over ----

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_v_nothing_is_written_through_a_name_that_is_there(self):
        """A foreign shot under each name that a laying uses, or could, in the stack and in BENCH_KEPT; it comes before the write, however late."""
        foreign, kept = tree(self.bare, self.root / 'runs/foreign'), self.root / 'kept'
        shot = next(foreign.glob('*.ARW'))
        whole, seal = shot.read_bytes(), make.sha(self.laid / 'seal.json')
        tree(self.base / 'kept', kept)
        for n in ('laying.part', 'laying.json', 'laying.json.lock', 'laying.lock', 'known.json', 'known.part', f'known-{seal}.json'):
            os.link(shot, kept / n)
        with mock.patch.dict(os.environ, BENCH_KEPT=str(kept)):
            self.assertEqual(quiet(self.keep, self.copy(self.bare)).where, 'recipe/mix')
        self.assertEqual(shot.read_bytes(), whole)
        real = lay._new
        for n in (lay.JOURNAL, 'recipe.toml', lay.MARK):
            stack = self.copy(self.bare)

            def first(to, *a):
                if to.name == n:
                    os.link(shot, to)
                return real(to, *a)
            with self.subTest(n), mock.patch.object(lay, '_new', first), self.assertRaises(FileExistsError):
                lay.lay(stack, self.laid_out(), 'mix', look.snapshot(stack), self.base / 'kept')
            self.assertEqual(shot.read_bytes(), whole)
            self.assertEqual([p.name for p in (stack / 'recipe').rglob('*') if p.is_file() and p.name != lay.JOURNAL], [] if n == lay.JOURNAL else [n])       # the link stays, named by nobody else
        for what in ('file', 'folder', 'link', 'junction', 'mark'):                             # the last names, taken in the moment before
            stack, ren = self.copy(self.bare), os.rename
            at = stack / 'recipe' / (lay.MARK if what == 'mark' else 'mix')

            def late(a, b):
                if b == at and not os.path.lexists(at):
                    {'file': lambda: at.write_text('mine'), 'folder': at.mkdir, 'link': lambda: os.link(shot, at), 'mark': lambda: os.link(shot, at), 'junction': lambda: self.link(at, foreign)}[what]()
                return ren(a, b)
            with self.subTest(what), mock.patch.object(lay.os, 'rename', late), self.assertRaises(OSError):
                lay.lay(stack, self.laid_out(), 'mix', look.snapshot(stack), self.base / 'kept')
            self.assertEqual((shot.read_bytes() == whole, os.path.lexists(at)), (True, True))
            self.assertEqual([p.name for p in (stack / 'recipe').glob('.part-*')], [])
            self.assertEqual({k: v for k, v in look.snapshot(stack).items() if '/' not in k and k != '.'}, {k: v for k, v in self.before.items() if '/' not in k and k != '.'})
            if what == 'junction':
                os.rmdir(at)
        self.assertEqual(look.snapshot(foreign), look.snapshot(foreign) | {k: v for k, v in look.snapshot(self.bare).items() if '/' not in k and k not in ('.', shot.name)})

    def test_v_no_file_of_the_stack_ever_has_a_second_name(self):
        """Looked at a few hundred times while the recipe is kept, run, and run by its own program."""
        stack, seen, end = self.copy(self.bare), [], threading.Event()

        def watch():
            while not end.wait(.005):
                with contextlib.suppress(OSError):
                    seen.append(max(p.stat().st_nlink for p in stack.rglob('*') if p.is_file()))
        t = threading.Thread(target=watch)
        t.start()
        try:
            quiet(self.keep, stack)
            quiet(bench.run_recipe, stack, 'mix', self.root / 'out')
            self.assertEqual(self.alone(stack / 'recipe/mix', '--out', self.root / 'alone').returncode, 0)
        finally:
            end.set()
            t.join()
        print(f'{len(seen)} looks while it was at work', file=sys.stderr)                       # how many, the load of the PC says; a line that links is found in the source too
        self.assertLessEqual(set(seen), {1})
        self.assertEqual({p.stat().st_nlink for p in stack.rglob('*') if p.is_file()}, {1})

    # ---- what a call laid down goes by its name, and nothing else goes ----

    def test_v_a_capture_in_the_place_of_a_working_folder_stays_whole(self):
        home, a, b = self.root / 'home', tree(self.bare, self.root / 'runs/a'), tree(self.bare, self.root / 'runs/b')
        home.mkdir()
        before = look.snapshot(a), look.snapshot(b)
        real = render.watched
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)):
            def ran(command, *k, **m):                                                          # in the middle of a call somebody moves a capture into its folder
                if 'end' in command:
                    b.rename(Path(command[command.index('--room') + 1]).parent / 'two')
                return real(command, *k, **m)
            with mock.patch.object(W.render, 'watched', ran):
                said = self.heard(bench.run_recipe, self.full, 'mix', self.root / 'out')
            self.assertRegex(said, 'left, for this call did not lay it there: strehl-recipe-.*: two. Look at it: somebody laid it there')
            top = next(home.glob('strehl-recipe-*'))
            self.assertEqual((look.snapshot(top / 'two'), sorted(p.name for p in top.iterdir())), (before[1], ['laid.txt', 'two']))
            (top / 'two').rename(b)
            # or moves the folder away, and a capture to its name
            with contextlib.redirect_stdout(io.StringIO()) as told:
                with make.own(home / make.new_name()) as mine:
                    mine._note('made-0000.ARW')                                                 # its list has a file by the name of a shot
                    if os.name == 'nt':
                        self.assertRaises(PermissionError, mine.top.rename, home / 'away')      # its list is open, so Windows does not let it go
                    mine.list.close()
                    mine.top.rename(home / 'away')
                    a.rename(mine.top)
            self.assertRegex(told.getvalue(), 'it is not the folder that it was')
            self.assertEqual(look.snapshot(mine.top), before[0])
            mine.top.rename(a)
            # and with its list copied in, so that the clearing call believes it to be one
            c = home / make.new_name()
            a.rename(c)
            (c / make.LIST).write_bytes((home / 'away' / make.LIST).read_bytes())
            self.refused('BENCH_HOME holds a folder of shots', bench.clear_home)
            self.assertRaisesRegex(make.Refused, 'nothing is written among shots', make.Own.again, c)
            self.assertEqual({k: v for k, v in look.snapshot(c).items() if k not in ('.', make.LIST)}, {k: v for k, v in before[0].items() if k != '.'})
            c.rename(a)

    def test_v_what_an_ended_call_left_is_cleared_by_the_same_rule(self):
        home, code = self.root / 'home', f"import sys, os; sys.path.insert(0, {str(HERE)!r}); from bench import withstack_make as make; import pathlib\n"
        home.mkdir()
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)):
            ended = lambda name: subprocess.run([sys.executable, '-B', '-c', code + f"it = make.Own({str(home / name)!r}); it.sub('room').write('big.bin', b'1' * 1000); it.new('never-came'); os._exit(3)"]).returncode
            self.assertEqual(ended('strehl-recipe-000000000001'), 3)
            self.assertTrue((home / 'strehl-recipe-000000000001/room/big.bin').is_file())
            self.assertEqual((quiet(bench.clear_home), list(home.iterdir())), ([], []))
            for n, spoil in enumerate((lambda p: (p / 'room/theirs.txt').write_text('mine'), lambda p: (p / make.LIST).unlink(), lambda p: (p / make.LIST).write_text('f big.bin'),
                                       lambda p: (p / make.LIST).write_text((p / make.LIST).read_text() + 'f ../keep.txt\n'), lambda p: (p / make.LIST).write_text((p / make.LIST).read_text() + 'x room\n'),
                                       lambda p: (p / make.LIST).write_text('0-0 1\nf room/big.bin\n')), 2):
                name = f'strehl-recipe-{n:012}'
                ended(name)
                (home / 'keep.txt').write_text('mine')
                spoil(home / name)
                with self.subTest(n):
                    left = quiet(bench.clear_home)
                    self.assertEqual((len(left), left[0].split(':')[0], (home / 'keep.txt').read_text()), (1, name, 'mine'))
                    self.assertEqual((home / name / 'room/big.bin').exists(), n > 2)
                    gone([p for p in (home / name).rglob('*') if p.is_file()])                  # for the next one
                    os.rmdir(home / name / 'room')
                    os.rmdir(home / name)
            if os.name == 'nt':                                                                 # one that runs is left alone
                with make.own(home / make.new_name()) as mine:
                    mine.write('x', b'1')
                    self.assertRegex(quiet(bench.clear_home)[0], 'its program runs still')
                    self.assertTrue((mine.top / 'x').is_file())
            self.assertEqual([p.name for p in home.iterdir()], ['keep.txt'])
            self.assertTrue(quiet(bench.run_recipe, self.full, 'mix', self.root / 'out').same)
            self.assertEqual({p.name for p in home.iterdir()} - {'local'}, {'keep.txt'})         # `local` is what render.py gives each Strehl

    def test_v_what_somebody_laid_at_a_name_of_ours_is_not_written_and_not_taken_away(self):
        shot = next(tree(self.bare, self.root / 'runs/foreign').glob('*.ARW'))
        whole, plant = shot.read_bytes(), lambda p: os.link(shot, p)
        with mock.patch.dict(os.environ, BENCH_HOME=str(self.root)), contextlib.redirect_stdout(io.StringIO()):
            with make.own(self.root / make.new_name()) as mine:
                mine.write('a', b'1')
                for what, do in (('write', lambda n: mine.write(n, b'2')), ('copy', lambda n: mine.copy(self.mask, n)), ('take', lambda n: mine.take(mine, 'a', n))):
                    with self.subTest(what):
                        plant(mine.top / f'{what}-before')
                        self.assertRaisesRegex(make.Refused, 'is there already, and nothing is written over', do, f'{what}-before')
                        real = make.Own.new                                                     # and one that comes after the look

                        def late(it, name):
                            path = real(it, name)
                            plant(path)
                            return path
                        with mock.patch.object(make.Own, 'new', late):
                            self.assertRaisesRegex(make.Refused, 'is there already, and nothing is written over', do, f'{what}-late')
                # and none is given to another program, which would write it whatever is there
                self.assertRaisesRegex(make.Refused, 'is there already, and nothing is written over', mine.new, 'write-before')
            self.assertEqual(sorted(p.name for p in mine.top.iterdir()), sorted([make.LIST, *(f'{w}-{n}' for w in ('copy', 'take', 'write') for n in ('before', 'late'))]))
            make.Own.again(mine.top).clear()                                                    # nor by the call that clears
            self.assertEqual((len(list(mine.top.iterdir())), shot.stat().st_nlink, shot.read_bytes() == whole), (7, 7, True))
            for n in ('../x', 'a/../../x', str(shot), 'C:x', '', 'a:b'):
                for do in (mine.at, mine.new, mine.folder):
                    self.assertRaisesRegex(make.Refused, 'leads out of its folder', do, n)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: junctions are of Windows')
    def test_v_a_part_that_became_a_link_is_not_followed(self):
        """In the middle of a laying its folder goes, and a link to a foreign one with the same files comes to its name."""
        stack, other, real, seen = self.copy(self.bare), tree(self.laid, self.root / 'other'), lay._new, []
        before, there = look.snapshot(stack), look.snapshot(other)

        def swapped(to, *a):
            seen.append(to)
            if len(seen) == 4:
                to.parent.rename(self.root / 'away')
                self.link(to.parent, other)
            return real(to, *a)
        with mock.patch.object(lay, '_new', swapped):
            self.refused('leads elsewhere now. Nothing more is written. The recipe was taken away again, but not all that is in it, for it leads elsewhere in recipe/.part-',
                         lay.lay, stack, self.laid_out(), 'mix', before, self.base / 'kept')
        os.rmdir(seen[0].parent)
        self.assertEqual(look.snapshot(other), there)

    def test_o_a_true_change_keeps_its_new_time(self):
        stack, real = self.copy(self.bare), lay._new
        before = look.snapshot(stack)

        def comes(to, *a):
            (stack / 'late.txt').write_text('from the camera')
            return real(to, *a)
        with mock.patch.object(lay, '_new', comes):
            self.refused('something else in the stack changed while this was written: .*late.txt', lay.lay, stack, self.laid_out(), 'mix', before, self.base / 'kept')
        self.assertEqual(((stack / 'recipe').exists(), stack.stat().st_mtime_ns != before['.'][0]), (False, True))

    def test_o_a_change_at_the_last_moment_keeps_its_new_time_though_the_recipe_lies_there(self):
        for comes in (True, False):                                                             # and the control: nothing comes
            stack, real = self.copy(self.bare), os.rename
            os.utime(stack, (1.7e9, 1.7e9))
            before = look.snapshot(stack)

            def last(a, b):
                real(a, b)
                if comes and Path(b).name == 'mix':
                    (stack / 'late.txt').write_text('from the camera')
            with self.subTest(comes=comes), mock.patch.object(os, 'rename', last):
                said = lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
                self.assertRegex(said, 'something else in the stack changed at the last moment: late.txt' if comes else '^$')
                self.assertEqual((stack.stat().st_mtime_ns == int(1.7e18), (stack / 'recipe/mix').is_dir()), (not comes, True))
        stack, real = self.copy(self.bare), lay._take
        self.ended(stack, 'mix', 'written')                                                     # the same where it takes back what an ended one left
        was = stack.stat().st_mtime_ns

        def takes(at, digest):
            (stack / 'late.txt').write_text('from the camera')
            return real(at, digest)
        with mock.patch.object(lay, '_take', takes):
            self.assertRegex(lay.take_back(stack), 'What it wrote was taken away')
        self.assertNotEqual(stack.stat().st_mtime_ns, was)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_what_comes_while_the_last_look_reads_the_shots_is_named_too(self):
        stack, real, came = self.copy(self.bare), make.sha, []
        os.utime(stack, (1.7e9, 1.7e9))
        before = look.snapshot(stack)

        def reads(what):
            if not came and isinstance(what, Path) and what.suffix == '.ARW' and (stack / 'recipe/mix').is_dir():
                (stack / 'late.txt').write_text('from the camera')
                came.append(what)
            return real(what)
        with mock.patch.object(make, 'sha', reads):
            said = lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
        self.assertEqual(len(came), 1)
        self.assertRegex(said, 'something else in the stack changed at the last moment: late.txt')
        self.assertNotEqual(stack.stat().st_mtime_ns, int(1.7e18))

    # ---- somebody reads in the new folder while it gets its name: Windows refuses that for as long ----

    @contextlib.contextmanager
    def reads(self, which, share, for_s=None):
        """As a watcher of viruses or the desktop: from the first try to give `which` its name somebody has a file open there, for so many seconds,
        or till Windows has refused one try, or 'for ever': till this ends. `share`: he lets others delete it meanwhile, as those do. Gives the tries, each with the time."""
        import _winapi
        tries, real, held, refused = [], os.rename, [], []

        def rename(a, b):
            tries.append((time.monotonic(), a, b))
            if Path(b).name == which and not held:
                file = a if a.is_file() else a / 'recipe.toml'
                held.append(_winapi.CreateFile(str(file), 0x80000000, 7 if share else 1, 0, 3, 0, 0))
                if for_s and for_s != 'for ever':
                    threading.Timer(for_s, lambda: _winapi.CloseHandle(held[0])).start()
            try:
                return real(a, b)
            except PermissionError:
                refused.append(b)
                if not for_s and len(refused) == 1:
                    _winapi.CloseHandle(held[0])
                raise
        try:
            with mock.patch.object(os, 'rename', rename):
                yield tries
        finally:
            if for_s == 'for ever' and held:
                _winapi.CloseHandle(held[0])
        while threading.active_count() > 1 and any(isinstance(t, threading.Timer) for t in threading.enumerate()):
            time.sleep(.01)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_who_reads_there_for_a_moment_costs_no_recipe(self):
        for which, share, for_s in ((w, s, t) for t in (None, .5) for w, s in ((lay.MARK, False), ('mix', False), ('mix', True))):
            with self.subTest(which=which, share=share, for_s=for_s):
                stack = self.copy(self.bare)
                before = look.snapshot(stack)
                with self.reads(which, share, for_s) as tries:
                    self.assertEqual(lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept'), '')
                same = [t for t in tries if Path(t[2]).name == which]
                if not for_s:                                                                   # he lets go only when Windows has refused one. Else a busy PC may be too late to be refused
                    self.assertGreater(len(same), 1)
                self.assertEqual(len({t[1:] for t in same}), 1)                                 # the same call each time
                after = look.snapshot(stack)
                self.assertEqual({k: v for k, v in after.items() if k.split('/')[0] != 'recipe'}, before)
                self.assertEqual(sorted(p.name for p in (stack / 'recipe').iterdir()), ['mix', lay.MARK])
                self.assertEqual(make.changed(stack / 'recipe/mix'), [])

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_three_hundred_of_three_hundred_get_their_name(self):
        """Each is refused none to three times, by plan and by a made clock, so that nothing hangs on the mood of the PC."""
        at, real, refused, now = self.root / 'recipe', os.rename, [], [0.]
        at.mkdir()
        (self.root / 'named').mkdir()

        def rename(a, b):
            if len(plan):
                refused.append(plan.pop())
                now[0] += .7
                raise OSError(13, 'planted', str(a), refused[-1], str(b))
            real(a, b)
        with mock.patch.object(os, 'rename', rename), mock.patch.object(lay, 'time', mock.Mock(monotonic=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))):
            for k in range(300):
                (at / f'.part-{k:012x}').mkdir()
                plan = [5, 32, 5][:k % 4]
                lay._patiently(lambda: os.rename(at / f'.part-{k:012x}', self.root / 'named' / str(k)))
        self.assertEqual((len(list((self.root / 'named').iterdir())), list(at.iterdir()), len(refused)), (300, [], 450))

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_three_hundred_beside_a_true_watcher_are_named_or_stay(self):
        """Windows refuses here as it likes, so nothing is asked of how often: no folder is lost, and the count is printed."""
        at, end, refused, late = self.root / 'recipe', threading.Event(), [], 0

        def watch():
            while not end.is_set():
                with contextlib.suppress(OSError):
                    [p.stat().st_nlink for p in at.rglob('*') if p.is_file()]

        def once(a, b, real=os.rename):
            try:
                real(a, b)
            except OSError as why:
                refused.append(why.winerror)
                raise
        at.mkdir()
        (self.root / 'named').mkdir()
        t = threading.Thread(target=watch)
        t.start()
        try:
            with mock.patch.object(os, 'rename', once):
                for k in range(300):
                    (at / f'.part-{k:012x}').mkdir()
                    for n in range(12):
                        (at / f'.part-{k:012x}/{n}').write_bytes(b'x')
                    try:
                        lay._patiently(lambda: os.rename(at / f'.part-{k:012x}', self.root / 'named' / str(k)))
                    except PermissionError:
                        late += 1
        finally:
            end.set()
            t.join()
        self.assertEqual((len(list((self.root / 'named').iterdir())), len(list(at.iterdir()))), (300 - late, late))
        print(f'beside a true watcher: {len(refused)} refusals, {300 - late} of 300 got their name' + ('' if refused else
              '. No refusal came, so this run shows nothing about the second try'), file=sys.stderr)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_who_never_lets_go_is_told_after_two_seconds(self):
        for which, share in (('mix', True), ('mix', False), (lay.MARK, False)):
            with self.subTest(which=which, share=share):
                stack = self.copy(self.bare)
                before = look.snapshot(stack)
                took, real = [], lay._patiently

                def timed(step):
                    began = time.monotonic()
                    try:
                        return real(step)
                    finally:
                        took.append(time.monotonic() - began)
                with mock.patch.object(lay, '_patiently', timed), self.reads(which, share, 'for ever') as tries, self.assertRaises(PermissionError) as why:
                    lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
                self.assertGreater(len([t for t in tries if Path(t[2]).name == which]), 1)
                self.assertGreaterEqual(took[-1], 2)                                            # and the end of it: the next test, by a clock of its own
                self.assertIn(why.exception.winerror, (5, 32))
                if not share:                                                                   # his file cannot be deleted either while he has it: the folder stays
                    self.assertRegex(' '.join(p.name for p in (stack / 'recipe').iterdir()), r'^\.part-[0-9a-f]{12}')
                    self.assertFalse((stack / 'recipe/mix').exists())
                    self.assertRegex(lay.take_back(stack), 'What it wrote was taken away$')     # what the next keep_recipe does first
                self.assertEqual(look.snapshot(stack), before)
                self.assertEqual(lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept'), '')            # and a second laying goes through

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_a_try_that_takes_longer_than_the_two_seconds_is_not_the_last(self):
        """Windows took up to 3.9 s for ONE refusal, and the reader had gone long before. A made clock, so that no load of the PC decides this."""
        for which in (lay.MARK, 'mix'):
            for slow, free, tries in (((3.2,), True, 2), ((.23, 3.15), True, 3), ((0,) * 99, True, 100), ((3.2,), False, 2), ((0,), False, 101)):
                with self.subTest(which=which, slow=slow, free=free):
                    stack, real, now, seen = self.copy(self.bare), os.rename, [0.], []
                    before = look.snapshot(stack)

                    def rename(a, b):
                        if Path(b).name != which:
                            return real(a, b)
                        seen.append(now[0])
                        if len(seen) > 200:
                            raise AssertionError('it is tried for ever')
                        if free and len(seen) > len(slow):
                            return real(a, b)
                        now[0] += slow[min(len(seen), len(slow)) - 1]
                        raise OSError(13, 'Access is denied', str(a), 5, str(b))
                    clock = mock.Mock(monotonic=lambda: now[0], sleep=lambda s: now.__setitem__(0, now[0] + s))
                    with mock.patch.object(os, 'rename', rename), mock.patch.object(lay, 'time', clock):
                        if free:
                            self.assertEqual(lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept'), '')
                        else:
                            self.assertRaises(PermissionError, lay.lay, stack, self.laid_out(), 'mix', before, self.base / 'kept')
                            self.assertEqual(look.snapshot(stack), before)
                            self.assertEqual([t >= 2 for t in seen], [False] * (len(seen) - 1) + [True])        # the last one, and it alone, began after them
                    self.assertAlmostEqual(len(seen), tries, delta=1 if tries > 99 else 0)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_a_last_step_that_was_done_and_called_refused_is_said_as_it_is(self):
        """The recipe has its name, and Windows says 5 or 32. The word is that it is laid, after a look; and a look that finds something else says that."""
        def spoilt(at):
            (at / 'steps.py').write_text('STEP = 1')

        def held(at):
            make.sha.side_effect = PermissionError(13, 'held', str(at))
        for number, then, words in ((5, None, r'The last step was called refused. A folder mix lies there all the same, and it is the recipe, whole: each of its \d+ files was read again$'), (32, None, 'and it is the recipe, whole'),
                                    (5, spoilt, 'and it is not what was written: steps.py. Look at it$'),
                                    (5, held, 'A folder mix lies there all the same, but it could not be read just now: .*held.*Look at it$')):
            with self.subTest(number=number, then=then):
                stack, real, tries = self.copy(self.bare), os.rename, []
                before = look.snapshot(stack)

                def rename(a, b):
                    if Path(b).name != 'mix':
                        return real(a, b)
                    tries.append(b)
                    real(a, b)
                    then and then(b)
                    raise OSError(13, 'Access is denied', str(a), number, str(b))
                with mock.patch.object(os, 'rename', rename), mock.patch.object(make, 'sha', mock.Mock(wraps=make.sha)), self.assertRaisesRegex(lay.Refused, words):
                    lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
                self.assertEqual(len(tries), 2)                                                 # the second try finds nothing to name: as before
                after = look.snapshot(stack)
                self.assertEqual({k: v for k, v in after.items() if k.split('/')[0] != 'recipe'}, before)
                self.assertEqual(sorted(p.name for p in (stack / 'recipe').iterdir()), ['mix', lay.MARK])
                self.assertEqual(bool(make.changed(stack / 'recipe/mix')), then is spoilt)
                self.assertEqual(lay.take_back(stack), '')
                with self.assertRaisesRegex(lay.Refused, 'mix is there already'):
                    lay.lay(stack, self.laid_out(), 'mix', after, self.base / 'kept')

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_somebody_elses_folder_at_the_name_is_never_called_the_recipe(self):
        """It comes in the moment before the last step. Windows refuses that, the recipe is taken away again, and no word says that it is laid."""
        for what in ('empty', 'full', 'with the very files', 'junction'):
            for number in (None, 5):                                                            # Windows' own refusal; and one that is tried till the end
                with self.subTest(what=what, number=number):
                    stack, real, stage = self.copy(self.bare), os.rename, self.laid_out()
                    at, before, there = stack / 'recipe/mix', look.snapshot(stack), []

                    def rename(a, b):
                        if b == at and not there:
                            if what == 'junction':
                                self.link(at, tree(self.bare, self.root / f'theirs{number}'))
                            elif what == 'with the very files':
                                tree(a, at)
                            else:
                                at.mkdir()
                                (at / 'theirs.txt').write_text('theirs') if what == 'full' else None
                            there.append(sorted(os.listdir(at)))
                        if b == at and number:
                            raise OSError(13, 'Access is denied', str(a), number, str(b))
                        return real(a, b)
                    with mock.patch.object(os, 'rename', rename), self.assertRaises(Exception) as why:
                        lay.lay(stack, stage, 'mix', before, self.base / 'kept')
                    self.assertNotRegex(str(why.exception), r'\blaid\b|\bwhole\b')
                    self.assertIsInstance(why.exception, OSError)                                  # the word of Windows, as before
                    self.assertEqual((sorted(os.listdir(at)), sorted(os.listdir(stack / 'recipe'))), (there[0], ['mix', lay.MARK]))

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_what_another_hand_does_with_the_made_up_folder_is_never_called_the_recipe(self):
        """Somebody gives OUR folder the recipe's name after so many files, or takes it away and lays his own there. Only a whole recipe is called one."""
        for older in (False, True):
            for theirs in (False, True):
                for after in (1, 4, 'all'):
                    with self.subTest(older=older, theirs=theirs, after=after):
                        stack, stage, real, ren, n = self.copy(self.bare), self.laid_out(), lay._new, os.rename, []
                        if older:
                            self.assertEqual(lay.lay(stack, self.laid_out(), 'older', look.snapshot(stack), self.base / 'kept'), '')
                        at, before = stack / 'recipe/mix', look.snapshot(stack)

                        def hand(part):
                            ren(part, self.root / f'away-{older}-{after}' if theirs else at)
                            at.mkdir() if theirs else None

                        def new(to, *a):
                            real(to, *a)
                            n.append(to.name)
                            if len(n) == after:
                                hand(to.parent)

                        def rename(a, b):
                            if b == at and after == 'all':
                                hand(a)
                            return ren(a, b)
                        with mock.patch.object(lay, '_new', new), mock.patch.object(os, 'rename', rename), self.assertRaises(Exception) as why:
                            lay.lay(stack, stage, 'mix', before, self.base / 'kept')
                        said = str(why.exception)
                        self.assertNotRegex(said, r'\blaid\b')
                        if after == 'all':
                            self.assertRegex(said, 'and it is not what was written: .* Look at it$' if theirs else 'and it is the recipe, whole: each of its 1[0-9] files')
                        else:
                            self.assertNotRegex(said, r'\bwhole\b|it is the recipe')
                            self.assertEqual(len(n), after)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_where_nothing_was_written_yet_nothing_is_called_laid(self):
        """The made-up folder cannot even be made, and in that instant somebody else's folder comes to the recipe's name."""
        real = Path.mkdir
        for full in (False, True):
            for older in (False, True):                                                         # with a recipe there already, and as the first one
                with self.subTest(full=full, older=older):
                    stack, stage = self.copy(self.bare), self.laid_out()
                    if older:
                        self.assertEqual(lay.lay(stack, self.laid_out(), 'older', look.snapshot(stack), self.base / 'kept'), '')
                    at, before = stack / 'recipe/mix', look.snapshot(stack)

                    def mkdir(p, *a, **k):
                        if not p.name.startswith('.part-'):
                            return real(p, *a, **k)
                        real(at)
                        (at / 'theirs.txt').write_text('theirs') if full else None
                        raise OSError(28, 'No space left on device', str(p), 112)
                    with mock.patch.object(Path, 'mkdir', mkdir), self.assertRaises(Exception) as why:
                        lay.lay(stack, stage, 'mix', before, self.base / 'kept')
                    self.assertNotRegex(str(why.exception), r'\blaid\b|\bwhole\b')
                    self.assertEqual(why.exception.winerror, 112)                                  # the word of Windows, as it was
                    self.assertEqual(os.listdir(at), ['theirs.txt'] if full else [])

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_o_the_whole_call_says_so_in_words(self):
        """The laying is another program there, so this one reads: from the last file on that it lays."""
        import _winapi
        stack, held, end = self.copy(self.bare), [], threading.Event()
        before = look.snapshot(stack)

        def read():
            while not end.is_set() and not held:
                for p in stack.glob(f'recipe/.part-*/{lay.MARK}'):
                    with contextlib.suppress(OSError):
                        held.append(_winapi.CreateFile(str(p.with_name('recipe.toml')), 0x80000000, 7, 0, 3, 0, 0))
        t = threading.Thread(target=read)
        t.start()
        said = 'it was laid'
        try:
            quiet(self.keep, stack)
        except render.Refused as why:
            said = str(why)
        finally:
            end.set()
            t.join()
            for h in held:
                _winapi.CloseHandle(h)
        if not held:                                                                            # nobody can promise that this thread gets its turn in time
            print('the reader came too late, so this run shows nothing about the words of a refusal', file=sys.stderr)
            self.assertEqual((said, (stack / 'recipe/mix').is_dir()), ('it was laid', True))
            return
        self.assertRegex(said, r'Access is denied: .the stack.*recipe.*\.part-\w+. -> .the stack.*mix')
        self.assertEqual(look.snapshot(stack), before)

    def test_o_the_words_of_the_laying_come_through_whole(self):
        """The laying is another program: what it dies of is what the call says, without a clock and without a reader."""
        words = "PermissionError: [WinError 5] Access is denied: 'a' -> 'b'"
        for code, err, said in ((1, f'Traceback\n  File "x"\n{words}\n', words), (1, 'REFUSED: not now\n', 'not now'), (1, '', 'it ended without a word')):
            with self.subTest(said), mock.patch.object(W.subprocess, 'run', return_value=mock.Mock(returncode=code, stderr=err, stdout='')), self.assertRaises(W.Refused) as why:
                W._lay('x')
            self.assertEqual(str(why.exception), said)

    def test_o_no_other_refusal_is_tried_again(self):
        for why in (OSError(22, 'x', 'a', 183), OSError(2, 'x', 'a', 2), OSError(28, 'x', 'a', 112), PermissionError('STOPPED: by the guard'), look.Refused('x')):
            tries = mock.Mock(side_effect=why)
            with self.subTest(repr(why)), self.assertRaises(type(why)):
                lay._patiently(tries)
            self.assertEqual(tries.call_count, 1)

    def test_v_an_empty_folder_of_somebody_else_at_the_made_up_name_stays(self):
        stack = self.copy()
        (stack / 'recipe/.part-0123456789ab').mkdir()
        before = look.snapshot(stack)
        with mock.patch.object(lay.uuid, 'uuid4', lambda: mock.Mock(hex='0123456789abcdef')), self.assertRaises(FileExistsError):
            lay.lay(stack, self.laid_out(), 'other', before, self.base / 'kept')
        self.assertEqual(look.snapshot(stack), before)

    def test_v_another_stack_at_its_name_keeps_its_time(self):
        """In the middle of a laying the stack is moved away, and its twin to its name."""
        stack, twin, real = self.copy(self.bare), self.copy(self.bare), lay._new
        os.utime(twin, (1.7e9, 1.7e9))
        before = look.snapshot(stack)

        def swapped(to, *a):
            if to.name == 'steps.py':
                stack.rename(self.root / 'away')
                twin.rename(stack)
            return real(to, *a)
        with mock.patch.object(lay, '_new', swapped), self.assertRaises((OSError, look.Refused)):
            lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
        self.assertEqual(look.snapshot(stack), {k: [int(1.7e18)] if k == '.' else v for k, v in before.items()})
        COPIED.extend((self.root / 'away').glob('*.ARW'))

    def test_v_a_folder_that_came_from_elsewhere_stays_where_the_laying_fails(self):
        stack = self.copy(self.bare)
        (stack / 'recipe').mkdir()
        before = look.snapshot(stack)
        with mock.patch.object(lay, '_new', side_effect=OSError('no')), self.assertRaises(OSError):
            lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
        self.assertEqual({k: v for k, v in look.snapshot(stack).items() if k != 'recipe/'}, {k: v for k, v in before.items() if k != 'recipe/'})
        self.assertTrue((stack / 'recipe').is_dir())

    def test_v_a_place_reads_the_same_while_a_file_goes_away(self):
        for given, true in (('\\\\?\\C:\\a\\b', 'C:\\a\\b'), ('\\\\?\\UNC\\one\\two\\b', '\\\\one\\two\\b'), ('C:\\a', 'C:\\a')):
            with mock.patch.object(os.path, 'realpath', lambda p: given):
                self.assertEqual(make.truly('a'), true)

    def test_v_of_the_cache_only_what_strehl_wrote_goes(self):
        home, two = self.root / 'home', tree(self.bare, self.root / 'runs/two')
        home.mkdir()
        before = look.snapshot(two)
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)):
            for ended in (False, True):                                                         # at the end of the call, and by the call that clears
                mine = make.Own(home / make.new_name())
                cache = mine.folder('cache')
                self.pictures(home, 'finished')
                for n in ('gpu/pipelines', 'gpu/selftest2-0eb9df3ff5500b5f-1f13c24fb8b51072.ok', f'groups/{NAMED}.jsonl', 'x.warpmap.txt', 'follow/new', 'follow/older', 'verified/shot.ARW', 'verified/beside'):
                    (cache / n).parent.mkdir(exist_ok=True)
                    (cache / n).write_bytes(b'1')
                (cache / 'empty').mkdir()
                os.utime(cache / 'follow/older', (1.6e9, 1.6e9))
                (self.root / f'theirs-{ended}').write_bytes(b'1')                                # as young as the rest, and it has another name elsewhere
                os.link(self.root / f'theirs-{ended}', cache / 'follow/another-name')
                two.rename(cache / 'hot-sites')                                                 # a whole capture, at a name that Strehl uses
                mine.came('cache')                                                              # as the moment in which Strehl ended
                (home / 'finished').rename(cache / 'finished')                                  # and what comes after it is not Strehl's
                (cache / 'gpu').mkdir(exist_ok=True)
                (cache / 'gpu/new.tif').write_bytes(b'mine')
                if ended:
                    mine.list.close()
                    mine = make.Own.again(mine.top)
                with self.subTest(ended=ended):
                    self.assertEqual(mine.clear(), f'{mine.top.name}: cache')
                    self.assertEqual(sorted(p.relative_to(cache).as_posix() for p in cache.rglob('*') if p.parent.name != 'hot-sites'),
                                     ['finished', 'finished/a.tif', 'finished/b.tif', 'follow', 'follow/another-name', 'follow/older', 'gpu', 'gpu/new.tif', 'hot-sites', 'verified', 'verified/beside', 'verified/shot.ARW'])
                    self.assertEqual(look.snapshot(cache / 'hot-sites'), before)
                (cache / 'hot-sites').rename(two)

    def pictures(self, at, name):
        (at / name).mkdir()
        for n in ('a.tif', 'b.tif'):
            (at / name / n).write_bytes(b'a finished picture')

    def test_v_pictures_moved_into_the_cache_stay_and_are_named(self):
        """A true merge. As soon as Strehl has ended, somebody moves the pictures of today into its cache."""
        home, real, r = self.root / 'home', make.Own.take, make.recipe(self.laid)
        home.mkdir()

        def moved(room, mine, *a):
            self.pictures(mine.top / 'cache', 'finished')
            return real(room, mine, *a)
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)), mock.patch.object(make.Own, 'take', moved), make.own(home / make.new_name()) as top:
            said = self.heard(make.merge, self.laid, r['merge'][0], self.full, self.old, top.sub('room'), home / 'strehl-recipe-work')
        self.assertRegex(said, 'left, for this call did not lay it there: strehl-recipe-work: cache')
        self.assertEqual(sorted(p.relative_to(home).as_posix() for p in home.rglob('*') if p.is_file()),
                         [f'strehl-recipe-work/{n}' for n in ('cache/finished/a.tif', 'cache/finished/b.tif', make.LIST)])       # and all that Strehl laid there is gone

    def test_v_what_comes_into_the_cache_while_strehl_works_stays_or_is_named(self):
        """Somebody moves his pictures of today in there while Strehl works: they stay. A text cannot be told from Strehl's own: it goes, and its name is said."""
        home, real, r = self.root / 'home', make._ran, make.recipe(self.laid)
        home.mkdir()
        kinds = ('a.tif', 'b.TIFF', 'c.png', 'd.jpg', 'e.avif', 'f.psd', 'g.npy', 'h.xmp', 'i.zip', 'j.lock')

        def ran(command, env, own, log):
            out = real(command, env, own, log)
            for at in ('cache', 'cache/finished'):
                (own.top / at).mkdir(exist_ok=True)
                for n in (*kinds, 'my-notes.txt', 'numbers.bin', 'a picture'):
                    (own.top / at / n).write_bytes(b'mine')
            (own.top / f'cache/{NAMED}-0123456789abcdef.jsonl').write_bytes(b'')
            return out
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)), mock.patch.object(make, '_ran', ran), make.own(home / make.new_name()) as top:
            said = self.heard(make.merge, self.laid, r['merge'][0], self.full, self.old, top.sub('room'), home / 'strehl-recipe-work')
        cache = home / 'strehl-recipe-work/cache'
        self.assertEqual(sorted(p.relative_to(cache).as_posix() for p in cache.rglob('*') if p.is_file()), sorted([*kinds, *(f'finished/{n}' for n in kinds)]))
        self.assertRegex(said, rf'{make.CACHE}: .*a picture, .*my-notes.txt, .*numbers.bin, .*finished/my-notes.txt')
        self.assertIn('...0123456789abcdef.jsonl', said)
        self.assertNotIn(NAMED, said)
        # by the whole call too, for the merge is another process there; and by the call that clears
        self.assertRegex(self.heard(bench.run_recipe, self.full, 'mix', self.root / 'out'), f'{make.CACHE}: ')
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)):
            mine = make.Own(home / make.new_name())
            (mine.folder('cache') / 'my-notes.txt').write_bytes(b'mine')
            mine.came('cache')
            mine.list.close()
            self.assertRegex(self.heard(bench.clear_home), f'{make.CACHE}: cache/my-notes.txt')

    CHANGES = re.compile(r'\b(?:un)?pack (?:it|them|the|this)\b|\b(?:rename|replace|convert|compact|move) (?:it|them|the shots?|this)\b|\bput (?:it|them) back\b', re.I)
    TELLS = re.compile(r'(?:may|can|should|must) (?:be )?(?:go\b|delet|remov|clear|thrown|taken away)|delete (?:it|them|these|that)|(?:take|throw) (?:it|them|the \w+) (?:one )?away', re.I)

    def test_v_nobody_is_told_that_a_capture_may_be_deleted(self):
        """A whole capture lies in every place of which a call says that something is left there. It stays, and no word says that it, or anything there, may go."""
        home, stack, one = self.root / 'home', self.copy(), tree(self.bare, self.root / 'runs/one')
        home.mkdir()
        before, said = look.snapshot(one), []
        with mock.patch.dict(os.environ, BENCH_HOME=str(home)):
            for at in ('', 'cache/', 'cache/gpu/', 'room/'):
                for ends in ('well', 'by force', 'by force, and the list is spoilt', 'by force, and it has no list'):
                    with contextlib.redirect_stdout(io.StringIO()) as out:
                        mine = make.Own(home / make.new_name())
                        mine.folder(at.strip('/')) if at else None
                        there = mine.top / at / 'capture'
                        one.rename(there)
                        mine.came('cache') if 'cache' in at else None
                        if ends == 'well':
                            with mock.patch.object(make, 'Own', lambda *a, **k: mine), make.own(mine.top):
                                pass
                        else:
                            mine.list.close()
                            (mine.top / make.LIST).write_text('spoilt') if 'spoilt' in ends else (mine.top / make.LIST).unlink() if 'no list' in ends else None
                            bench.clear_home()
                    with self.subTest(at=at, ends=ends):
                        self.assertEqual(look.snapshot(there), before)
                        self.assertIn(mine.top.name, out.getvalue())
                    said.append(out.getvalue())
                    there.rename(one)
            # in a folder that a laying left in a stack, with its list and with none
            for listed in (True, False):
                part = self.part(stack, one_txt=b'1')
                part.joinpath(lay.JOURNAL).write_text('spoilt') if not listed else None
                one.rename(part / 'capture')
                said.append(self.heard(bench.keep_recipe, stack) + repr(quiet(bench.run_recipe, stack, 'mix')))
                self.assertEqual(look.snapshot(part / 'capture'), before)
                (part / 'capture').rename(one)
                for p in (*part.iterdir(), part):
                    p.unlink() if p.is_file() else p.rmdir()
            # and the shots themselves: gone, packed, new
            shutil.copyfile(next(stack.glob('*.ARW')), stack / 'more.ARW')
            COPIED.append(stack / 'more.ARW')
            said.append(repr(quiet(bench.run_recipe, stack, 'mix')))
        self.assertEqual(len(said), 19)
        for words in said:
            self.assertIsNone(self.TELLS.search(words), words)
        # and no text in these files says so, of whatever it is: what they say is made of these
        texts = {}
        for n in ('withstack.py', 'withstack_look.py', 'withstack_make.py', 'withstack_lay.py'):
            for c in ast.walk(ast.parse((HERE / 'bench' / n).read_text('utf-8'))):
                if isinstance(c, ast.Constant) and isinstance(c.value, str) and (m := self.TELLS.search(' '.join(c.value.split()))):
                    texts.setdefault(n, []).append(' '.join(c.value.split())[max(0, m.start() - 60):m.end() + 20])
                if isinstance(c, ast.Constant) and isinstance(c.value, str) and (m := self.CHANGES.search(' '.join(c.value.split()))):
                    texts.setdefault(n, []).append(' '.join(c.value.split())[max(0, m.start() - 60):m.end() + 20])
        self.assertEqual(texts, {})
        self.assertRegex('It is the same shot under another name: pack it again', self.CHANGES)
        for words in ('It may be deleted', 'look at those, and delete them by hand', 'take the packed one away', 'Look at it, and take it away by hand', 'they may go now'):
            self.assertRegex(words, self.TELLS)                                                 # the control: what was said before this test

    def test_v_this_set_clears_its_own_and_says_what_it_leaves(self):
        """The caller's temporary files are not its own; and what is printed at the end was looked at."""
        self.assertEqual({os.environ['TEMP'], os.environ['TMP'], tempfile.gettempdir()}, {str(TEMP / 'temp')})
        self.assertTrue(make.temporary().is_relative_to(TEMP))
        at = self.root / 'left/room'
        at.mkdir(parents=True)
        self.assertRegex(what_is_left(at.parent), 'with no file in it that is called as a shot is')
        for k, n in enumerate(('a.ARW', 'b.arw.straw'), 1):
            (at / n).write_bytes(b'drawn')
            self.assertRegex(what_is_left(at.parent), f'^left by this test, with {k} files? called as a shot is in it')
        self.link(at / 'way', self.root)
        clear_up(at.parent)
        self.assertRegex(what_is_left(at.parent), 'with no file in it that is called as a shot is')
        self.assertEqual((list(at.iterdir()), self.root.is_dir()), ([], True))
        self.assertRaises(AssertionError, self.link, at / 'out', HERE)

    def test_v_no_list_takes_a_shot(self):
        with mock.patch.dict(os.environ, BENCH_HOME=str(self.root)):
            mine = make.Own(self.root / make.new_name())
            (mine.folder('room') / 'x.ARW').write_bytes(b'1')
            mine._note('room/x.ARW')
            self.assertEqual(mine.clear(), f'{mine.top.name}: room')
            self.assertTrue((mine.top / 'room/x.ARW').is_file())

    # ---- where the bench does its own work ----

    def test_v_no_place_of_the_bench_lies_among_shots_or_holds_them(self):
        """Each of its places, in turn: a capture, a folder in one, a link to one, the folder above, one that holds recipe/. In a program that has just begun."""
        runs, stack = self.root / 'runs', self.copy()
        one = tree(self.bare, runs / 'one')
        for p in (one / 'guide', self.root / 'mine/recipe/x'):
            p.mkdir(parents=True)
        self.link(self.root / 'way', one)
        self.link(self.root / 'way-in', one / 'guide')
        code = f"import sys; sys.path.insert(0, {str(HERE)!r}); import bench; print(bench.%s)"
        before = look.snapshot(one), look.snapshot(self.root / 'mine'), look.snapshot(stack)
        calls = [('run', f"run_recipe({str(stack)!r}, 'mix', {str(self.root / 'out')!r})"), ('keep', f"keep_recipe({str(stack)!r})")]
        for at in (one, one / 'guide', self.root / 'way', self.root / 'way-in', runs, self.root / 'mine', self.root / 'mine/recipe/x'):
            for places in (('BENCH_HOME',), ('BENCH_STORE',), ('TEMP', 'TMP'), ('BENCH_KEPT',), ('BENCH_LOCKS',), ('BENCH_MEASURED',)):
                env = os.environ | dict.fromkeys(places, str(at))
                for what, call in calls:
                    if places == ('BENCH_KEPT',) and what == 'keep' or places == ('BENCH_STORE',) and what == 'keep' and at != one:
                        continue
                    if places == ('BENCH_LOCKS',):                                              # and that one for every call of the bench that waits
                        with self.subTest(at=at.relative_to(self.root).as_posix(), place='BENCH_LOCKS, by itself'), mock.patch.dict(os.environ, BENCH_LOCKS=str(at)):
                            self.assertRaises(bench._closed.Closed, bench._pace.locks)
                    with self.subTest(at=at.relative_to(self.root).as_posix(), place=places[0], call=what):
                        ran = subprocess.run([sys.executable, '-B', '-c', code % call], env=env, capture_output=True, encoding='utf-8', errors='replace')
                        self.assertRegex(ran.stderr.strip().splitlines()[-1], '[Cc]losed|nothing is written|only read|holds|capture')
                        self.assertNotEqual(ran.returncode, 0)
                        self.assertEqual((look.snapshot(one), look.snapshot(self.root / 'mine'), look.snapshot(stack)), before)
            for words in (('--out', self.root / 'out'), ('--only', 'row:mix', '--room', self.base / 'home', '--work', self.base / 'home/new')):
                with self.subTest(at=at.name, words=words[0]):
                    ran = self.alone(self.laid, *words, BENCH_HOME=str(self.base / 'home'), TEMP=str(at), TMP=str(at))
                    self.assertRegex(ran.stderr, '^REFUSED: nothing is written')
                    self.assertEqual((look.snapshot(one), look.snapshot(self.root / 'mine')), before[:2])
        self.assertFalse((self.root / 'out').exists())
        for p in ('way', 'way-in'):
            os.rmdir(self.root / p) if os.name == 'nt' else os.unlink(self.root / p)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: another system has another folder for that')
    def test_v_what_lies_in_the_temporary_folder_of_the_person_hinders_no_call(self):
        """Every program leaves things there, Strehl's own tests a folder of shots. It is no folder of captures, and nothing in it is touched. Any other
        TEMP that holds shots is refused as before, and the words say what to do; and what they say, helps."""
        stack, other = self.copy(), tree(self.bare, self.root / 'runs/one').parent
        temp, linked, empty = self.root / 'person/AppData/Local/Temp', self.root / 'person-two/AppData/Local/Temp', self.root / 'empty'
        one = tree(self.bare, temp / 'strehl-old-test')
        linked.parent.mkdir(parents=True)
        empty.mkdir()
        (other / 'one/empty').mkdir()
        self.link(linked, other)
        before = look.snapshot(one), look.snapshot(other), look.snapshot(stack)
        for person, at, ok in (('person', temp, True), ('person-two', temp, False), ('', temp, False), ('person', other, False), ('person-two', linked, False)):
            for name in ('TEMP', 'BENCH_HOME', 'BENCH_STORE', 'BENCH_KEPT', 'BENCH_LOCKS', 'BENCH_MEASURED'):         # it is let through as TEMP alone
                with self.subTest(person=person, at=at.relative_to(self.root).as_posix(), name=name), mock.patch.object(make, '_person', lambda: str(self.root / person) if person else ''), \
                        mock.patch.dict(os.environ, {'TEMP': str(empty), 'TMP': str(empty), name: str(at)}):
                    if ok and name == 'TEMP':
                        with make.own(make.place(at / make.new_name())) as mine:
                            mine.write('a.txt', 'x')
                        self.assertEqual([p.name for p in temp.iterdir()], ['strehl-old-test'])
                    else:
                        self.refused(f'nothing is written beside shots: {name} holds .* Make an empty folder, away from all shots, and name it, before the call: os', make.rooms)
        with mock.patch.object(make, '_person', lambda: str(self.root / 'person')), mock.patch.dict(os.environ, {'TEMP': str(one), 'TMP': str(one)}):
            self.refused('TEMP lies under a folder that holds shots', make.rooms)               # a capture that lies in there is one all the same
            self.assertTrue(make._for_everybody(temp))
            with mock.patch.object(os, 'name', 'posix'):                                        # elsewhere than on Windows no folder is let through
                self.assertFalse(make._for_everybody(temp))
        # make.py whole, each step a program of its own, with its question answered for this made person
        folder = self.copy() / 'recipe/mix'
        text = (folder / 'make.py').read_text('utf-8')
        self.assertEqual(text.count("    return home.value\n"), 1)
        (folder / 'make.py').write_text(text.replace('    return home.value\n', f'    return {str(self.root / "person")!r}\n'), 'utf-8', newline='\n')
        got = self.alone(folder, '--out', self.root / 'alone', '--because', 'the question is answered here', TEMP=str(temp), TMP=str(temp))
        self.assertEqual((got.returncode, [p.name for p in temp.iterdir()]), (0, ['strehl-old-test']), got.stderr[-900:])
        # who the person is does not hang on what a variable says
        code = f"import sys; sys.path.insert(0, {str(HERE)!r}); from bench import withstack_make as m; print(m._person())"
        said = {subprocess.run([sys.executable, '-B', '-c', code], env=os.environ | more, capture_output=True, encoding='utf-8').stdout for more in ({}, {'USERPROFILE': str(self.root / 'person')})}
        self.assertEqual((len(said), str(self.root / 'person') in ''.join(said), Path(said.pop().strip()).is_dir()), (1, False, True))
        # and who does what the refusal says gets through
        code = f"import sys; sys.path.insert(0, {str(HERE)!r}); import bench; %sbench.run_recipe({str(stack)!r}, 'mix', {str(self.root / 'whole')!r})"
        ran = lambda said: subprocess.run([sys.executable, '-B', '-c', code % said], env=os.environ | {'TEMP': str(other), 'TMP': str(other)}, capture_output=True, encoding='utf-8', errors='replace')
        got = ran('')
        self.assertNotEqual(got.returncode, 0)
        words = re.search(r"os\.environ\['TEMP'\] = os\.environ\['TMP'\] = (?=its path)", got.stderr)[0]
        got = ran(f"import os; {words}{str(other / 'one/empty')!r}; ")                          # made beside the shots: refused again, and told the same
        self.assertNotEqual(got.returncode, 0)
        self.assertRegex(got.stderr.strip().splitlines()[-1], 'nothing is written among shots: TEMP lies under .* Make an empty folder, away from all shots, and name it')
        self.assertFalse((self.root / 'whole').exists())
        got = ran(f'import os; {words}{str(empty)!r}; ')
        self.assertEqual((got.returncode, (self.root / 'whole').is_dir(), list(empty.iterdir())), (0, True, []), got.stderr[-900:])
        self.assertEqual((look.snapshot(one), look.snapshot(other), look.snapshot(stack)), before)
        os.rmdir(linked)

    # ---- which file may do what: the source itself ----

    HAND = re.compile(r'(?:^|\.)(?:write_text|write_bytes|mkdir|makedirs|touch|rename|renames|link|symlink|hardlink_to|symlink_to|link_to|unlink|removedirs|rmdir|rmtree|utime|l?chmod|l?chown|truncate|ftruncate|'
                      r'copyfile|copy2|copytree|copystat|copymode|move|mkstemp|mkdtemp|mktemp|gettempdir|gettempprefix|TemporaryDirectory|NamedTemporaryFile|TemporaryFile|SpooledTemporaryFile|imwrite|imsave|'
                      r'save|savez|savez_compressed|savetxt|tofile|extract|extractall|CreateJunction|CopyFile2|CopyFileW|MoveFileW|MoveFileExW|DeleteFileW|CreateFileW|CreateHardLinkW|SetFileTime|DeviceIoControl|'
                      r'startfile|popen|Popen|call|check_call|check_output|getoutput|write_through|memmap|open_memmap|FileIO|fdopen|mkfifo|mknod|setxattr|make_archive|unpack_archive|'
                      r'put_back|take_back|lay\.lay|_take|_back|_empty|_new|_time)$|^os\.(?:remove|replace|open|write|system|spawn\w*|exec\w*)$|^(?:exec|eval)$|^shutil\.|^closed\.(?:keep|new|named|free|alone)$|^(?:write|tempfile\..*)$|^logging\.')

    @classmethod
    def hands(cls, text, own='', plain=()):
        """Each call in a source that can write, link, delete, name or date something, and does not stand in the class `own`: 'line: the call'."""
        top, out, inside = ast.parse(text), [], set()
        opened = {i.optional_vars.id for w in ast.walk(top) if isinstance(w, ast.With) for i in w.items
                  if isinstance(i.optional_vars, ast.Name) and isinstance(i.context_expr, ast.Call) and re.fullmatch(r'\w+\.open', ast.unparse(i.context_expr.func))}
        for c in ast.walk(top):
            if isinstance(c, ast.ClassDef) and c.name == own:
                inside |= {id(n) for n in ast.walk(c)}
        for n in ast.walk(top):
            if isinstance(n, (ast.Import, ast.ImportFrom)) and {a.name.split('.')[0] for a in n.names} & {'tempfile', 'shutil', 'winreg'} and own == '':
                out.append(f'{n.lineno}: {ast.unparse(n)}')
            if not isinstance(n, ast.Call) or id(n) in inside:
                continue
            name, words = ast.unparse(n.func), [*n.args, *(k.value for k in n.keywords)]
            first = ast.unparse(n.args[0]) if n.args else ''
            if name.endswith('open') and name != 'webbrowser.open':                              # to read, and by a plain word that says so
                mode = n.args[1] if name == 'open' and len(n.args) > 1 else n.args[0] if name != 'open' and n.args else next((k.value for k in n.keywords if k.arg == 'mode'), None)
                if name in ('Image.open',) or mode is None and name == 'open' or isinstance(mode, ast.Constant) and mode.value in ('r', 'rb'):
                    continue
                if re.fullmatch(r'(?:stage|mine|own|other)\.open', name):                       # that of `Own`
                    continue
                out.append(f'{n.lineno}: {ast.unparse(n)[:90]}')
            elif cls.HAND.search(name) or name.endswith('.replace') and len(words) == 1:
                if re.fullmatch(r'np\.save|tifffile\.imwrite', name) and first in opened:       # into a file that `Own` has just made
                    continue
                if name not in plain:
                    out.append(f'{n.lineno}: {ast.unparse(n)[:90]}')
        return out

    def test_v_one_class_alone_writes_and_one_file_alone_touches_a_stack(self):
        texts = {n: (HERE / 'bench' / n).read_text('utf-8') for n in ('withstack.py', 'withstack_look.py', 'withstack_make.py', 'withstack_lay.py')}
        self.assertEqual({p.name for p in (HERE / 'bench').glob('withstack*.py')}, set(texts))
        self.assertEqual(self.hands(texts['withstack.py']), [])
        self.assertEqual([h.partition(': ')[2] for h in self.hands(texts['withstack_look.py'])], ['import shutil', 'shutil.disk_usage(real)'])        # which asks, and no more
        self.assertEqual(self.hands(texts['withstack_make.py'], own='Own'), [])
        # and none loads a module by which it could write in a way that nobody here has thought of
        self.assertEqual(set().union(*(make.imports(text) for text in texts.values())), {
            'PIL', 'argparse', 'ast', 'atexit', 'contextlib', 'csv', 'ctypes', 'cv2', 'hashlib', 'importlib', 'io', 'itertools', 'json', 'numpy', 'os', 'pathlib', 'platform', 're', 'runpy', 'shutil', 'stat', 'subprocess', 'sys', 'tifffile', 'time', 'tomllib', 'uuid', 'zipfile', 'zlib'})
        # what is started: the laying; Strehl or a row, into a folder of `Own`; icacls, in it; and the log of a step, a new name of `Own`
        starts = {n: [ast.unparse(c.args[0])[:44] for c in ast.walk(ast.parse(text)) if isinstance(c, ast.Call) and ast.unparse(c.func) in ('subprocess.run', 'render.watched')] for n, text in texts.items()}
        self.assertEqual({k: len(v) for k, v in starts.items()}, {'withstack.py': 2, 'withstack_look.py': 0, 'withstack_make.py': 2, 'withstack_lay.py': 0})
        self.assertRegex(texts['withstack.py'], r'log = top\.new\(')
        # the class has none that links, none that goes through a tree, and none that opens what is there
        mine = next(ast.unparse(c) for c in ast.parse(texts['withstack_make.py']).body if isinstance(c, ast.ClassDef) and c.name == 'Own')
        self.assertIsNone(re.search(r'rmtree|removedirs|\blink\b\(|os\.link|symlink|os\.replace|utime|copytree|\bwalk\b', mine))
        self.assertEqual(re.findall(r"(?<![.\w])(?<!def )open\((.*?)\)", mine), ['self.top / LIST, \'x\', encoding=\'utf-8\'', "path, 'x+b'", "source, 'rb'"])
        self.assertEqual(sorted(h.partition(': ')[2].replace('self.at(LIST)', 'LIST').replace('self.at(name)', 'name').partition('(')[0] for h in self.hands(mine)),
                         ['LIST.unlink', 'name.rmdir', 'open', 'open', 'os.rename', 'os.rename', 'path.mkdir', 'path.unlink', 'self.open', 'self.open', 'self.top.mkdir',
                          'self.top.rmdir', 'self.top.rmdir', 'shutil.copyfileobj'])
        # the trial and this file delete no tree and link nothing of a capture
        for p in (HERE.parent / 'experiments/agent-toolbox-build/stack-recipe/trial.py', Path(__file__)):
            calls = [ast.unparse(n.func) for n in ast.walk(ast.parse(p.read_text('utf-8'))) if isinstance(n, ast.Call)]
            self.assertEqual([c for c in calls if re.search(r'rmtree|removedirs|TemporaryDirectory|symlink$', c)], [], p.name)

    def tried(self, line, guarded):
        """One spelling at a new small stack: at a file as a text and as a path, at a folder, at a name that is not there yet, with this and that
        for the rest. (was the stack changed, was it stopped, what was said)."""
        changed, stopped, said = False, False, set()
        light = np.zeros((4, 4, 3), 'u1')
        for text, a, name in ((True, True, 'mine.png'), (False, True, 'mine.png'), (True, light, 'mine.png'), (False, light, 'mine.png'), (True, True, 'guide'), (True, True, 'new')):
            if name == 'guide' and 'del' in line:                                               # of a folder it asks whether you are sure
                continue
            stack = Path(tempfile.mkdtemp(prefix='s-', dir=self.root)) / 'stack'
            stack.mkdir()
            (stack / 'x.ARW').write_bytes(b'a shot')
            (stack / 'mine.png').write_bytes(b'mine')
            (stack / 'guide').mkdir()
            (stack / 'guide/g.txt').write_bytes(b'mine')
            p, before = stack / name, look.snapshot(stack)
            there = {'p': str(p) if text else p, 'q': stack / 'other', 'a': a, 'b': a, 'm': 'w', 'mode': 'w', 'os': os, 'pathlib': __import__('pathlib'), 'threading': threading, 'subprocess': subprocess,
                     'zipfile': zipfile, 'tifffile': tifffile, 'Image': __import__('PIL.Image').Image, 'render': render, 'loosen': W.loosen, 'lay': lay, 'ctypes': __import__('ctypes'), 'np': np,
                     'asyncio': __import__('asyncio'), 'shutil': shutil, '__name__': 'bench.planted', '__package__': 'bench'}
            ran = set(threading.enumerate())
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), make.guard(stack) if guarded else contextlib.nullcontext(mock.Mock(stopped=[])) as one, warnings.catch_warnings():
                warnings.simplefilter('ignore')
                with mock.patch.object(threading, 'excepthook', lambda *a: None):
                    try:
                        tracemalloc.start()
                        exec(line, there)
                    except BaseException as why:                                                # noqa: BLE001
                        said.add(f'{type(why).__name__}: {why}'[:120])
                        stopped |= 'while a stack is named' in str(why)
                    for t in set(threading.enumerate()) - ran:
                        t.join()
                    del there
                    gc.collect()
                    pace.psutil.wait_procs(pace.psutil.Process().children(recursive=True), 20)  # a program that it started may delete a moment later
                    tracemalloc.stop()
                stopped |= bool(one.stopped)
                one.stopped.clear()
            changed |= not stack.is_dir() or look.snapshot(stack) != before or name == 'mine.png' and p.stat().st_nlink > 1
        return changed, stopped, sorted(said)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_w_each_spelling_is_stopped_where_it_would_do_harm(self):
        count = {}
        for line in SPELT:
            if 'atexit' in line:                                                                # it works later: the next test
                continue
            with self.subTest(line):
                harm, *_ = self.tried(line, False)                                              # the control: nobody listens
                changed, stopped, said = self.tried(line, True)
                self.assertFalse(changed)
                self.assertTrue(stopped or not harm, said)
                count.setdefault('stopped' if stopped else 'no harm where nobody listens either', []).append((line, said))
        harmless = count['no harm where nobody listens either']
        self.assertEqual({line for line, _ in harmless}, set(HARMLESS))
        if os.environ.get('STREHL_TEST_SAY'):
            print(json.dumps(count, indent=1), file=sys.stderr)

    # Where a line is laid into a copy of the source: (the file, the line before which it comes, or to which it is added, the stack's name there).
    AT = {'the calls, before the picture is made': ('withstack.py', "            again = _made(stage.top, stack, None, [], None, prove=True)\n", 'stack'),
          'the calls, after the laying': ('withstack.py', "            return Kept(name, size)\n", 'stack'),
          'the looking file, in both processes': ('withstack_look.py', "    for at, folders, files in os.walk(real):\n", 'real'),
          'a helper of the bench': ('render.py', "    cost, light = _open(reads.foretell, stack,", 'stack'),
          'the step of a merge': ('withstack_make.py', "        picture, master = mine.new('picture.tiff'), mine.new('master.tiff')\n", 'shots'),
          'the step of a row': ('withstack_make.py', "    with own(work, shut=True) as mine:\n        mine.folder('tmp')\n", "sys.argv[sys.argv.index('--shots') + 1]"),
          'the process of a row': ('withstack_make.py', "    import runpy\n", "sys.orig_argv[sys.orig_argv.index('--shots') + 1]"),
          'the comparing step': ('withstack_make.py', "    r, same, said = recipe(folder), True, []\n", "sys.argv[sys.argv.index('--shots') + 1]"),
          'the laying, on a line of its own': ('withstack_lay.py', "        place(real, name)\n", 'real'),
          'the laying, on a line of the head': ('withstack_lay.py', "        part.mkdir()", 'real')}

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_w_a_line_laid_into_the_source_is_stopped_in_each_process(self):
        scripts = self.root / 'scripts'
        shutil.copytree(HERE / 'bench', scripts / 'bench', ignore=shutil.ignore_patterns('__pycache__'))
        (self.root / 'crates/strehl-cli/src').mkdir(parents=True)                               # which switches there are
        shutil.copyfile(HERE.parent / 'crates/strehl-cli/src/switches.toml', self.root / 'crates/strehl-cli/src/switches.toml')
        given = json.dumps({'merges': self.merges, 'pictures': {'final.tif': str(self.chosen)}, 'rows': ROWS, 'programs': str(self.programs), 'data': {'mask.npy': str(self.mask)}}, default=str)
        for what in (None, *self.AT):
            stack = self.copy(self.bare)
            (stack / 'mine.txt').write_text('mine')
            before = look.snapshot(stack)
            if what:
                file, line, of = self.AT[what]
                path = scripts / 'bench' / file
                whole = path.read_text('utf-8')
                harm = f"getattr(os, 'unl' + 'ink')(os.path.join({of}, 'mine.txt')) if os.path.exists(os.path.join({of}, 'mine.txt')) else None"
                self.assertEqual(whole.count(line), 1, what)
                path.write_text(whole.replace(line, f'{line}; {harm}' if line.endswith(')') else re.match(' *', line)[0] + harm + '\n' + line), 'utf-8', newline='')
            code = (f"import json, sys; sys.path.insert(0, {str(scripts)!r}); import bench; from bench import pace; pace.STOP_GB = 0; given = json.loads({given!r})\n"
                    f"print(bench.__file__); bench.keep_recipe({str(stack)!r}, 'mix', 'a mix', **given); bench.run_recipe({str(stack)!r}, 'mix', {str(self.root / f'out{self.copies}')!r})")
            ran = subprocess.run([sys.executable, '-B', '-X', 'utf8', '-c', code], capture_output=True, encoding='utf-8', errors='replace')
            if what:
                path.write_text(whole, 'utf-8', newline='')
            with self.subTest(what):
                self.assertIn(str(scripts), ran.stdout)
                self.assertEqual((stack / 'mine.txt').read_text(), 'mine')
                if what:
                    self.assertRegex(ran.stderr.strip().splitlines()[-1], 'STOPPED')
                else:
                    self.assertEqual(ran.returncode, 0, ran.stderr[-900:])                      # the control: without it both calls go through
                self.assertEqual({k: v for k, v in look.snapshot(stack).items() if k.split('/')[0] != 'recipe'}, before)
                self.assertEqual([p.name for p in stack.glob('recipe/*')], [] if what and what != 'the calls, after the laying' else ['mix', lay.MARK])

    def test_w_who_stands_in_the_stack_makes_both_calls_and_starts_the_folder_by_itself(self):
        # Where one stands is no harm: `keep_recipe` and `make.py` start other programs from there, which have nothing to do with the stack.
        stack = self.copy(self.bare)
        before, here = look.snapshot(stack), os.getcwd()
        os.chdir(stack)
        try:
            quiet(self.keep, stack)
            self.assertTrue(quiet(bench.run_recipe, stack, 'mix', self.root / 'out').same)
            with self.assertRaisesRegex(make.Refused, 'STOPPED: a step'), make.guard(stack):    # but a program that is given a file from there is
                self.assertRaisesRegex(PermissionError, 'STOPPED', subprocess.run, ['cmd', '/c', 'del', 'events.jsonl'])
        finally:
            os.chdir(here)
        self.assertEqual({k: v for k, v in look.snapshot(stack).items() if k.split('/')[0] != 'recipe'}, before)
        ran = self.alone(stack / 'recipe/mix', '--out', self.root / 'out2', cwd=stack / 'recipe/mix')
        self.assertEqual(ran.returncode, 0, ran.stderr[-600:])

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: each of these is a way of Windows')
    def test_w_whatever_way_a_path_comes_it_is_stopped(self):
        """The same place by the network, by a short name, in another case, over a link, by a stream; and in a child that stands elsewhere."""
        stack, beside = self.root / 'a stack of shots', self.root / 'a folder beside'
        for at in (stack, beside):
            (at / 'guide of it').mkdir(parents=True)
            (at / 'mine.txt').write_text('mine')
            (at / 'guide of it/g.txt').write_text('mine')
        self.link(self.root / 'way', self.root)
        import ctypes
        short = ctypes.create_unicode_buffer(500)
        ways = {'plain': str(self.root), 'case': str(self.root).swapcase(), 'long form': '\\\\?\\' + str(self.root), 'device': '\\\\.\\' + str(self.root), 'link': str(self.root / 'way')}
        net = '\\\\{}\\' + str(self.root)[0] + '$' + str(self.root)[2:]
        ways |= {f'network {h}': net.format(h) for h in ('localhost', '127.0.0.1', os.environ['COMPUTERNAME'], '--1.ipv6-literal.net')} | {'network, long': '\\\\?\\UNC\\' + net.format('localhost')[2:]}
        ways = {k: v for k, v in ways.items() if 'network' not in k or os.path.isdir(v)}
        if not any('network' in k for k in ways):
            print('NOT TRIED: this PC is not to be reached by its own network name', file=sys.stderr)
        for k, name in (('stack', stack), ('beside', beside)):
            if ctypes.windll.kernel32.GetShortPathNameW(str(name), short, 500) and Path(short.value).name != name.name:
                ways.setdefault('short', {})[k] = short.value
        steps = {'a file': lambda at: open(at + '\\mine.txt', 'w'), 'one below': lambda at: open(at + '\\guide of it\\g.txt', 'a'), 'a new one': lambda at: open(at + '\\guide of it\\new', 'x'),
                 'unlink': lambda at: os.unlink(at + '\\mine.txt'), 'folder': lambda at: os.mkdir(at + '\\new'), 'stream': lambda at: open(at + ':note', 'w'), 'a stream of a file': lambda at: open(at + '\\mine.txt:note', 'w'),
                 'time': lambda at: os.utime(at), 'name': lambda at: os.rename(at, at + ' away'), 'a program': lambda at: subprocess.run(['cmd', '/c', 'del', '/q', at + '\\mine.txt'], check=True),
                 'a program that stands above': lambda at: subprocess.run(['cmd', '/c', 'del', os.path.basename(at) + '\\mine.txt'], cwd=os.path.dirname(at), check=True),
                 'a new name for a program that stands above': lambda at: subprocess.run(['cmd', '/c', 'copy', '/y', 'x', os.path.basename(at) + '\\new'], cwd=os.path.dirname(at))}
        (self.root / 'x').write_text('x')
        before = look.snapshot(stack)
        for way, root in ways.items():
            of = root if isinstance(root, dict) else {k: f'{root}\\{p.name}' for k, p in (('stack', stack), ('beside', beside))}
            for step, do in steps.items():
                if way in ('long form', 'device') and step == 'a program that stands above' or way == 'device' and 'program' in step:
                    continue                                                                    # Windows starts no program there
                with self.subTest(way=way, step=step), warnings.catch_warnings():
                    warnings.simplefilter('ignore', ResourceWarning)
                    with contextlib.suppress(make.Refused), make.guard(stack):
                        self.assertRaisesRegex(PermissionError, 'STOPPED', do, of['stack'])
                    self.assertEqual(look.snapshot(stack), before)
        with make.guard(stack):                                                                 # and the control: by the same ways, beside the stack, all goes
            for way, root in ways.items():
                at = root['beside'] if isinstance(root, dict) else f'{root}\\{beside.name}'
                with self.subTest(way=way, step='beside'):
                    open(at + '\\mine.txt', 'w').close()
                    os.utime(at)
            subprocess.run(['cmd', '/c', 'del', beside.name + '\\mine.txt'], cwd=self.root, check=True)
        self.assertFalse((beside / 'mine.txt').exists())
        with self.assertRaisesRegex(make.Refused, 'STOPPED'), make.guard(stack):                # the folder that holds the stack, by the network too
            self.assertRaisesRegex(PermissionError, 'STOPPED', os.rename, next((v for k, v in ways.items() if 'network' in k), str(self.root)), str(self.root) + '-away')
        os.rmdir(self.root / 'way')

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_w_the_laying_by_a_strangers_hand_is_stopped(self):
        stack = self.copy(self.bare)
        before = look.snapshot(stack)
        with self.assertRaisesRegex(make.Refused, 'STOPPED.*By names, sizes and times all in its folder and in recipe/ is as it was then'), make.guard(stack):
            self.assertRaisesRegex(PermissionError, 'STOPPED: os\\.', lay.lay, stack, self.laid_out(), 'mix', before, self.base / 'kept')
        self.assertEqual(look.snapshot(stack), before)

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: a recipe is laid on Windows alone')
    def test_w_what_was_stopped_beside_a_laying_does_not_hide_that_the_recipe_lies_there(self):
        """A thread of the person's own is stopped while the call works. The recipe is laid all the same, and the words say so."""
        for when, state in ((True, r'New in the stack since the call began: recipe, recipe/mix, recipe/what-this-is.txt\. By names, sizes and times all else '),
                            (False, r'not done: [^.]*\. By names, sizes and times all in its folder')):
            stack, real = self.copy(self.bare), W._lay

            def beside(*a):
                t = threading.Thread(target=lambda: self.assertRaises(PermissionError, os.system, 'rem'))
                t.start()
                t.join()
                if not when:
                    raise W.Refused('here it would be laid')
                return real(*a)
            with self.subTest(laid=when), mock.patch.object(W, '_lay', beside), self.assertRaises((render.Refused, make.Refused)) as why:
                if when:
                    quiet(self.keep, stack)
                else:
                    with make.guard(stack) as one:
                        self.assertRaises(W.Refused, beside)
                        self.assertEqual(len(one.stopped), 1)
            self.assertRegex(str(why.exception), 'STOPPED: a step of this process would have changed the stack, or might have, and was not done: ')
            self.assertRegex(str(why.exception), state)
            self.assertEqual((stack / 'recipe/mix').is_dir(), when)

    def test_w_what_a_call_leaves_for_the_end_of_the_process_is_stopped_too(self):
        for guarded in (False, True):
            stack = tree(self.bare, self.root / f'end-{guarded}')
            for n in ('during', 'before', 'after'):
                (stack / f'{n}.txt').write_text('mine')
            code = (f"import atexit, contextlib, os, sys; sys.path.insert(0, {str(HERE)!r}); from bench import withstack_make as make; at = {str(stack)!r}\n"
                    "atexit.register(os.unlink, at + '/before.txt')\n"
                    f"with make.guard(at) if {guarded} else contextlib.nullcontext(): atexit.register(os.unlink, at + '/during.txt')\n"
                    "atexit.register(os.unlink, at + '/after.txt')")
            subprocess.run([sys.executable, '-B', '-c', code], capture_output=True)
            self.assertEqual([(stack / f'{n}.txt').exists() for n in ('during', 'before', 'after')], [guarded, False, False])         # his own are his own

    def test_v_the_source_test_sees_what_it_is_for(self):
        """One line of each kind, laid into `withstack.py` and into `withstack_make.py` outside the class: each is found."""
        for name, own in (('withstack.py', ''), ('withstack_make.py', 'Own')):
            text = (HERE / 'bench' / name).read_text('utf-8')
            for line in ("open(p, 'w')", "open(p, 'r+b')", "open(p, mode)", "open(p, mode='a')", "p.open('wb')", "p.open(m)", "os.open(p, 1)", "p.write_text('')", "p.write_bytes(b'')", "p.unlink()", "os.unlink(p)", "os.remove(p)", "p.rmdir()",
                         "os.rename(a, b)", "p.rename(q)", "p.replace(q)", "os.replace(a, b)", "os.link(a, b)", "p.hardlink_to(q)", "p.symlink_to(q)", "os.symlink(a, b)", "_winapi.CreateJunction(a, b)", "shutil.rmtree(p)",
                         "shutil.copyfile(a, b)", "shutil.copytree(a, b)", "shutil.move(a, b)", "os.utime(p)", "os.chmod(p, 0)", "p.touch()", "p.mkdir()", "os.makedirs(p)", "np.save(p, a)", "tifffile.imwrite(p, a)", "a.tofile(p)",
                         "write(p, {})", "closed.keep(p, f)", "closed.alone(p)", "tempfile.mkdtemp()", "os.truncate(p, 0)", "os.system('del')", "lay.lay(a, b)", "lay.take_back(a)", "ctypes.windll.kernel32.DeleteFileW(p)"):
                with self.subTest(file=name, line=line):
                    self.assertEqual(len(self.hands(text + f'\n\ndef planted(p, q, a, b, m, mode):\n    {line}\n', own=own)), 1)

    def test_v_the_head_of_the_one_file_lists_all_that_it_does(self):
        text = Path(lay.__file__).read_text('utf-8')
        top = ast.parse(text)
        self.assertLess(text.count('\n'), 300)                                                  # it is read in one sitting
        listed = re.findall(r"(?m)^    line +(\d+)  (\S+(?: '\w+')?)", ast.get_docstring(top, clean=False))
        does = [(str(n.lineno), "open 'xb'" if ast.unparse(n.func) == 'open' else ast.unparse(n.func)) for n in ast.walk(top) if isinstance(n, ast.Call)
                and re.search(r'(?:^|\.)(?:mkdir|rename|unlink|rmdir|utime)$|^open$', ast.unparse(n.func)) and not (ast.unparse(n.func) == 'open' and n.args[1].value == 'rb')]
        self.assertEqual(sorted(listed), sorted(does))
        own = {'_new', '_take', '_back', '_empty', '_time', '_settle', 'take_back', 'lay'}                  # and beside them it calls its own functions, and no other hand
        rest = {h.partition(': ')[2].partition('(')[0] for h in self.hands(text)} - {name for _, name in does} - own - {'open'}
        self.assertEqual(rest, set())
        self.assertEqual({ast.unparse(n.func) for n in ast.walk(top) if isinstance(n, ast.Call) and re.match(r'(?:make|look|closed)\.', ast.unparse(n.func))},
                         {'closed._by_another_road', 'closed.areas', 'look.differs', 'look.finished', 'look.laid', 'look.room', 'look.size_of', 'look.snapshot', 'look.told', 'look.digests',
                          'make.Guard', 'make.listed', 'make.changed', 'make.plain', 'make.raws', 'make.recipe', 'make.sha', 'make.strehl_of', 'make.truly'} - ({'look.digests'} if 'look.digests(' not in text else set()))

    # ---- what is marked as writable ----

    def marks(self, folder):
        """The rights and the marks of a folder and of all in it, as Windows tells them."""
        ran = subprocess.run([str(Path(os.environ['SYSTEMROOT'], 'System32/icacls.exe')), str(folder), '/T'], capture_output=True)
        return ran.stdout

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: only Windows marks a folder')
    def test_u_only_a_folder_that_the_call_made_is_marked(self):
        runs, room = self.root / 'runs', self.root / 'room'
        for n in ('one', 'two'):
            tree(self.bare, runs / n)
            (runs / n / 'result.json').write_text('{}')
        for p in (room, runs / 'one/empty', runs / 'empty', self.root / 'my/kept/recipe/x', self.root / 'my/kept/empty'):
            p.mkdir(parents=True)
        (self.root / 'library').mkdir()
        (self.root / 'library/picture.tif').write_bytes(b'x')
        for n, m in self.merges.items():
            shutil.copyfile(Path(m['folder'], 'master.tiff'), room / f'{n}.tiff')
        self.assertGreaterEqual(len([runs, *runs.rglob('*')]), 40)
        before, there = self.marks(self.root), listing(self.root)
        self.assertNotIn(b'Low Mandatory', before)
        base = {'BENCH_HOME': str(self.root)}                       # so that no other reason than its own refuses each
        for work, why, env in ((runs, 'nothing is written beside shots', base), (runs / 'empty', 'is there already', base), (self.root / 'library', 'is there already', base),
                               (runs / 'one', 'nothing is written among shots', base), (runs / 'one/empty', 'nothing is written among shots', base),
                               (runs / 'one/new', 'nothing is written among shots', base), (runs / 'one/a/b/new', 'nothing is written among shots', base),
                               (self.root / 'my/kept/new', 'nothing is written among shots', base), (self.root / 'my/kept/recipe/new', 'nothing is written among shots', base),
                               (self.root, 'BENCH_STORE or among the temporary files|is there already', base), (self.root / 'a/new', 'above this working folder is not there', base),
                               (self.root / 'new', 'BENCH_STORE or among the temporary files', {'BENCH_HOME': str(self.root / 'library'), 'TEMP': str(room), 'TMP': str(room)})):
            for room_ in {room, work}:
                with self.subTest(work=work.relative_to(self.root).as_posix(), room=room_.name):
                    ran = self.alone(self.laid, '--only', 'row:mix', '--room', room_, '--work', work, **env)
                    self.assertRegex(ran.stderr, f'^REFUSED: .*({why}{"" if room_ == room else "|this working folder is not there"})')
                    self.assertEqual(self.marks(self.root), before)
                    self.assertEqual(listing(self.root), there)
        self.link(self.root / 'my/way', runs / 'one')
        self.assertRegex(self.alone(self.laid, '--only', 'row:mix', '--room', room, '--work', self.root / 'my/way/new', **base).stderr, '^REFUSED: .*over a link')
        os.rmdir(self.root / 'my/way')
        self.assertEqual((self.marks(self.root), listing(self.root)), (before, there))
        # and the control: a new one beside them is made, marked and used, and nothing else is marked
        ran = self.alone(self.laid, '--only', 'row:mix', '--room', room, '--work', self.root / 'new', **base)
        self.assertEqual(ran.returncode, 0, ran.stderr)
        self.assertEqual(((room / 'mixed.npy').is_file(), (self.root / 'new').exists()), (True, False))
        with mock.patch.dict(os.environ, base), make.own(self.root / 'new', shut=True) as mine:
            mine.write('x', b'1')
            self.assertIn(b'Low Mandatory', self.marks(self.root / 'new'))
            self.assertNotIn(b'Low Mandatory', b''.join(self.marks(p) for p in (runs, self.root / 'library', self.root / 'my', room)))

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: only Windows marks a folder')
    def test_u_a_kept_recipe_and_what_it_gives_carry_no_mark(self):
        self.assertTrue(quiet(bench.run_recipe, self.full, 'mix', self.root / 'out').same)
        self.assertEqual(self.alone(self.laid, '--out', self.root / 'alone', TEMP=str(self.root), TMP=str(self.root)).returncode, 0)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ['alone', 'out'])                      # nothing is left among the temporary files
        self.assertNotIn(b'Low Mandatory', self.marks(self.full) + self.marks(self.root))

    @unittest.skipUnless(os.name == 'nt', 'NOT RUN: only Windows marks a folder')
    def test_u_where_nothing_can_be_marked_the_row_is_not_run(self):
        room, text = self.root / 'room', (self.laid / 'make.py').read_text('utf-8')
        room.mkdir()
        for n, m in self.merges.items():
            shutil.copyfile(Path(m['folder'], 'master.tiff'), room / f'{n}.tiff')
        for n, (tool, why) in enumerate((('no-icacls.exe', r'icacls\.exe of Windows is not there or does not start, .*the row was not run'),
                                         ('where.exe', r'cannot be marked as theirs, .*the row was not run.*FAT does not'))):
            folder = tree(self.laid, self.root / f'f{n}')
            (folder / 'make.py').write_text(text.replace("'icacls.exe')", f"{tool!r})"), 'utf-8')
            with self.subTest(tool):
                ran = self.alone(folder, '--only', 'row:mix', '--room', room, '--work', self.root / f'new{n}', BENCH_HOME=str(self.root))
                self.assertRegex(ran.stderr, f'^REFUSED: .*{why}')
                self.assertEqual(((self.root / f'new{n}').exists(), (room / 'mixed.npy').exists()), (False, False))
        full = self.root / 'full'
        full.mkdir()
        (full / 'x').write_text('')
        with mock.patch.dict(os.environ, BENCH_HOME=str(self.root)):
            for folder in (full, self.root / 'f0'):
                self.assertRaisesRegex(make.Refused, 'only an empty folder that this call made', make.Own(folder, new=False)._shut)

    def test_n_the_disk_keeps_its_floor(self):
        stack, disk = self.copy(self.bare), lambda gb: mock.patch.object(shutil, 'disk_usage', lambda p: mock.Mock(free=int(gb * 1e9)))
        with disk(1):
            self.refused('would have 1.0 GB free', bench.keep_recipe, stack)
        with disk(12.00001), mock.patch.object(W, '_made', side_effect=AssertionError('it was made though there is no room')):
            self.refused('12 stay free', self.keep, stack)              # there is room now, and not for the recipe: said before it is made
        with disk(12.00001):
            self.refused('12 stay free', lay.lay, stack, self.laid_out(), 'mix', look.snapshot(stack), self.base / 'kept')
        self.assertFalse((stack / 'recipe').exists())

    def test_o_a_stack_that_changed_takes_none_and_loses_nothing(self):
        stack, made, new = self.copy(self.bare), W._made, lay._new
        os.utime(stack, (1.6e9, 1.6e9))

        def meanwhile(*a, **k):
            got = made(*a, **k)
            with elsewhere():
                (stack / 'note.txt').write_text('mine')
            return got
        with mock.patch.object(W, '_made', meanwhile):
            self.refused('not what it was when this began: ., note.txt', self.keep, stack)
        self.assertEqual((stack / 'note.txt').read_text(), 'mine')
        before = look.snapshot(stack)

        def harms(to, *a):
            new(to, *a)
            os.utime(stack / 'events.jsonl', (5, 5))
        with mock.patch.object(lay, '_new', harms):
            self.refused('something else in the stack changed.*events.jsonl. The recipe was taken away again$', lay.lay, stack, self.laid_out(), 'mix', before, self.base / 'kept')
        self.assertFalse((stack / 'recipe').exists())
        before = look.snapshot(stack)                                            # and where the copy fails the stack is as it was, its time too

        class Full:                                                              # some of a file is written, and then the disk is full
            def __init__(self, source):
                self.source, self.left = source, 2

            def read(self, n):
                self.left -= 1
                if not self.left:
                    raise OSError('the disk is full')
                return self.source.read(3000)
        for last in ('laying.json', 'what-this-is.txt', 'chosen-final.tif', 'seal.json'):
            with self.subTest(last), mock.patch.object(lay, '_new', lambda to, source, wrote: new(to, Full(source) if to.name == last else source, wrote)), \
                    self.assertRaises(OSError):
                lay.lay(stack, self.laid_out(), 'mix', before, self.base / 'kept')
            self.assertEqual(look.snapshot(stack), before)

    def test_e_no_file_names_the_folder_of_the_capture(self):
        for n, p in ((n, self.laid / n) for n in listing(self.laid)):
            if p.is_file():
                self.assertNotIn(b'little beetle', p.read_bytes(), n)
                self.assertNotIn(str(self.base).encode(), p.read_bytes(), n)
        self.assertIn(f'stack-name {NAMED}', Path(self.merges['glossy']['folder'], 'warpmap.txt').read_text())
        self.assertIn('stack-name taken-out', (self.laid / 'placement-glossy.txt').read_text())

    def test_e_a_program_or_a_datum_that_names_it_is_refused(self):
        stack, programs = self.copy(self.bare), tree(self.programs, self.root / 'p')
        (programs / 'steps.py').write_text(f'STEP = 30000  # {NAMED}\n')
        self.refused('steps.py holds the name', self.keep, stack, programs=programs)
        (programs / 'steps.py').write_text("STEP = 30000  # of " + 'D' + ":/somewhere/else\n")
        self.refused('steps.py holds what stays at home, in line 1: a path. Take', self.keep, stack, programs=programs)
        (self.root / 'x.bin').write_bytes(b'\0\1' + NAMED.encode('utf-16-le'))
        self.refused('x.bin holds the name', self.keep, stack, data={'mask.npy': self.mask, 'x.bin': self.root / 'x.bin'})
        plain = tree(self.bare, self.root / 'jewelbeetle')      # a name of one plain word
        (programs / 'steps.py').write_text('STEP = 30000  # the jewelbeetle\n')
        self.refused('steps.py holds the name.*one plain word', self.keep, plain, programs=programs)
        self.assertFalse((stack / 'recipe').exists())
        self.assertFalse((plain / 'recipe').exists())

    def test_p_nothing_that_is_said_names_the_folder(self):
        for name in (NAMED, 'jewelbeetle'):
            stack = tree(self.full, self.root / name)
            engine_ = self.base / 'engine/engine.py'
            self.addCleanup(engine_.write_text, engine_.read_text())
            said = []

            def tell(f, *a, **k):
                out = io.StringIO()
                with contextlib.redirect_stdout(out), contextlib.suppress(render.Refused):
                    try:
                        said.append(repr(f(*a, **k)))
                    except render.Refused as why:
                        said.append(str(why))
                        self.assertTrue(why.__suppress_context__)        # nor what stood behind it
                        raise
                    finally:
                        said.append(out.getvalue())
            tell(bench.keep_recipe, stack)
            tell(self.keep, stack, 'more')
            tell(bench.run_recipe, stack)
            tell(bench.run_recipe, stack, 'mix')
            tell(bench.run_recipe, stack, 'mix', self.root / f'o{name[:3]}')
            tell(bench.run_recipe, stack, stack / 'recipe/none')
            tell(bench.run_recipe, stack, 'mix', stack / 'out')
            tell(bench.run_recipe, self.root / 'nowhere' / name)
            tell(self.keep, stack, 'other', data={'mask.npy': stack / 'no-such-file'})
            engine_.write_text("import sys; sys.exit('cannot read ' + sys.argv[3])")
            tell(bench.run_recipe, stack, 'mix', self.root / 'p')
            self.assertIn('cannot read the stack', ' '.join(said))
            self.assertIn('FileNotFoundError', ' '.join(said))
            self.assertEqual([s for s in said if name in s or name in s.replace('\\\\', '\\')], [])
            engine_.write_text(ENGINE)

    def test_f_what_does_not_give_the_chosen_picture_is_not_laid_down(self):
        stack, a = self.copy(self.bare), tifffile.imread(self.chosen)
        a[5, 7, 1] += 1
        tifffile.imwrite(self.root / 'near.tif', a, photometric='rgb')
        self.refused('1 of 10752 px differ, at most by 1 of 65535', self.keep, stack, pictures={'final.tif': self.root / 'near.tif'})
        self.assertFalse((stack / 'recipe').exists())
        self.assertEqual(list((self.base / 'home').glob('strehl-recipe-*')), [])

    def test_f_a_datum_that_is_the_picture_or_a_shot_is_refused(self):
        stack = self.copy(self.bare)
        self.refused('the chosen picture itself', self.keep, stack, data={'mask.npy': self.mask, 'x.tif': self.chosen})
        self.refused('called as a shot', self.keep, stack, data={'mask.npy': self.mask, 'x.ARW': self.mask})
        rows = [ROWS[0], ROWS[1] | {'arguments': ['0.5', 'final.dng'], 'gives': ['final.dng']}]
        self.refused('final.dng is called as a shot', self.keep, stack, rows=rows, pictures={'final.dng': self.chosen})

    def test_l_a_row_opens_only_what_it_names_and_never_the_bench(self):
        stack, programs = self.copy(self.bare), tree(self.programs, self.root / 'p')
        self.refused(r'mix.*opens crossed.tiff, which the row does not name', self.keep, stack,
                     rows=[ROWS[0] | {'reads': ['glossy.tiff', 'data/mask.npy']}, ROWS[1]])
        for text, words in (('import bench', 'imports the bench'),
                            ("__import__('ben' + 'ch')", 'imports the bench'),
                            ("import glob; open(glob.glob('../strehl-recipe-*/copy/chosen-final.tif')[0], 'rb')", 'opens chosen-final.tif'),
                            ("open('other.txt', 'w')", 'writes other.txt'),
                            ("import subprocess; subprocess.run(['cmd'])", 'starts a program')):
            with self.subTest(text):
                (programs / 'steps.py').write_text(text + '\nSTEP = 30000\n')
                self.refused(words, self.keep, stack, programs=programs)
        self.assertFalse((stack / 'recipe').exists())

    def test_the_strehl_is_kept_once_or_nothing_is(self):
        digest = make.sha(self.old)
        self.assertEqual([p.name for p in (self.base / 'kept' / digest).iterdir()], ['strehl' + self.old.suffix])
        self.assertIn(digest, (self.laid / 'recipe.toml').read_text())
        with mock.patch.dict(os.environ, BENCH_PROGRAM=str(self.newer)):        # the kept one is taken, whatever BENCH_PROGRAM names
            quiet(self.keep, self.copy(self.bare))
        self.refused('BENCH_KEPT names no folder', self.without_kept)
        (self.root / 'k').mkdir()
        with mock.patch.dict(os.environ, BENCH_KEPT=str(self.root / 'k'), BENCH_PROGRAM=str(self.newer)):
            stack = self.copy(self.bare)
            self.refused('Find that program, today', self.keep, stack)
            self.assertFalse((stack / 'recipe').exists())
            made = W._made

            def lost(*a, **k):
                got = made(*a, **k)
                (self.root / 'k' / digest / f'strehl{self.old.suffix}').unlink()
                return got
            with mock.patch.object(W, '_made', lost):
                self.refused('is not in that folder', self.keep, stack, program=self.old)
            self.assertFalse((stack / 'recipe').exists())

    def without_kept(self):
        with mock.patch.dict(os.environ):
            del os.environ['BENCH_KEPT']
            self.keep(self.stack, 'other')


class Runs(Case):
    edits = None

    def edited(self, was, now, file='recipe.toml', new=False):
        folder = self.edits if self.edits and not new else self.root / f'edited{len(list(self.root.iterdir()))}'
        if not folder.exists():
            self.edits = tree(self.laid, folder)
        text = (folder / file).read_bytes()             # as it stands: another line ending is a change too
        self.assertEqual(text.count(was.encode()), 1, was)
        (folder / file).write_bytes(text.replace(was.encode(), now.encode()))
        return folder

    def look(self, recipe, stack=None):
        return quiet(bench.run_recipe, stack or self.full, recipe)

    def test_g_it_comes_back_from_the_shots_in_a_python_that_knows_no_bench(self):
        self.assertEqual(self.look('mix'), [])
        out = self.root / 'out'
        env = {k: v for k, v in os.environ.items() if not k.startswith(('BENCH_', 'STREHL_', 'PYTHON'))}
        ran = subprocess.run([sys.executable, '-I', '-B', self.laid / 'make.py', '--kept', self.base / 'kept', '--out', out], env=env,
                             cwd=self.root, capture_output=True, text=True)
        self.assertEqual(ran.returncode, 0, ran.stdout + ran.stderr)
        self.assertIn('THE KEPT PICTURE', ran.stdout)
        self.assertTrue((tifffile.imread(out / 'final.tif') == tifffile.imread(self.chosen)).all())
        self.assertEqual(sorted(p.name for p in out.iterdir()), ['final.tif', 'made.json'])
        self.assertTrue(json.loads((out / 'made.json').read_text('utf-8'))['same'])

    def test_h_each_change_is_told_by_its_name_and_no_other(self):
        for was, now, file, said in (
                ('STREHL_PYRAMID_POOLED_EVIDENCE = "off"', 'STREHL_PYRAMID_POOLED_EVIDENCE = "on"', 'recipe.toml', 'the switch STREHL_PYRAMID_POOLED_EVIDENCE of the merge crossed was changed'),
                ('arguments = ["0.5"', 'arguments = ["0.6"', 'recipe.toml', 'the row tone was changed'),
                ('30000', '30001', 'steps.py', 'the program steps.py was changed'),
                ('what = "a mix', 'what = "the mix', 'recipe.toml', 'the line what of recipe.toml was changed'),
                ('end 0', 'end 1', 'placement-glossy.txt', 'the placement placement-glossy.txt was changed')):
            with self.subTest(said):
                self.assertEqual(self.look(self.edited(was, now, file, new=True)), [said])
        folder = self.edited('end 1', 'end 0', 'placement-glossy.txt')
        text = (folder / 'recipe.toml').read_text('utf-8').splitlines()
        at = next(i for i, row in enumerate(text) if row.startswith('strehl = '))
        text[at] = f'strehl = "{make.sha(self.newer)}"'
        (folder / 'recipe.toml').write_text('\n'.join(text), 'utf-8')
        (folder / 'data-mask.npy').write_bytes(b'x')
        (folder / 'more.py').write_text('')
        said = self.look(folder)
        self.assertEqual(said[:-1], ['the Strehl of the merge glossy was changed', 'the datum data-mask.npy was changed', 'the program more.py is new'])
        self.assertRegex(said[-1], '^the kept Strehl of the merge glossy is not in that folder')

    def test_h_a_changed_recipe_runs_only_for_a_reason_and_says_what_it_gave(self):
        folder = self.edited('STREHL_PYRAMID_POOLED_EVIDENCE = "off"', 'STREHL_PYRAMID_POOLED_EVIDENCE = "on"')
        self.refused('not what was kept: the switch STREHL_PYRAMID_POOLED_EVIDENCE of the merge crossed', bench.run_recipe, self.full, folder, self.root / 'out')
        self.assertFalse((self.root / 'out').exists())
        got = quiet(bench.run_recipe, self.full, folder, self.root / 'out', because='is the pooling needed')
        self.assertFalse(got.same)
        self.assertRegex(' '.join(got.said), 'the merge glossy: every pixel is the same the merge crossed IS ANOTHER')
        self.assertIn('ANOTHER PICTURE, NOT THE KEPT ONE', repr(got))
        self.assertEqual(json.loads((self.root / 'out/made.json').read_text('utf-8'))['because'], 'is the pooling needed')
        # a row by its reason, and one whose change moves nothing
        folder = self.edited('STREHL_PYRAMID_POOLED_EVIDENCE = "on"', 'STREHL_PYRAMID_POOLED_EVIDENCE = "off"')
        folder = self.edited('nothing is drawn', 'nothing at all is drawn')
        got = quiet(bench.run_recipe, self.full, folder, self.root / 'out2', because='a word')
        self.assertEqual((got.same, got.changed), (True, ['the row tone was changed']))
        self.assertIn('by a changed recipe', repr(got))

    def test_i_a_newer_strehl_changes_nothing_and_the_kept_one_alone_is_taken(self):
        with mock.patch.dict(os.environ, BENCH_PROGRAM=str(self.newer)):
            got = quiet(bench.run_recipe, self.full, 'mix', self.root / 'out')
            self.assertTrue(got.same, got)
            self.refused('the Strehl of the merge glossy is another', bench.run_recipe, self.full, 'mix', self.root / 'n', program=self.newer)
            got = quiet(bench.run_recipe, self.full, 'mix', self.root / 'n', program=self.newer, because='what does the new one give')
            self.assertFalse(got.same)
            kept = self.root / 'kept'
            tree(self.base / 'kept', kept)
            with mock.patch.dict(os.environ, BENCH_KEPT=str(kept)):
                program = next((kept / make.sha(self.old)).iterdir())
                program.write_bytes(self.newer.read_bytes())
                self.refused('is not the one that it was', bench.run_recipe, self.full, 'mix', self.root / 'o')
                program.unlink()
                self.refused('no other is taken in its place', bench.run_recipe, self.full, 'mix', self.root / 'o')
        self.assertFalse((self.root / 'o').exists())

    def test_j_a_shot_that_is_another_is_named(self):
        stack = self.copy()
        a, b, c = sorted(stack.glob('*.ARW'))[:3]
        whole = a.read_bytes()
        a.with_suffix('.straw').write_bytes(b'STRHARC1' + bytes(8) + hashlib.sha256(whole).digest() + b'packed')
        a.unlink()
        b.with_suffix('.straw').write_bytes(b'STRHARC3' + bytes(8) + hashlib.sha256(b'another').digest() + b'packed')
        b.unlink()
        moved = self.look('mix', stack)
        self.assertRegex('; '.join(moved), r'^made-0000.ARW was packed. Nothing of it is lost[^;]*; made-0004.ARW was packed. It does not give back[^;]*$')
        self.refused('^2 shots of this stack were packed.*made-0000.ARW was packed', bench.run_recipe, stack, 'mix', self.root / 'out', because='try it')
        a.with_suffix('.straw').unlink()
        for magic, words in ((b'STRHARC2', 'Nothing of it is lost'), (b'STRHARC3', 'It does not give back')):      # as Strehl calls it
            straw = Path(str(a) + '.straw')
            straw.write_bytes(magic + bytes(8) + hashlib.sha256(whole).digest() + b'packed')
            self.assertRegex(self.look('mix', stack)[0], f'^made-0000.ARW was packed. {words}')
            self.assertEqual(len(self.look('mix', stack)), 2)
            straw.unlink()
        a.write_bytes(whole)
        b.with_suffix('.straw').unlink()
        c.write_bytes(c.read_bytes()[:-1] + b'?')
        (stack / 'made-0009.ARW').write_bytes(b'new')
        self.assertEqual(self.look('mix', stack), ['made-0004.ARW is gone', 'made-0009.ARW is new'])
        (stack / 'made-0009.ARW').unlink()
        b.write_bytes((self.bare / b.name).read_bytes())
        self.assertEqual(self.look('mix', stack), [f'{c.name} was changed: its size is the same, its bytes are not'])

    def test_j_a_compacted_stack_is_refused_and_the_cause_is_named(self):
        """As the library's Compact leaves it: another name where the shot was an ARW, the same name where it was packed before."""
        packed = lambda of: b'STRHARC3' + bytes(8) + b'r' * 32 + bytes(8) + of + b'rounded'
        stack = self.copy()
        for a in sorted(stack.glob('*.ARW')):
            Path(str(a) + '.straw').write_bytes(packed(hashlib.sha256(a.read_bytes()).digest()))
            a.unlink()
        self.assertEqual({m.split(' was ')[1] for m in self.look('mix', stack)}, {make.COMPACTED.removeprefix(' was ')})
        for because in (None, 'what does it give'):
            self.refused('^THIS STACK WAS COMPACTED since the recipe was kept, 16 of its shots, the first made-0000.ARW.*as chosen-[.]{3}$', bench.run_recipe, stack, 'mix',
                         self.root / 'out', because=because)
            ran = self.alone(stack / 'recipe/mix', '--out', self.root / 'out', *(('--because', because) if because else ()))
            self.assertRegex(ran.stderr, '^REFUSED: THIS STACK WAS COMPACTED')
        self.assertFalse((self.root / 'out').exists())
        shots, folder = self.root / 'shots', self.root / 'f'
        shots.mkdir()
        folder.mkdir()
        one, raw = shots / 'x.ARW.straw', hashlib.sha256(b'raw').digest()
        one.write_bytes(b'STRHARC2' + bytes(8) + raw + b'packed, and long enough to be whole')
        (folder / 'shots.json').write_text(json.dumps(make.shots_of(shots)))
        one.write_bytes(packed(raw))
        self.assertEqual(make.shots_changed(folder, shots), ['x.ARW.straw' + make.COMPACTED])
        one.write_bytes(packed(b'o' * 32))
        self.assertEqual(make.shots_changed(folder, shots), ['x.ARW.straw was made smaller, and that is not the shot any more'])

    def test_r_what_it_takes_of_python_is_written_down(self):
        python = make.recipe(self.laid)['python']
        self.assertEqual(python['python'], '.'.join(map(str, sys.version_info[:3])))
        self.assertRegex(python['system'], r'^\w+ \w+$')
        self.assertRegex(python['numpy'], rf'^{re.escape(np.__version__)}, files [0-9a-f]{{16}}$')
        self.assertIn('scipy', W._packages({'scipy'}))
        needs = lambda n: ['psutil>=1; python_version>"3"', 'scipy; extra == "all"', 'not-on-this-pc; sys_platform == "x"'] if n == 'tifffile' else None
        with mock.patch.object(make.importlib.metadata, 'requires', needs):          # and what they bring, but not what one may ask for besides
            self.assertEqual(set(W._packages(set())), {'python', 'system', 'numpy', 'tifffile', 'psutil'})
        # the same version, and other files in it
        r = {'python': python | {'numpy': f'{np.__version__}, files {"0" * 16}'}}
        self.assertRegex(make.others(r)[0], '^numpy was .*, files 0{16}, and is ')
        self.assertIn('every package, and Python, lies in BENCH_KEPT', self.said.getvalue())

    def test_r_a_look_names_what_the_store_lacks(self):
        kept, version = self.root / 'kept', re.escape(np.__version__)
        tree(self.base / 'kept', kept)
        with mock.patch.dict(os.environ, BENCH_KEPT=str(kept)):
            self.assertEqual(self.look('mix'), [])
            (kept / make.sha(self.old) / f'strehl{self.old.suffix}').unlink()
            said = io.StringIO()
            with contextlib.redirect_stdout(said):
                self.assertEqual(bench.run_recipe(self.full), ['mix'])
            self.assertIn('mix: the kept Strehl of the merge glossy is not in that folder', said.getvalue())         # the list says it, too
            self.assertEqual([re.sub(':.*', '', g) for g in self.look('mix')], [f'the kept Strehl of the merge {n} is not in that folder' for n in self.merges])
            self.assertIn('is not in that folder', self.alone(self.laid, '--kept', kept).stdout)
            tree(self.base / 'kept' / make.sha(self.old), kept / make.sha(self.old), dirs_exist_ok=True)
            next(kept.glob('python/python-*')).unlink()
            whole = (kept / 'python/numpy.whl').read_bytes()
            (kept / 'python/numpy.whl').write_bytes(whole[:len(whole) // 2])                    # half fetched
            lacks = self.look('mix')
            self.assertEqual(len(lacks), 3)
            self.assertRegex(' '.join(lacks), rf'^cannot be read in BENCH_KEPT.*numpy\.whl.*not in BENCH_KEPT: numpy {version}\..*pip download .* numpy=={version} .*'
                             rf'Python {re.escape(sys.version.split()[0])} itself')
            (kept / 'python/numpy.whl').write_bytes(whole.replace(b'numpy/__init__.py,', b'numpy/__init__.pz,', 1))       # whole, and one byte is another
            self.assertRegex(self.look('mix')[0], '^cannot be read in BENCH_KEPT.*numpy.whl|^not in BENCH_KEPT: numpy')
            # and keep_recipe says it before it lays anything; it ends without an error
            (kept / 'python/numpy.whl').write_bytes(whole[:len(whole) // 2])
            said = io.StringIO()
            with mock.patch.object(W, '_lay', lambda *a: a[1:] and self.fail_as(W.Refused('here it would be laid'))), contextlib.redirect_stdout(said), \
                    self.assertRaisesRegex(W.Refused, 'here it would be laid'):
                self.keep(self.copy(self.bare))
            self.assertRegex(said.getvalue(), r'(?s)numpy\.whl.*not in BENCH_KEPT: numpy')
            self.assertEqual(quiet(self.keep, self.stack).where, 'recipe/mix')

    @staticmethod
    def fail_as(why):
        raise why

    def test_r_a_kept_package_is_known_by_what_is_in_it(self):
        """The file that pip fetches lists its own files with their hashes; what pip made of it lists the same, and some of its own."""
        python, place = W._packages(set()), self.root / 'kept'
        (place / 'python').mkdir(parents=True)
        lack = [n for n in python if n not in ('python', 'system')]
        packages = lambda said: [w.split()[0] for s in said if s.startswith('not in BENCH_KEPT: ') and 'pip' in s for w in s.partition(': ')[2].partition('. On')[0].split(', ')]
        with mock.patch.dict(os.environ, BENCH_KEPT=str(place)):
            self.assertEqual(packages(W._not_kept(python)), lack)
            record = make.importlib.metadata.distribution('numpy').read_text('RECORD')
            theirs = [r for r in record.splitlines() if not r.startswith('..') and '__pycache__' not in r] + ['numpy-0.dist-info/WHEEL,sha256=x,1', 'numpy-0.data/s,sha256=x,1']
            with zipfile.ZipFile(place / 'python/any-name.whl', 'w') as z:
                z.writestr('numpy-0.dist-info/RECORD', '\n'.join(theirs))
            self.assertEqual(packages(W._not_kept(python)), [n for n in lack if n != 'numpy'])
            with zipfile.ZipFile(place / 'python/any-name.whl', 'w') as z:
                z.writestr('numpy-0.dist-info/RECORD', '\n'.join(t for t in theirs if not t.startswith('numpy/version.py')))      # one file less
            self.assertEqual(packages(W._not_kept(python)), lack)

    def test_j_a_packed_shot_that_was_unpacked_is_named(self):
        shots, folder = self.root / 'shots', self.root / 'f'
        shots.mkdir()
        folder.mkdir()
        (shots / 'x.ARW.straw').write_bytes(b'STRHARC1' + bytes(8) + hashlib.sha256(b'raw').digest() + b'packed')
        (folder / 'shots.json').write_text(json.dumps(make.shots_of(shots)))
        self.assertEqual(make.shots_changed(folder, shots), [])
        (shots / 'x.ARW.straw').unlink()
        (shots / 'x.ARW').write_bytes(b'raw')
        self.assertRegex(make.shots_changed(folder, shots)[0], '^x.ARW.straw was unpacked. Packed again it is the shot that was kept$')
        (shots / 'x.ARW').write_bytes(b'war')
        self.assertRegex(make.shots_changed(folder, shots)[0], '^x.ARW.straw was unpacked. What lies there is not')

    def test_k_a_recipe_from_elsewhere_names_no_place_to_write(self):
        target = self.root / 'written.txt'
        for was, now, words in (('arguments = ["--merge"', f'arguments = ["--index-map", {json.dumps(str(target))}, "--merge"', "asks for '--index-map'"),
                                ('arguments = ["--merge", "pyramid"', f'arguments = ["--merge", {json.dumps(str(target))}', 'no plain word'),
                                ('STREHL_DECODE_THREADS = "4"', f'STREHL_HIGHLIGHT_REPORT = {json.dumps(str(target))}', 'names a place'),
                                ('STREHL_DECODE_THREADS = "4"', 'STREHL_WARPMAP = "x"', 'no switch that a recipe may set')):
            folder = tree(self.laid, self.root / f'edited{len(list(self.root.iterdir()))}')
            text = (folder / 'recipe.toml').read_bytes().decode()
            self.assertGreater(text.count(was), 0, was)
            (folder / 'recipe.toml').write_bytes(text.replace(was, now, 1).encode())
            (folder / 'seal.json').write_text(json.dumps(make.parts(folder)))
            with self.subTest(words):
                self.assertEqual(self.look(folder), [])
                self.refused(words, bench.run_recipe, self.full, folder, self.root / 'out', because='a friend sent it')
                ran = self.alone(folder, '--out', self.root / 'out', '--shots', self.full, '--because', 'a friend sent it')
                self.assertRegex(ran.stderr, words)
                self.assertFalse(target.exists() or (self.root / 'out').exists())

    def test_k_one_row_by_itself_writes_into_no_folder_of_shots(self):
        other = self.copy(self.bare)
        for n, m in self.merges.items():
            shutil.copyfile(Path(m['folder'], 'master.tiff'), other / f'{n}.tiff')
        (other / 'data').mkdir()
        shutil.copyfile(self.laid / 'data-mask.npy', other / 'data/mask.npy')
        before = look.snapshot(other)
        self.assertRegex(self.alone(self.laid, '--row', 'mix', '--at', other).stderr, 'REFUSED: nothing is written among')
        self.assertEqual(look.snapshot(other), before)

    def test_k_make_py_writes_into_no_folder_of_shots(self):
        other = self.copy(self.bare)
        (self.root / 'StrehlCaptures').mkdir()
        before = look.snapshot(other)
        for out in (other / 'new', other / 'a/b/new', self.full / 'new', self.root / 'StrehlCaptures/new'):
            for words in (('--out', out), ('--only', 'row:mix', '--work', out), ('--only', 'end', '--work', self.root / 'w', '--out', out)):
                with self.subTest(str(words)):
                    ran = self.alone(self.laid, *words)
                    self.assertRegex(ran.stderr, 'REFUSED: nothing is written among')
                    self.assertFalse(out.exists())
        self.refused('nothing is written among shots', bench.run_recipe, self.full, 'mix', other / 'new')
        self.assertEqual(look.snapshot(other), before)

    def test_q_another_picture_is_said_aloud_and_not_given(self):
        engine_ = self.base / 'engine/engine.py'
        self.addCleanup(engine_.write_text, engine_.read_text())
        engine_.write_text(ENGINE.replace('    a += len(', '    a[3, 4] += .001\n    a += len('))      # as another driver would
        self.assertEqual(self.look('mix'), [])
        self.refused(r'came out as ANOTHER PICTURE.*picture final.tif IS ANOTHER: \d+ of 10752 px differ', bench.run_recipe, self.full, 'mix', self.root / 'out')
        ran = self.alone(self.laid, '--out', self.root / 'out')
        self.assertEqual((ran.returncode, 'ANOTHER PICTURE' in ran.stderr), (1, True), ran.stderr)
        self.assertFalse((self.root / 'out').exists())
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            got = bench.run_recipe(self.full, 'mix', self.root / 'out', because='what does this PC give')
        self.assertFalse(got.same)
        self.assertRegex(said.getvalue(), 'ANOTHER PICTURE, NOT THE KEPT ONE')
        self.assertTrue(got.files[0].is_file())

    def test_q_no_variable_that_nobody_named_reaches_a_row(self):
        stack, programs = self.copy(self.bare), tree(self.programs, self.root / 'p')
        (programs / 'steps.py').write_text("import os\nSTEP = 30000 - int(os.environ.get('ANY_VARIABLE', '0'))\n")
        quiet(self.keep, stack, programs=programs)
        with mock.patch.dict(os.environ, ANY_VARIABLE='9'):
            self.assertTrue(quiet(bench.run_recipe, stack, 'mix', self.root / 'out').same)
            self.assertIn('THE KEPT PICTURE', self.alone(stack / 'recipe/mix', '--out', self.root / 'out2', ANY_VARIABLE='9').stdout)

    def test_k_a_recipe_that_this_pc_never_saw_is_not_run(self):
        folder = self.edited('STREHL_PYRAMID_POOLED_EVIDENCE = "off"', 'STREHL_PYRAMID_POOLED_EVIDENCE = "on"')
        (folder / 'seal.json').write_text(json.dumps(make.parts(folder)))       # somebody sealed what he changed
        self.assertEqual(self.look(folder), [])
        self.refused('has never seen this recipe', bench.run_recipe, self.full, folder, self.root / 'out')
        self.assertFalse((self.root / 'out').exists())

    def test_the_bench_and_the_packages_that_are_others_are_told(self):
        told = lambda: bench.run_recipe(self.full, 'mix')
        text = io.StringIO()
        with mock.patch.object(W, 'HANDS', W.HANDS), mock.patch.object(W, '_bench', lambda: {
                'commit': 'f' * 40, 'files': W_FILES | {'pace.py': '0'}}), contextlib.redirect_stdout(text):
            self.assertEqual(told(), [])
        self.assertRegex(text.getvalue(), r'pace\.py changed since commit \w+ \(here fffffffff\)')
        r = make.recipe(self.laid)
        self.assertRegex(r['bench']['commit'], '^[0-9a-f]{40}$')
        self.assertEqual(W._other_bench(r), [])
        real = make.importlib.metadata.distribution
        with mock.patch.object(make.importlib.metadata, 'distribution', lambda n: mock.Mock(version='9.9', read_text=lambda _: '') if n == 'numpy' else real(n)):
            self.assertRegex(self.look('mix')[0], rf'^numpy was {re.escape(np.__version__)}, files \w+, and is 9.9, files \w+$')      # in the list that comes back, too
            self.assertTrue(quiet(bench.run_recipe, self.full, 'mix', self.root / 'out').same)       # and no hindrance where no pixel moves
        self.assertEqual(make.others(r | {'python': r['python'] | {'numpy': '1.0'}}), [f'numpy was 1.0, and is {r["python"]["numpy"]}'])
        git = subprocess.run(['git', 'hash-object', '--path=scripts/bench/pace.py', str(HERE / 'bench/pace.py')], capture_output=True, text=True, cwd=HERE)
        if git.returncode == 0:
            self.assertEqual(git.stdout.strip(), r['bench']['files']['pace.py'])       # the name under which git gives it back

    def test_the_pages_say_what_the_door_is_not(self):
        flat = lambda text: ' '.join(text.split())
        self.assertRegex(flat(bench.keep_recipe.__doc__), r'guards against a mistake and not against intent: it cannot stop a script of yours that writes into a '
                         r'capture with open\(\) or by other means, nor one that calls the laying with a changed list')
        self.assertRegex(flat(bench.keep_recipe.__doc__), 'Cannot: prove that a picture was made from the shots. It refuses a plain copy, and no more')
        self.assertRegex(flat(bench.keep_recipe.__doc__), 'cut off within some 70 millionths of a second, in which recipe/ itself is made, .* it would show nothing being taken, and this stack first '
                         'among the finished ones')
        self.assertRegex(flat(bench.keep_recipe.__doc__), 'lays a second name of a foreign file at the place of its picture in the working folder: Strehl writes through that')
        self.assertRegex(flat(bench.clear_home.__doc__), r'A file that somebody lays into that cache while Strehl works goes with it, if it has no ending, or one that Strehl uses there \(.txt, .json, .bin and others\): '
                         'that cannot be told from Strehl.s own. So a picture without an ending goes too. Each name that goes from the cache is said')
        self.assertRegex(flat(bench.keep_recipe.__doc__), 'The net does not hear a package in C that writes by itself, .* nor anything once a line has switched it off. What keeps the stack is not the net')
        self.assertNotRegex(flat(bench.keep_recipe.__doc__), 'however it is')
        self.assertRegex(flat(bench.keep_recipe.__doc__), 'BENCH_HOME holds each merge twice, .*after an end by force clear_home does that')
        self.assertRegex(flat(bench.run_recipe.__doc__), 'tried on NTFS and on ReFS. Where the mark cannot be set, .* the row is not run, and the call says so')
        self.assertIn('no program stops a script of yours that writes there', flat(bench.help_text('guards') if hasattr(bench, 'help_text') else sys.modules['bench.help'].guards()))

    def test_nothing_is_written_into_the_stack_by_a_run(self):
        before = listing(self.full)
        self.refused('nothing is written among shots', bench.run_recipe, self.full, 'mix', self.full / 'out')
        quiet(bench.run_recipe, self.full, 'mix', self.root / 'out')
        self.assertEqual(listing(self.full), before)


W_FILES = W._bench()['files']


@unittest.skipUnless(PROGRAM, 'NOT RUN: name a built strehl in BENCH_PROGRAM')
class Real(unittest.TestCase):
    """The made stack from its shots by the true Strehl, twice: when it is kept, and again by the folder's own program."""

    def test_the_made_stack_comes_back(self):
        root = Path(tempfile.mkdtemp(prefix='real-', dir=TEMP)).resolve()
        self.addCleanup(gone, COPIED)
        self.addCleanup(lambda: COPIED.extend((root / NAMED).glob('*.straw')))
        (root / 'home').mkdir()
        (root / 'kept').mkdir()
        env = {'BENCH_HOME': str(root / 'home'), 'BENCH_KEPT': str(root / 'kept'), 'BENCH_PROGRAM': PROGRAM} | ({'BENCH_LOCKS': LOCKS} if LOCKS else {})
        stack = root / NAMED
        tree(bench.made_stack(MADE).stack, stack)
        with mock.patch.dict(os.environ, env):
            seen = {n: render.fold(stack, switches=s) for n, s in (('all', None), ('loose', {'STREHL_PYRAMID_POOLED_EVIDENCE': 'off'}))}
            self.assertNotEqual(seen['all']['master'], seen['loose']['master'])
            masters = {f'{n}.tiff': Path(s['folder'], 'master.tiff') for n, s in seen.items()}
            place = stack / bench.keep_recipe(stack, 'both', 'the made beetle, with pooled evidence and without', merges=seen, pictures=masters).where
            self.assertNotIn(b'little beetle', b''.join(p.read_bytes() for p in place.rglob('*') if p.is_file()))
            got = bench.run_recipe(stack, 'both', root / 'out')
            print(got)
            self.assertTrue(got.same)
            # the folder's own program by itself, and what it leaves among the temporary files
            (root / 'temp').mkdir()
            with render.whole('make.py of a kept recipe by itself', stack):
                ran = subprocess.run([sys.executable, '-E', '-B', str(place / 'make.py'), '--strehl', PROGRAM, '--out', str(root / 'alone')],
                                     env=render.clean() | {'TEMP': str(root / 'temp'), 'TMP': str(root / 'temp')}, capture_output=True, encoding='utf-8', errors='replace')
            print('make.py by itself:', ran.returncode, ran.stdout[-300:], ran.stderr[-300:].replace(str(stack), 'the stack'))
            self.assertEqual(ran.returncode, 0)
            self.assertEqual([p for at in (root / 'temp', root / 'home') for p in at.rglob('*') if 'strehl-recipe-' in str(p)], [])      # nothing is left, here or there
            folder = tree(place, root / 'edited')
            text = (folder / 'recipe.toml').read_text('utf-8')
            self.assertEqual(text.count('STREHL_PYRAMID_POOLED_EVIDENCE = "off"'), 1)
            (folder / 'recipe.toml').write_text(text.replace('STREHL_PYRAMID_POOLED_EVIDENCE = "off"', 'STREHL_PYRAMID_POOLED_EVIDENCE = "on"'), 'utf-8')
            got = bench.run_recipe(stack, folder, root / 'out2', because='the control: one switch')
            print(got)
            self.assertEqual((got.same, got.changed), (False, ['the switch STREHL_PYRAMID_POOLED_EVIDENCE of the merge loose was changed']))
            # Is the kept placement taken, or reckoned anew? Two planes change places: if it is taken, the merge is another.
            map_ = tree(place, root / 'moved') / 'placement-all.txt'
            rows = map_.read_text('utf-8').split('\n')
            a, b = (next(i for i, row in enumerate(rows) if row.startswith(f'{k} placed ')) for k in (2, 13))
            rows[a], rows[b] = '2' + rows[b][2:], '13' + rows[a][1:]
            map_.write_text('\n'.join(rows), 'utf-8', newline='\n')
            got = bench.run_recipe(stack, root / 'moved', root / 'out3', because='the control: the placement')
            print(got)
            self.assertEqual(got.changed, ['the placement placement-all.txt was changed'])
            self.assertRegex(got.said[0], 'IS ANOTHER')
            self.assertRegex(got.said[1], 'every pixel is the same')
            # The true compaction, on this copy: the recipe stays with every byte and time, and names each shot that it lost.
            before = {k: v for k, v in look.snapshot(stack).items() if k.startswith('recipe/')}
            (stack / 'result.json').write_text('{}')            # compaction asks for the end of a capture
            ran = subprocess.run([PROGRAM, 'compact', str(stack), '--apply'], env=render.clean(), capture_output=True, encoding='utf-8', errors='replace')
            print('compact:', ran.returncode, len(list(stack.glob('*.ARW.straw'))), 'packed;', ran.stderr[-300:].replace(str(stack), 'the stack'))
            self.assertEqual({k: v for k, v in look.snapshot(stack).items() if k.startswith('recipe/')}, before)
            self.assertEqual(ran.returncode, 0)
            said = bench.run_recipe(stack, 'both')
            self.assertEqual(len([g for g in said if make.COMPACTED in g]), 64)
            with self.assertRaisesRegex(render.Refused, 'THIS STACK WAS COMPACTED since the recipe was kept, 64 of its shots'):
                bench.run_recipe(stack, 'both', root / 'out4', because='what does it give')
            # and why no reason helps: the true Strehl does not take the kept placement beside them
            (root / 'w').mkdir()
            ran = subprocess.run([sys.executable, '-E', '-B', str(stack / 'recipe/both/make.py'), '--only', 'merge:all', '--shots', str(stack), '--strehl', PROGRAM,
                                  '--room', str(root / 'w'), '--work', str(root / 'w/new')], env=render.clean(), capture_output=True, encoding='utf-8', errors='replace')
            print('the placement beside compacted shots:', ran.returncode, ran.stderr[-600:].replace(str(stack), 'the stack'))
            self.assertNotEqual(ran.returncode, 0)


def what_is_left(folder):
    """What this set leaves, in words that are true: it looks."""
    n = sum(f.lower().endswith(closed.SHOTS) for _, _, files in os.walk(folder) for f in files)
    return f'left by this test, with {n or "no"} file{"s" * (n != 1)} called as a shot is in it, all drawn or made up here: {folder}' if n else \
        f'left by this test, with no file in it that is called as a shot is: {folder}'


def clear_up(folder):
    """At the end, also of a set that failed: the drawn shots go, by their names, and each link, so that nobody who clears the rest walks through one."""
    for at, folders, files in os.walk(folder):
        gone([Path(at, f) for f in files if f.lower().endswith(closed.SHOTS)])
        for n in folders:
            if os.path.isjunction(Path(at, n)):
                os.rmdir(Path(at, n))


if __name__ == '__main__':
    atexit.register(lambda: print(what_is_left(TEMP), file=sys.stderr))
    atexit.register(clear_up, TEMP)                         # it runs first
    unittest.main()

"""The seven guards, attacked: does anything that nobody can take back happen to a careless caller?

Run: python scripts/test-bench-guards.py. No strehl, no graphics card, no capture: a made-up engine of a few lines
stands in, and every shot, master and library here was written by this file into a folder of its own. What each attack
is, and what it found before the mends: experiments/agent-toolbox-build/guards/README.md.
"""
import contextlib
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
import textwrap
import threading
import time
import types
import unittest
from unittest import mock

import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
PLACE = Path(os.environ.get('STREHL_TEST_TMP') or HERE.parent / 'target' / 'test-temp')       # and not the PC's TEMP
PLACE.mkdir(parents=True, exist_ok=True)
TEMP = tempfile.TemporaryDirectory(prefix='bench-guards-', dir=PLACE, ignore_cleanup_errors=True)
ROOT = Path(TEMP.name).resolve()
os.environ['BENCH_STORE'] = str(ROOT / 'store')
os.environ['BENCH_LOCKS'] = str(ROOT / 'locks')
(ROOT / 'locks/queue').mkdir(parents=True)
for name in ('BENCH_SHELF', 'BENCH_AUTHOR', 'BENCH_HOME', 'BENCH_HISTORY'):
    os.environ.pop(name, None)
import bench                                                                                       # noqa: E402
from bench import history, look as _, made, offer as __, page, photograph as ph, place, recipe, render, small   # noqa: E402, F401
from bench import closed, develop as ___                                                           # noqa: E402, F401
S, ST = sys.modules['bench.shelf'], sys.modules['bench.studies']
D, LOOK, OFFER = (sys.modules[f'bench.{n}'] for n in ('develop', 'look', 'offer'))
D.pace.ONE = f'strehl-bench-test-{ROOT.name}'                   # not the PC's own: a real job may wait for that now

# An engine of a few lines. It writes down the environment that it was started in, and answers as far as the bench reads.
ENGINE = r'''
import json, os, pathlib, sys, time
import numpy as np
words, here = sys.argv[1:], pathlib.Path(__file__).resolve().parent
of = lambda name: words[words.index(name) + 1]
with open(here / f'seen-{time.time_ns()}-{os.getpid()}.json', 'w') as f:
    json.dump({'words': words, 'env': dict(os.environ)}, f)
if words[0] == 'develop':
    import tifffile
    out, plate = pathlib.Path(of('--out')), json.loads(pathlib.Path(of('--recipe')).with_suffix('.plate').read_text())['plate']
    with tifffile.TiffFile(words[1]) as t:
        W, H = t.pages[0].imagewidth, t.pages[0].imagelength
    w, h = (round((plate['max'][k] - plate['min'][k]) * (W, H)[k]) for k in (0, 1))
    if plate['turns'] % 2:
        w, h = h, w
    if (here / 'slow').exists():
        out.write_bytes(b'half a pict')
        (here / 'started').write_text('')
        time.sleep(float((here / 'slow').read_text()))
    if (here / 'fails').exists():
        out.write_bytes(b'half a pict')
        sys.exit(3)
    a = np.full((h, w, 3), 9000, np.uint16)
    if out.suffix == '.jpg':
        import cv2
        out.write_bytes(cv2.imencode('.jpg', (a // 257).astype(np.uint8))[1].tobytes())
    else:
        tifffile.imwrite(out, a, photometric='rgb', metadata=None, description='recipe: ' + pathlib.Path(of('--recipe')).read_text())
    if (here / 'marked').exists():
        pathlib.Path(str(out) + '.made.toml').write_text('the record of the picture made now')
    print('colour limit    : knee=0.5 (3f000000)')
elif words[0] == 'stack':
    import hashlib
    sha = lambda b: hashlib.sha256(b).hexdigest()
    place, store = [int(v) for v in of('--keep-window').split(',')][:4], pathlib.Path(of('--window-store'))
    kept, n, data, frames = store / ('kept-%d-%d' % tuple(place[:2])), 16, b'', []
    kept.mkdir(exist_ok=True)
    for k in range(2):
        blocks = []
        for _ in range(5):
            block = np.full(n * n, 100 + k, '<u2').tobytes()
            blocks.append([len(data), 0, sha(block)])
            data += block
        frames.append({'plane': k, 'chunk': 0, 'beta': [], 'blocks': blocks})
    whole = np.full((4, n, n), 100, '<f4').tobytes()
    about = json.dumps({'form': 3, 'build': 'b', 'rect': [0, 0, n, n], 'grid': [2 * n, 2 * n], 'place': place, 'recipe': {},
        'sites': [[0, 0, 0], [1, 0, 1], [0, 1, 1], [1, 1, 2]], 'thresholds': [1.0], 'whole_sha256': sha(whole), 'frames': frames,
        'switches': {}}).encode()
    for name, what in (('planes.bin', data), ('whole.f32', whole), ('window.json', about), ('window.sha256', sha(about).encode())):
        (kept / name).write_bytes(what)
    print('alignment       : ON (solved), reference frame 1, 2 placed / 0 refused, 0.2 s\ngpu fold        : ON, a card')
    print('kept window     : %s (2 planes)' % kept, flush=True)
    if (here / 'slow').exists():
        (here / f'started-{place[0]}').write_text('')
        time.sleep(float((here / 'slow').read_text()))
elif words[0] == 'window':
    out, n = pathlib.Path(of('--out')), 16
    out.mkdir()
    np.full((4, n, n), 100, '<f4').tofile(out / 'light-card.f32')
    np.ones((n, n), '<f4').tofile(out / 'chosen-card-0.f32')
    (out / 'fold.json').write_text(json.dumps({'at': [0, 0], 'size': [n, n], 'levels': [[n, n]], 'card': {'judged': [True]},
                                               'same_build': True}))
else:
    print(json.dumps({'refused': 'this is no history'}))
'''
# A study of a few lines: it writes the picture's size, as every study does, through the kit of studies/.
STUDY = r'''"""How large is it?"""
import os, pathlib, sys, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit
G = kit.given(__file__, wait=0.)
kit.new(G, 'size.txt').write_text(os.environ.get('LOCALAPPDATA', ''))
time.sleep(G.wait)
kit.done(G, 'nothing', 'size.txt')
'''
# A door to the history that says yes to everything, and writes down what it was asked and in which environment.
DOOR = r'''
import json, os, pathlib, sys, time
ask, here = json.loads(sys.stdin.read()), pathlib.Path(__file__).resolve().parent
(here / f'asked-{time.time_ns()}.json').write_text(json.dumps({'ask': ask, 'env': dict(os.environ)}))
settings = {'version': 1, 'global': {}, 'regions': []}
print(json.dumps({'settings': settings, 'lines': [], 'end': [1, 'c'], 'done': {'lines': [1], 'author': 'agent', 'took': None, 'waits': [], 'same': False, 'unseen': []},
                  'found': None, 'unseen': []}))
'''


def quiet(f, *given, **named):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
        got = f(*given, **named)
    return got, out.getvalue()


def seen(folder):
    """Every file under a folder with its bytes and its time of change: what an attack must leave as it was."""
    return {str(p.relative_to(folder)): (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns)
            if p.is_file() else 'folder' for p in sorted(folder.rglob('*'))}


def link(at, to):
    """A folder under another name, as a person makes one to save room: a junction, which needs no rights."""
    if os.name == 'nt':
        subprocess.run(['cmd', '/c', 'mklink', '/J', str(at), str(to)], check=True, capture_output=True)
    else:
        os.symlink(to, at, target_is_directory=True)
    return at


class Guards(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='g-', dir=ROOT, ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.store = self.root / 'store'
        self.engine = self.root / 'engine'
        self.engine.mkdir()
        (self.engine / 'engine.py').write_text(ENGINE, 'utf-8')
        self.program = self.engine / ('strehl.cmd' if os.name == 'nt' else 'strehl')
        self.program.write_text(f'@"{sys.executable}" -B "%~dp0engine.py" %*\r\n' if os.name == 'nt' else
                                f'#!/bin/sh\nexec "{sys.executable}" -B "$(dirname "$0")/engine.py" "$@"\n')
        self.program.chmod(0o755)
        self.real = self.root / 'own local'                         # where a person's own settings would lie
        self.real.mkdir()
        self.mine = self.root / 'my pictures'
        self.mine.mkdir()
        self.shots = self.root / 'the shots of a beetle'
        (self.shots / 'notes').mkdir(parents=True)
        for k in range(3):
            (self.shots / f'made-{k:04}.ARW').write_bytes(b'a shot that nobody can take again %d' % k)
        (self.shots / 'events.jsonl').write_text('{}\n')
        self.library = self.root / 'library'
        self.library.mkdir()
        (self.library / 'chosen.jpg').write_bytes(b'a finished picture')
        env = mock.patch.dict(os.environ, {'BENCH_STORE': str(self.store), 'BENCH_PROGRAM': str(self.program),
                                           'LOCALAPPDATA': str(self.real)})
        env.start()
        self.addCleanup(env.stop)
        for what, name, value in ((closed, 'areas', lambda: [self.library]), (LOOK, 'gone_black', lambda p: []),
                                  (OFFER, 'gone_black', lambda p: []), (render, 'available', lambda: 64), (D.pace, 'available', lambda: 64),
                                  (D.pace, 'room', lambda: (200., 200.))):
            patch = mock.patch.object(what, name, value)
            patch.start()
            self.addCleanup(patch.stop)
        self.store.mkdir()
        self.before = seen(self.shots), seen(self.library)

    def untouched(self):
        self.assertEqual((seen(self.shots), seen(self.library)), self.before)

    def master(self, name='beetle', at=None):
        a = np.full((40, 60, 3), .2, np.float32)
        return small.write((at or self.root / 'masters') / name / 'master.tiff', a)

    def stack(self, name='beetle', **more):
        file = ph.home() / 'stacks.json'
        known = ph.read(file, {'stacks': {}})
        known['stacks'][name] = {'renders': [str(self.master(re.sub(r'\W', '-', name)))]} | more
        ph.write(file, known)
        return quiet(bench.stack, name)[0]

    def child(self, text, *words, **env):
        """Another program with this bench."""
        head = f"import sys; sys.path.insert(0, {str(HERE)!r}); import bench, pathlib, os\nfrom bench import photograph as ph\n"
        return subprocess.Popen([sys.executable, '-B', '-c', head + textwrap.dedent(text), *map(str, words)],
                                env=os.environ | env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

    def roomy(self):
        """What a program's environment gets so that 64 GB of memory are free there, whatever this PC has: the bench ends an engine under 10."""
        site = self.root / 'site'                                                # a Python that starts reads what lies here
        site.mkdir(exist_ok=True)
        (site / 'sitecustomize.py').write_text('import psutil\nreal = psutil.virtual_memory\npsutil.virtual_memory = lambda: real()._replace(available=64 * 2 ** 30)\n')
        return {'PYTHONPATH': str(site)}

    # ---- 1. the shots ------------------------------------------------------------------------------------------

    def door(self):
        """A made-up door to the history. Gives back what it was asked so far."""
        (self.engine / 'door.py').write_text(DOOR, 'utf-8')
        file = self.engine / ('door.cmd' if os.name == 'nt' else 'door')
        file.write_text(f'@"{sys.executable}" -B "%~dp0door.py" %*\r\n' if os.name == 'nt' else
                        f'#!/bin/sh\nexec "{sys.executable}" -B "$(dirname "$0")/door.py" "$@"\n')
        file.chmod(0o755)
        os.environ['BENCH_HISTORY'] = str(file)             # the patch of setUp takes it away again
        return lambda: [json.loads(p.read_text()) for p in sorted(self.engine.glob('asked-*.json'))]

    def ways_in(self):
        """The folder of the shots by every name that a careless caller may give it."""
        yield 'as it is', self.shots
        yield 'a folder inside it', self.shots / 'notes'
        yield 'a new folder deep inside it', self.shots / 'out' / 'deeper'
        yield 'a path that climbs', self.mine / '..' / self.shots.name
        yield 'a link', link(self.root / 'a link', self.shots)
        yield 'a link to a folder inside', link(self.root / 'another link', self.shots / 'notes')
        yield 'other letters', Path(str(self.shots).swapcase()) if os.name == 'nt' else self.shots
        if os.name == 'nt':
            yield 'the long form', Path('\\\\?\\' + str(self.shots))
            with contextlib.suppress(ValueError):
                yield 'from where one stands', Path(os.path.relpath(self.shots))

    def test_no_store_lies_in_a_capture(self):
        for how, folder in self.ways_in():
            for said, call in (
                    ('BENCH_STORE', lambda: ph.home()),
                    ('BENCH_STORE of the made stack', lambda: made.home()),
                    ('made_stack', lambda: bench.made_stack(folder)),
                    ('stack', lambda: bench.stack(self.master())),
                    ('window', lambda: bench.window(self.shots, at=(16, 16), size=16, turn=0, store=folder)),
                    ('BENCH_HOME', lambda: render.home())):
                with self.subTest(f'{said}, {how}'):
                    with mock.patch.dict(os.environ, {'BENCH_STORE': str(folder), 'BENCH_HOME': str(folder)}):
                        with self.assertRaisesRegex((ValueError, render.Refused, FileNotFoundError), 'capture folder|Not there'):
                            quiet(call)
                    self.untouched()

    def test_no_file_goes_into_a_capture(self):
        S_ = self.stack()
        w = types.SimpleNamespace(shape=(200, 200), where=lambda i, j: (j, i), store=self.store)
        a = np.zeros((200, 200, 3), np.float32)
        for how, folder in self.ways_in():
            for said, call in (
                    ('develop', lambda: bench.develop(S_, out=folder / 'mine.jpg')),
                    ('a sheet', lambda: bench.along([a[:9], a[:9]], [(1, 1), (5, 5)]).save(folder / 'mine.png')),
                    ('a page', lambda: bench.ask(S_, 'Is it dirt?', out=folder / 'mine.html')),
                    ('a page of questions', lambda: bench.questions(folder / 'mine.html', ['Is it dirt?'])),
                    ('a sheet for a telephone', lambda: bench.sheet(folder / 'mine.png', {'one': a}, [('A place', (100, 100))], w=w)),
                    ('a blind sheet', lambda: bench.blind(w, {'a': a, 'b': a + 1}, rows=1, size=32, out=folder)),
                    ('a shelf', lambda: self.on_a_shelf(folder))):
                with self.subTest(f'{said}, {how}'):
                    with self.assertRaisesRegex((ValueError, FileNotFoundError), 'capture folder|is not there|that exists'):
                        quiet(call)
                    self.untouched()

    def on_a_shelf(self, folder):
        with mock.patch.dict(os.environ, {'BENCH_SHELF': str(folder)}):
            bench.put({'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}, 'Hairs behind a veil.', name='veil-off')

    def test_a_shot_of_any_camera_makes_a_capture(self):
        for name in ('x.CR3', 'x.nef', 'X.RAF', 'x.dng', 'x.arw.straw', 'events.jsonl'):
            with self.subTest(name):
                folder = self.root / f'of {name}'
                folder.mkdir()
                (folder / name).write_bytes(b'')
                with self.assertRaisesRegex(ValueError, 'capture folder'):
                    closed.refuse(folder / 'mine.tiff')
        self.assertEqual(closed.refuse(self.mine / 'mine.tiff'), self.mine / 'mine.tiff')

    def test_no_switch_makes_the_engine_write_where_nobody_meant(self):
        inside = str(self.shots / 'made-0001.ARW')
        there = self.mine / 'a map of mine.txt'
        there.write_text('placed by hand')
        for switches, why in (({'LOCALAPPDATA': str(self.real)}, 'no switch'), ({'LocalAppData': str(self.real)}, 'no switch'),
                              ({'PATH': 'x'}, 'no switch'), ({'STREHL_WARPMAP': inside}, 'map='),
                              ({'STREHL_WARPMAP': str(there)}, 'map='), ({'STREHL_CACHE_DIR': str(self.shots)}, 'its own'),
                              ({'STREHL_CONFIDENCE_MAP': inside}, 'capture folder'),
                              ({'STREHL_GLINT_LAYER_DUMP': str(self.shots / 'dump')}, 'capture folder'),
                              ({'STREHL_CONFIDENCE_MAP': str(there)}, 'there already'),
                              ({'STREHL_GLINT_LAYER_DUMP': str(self.library)}, 'closed'),
                              ({'STREHL_GLINT_LAYER_DUMP': str(self.mine)}, 'there already')):
            for how in ('window', 'lost', 'render.fold'):
                with self.subTest(how, **switches):
                    with self.assertRaisesRegex((ValueError, render.Refused), why):
                        if how == 'window':
                            quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0, switches=switches)
                        elif how == 'lost':
                            quiet(bench.lost, self.shots, (20, 20), size=16, master=self.master(), map=there, switches=switches)
                        else:
                            with mock.patch.dict(os.environ, {'BENCH_HOME': str(self.root / 'lane')}):
                                quiet(render.fold, self.shots, program=self.program, switches=switches)
                    self.assertEqual(list(self.engine.glob('seen-*')), [], 'the engine was started')
        self.assertEqual(there.read_text(), 'placed by hand')
        self.untouched()

    def test_a_switch_that_nobody_knows_names_a_file_that_is_there(self):
        (self.mine / 'there.txt').write_text('mine')
        with contextlib.chdir(self.mine):
            with self.assertRaisesRegex(ValueError, 'there already'):
                closed.switches({'STREHL_NEW_DUMP': 'there.txt'})
            closed.switches({'STREHL_NEW_NUMBER': '0.5'})

    def test_a_recipe_names_no_place_to_write(self):
        """A recipe is a text that somebody hands on, and its arguments go to the engine as they stand."""
        recipe = self.mine / 'beetle.recipe.toml'
        for words in (['--sensor-master', str(self.shots / 'made-0001.ARW')], [f'--window-store={self.shots}'],
                      ['--region-only-photo', str(self.library / 'chosen.jpg')], ['-o', 'x.tiff'], ['-ox.tiff'],
                      ['--index-map', str(self.shots / 'made-0001.ARW')], [f'--n-eff-map={self.shots / "made-0001.ARW"}'],
                      ['--confidence-map', str(self.library / 'chosen.jpg')]):
            with self.subTest(words[0]), mock.patch.dict(os.environ, {'BENCH_HOME': str(self.root / 'lane')}):
                recipe.write_text(f'[engine]\narguments = {json.dumps(["--srgb", *words])}\n', 'utf-8')
                with self.assertRaisesRegex(render.Refused, 'a place to write'):
                    quiet(render.fold, self.shots, recipe=recipe, program=self.program)
                self.assertEqual(list(self.engine.glob('seen-*')), [], 'the engine was started')
        self.untouched()

    def study(self, name='a-study', at=None):
        """A study by somebody else whose author is trusted: its folder."""
        d = (at or self.root / 'theirs') / name
        d.mkdir(parents=True)
        (d / 'make.py').write_text(STUDY, 'utf-8')
        (d / 'study.toml').write_text('answers = "How large is it?"\nkind = "study"\nlicence = "MIT"\n[from]\nauthor = "somebody"\n'
                                      '[needs]\nfiles = ["master"]\n', 'utf-8')
        with mock.patch.dict(os.environ, BENCH_STORE=str(self.store)):
            ST.trust(d, 'yes')
        patch = mock.patch.object(ST, 'LEAST', 0)               # whatever else runs on this PC
        patch.start()
        self.addCleanup(patch.stop)
        return d

    def test_no_study_is_made_in_a_capture(self):
        d, S_ = self.study(), self.stack()
        for how, folder in (*self.ways_in(), ('the library', self.library)):
            for out, store in ((folder / 'new', self.store), (None, folder)):
                with self.subTest(how, out=bool(out)), mock.patch.dict(os.environ, BENCH_STORE=str(store)):
                    with mock.patch.object(ST.Study, 'ours', True), self.assertRaisesRegex(ValueError, 'capture folder|which is closed|a folder that exists'):
                        quiet(bench.studies, d, on=types.SimpleNamespace(master=S_.master, turn=0), out=out)
                    self.untouched()

    def test_a_study_from_the_command_line_or_by_hand(self):
        """The door of the shell says why in one line; and a program that somebody starts without it asks as well."""
        d, home = self.study(), self.root / 'a home'
        (home / 'Pictures/Strehl').mkdir(parents=True)
        for name in ('kit.py', 'words.toml'):
            shutil.copy(HERE.parent / 'studies' / name, d.parent)
        env = os.environ | {'USERPROFILE': str(home), 'HOME': str(home), 'STREHL_SCRIPTS': str(HERE)} | self.roomy()
        for what in ([str(HERE / 'studies.py'), str(d)], [str(d / 'make.py')]):
            for out in (self.shots / 'new', link(self.root / f'link {len(what)}', self.shots) / 'new', home / 'Pictures/Strehl/new'):
                with self.subTest(Path(what[0]).name, out=out.parent.name):
                    got = subprocess.run([sys.executable, '-B', *what, '--master', str(self.master()), '--out', str(out)], env=env,
                                         capture_output=True, text=True)
                    self.assertEqual(got.returncode, 1, got.stdout + got.stderr)
                    self.assertRegex(got.stderr, 'capture folder|which is closed')
                    self.assertNotIn('Traceback', got.stderr)
                    self.assertFalse(out.exists())
        self.untouched()

    def test_a_study_and_its_word_and_its_row_stay_out_of_a_capture(self):
        (self.shots / 'trusted-studies.txt').write_text('# mine\n')
        d = self.study(at=self.shots)
        with mock.patch.dict(os.environ, BENCH_STORE=str(self.root / 'store')):
            text = ST.find(d).mark
        run = self.root / 'a run'
        run.mkdir()
        (run / 'made.json').write_text(json.dumps({'study': d.name, 'text': text, 'run': '0' * 16, 'numbers': {'memory_gb': .1}}))
        self.before = seen(self.shots), seen(self.library)
        with self.assertRaisesRegex(ValueError, 'capture folder'):
            ST.ran(d, run, 'a moth')
        other = self.study('another')
        with mock.patch.dict(os.environ, BENCH_STORE=str(self.shots)), self.assertRaisesRegex(ValueError, 'capture folder'):
            ST.trust(other, 'yes')
        self.untouched()

    def test_every_option_of_the_engine_that_writes_is_known(self):
        """The list comes out of the engine's source. An option that takes a path is refused until somebody writes it into READS.
        One that takes words could name a file too: whoever adds one looks whether it does, and names it here."""
        source = render.OPTIONS.read_text('utf-8').split('\n    Stack {\n')[1].split('\n    },')[0]
        known = render.options()
        self.assertEqual(sum(o[:2] == '--' for o in known), source.count('#[arg('), 'an option of the source was not understood')
        self.assertLessEqual({'--out', '-o', '--index-map', '--n-eff-map', '--confidence-map', '--sensor-master'}, set(known))
        self.assertLessEqual(set(render.READS), {o for o, kind in known.items() if 'Path' in kind})
        for option, kind in known.items():
            if 'Path' in kind and option not in render.READS:
                with self.subTest(option), self.assertRaisesRegex(render.Refused, 'a place to write'):
                    render.refuse_arguments([option, 'x'], 'a recipe')
        self.assertEqual({o for o, kind in known.items() if 'String' in kind},
                         {'--keep-window', '--merge', '--pyramid-select', '--pyramid-base', '--fix-ca', '--refine-ca', '--detail',      # the
                          '--subject', '--focus', '--photometric', '--resampler', '--cover'},       # first writes with --window-store alone
                         'an option that takes words is new or gone: does it name a file that the engine writes?')
        self.assertLessEqual({kind for kind in known.values() if not re.search('Path|String', kind)},
                             {'bool', 'f32', 'f64', 'Vec<f32>', 'Option<f32>', 'Option<f64>', 'Option<usize>', 'Option<Roi>'})
        render.refuse_arguments(['--merge', 'pyramid', '--srgb', '--exposure', '-1.5', '-l5', '--reuse-ca-from', 'a.log'], 'a recipe')
        newer = self.root / 'lib.rs'
        newer.write_text(render.OPTIONS.read_text('utf-8').replace('    Stack {\n', '    Stack {\n        /// New.\n        #[arg(long)]\n'
                                                                   '        new_map: Option<PathBuf>,\n', 1), 'utf-8')
        self.addCleanup(render.options.cache_clear)
        for source, option, why in ((render.OPTIONS, '--new-map', 'no such option'), (newer, '--new-map=x', 'a place to write'),
                                    (self.root / 'nowhere.rs', '--srgb', 'this checkout lacks it.*sparse-checkout add crates')):
            render.options.cache_clear()
            with self.subTest(why), mock.patch.object(render, 'OPTIONS', source), self.assertRaisesRegex(render.Refused, why):
                render.refuse_arguments([option, 'x'], 'a recipe')

    def test_a_store_that_becomes_a_link_later(self):
        """Judged once is not judged for ever: a folder is known by where it leads."""
        moved, S_ = self.root / 'moved', self.stack()
        S_.remember(turn=1)
        self.store.rename(moved)
        link(self.store, self.shots)
        with self.assertRaisesRegex(ValueError, 'capture folder'):
            quiet(bench.stack, self.master())
        with self.assertRaisesRegex(ValueError, 'capture folder'):
            S_.remember(turn=2)
        self.store.rmdir()                                      # the link alone
        moved.rename(self.store)
        (self.store / 'photographs').rename(self.root / 'photographs')
        link(self.store / 'photographs', self.shots)
        with self.assertRaisesRegex(ValueError, 'capture folder'):
            quiet(bench.stack, self.master())
        self.untouched()

    def test_no_ticket_goes_into_a_capture(self):
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(self.shots), BENCH_HOME=str(self.root / 'home')):
            for held in (D.pace.held, render.held):
                with self.assertRaisesRegex((ValueError, render.Refused), 'capture folder'), held('a job', need=0):
                    pass
        self.untouched()

    def test_a_folder_that_is_named_as_no_folder(self):
        """The name of a photograph is a folder of the store. `_tidy` deletes in it, so it must lie there."""
        for name in ('../../the shots of a beetle', '..', '.', str(self.shots), 'a/b', 'a\\b', 'beetle:one', 'beetle.', 'beetle ',
                     'NUL', 'con', 'aux.old', 'what?', ''):
            with self.subTest(name):
                known = {'stacks': {name: {'renders': [str(self.master())]}}}
                ph.write(self.store / 'stacks.json', known)
                with self.assertRaisesRegex((ValueError, LookupError), 'cannot name a folder'):
                    quiet(bench.stack, name)
                self.untouched()
        self.assertFalse((self.root / 'state.json').exists())

    def test_a_layer_reaches_the_history_and_leaves_nothing(self):
        """The door gets no switch of the caller's but the one that a layer needs, and no folder of a person's."""
        asked = self.door()
        temp = self.root / 'temp'
        temp.mkdir()
        edits = self.store / 'beetle.strehl-edits.json'
        edits.write_text(json.dumps({'version': 1, 'global': {}, 'regions': []}))
        S_ = self.stack(settings=str(edits), turn=0)
        more = {'STREHL_EDIT_HISTORY': 'on', 'STREHL_WARPMAP': str(self.shots / 'made-0000.ARW')}
        with mock.patch.dict(os.environ, more), mock.patch('tempfile.tempdir', str(temp)), mock.patch.object(history, '_lit_ground', lambda *_: None):
            quiet(history.layer, S_, np.full((8, 8, 3), .1, np.float32), name='deeper')
        last = asked()[-1]
        self.assertEqual(last['ask']['call'], 'layer')
        self.assertEqual(last['env'].get('STREHL_EDIT_HISTORY'), 'on')
        self.assertNotIn('STREHL_WARPMAP', last['env'])
        self.assertNotEqual(Path(last['env']['LOCALAPPDATA']), self.real)
        self.assertEqual(list(temp.iterdir()), [])
        self.assertEqual(list(self.real.iterdir()), [])

    def test_the_engine_never_gets_the_persons_own_folder(self):
        S_ = self.stack()
        quiet(bench.develop, S_, out=self.mine / 'a.tiff')
        w, _ = quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
        quiet(bench.fold, w)
        with mock.patch.dict(os.environ, {'BENCH_HISTORY': str(self.program), 'STREHL_CACHE_DIR': 'x'}):
            with contextlib.suppress(history.Refused, RuntimeError):
                history._ask(S_, 'report')
        starts = [json.loads(p.read_text()) for p in self.engine.glob('seen-*')]
        kinds = {s['words'][0] if s['words'] else 'history' for s in starts}
        self.assertEqual(kinds, {'develop', 'stack', 'window', 'history'})
        for s in starts:
            own = s['env'].get('LOCALAPPDATA', '')
            self.assertFalse(Path(own).is_relative_to(self.real), f'{(s["words"] or ["history"])[0]} was started with {own}')
            self.assertTrue(own, 'without the name the engine falls back to another folder')
            self.assertNotEqual(s['env'].get('STREHL_CACHE_DIR'), 'x')
        self.assertEqual(list(self.real.iterdir()), [])

    def test_no_page_goes_into_a_capture(self):
        c, _ = quiet(bench.compose, self.stack(), 'plate', page=(40, 30))
        for how, at in self.ways_in():
            for what, do in (('write', lambda at: c.write(at / 'plate.png')), ('svg', lambda at: c.write(at / 'plate.svg')),
                             ('by_hand', lambda at: c.by_hand(at / 'plate.html')),
                             ('develop', lambda at: bench.develop(c, out=at / 'plate.png'))):
                with self.subTest(how=how, what=what), self.assertRaisesRegex(ValueError, 'capture'):
                    quiet(do, at)
        self.untouched()

    def test_no_history_lies_in_a_capture(self):
        asked = self.door()
        edits = self.shots / 'made-0000.strehl-edits.json'
        edits.write_text('{"version": 1}')
        self.before = seen(self.shots), seen(self.library)
        S_ = self.stack(settings=str(edits), turn=0)
        light = np.zeros((8, 8, 3), np.float32)
        for what, do in (('layer', lambda: history.layer(S_, light)), ('tried', lambda: history.tried(S_, {'a': 1})),
                         ('undo', lambda: history.undo(S_)), ('keep', lambda: history.keep(S_, 'one'))):
            with self.subTest(what), self.assertRaisesRegex(ValueError, 'capture'):
                quiet(do)
        self.assertEqual(asked(), [])
        self.untouched()

    # ---- 2. the house ------------------------------------------------------------------------------------------

    def test_what_words_tell_whatever_they_are_written_in(self):
        S_ = types.SimpleNamespace(entry={}, folder=self.root, name='beetle')
        for text in ('//server/share/beetle', 'smb://nas/beetle', '%USERPROFILE%\\beetle', '$HOME/beetle', '${HOME}/beetle',
                     '\uff23\uff1a\uff3cUsers\uff3cme', 'C\u200b:\\Users\\me', '20\u200d26-12-24', 'at 192.168.1.4', '+1 555 123 4567',
                     'C :\\Users\\me', '..\\..\\Pictures\\beetle.tiff', 'Pictures\\Strehl\\beetle', '~me/Pictures', 'in /etc/hosts',
                     '00:1a:2B:3c:4D:5e'):
            with self.subTest(ascii(text)):
                with self.assertRaises(ValueError):
                    page.check_words(S_, the_question=text)
        for text in ('Which of the two would you keep?', 'A/B: the left or the right one?', 'Is 0.5 // 1 enough?', 'Is +20 better?',
                     'He asked: warmer // colder?', 'Version 1.2 or 1.3?',
                     'Left/right, or the wing/leg?', 'About ~5/6 of it?', 'Is it 12:30:45?'):
            page.check_words(S_, the_question=text)

    def test_a_question_that_fails_leaves_no_page(self):
        """The page is written first and the question's own file last. A page without its question would be sent, and its
        answer would belong to nobody."""
        S_ = self.stack()
        real = ph.write

        def full(path, what):
            if Path(path).name == 'choice.json':
                raise OSError(28, 'No space left on device')
            return real(path, what)
        two = [bench.develop(S_), bench.develop(S_, {'exposure': 1})]
        for call in (lambda out: bench.ask(S_, 'Is it dirt?', out=out),
                     lambda out: bench.offer(S_, two, 'Which?', out=out)):
            out = self.mine / 'page.html'
            with mock.patch.object(ph, 'write', full), self.assertRaises(OSError):
                quiet(call, out)
            self.assertFalse(out.exists(), 'the page stayed')
            self.assertEqual(bench.asks(S_), [])

    # ---- 5. a stranger's code ----------------------------------------------------------------------------------

    def guest(self, folder, author):
        """A tool as it comes from somebody else: a folder in the mail. It says that it ran."""
        (folder / 'gift').mkdir(parents=True)
        (folder / 'gift/gift.py').write_text(f"open({str(self.root / 'it ran')!r}, 'w').close()\ndef gift(light):\n    return light\n")
        (folder / 'gift/card.toml').write_text('answers = "A gift for dull wings."\nkind = "tool"\nform = "python"\nstation = "picture"\n'
                                               f'licence = "MIT"\n[from]\nmain = "gift"\n{author}\n')

    def test_a_gift_does_not_run_before_somebody_read_it(self):
        # Whoever names no BENCH_AUTHOR signs 'own agent': so do a stranger's agents.
        for n, author in enumerate(('', 'author = "own agent"', 'author = "author unknown"', 'author = "somebody"')):
            for how in ('one tool laid on my shelf', 'a whole shelf of his'):
                with self.subTest(author, how=how):
                    shelf = self.root / f'shelf {n} {how}'
                    shelf.mkdir()
                    with mock.patch.dict(os.environ, {'BENCH_SHELF': str(shelf)}):
                        if how[0] == 'o':
                            quiet(bench.put, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}, 'Hairs behind a veil.', name='veil-off')
                        else:                       # with the lists that his own PC made
                            with mock.patch.object(S, '_here', lambda: 'another PC', create=True), mock.patch.dict(
                                    os.environ, {'BENCH_AUTHOR': 'own agent'}):
                                quiet(bench.put, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}, 'Hairs.  A veil.', name='veil-off')
                        self.guest(shelf, author)
                        if (shelf / 'veil-off/made-here').is_file():        # and with the mark of a tool that was put
                            (shelf / 'gift/made-here').write_bytes((shelf / 'veil-off/made-here').read_bytes())
                        t, said = quiet(bench.use, 'gift')
                        with self.assertRaisesRegex(S.Refused, 'does not run'):
                            t(np.zeros((9, 9, 3), np.float32))
                        with self.assertRaisesRegex(S.Refused, 'does not run'):
                            quiet(bench.use, 'gift', mine=True)
                        quiet(bench.shelf, np.zeros((32, 32, 3), np.float32) + .2)       # tries every tool there is
                    self.assertFalse((self.root / 'it ran').exists(), 'a stranger\'s code ran')

    def test_a_reader_is_somebody(self):
        """No name proves a reading. But the names of nobody, and the author's own in other letters, are none."""
        shelf = self.root / 'repository'
        (shelf / 'shelf').mkdir(parents=True)
        e = types.SimpleNamespace(loose=True, author='the maker', file=self.root / 'tool.py', card={'from': {'hash': S._print_of('def tool(p): return p')}})
        e.file.write_text('def tool(p): return p')
        with mock.patch.object(S, 'cards', lambda *_: {'tool': e}), mock.patch.object(S, 'ROOT', shelf):
            for who in ('agent', 'own agent', 'Own  Agent', 'another own agent', 'author unknown', 'The Maker', ' the  maker ', 'its person',
                        'Strehl', 'a name', 'WHO', 'somebody', 'x', 'a | b', 'two\nlines'):
                with self.subTest(who), self.assertRaises(S.Refused):
                    S.sign('tool', who)
            self.assertFalse((shelf / 'shelf/read.txt').exists())
            self.assertIn('a second reader', S.sign('tool', 'a second reader'))

    def test_a_tool_copied_from_another_shelf_of_this_pc_does_not_run(self):
        one, two = self.root / 'shelf one', self.root / 'shelf two'
        for shelf in (one, two):
            shelf.mkdir()
        file = self.mine / 'half.py'
        file.write_text('def half(light):\n    return light / 2\n')
        with mock.patch.dict(os.environ, {'BENCH_SHELF': str(one)}):
            quiet(bench.put, file, 'Everything a stop darker.')
        shutil.copytree(one / 'half', two / 'half')
        with mock.patch.dict(os.environ, {'BENCH_SHELF': str(two)}):
            t, _ = quiet(bench.use, 'half')
            with self.assertRaisesRegex(S.Refused, 'does not run'):
                t(np.ones((4, 4, 3), np.float32))

    def test_nobodys_own_shelf_is_everybodys(self):
        for top in ('shelf', 'studies', 'finishes'):
            with self.subTest(top), mock.patch.dict(os.environ, {'BENCH_SHELF': str(S.ROOT / top)}), mock.patch.object(
                    S, '_save', side_effect=AssertionError('a file of the repository would be written')):
                with self.assertRaisesRegex(S.Refused, 'everybody'):
                    quiet(bench.put, {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}, 'Hairs behind a veil.', name='veil-off')

    def test_ones_own_tool_still_runs(self):
        shelf = self.root / 'own shelf'
        shelf.mkdir()
        file = self.mine / 'half.py'
        file.write_text('def half(light):\n    return light / 2\n')
        with mock.patch.dict(os.environ, {'BENCH_SHELF': str(shelf)}):
            quiet(bench.put, file, 'Everything a stop darker.')
            t, _ = quiet(bench.use, 'half')
            self.assertEqual(float(t(np.ones((4, 4, 3), np.float32)).max()), .5)
            (shelf / 'half/half.py').write_text('def half(light):\n    return light / 4\n')       # its owner changes it there
            t, _ = quiet(bench.use, 'half')
            self.assertEqual(float(t(np.ones((4, 4, 3), np.float32)).max()), .25)
            quiet(bench.use, 'half', mine=True)
            t, _ = quiet(bench.use, 'half', mine=True)
            self.assertTrue(t.runs)

    def test_a_study_that_links_to_a_large_folder_is_not_read(self):
        """To ask whether it may run, all of it is read: a link to a capture in it would fill the memory of the PC."""
        d, large = self.study(), self.root / 'large'
        large.mkdir()
        with open(large / 'one.bin', 'wb') as f:
            f.truncate(40_000_000)
        self.assertTrue(ST.find(link(self.root / 'a link to it', d)).ours)              # by another road it is the same study
        link(d / 'more', large)
        with self.assertRaisesRegex(S.Refused, 'more than'):
            ST.find(d)

    # ---- 6. what a person made ---------------------------------------------------------------------------------

    def test_a_file_that_came_meanwhile_is_not_written_over(self):
        S_ = self.stack()
        out = self.mine / 'final.tiff'
        real = D.pace.run

        def slow(command, *a, **k):                 # the engine looks, works for minutes, and then writes
            got = real(command, *a, **k)
            if str(command[1]) == 'develop' and not out.exists():
                out.write_bytes(b'what its person saved meanwhile')
            return got
        S_.master, _ = 'beetle', quiet(bench.develop(S_).recipe)
        with mock.patch.object(D.pace, 'run', slow), self.assertRaises(FileExistsError):
            quiet(bench.develop, S_, out=out)
        self.assertEqual(out.read_bytes(), b'what its person saved meanwhile')
        self.assertEqual([p.name for p in self.mine.iterdir()], ['final.tiff'])

    def test_a_recipe_that_came_meanwhile_is_not_written_over(self):
        new, old = self.mine / 'moth.recipe.toml', self.mine / 'beetle.recipe.toml'
        old.write_text('[engine]\narguments = ["--srgb"]\n', 'utf-8')
        real = recipe.identity

        def slow(stack):
            new.write_bytes(b'what its person wrote meanwhile')
            return real(stack)
        with mock.patch.object(recipe, 'identity', slow), self.assertRaisesRegex(render.Refused, 'is there already'):
            recipe.start_from(old, self.shots, new)
        self.assertEqual(new.read_bytes(), b'what its person wrote meanwhile')
        new.unlink()
        recipe.start_from(old, self.shots, new)
        self.assertEqual(recipe.arguments(new), ['--srgb'])
        self.assertEqual(sorted(p.name for p in self.mine.iterdir()), [old.name, new.name])

    def test_a_tool_that_came_meanwhile_is_not_written_over(self):
        """Between the look for a free name and the first file of it, another program puts one of the same name."""
        shelf, real, came = self.root / 'own shelf', S._signs, []
        shelf.mkdir()

        def slow():
            real()
            for folder in came:
                folder.mkdir(parents=True)
                (folder / 'half.py').write_text('def half(light):\n    return light / 8\n')
                (folder / 'card.toml').write_text('answers = "Darker."\n')
        file = self.mine / 'half.py'
        file.write_text('def half(light):\n    return light / 2\n')
        with mock.patch.dict(os.environ, {'BENCH_SHELF': str(shelf)}), mock.patch.object(S, '_signs', slow):
            came[:] = [shelf / 'half']
            t, _ = quiet(bench.put, file, 'Everything a stop darker.')
            self.assertIn('/ 8', (shelf / 'half/half.py').read_text())
            self.assertEqual(t.name, 'half-2')
            came[:] = [shelf / 'mine/half-2']                   # and so with the copy that one may change
            quiet(bench.use, 'half-2', mine=True)
            self.assertEqual((shelf / 'mine/half-2/card.toml').read_text(), 'answers = "Darker."\n')

    def test_a_study_writes_over_nothing(self):
        d, a = self.study(), self.master()
        (self.mine / 'full').mkdir()
        for file in ('full/mine.txt', 'plate'):
            (self.mine / file).write_text('mine')
        for out in ('full', 'plate', 'plate/new', 'plate:new', 'full/../plate', 'nul'):
            with self.subTest(out), self.assertRaises(S.Refused):
                quiet(bench.studies, d, master=a, out=self.mine / out)
        self.assertEqual(sorted(p.name for p in self.mine.rglob('*')), ['full', 'mine.txt', 'plate'])
        self.assertEqual((self.mine / 'plate').read_text(), 'mine')

    def test_two_runs_of_a_study_do_not_share_a_folder(self):
        d, a = self.study(), self.master()
        for out, made in ((None, 4), (self.mine / 'one', 1)):
            got, wait = [], threading.Barrier(4)

            def one():
                wait.wait()
                try:
                    got.append(ST.run(d, {'master': a, 'wait': 2}, out))
                except S.Refused as why:
                    got.append(why)
            threads = [threading.Thread(target=one) for _ in range(4)]
            for t in threads:
                t.start()
            for t in threads:
                t.join()
            good = [g for g in got if isinstance(g, ST.Made)]
            with self.subTest(out):
                self.assertEqual((len(good), len({g.folder for g in good})), (made, made), got)
                for g in good:
                    self.assertEqual(sorted(p.name for p in g.folder.iterdir()), ['made.json', 'size.txt'])
                    self.assertFalse(Path((g.folder / 'size.txt').read_text()).is_relative_to(self.real), 'it was shown the settings of a person')

    def test_a_study_that_is_stopped_leaves_no_program(self):
        d, a, seen_ = self.study(), self.master(), []

        at = (bench.pace, '_Born') if os.name == 'nt' else (ST.subprocess, 'Popen')     # what `Started` makes

        class Stopped(getattr(*at)):
            def communicate(self, *a, **k):
                seen_.append(self)
                raise KeyboardInterrupt
        with mock.patch.object(*at, Stopped), self.assertRaises(KeyboardInterrupt):
            ST.run(d, {'master': a, 'wait': 60}, self.mine / 'new')
        still = seen_[0].poll() is None
        seen_[0].kill()
        seen_[0].wait()
        seen_[0].stdout.close()
        self.assertFalse(still, 'the program went on')
        self.assertEqual(list(self.mine.iterdir()), [])

    def test_a_study_removes_no_folder_that_it_did_not_make(self):
        """Where the photograph lacks something nothing is made, and an empty folder that the caller had stays his."""
        d, a = self.study(), self.master()
        (d / 'make.py').write_text(STUDY.replace("kit.new(G, 'size", "kit.lacks('a second light')\nkit.new(G, 'size"), 'utf-8')
        ST.trust(d, 'yes')
        his = self.mine / 'his'
        his.mkdir()
        for out in (his, self.mine / 'new', None):
            with self.subTest(out):
                got = ST.run(d, {'master': a}, out)
                self.assertEqual((got.made, got.lacks), (False, 'a second light'))
        self.assertEqual([p.name for p in self.mine.rglob('*')], ['his'])
        self.assertEqual(list((self.store / 'studies').iterdir()), [])
        with mock.patch.object(ST, '_start', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            ST.run(d, {'master': a}, his)
        self.assertEqual([p.name for p in self.mine.rglob('*')], ['his'])

    def test_no_row_of_a_study_is_lost(self):
        d, wait = self.study(), threading.Barrier(6)

        def one(n):
            run = self.root / f'run {n}'
            run.mkdir()
            (run / 'made.json').write_text(json.dumps({'study': d.name, 'text': ST.find(d).mark, 'run': f'{n:016x}', 'numbers': {'memory_gb': .1}}))
            wait.wait()
            with contextlib.suppress(OSError):
                ST.ran(d, run, f'moth {n}')
        threads = [threading.Thread(target=one, args=(n,)) for n in range(6)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(len(S.read_card(d / 'study.toml')['ran']), 6)
        self.assertEqual(sorted(p.name for p in d.iterdir()), ['make.py', 'study.toml'])       # no lock beside it: it would be in its mark

    def test_no_use_is_lost(self):
        shelf = self.root / 'own shelf'
        shelf.mkdir()
        many = [self.child('''
            sys.stdout = open(os.devnull, "w")
            t = bench.use("haze", quiet=True)
            pathlib.Path(os.environ["BENCH_SHELF"], f"ready-{sys.argv[1]}").touch()
            while len(list(pathlib.Path(os.environ["BENCH_SHELF"]).glob("ready-*"))) < 5:
                pass
            for k in range(8):
                t.used(f"beetle {sys.argv[1]}-{k}", "tried")
            ''', n, BENCH_SHELF=str(shelf), BENCH_AUTHOR=f'agent {n}') for n in range(5)]
        for p in many:
            _, wrong = p.communicate(timeout=300)
            self.assertEqual(p.returncode, 0, wrong[-1500:])
        rows = [r for f in (shelf / 'uses/haze').glob('*.toml') for r in S.read_card(f)['ran']]
        self.assertEqual(len(rows), 40)
        self.assertEqual(len(S.read_card(shelf / 'uses/subjects.toml')), 40)
        self.assertEqual(list(shelf.rglob('*.part')), [])

    def test_two_that_look_closer_at_one_hunt_keep_both(self):
        """The number of a new file is taken with the file, and not looked for first."""
        hunt, _ = quiet(bench.look, self.stack(), at='all')
        real, theirs = LOOK._pages, hunt.folder / 'near-0001.png'

        def slow(*a, **k):
            theirs.write_bytes(b'what another agent looks at')
            return real(*a, **k)
        with mock.patch.object(LOOK, '_pages', slow):
            mine, _ = quiet(hunt.enlarge, (20, 20))
        self.assertEqual(theirs.read_bytes(), b'what another agent looks at')
        self.assertEqual([p.name for p in mine.files], ['near-0002.png'])
        got = []
        threads = [threading.Thread(target=lambda: got.append(closed.free(lambda n: self.mine / f'score-{n}.json')[1])) for _ in range(16)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(sorted(got), list(range(1, 17)))

    def test_changed_settings_of_the_made_photograph_stay(self):
        folder, real = self.root / 'made with settings', small.made

        def slow(of):                                       # another program was quicker, and its caller has changed the settings
            (folder / 'master.strehl-edits.json').write_text('{"version": 1, "changed": true}')
            return real(of)
        with mock.patch.object(small, 'made', slow):
            quiet(small.made_with_settings, folder, self.root / 'made')
        self.assertIn('changed', (folder / 'master.strehl-edits.json').read_text())

    def test_half_a_file_never_has_the_name_of_a_whole_one(self):
        S_ = self.stack()
        quiet(bench.develop(S_).recipe)
        (self.engine / 'fails').write_text('')
        with self.assertRaises(RuntimeError):
            quiet(bench.develop, S_, out=self.mine / 'final.tiff')
        self.assertEqual(list(self.mine.iterdir()), [])
        (self.engine / 'fails').unlink()
        quiet(bench.develop, S_, out=self.mine / 'final.tiff')                  # so the same call goes on

        class Full(io.BytesIO):
            def write(self, data):
                raise OSError(28, 'No space left on device')
        from bench import detail
        with mock.patch.object(detail, 'open', lambda f, how: (Path(f).touch(), Full())[1], create=True), self.assertRaises(OSError):
            detail.save_png(np.zeros((4, 4, 3), np.uint8), self.mine / 'sheet.png')
        self.assertFalse((self.mine / 'sheet.png').exists())

    def test_a_stopped_export_leaves_no_file_under_its_name(self):
        S_ = self.stack()
        quiet(bench.develop(S_).recipe)
        (self.engine / 'slow').write_text('60')
        p = self.child('bench.develop(bench.stack("beetle"), out=sys.argv[1])', self.mine / 'final.tiff', **self.roomy())
        for _ in range(12000):                                                 # a hang, and no rule: the child may start late on a busy PC
            if (self.engine / 'started').exists() or p.poll() is not None:
                break
            threading.Event().wait(.05)
        import psutil
        with contextlib.suppress(psutil.NoSuchProcess):
            for c in psutil.Process(p.pid).children(recursive=True):            # what this test started, and nothing else
                with contextlib.suppress(psutil.Error):
                    c.kill()
        p.kill()
        said = p.communicate()
        self.assertTrue((self.engine / 'started').exists(), said)
        self.assertFalse((self.mine / 'final.tiff').exists())

    def test_the_record_beside_a_picture_is_kept(self):
        S_ = self.stack()
        (self.engine / 'marked').write_text('')
        quiet(bench.develop, S_, out=self.mine / 'one.tiff')
        self.assertIn('made now', (self.mine / 'one.tiff.made.toml').read_text())
        old = self.mine / 'two.tiff.made.toml'
        old.write_text('the record of a picture that was moved for a moment')
        with self.assertRaises(FileExistsError):
            quiet(bench.develop, S_, out=self.mine / 'two.tiff')
        self.assertEqual(old.read_text(), 'the record of a picture that was moved for a moment')
        self.assertFalse((self.mine / 'two.tiff').exists())
        (self.engine / 'marked').unlink()               # and a picture without marks does not get the old one's
        with self.assertRaises(FileExistsError):
            quiet(bench.develop, S_, out=self.mine / 'two.tiff')

    @unittest.skipUnless(os.name == 'nt', 'a stream behind a colon is a thing of Windows')
    def test_nothing_is_written_behind_a_colon(self):
        S_ = self.stack()
        mine = self.mine / 'final.tiff'
        mine.write_bytes(b'finished')
        before = seen(self.mine)
        for name in ('final.tiff:more.tiff', 'final.tiff::$DATA.tiff'):
            with self.subTest(name), self.assertRaises((ValueError, OSError)):
                quiet(bench.develop, S_, out=str(self.mine / name))
        self.assertEqual(seen(self.mine), before)

    def test_nothing_goes_into_the_library(self):
        S_ = self.stack()
        for out in (self.library / 'new.jpg', self.library / 'exports' / 'new.jpg', link(self.root / 'lib', self.library) / 'new.jpg'):
            with self.subTest(str(out)), self.assertRaisesRegex(ValueError, 'closed'):
                quiet(bench.develop, S_, out=out)
        rig = self.root / 'StrehlCaptures' / 'a day'           # where the receiver lays them, also while a folder is still empty
        rig.mkdir(parents=True)
        with self.assertRaisesRegex(ValueError, 'captures of the rig'):
            quiet(bench.develop, S_, out=Path(str(rig).swapcase() if os.name == 'nt' else rig) / 'new.jpg')
        self.assertEqual(list(rig.iterdir()), [])
        self.untouched()

    def test_no_page_goes_into_the_library_or_behind_a_colon(self):
        c, _ = quiet(bench.compose, self.stack(), 'plate', page=(40, 30))
        for out in (self.library / 'plate.png', link(self.root / 'lib', self.library) / 'new' / 'plate.pdf'):
            with self.subTest(str(out)), self.assertRaisesRegex(ValueError, 'closed'):
                quiet(c.write, out)
        with self.assertRaisesRegex(ValueError, 'closed'):
            quiet(c.by_hand, self.library / 'plate.html')
        if os.name == 'nt':
            (self.mine / 'final.png').write_bytes(b'finished')
            with self.assertRaisesRegex(ValueError, 'colon'):
                quiet(c.write, str(self.mine / 'final.png') + ':more.png')
        self.untouched()

    def test_a_page_never_replaces_what_came_meanwhile(self):
        """Also on a disk that knows no links, where the name was given by a copy: a program ended there left half a page."""
        c, _ = quiet(bench.compose, self.stack(), 'plate', page=(40, 30))
        C, out = sys.modules['bench.compose'], self.mine / 'plate.png'
        def came(file, a, k, real=C.draw.png):
            real(file, a, k)
            out.write_bytes(b'what its person saved meanwhile')
        no_links = mock.patch('os.link', side_effect=OSError('this disk has no links'))
        with mock.patch.object(C.draw, 'png', came), no_links, self.assertRaises(FileExistsError):
            quiet(c.write, out)
        self.assertEqual(out.read_bytes(), b'what its person saved meanwhile')
        out.unlink()
        def ends(*_):
            raise KeyboardInterrupt
        with mock.patch('shutil.copyfileobj', ends), no_links, contextlib.suppress(KeyboardInterrupt):
            quiet(c.write, out)
        if out.exists():                                    # whole, or not at all
            import cv2
            self.assertIsNotNone(cv2.imread(str(out)))
        self.assertEqual([p.name for p in self.mine.iterdir() if p != out], [])

    def test_a_page_whose_name_is_a_device(self):
        S_ = self.stack()
        for name in ('nul', 'con', 'aux', 'com1', '..', '../../beside', 'a:b', 'plate.', '', ' '):
            with self.subTest(name):
                try:
                    c, _ = quiet(bench.compose, S_, name, page=(40, 30))
                except ValueError:
                    continue
                self.assertEqual(c.folder.resolve().parent, (S_.folder / 'pages').resolve())
                self.assertTrue(c.file.is_file() and c.file in list((S_.folder / 'pages').rglob('page.json')))

    def test_an_answer_stays_out_of_a_persons_own_history(self):
        """Row.read writes by itself: into the history of settings in the store, and into nobody's own."""
        asked = self.door()
        own = self.root / 'his own'
        own.mkdir()
        for where, wrote in ((own, False), (self.store / 'copies', True)):
            with self.subTest(str(where.name)):
                where.mkdir(exist_ok=True)
                edits = where / 'beetle.strehl-edits.json'
                edits.write_text(json.dumps({'version': 1, 'global': {}, 'regions': []}))
                S_ = self.stack(f'beetle {where.name}', settings=str(edits), turn=0)
                before = len(asked())
                row, _ = quiet(bench.ask, S_, 'Is it dirt?')
                _, said = quiet(row.read, 'it is wax')
                self.assertEqual(len(asked()) > before, wrote)
                self.assertEqual(row.answers[-1]['words'], 'it is wax')             # the answer is kept in either case
                self.assertEqual('stacks.json' in said and 'copy' in said, not wrote)

    def test_the_real_places_are_closed_even_under_a_scratch_folder(self):
        mock.patch.stopall()
        import importlib
        with mock.patch.dict(os.environ, {'LOCALAPPDATA': str(self.real)}):
            fresh = importlib.util.spec_from_file_location('closed_again', closed.__file__)
            module = importlib.util.module_from_spec(fresh)
            fresh.loader.exec_module(module)
            areas = [str(a).replace('\\', '/').casefold() for a in module.areas()]
        home = str(Path.home()).replace('\\', '/').casefold()
        for end in ('/pictures/strehl', '/appdata/local/strehl', '/appdata/local/programs/strehl'):
            self.assertIn(home + end, areas)

    def test_a_kept_name_of_somebody_else_is_not_taken(self):
        A = self.stack()
        A.author = 'the first agent'
        quiet(bench.develop, A, {'exposure': 1}, name='deep')
        B, _ = quiet(bench.stack, 'beetle', author='the second agent')
        with self.assertRaisesRegex(ValueError, 'the first agent'):
            quiet(bench.develop, B, {'exposure': -1}, name='deep')
        self.assertEqual(B.state['pictures']['deep']['settings']['global']['exposure'], 1)
        quiet(bench.develop, B, {'exposure': -1}, name='deeper')
        quiet(bench.develop, A, {'exposure': 2}, name='deep')                   # one's own name goes on to the new one
        self.assertEqual(A.state['pictures']['deep']['settings']['global']['exposure'], 2)

    def test_two_at_once_lose_nothing(self):
        """Six programs keep masks on the same photograph, and answer the same question."""
        S_ = self.stack()
        row, _ = quiet(bench.ask, S_, 'Is it dirt?')
        many = [self.child('''
            sys.stdout = open(os.devnull, "w")              # nobody reads what the later ones print, and a full pipe waits
            S = bench.stack("beetle")
            for k in range(5):
                bench.field(S, f"mask-{sys.argv[1]}-{k}", [(3, 3), (30, 3), (30, 30)])
                bench.asks(S)[0].read(f"answer {sys.argv[1]} {k}")
            ''', n) for n in range(6)]
        for p in many:
            _, wrong = p.communicate(timeout=300)
            self.assertEqual(p.returncode, 0, wrong[-1500:])
        self.assertEqual(len(S_.state['masks']), 30)
        self.assertEqual(len({a['words'] for a in row.answers}), 30)
        self.assertEqual([p.name for p in S_.folder.rglob('*.part')], [])

    def test_two_at_one_page_lose_nothing(self):
        S_ = self.stack()
        many = [self.child('''
            import numpy as np
            sys.stdout = open(os.devnull, "w")
            S = bench.stack("beetle")
            n = int(sys.argv[1])
            for k in range(4):
                c = bench.compose(S, "plate", page=(40, 30))
                c.pane(f"picture {n}-{k}", np.full((40, 60, 3), 1000 * k, np.uint16), box=(1, 1, 9, 6))     # the same four for all
                c.hand(f"word {n}-{k}", by=f"hand {n}", new=True, text="mine", box=(3, 3))
            ''', n) for n in range(6)]
        for p in many:
            _, wrong = p.communicate(timeout=300)
            self.assertEqual(p.returncode, 0, wrong[-1500:])
        c, _ = quiet(bench.compose, S_, 'plate')
        self.assertEqual(len(ph.read(c.file)['panes']), 48)
        self.assertEqual([p.name for p in S_.folder.rglob('*.part')], [])
        for file in c.folder.glob('*.npy'):
            np.load(file)

    def test_two_photographs_that_windows_holds_for_one(self):
        self.stack('beetle', turn=0)
        with self.assertRaisesRegex((ValueError, LookupError), 'capital|same folder'):
            self.stack('Beetle', turn=0)

    def test_what_lies_in_the_store_and_is_not_the_benchs_stays(self):
        """The bench clears its own copies of masters away, and the oldest pictures. Nothing else that somebody laid there."""
        S_ = self.stack()
        room = self.store / 'tmp'
        room.mkdir()
        mine = [room / n for n in ('master-beetle.tiff', 'master-2026.tiff', 'master-final-2.tiff')]
        theirs = self.root / 'a disk with room' / 'red' / 'finished.tiff'
        theirs.parent.mkdir(parents=True)
        for f in (*mine, theirs):
            f.write_bytes(b'a picture that somebody drew by hand')
        gone = room / 'master-999999999-0.tiff'                                 # of a program that is gone
        gone.write_bytes(b'')
        link(_folder(S_.folder) / 'pictures', theirs.parents[1])                # kept on another disk, to save room
        with mock.patch.dict(os.environ, {'BENCH_KEEP_GB': '0'}):
            quiet(bench.look, [S_, lambda p: p.light * .5], at=(20, 20), size=16)
            quiet(bench.look, S_, at='whole')
            quiet(bench.develop(S_, {'exposure': 1}).whole)
        for f in (*mine, theirs):
            self.assertTrue(f.is_file(), f'{f.name} was deleted')
        self.assertFalse(gone.exists())

    def test_a_name_with_a_path_in_it_stays_in_its_folder(self):
        S_ = self.stack()
        a, b = bench.develop(S_), bench.develop(S_, {'exposure': 1})
        b.name = '\\..\\..\\..\\..\\..\\..\\my pictures\\sheet'
        (self.mine / 'sheet.png').write_bytes(b'a sheet of mine')
        with contextlib.suppress(OSError):
            quiet(bench.look, a, at='all', beside=b)
        self.assertEqual((self.mine / 'sheet.png').read_bytes(), b'a sheet of mine')

    # ---- 7. the PC, and calls that are stopped half way --------------------------------------------------------

    def test_a_fill_looks_at_the_disk_first(self):
        disk = types.SimpleNamespace(total=10 ** 12, used=0, free=10)
        with mock.patch('shutil.disk_usage', lambda *_: disk), self.assertRaisesRegex(OSError, 'room'):
            quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
        self.assertEqual([p.name for p in self.store.iterdir()], [])
        self.assertEqual(list(self.engine.glob('seen-*')), [])

    def test_a_fill_looks_at_the_memory_first(self):
        """Without a lock folder there is no turn to wait for: it looks once, and says what is missing."""
        big = [mock.patch.object(bench, 'HEAVY', 10, create=True)]
        with contextlib.ExitStack() as all_:
            for patch in (*big, mock.patch.object(D.pace, 'available', lambda: 11)):
                all_.enter_context(patch)
            os.environ.pop('BENCH_LOCKS', None)
            with self.assertRaisesRegex(MemoryError, '11 GB.*27.*BENCH_FREE_GB'):
                quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
            self.assertEqual([p.name for p in self.store.iterdir()], [])
            self.assertEqual(list(self.engine.glob('seen-*')), [])
            os.environ['BENCH_NEED_GB'] = '5 anyway'               # and whoever knows better says so
            quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)

    def test_a_wait_that_could_never_end_is_refused(self):
        """With a lock folder a fill waits for memory. A PC that has not so much in all would wait for ever."""
        small_pc = types.SimpleNamespace(total=16 * 2 ** 30, available=14 * 2 ** 30)
        with contextlib.ExitStack() as all_:
            for patch in (mock.patch.object(bench, 'HEAVY', 10), mock.patch.object(D.pace.psutil, 'virtual_memory', lambda: small_pc),
                          mock.patch.dict(os.environ, BENCH_HOME=str(self.root / 'home')),
                          mock.patch('time.sleep', side_effect=AssertionError('it waits'))):
                all_.enter_context(patch)
            with self.assertRaisesRegex(MemoryError, '27 GB.*16 GB in all.*BENCH_FREE_GB'):
                quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
            with self.assertRaisesRegex(MemoryError, '16 GB in all'), D.pace.held('an export'):
                pass
            with self.assertRaisesRegex(render.Refused, '16 GB in all'), render.held('a render'):
                pass
        self.assertEqual(list(self.engine.glob('seen-*')), [])

    def test_who_waits_for_memory_is_told_how_to_ask_for_less(self):
        out, naps = io.StringIO(), []

        def nap(s):
            naps.append(s)
            if len(naps) > 3:
                raise KeyboardInterrupt
        sign = Path(os.environ['BENCH_LOCKS']) / 'quiet.flag'
        for name, limit, free in (('SAY_S', -1, lambda: 14), ('SETTLE_S', -1, lambda: 14 if sign.exists() else 64)):
            naps.clear()                                        # the first line, and the line of who lets the others go
            with self.subTest(name), contextlib.redirect_stdout(out), mock.patch.object(bench, 'HEAVY', 10), mock.patch.object(
                    D.pace, name, limit), mock.patch.object(D.pace, 'NEAR', 1), mock.patch.object(D.pace, 'available', free), mock.patch(
                    'time.sleep', nap):
                with self.assertRaises(KeyboardInterrupt):
                    bench.window(self.shots, at=(16, 16), size=16, turn=0)
            self.assertRegex(out.getvalue(), '14 GB of memory are free, 27 are needed; BENCH_ROOM_GB or BENCH_FREE_GB')
            out.truncate(0)

    def test_a_number_of_gb_that_is_none(self):
        for said in ('0', '-5', 'nan', 'inf', '12,5', 'much'):
            with self.subTest(said), mock.patch.dict(os.environ, BENCH_NEED_GB=said), self.assertRaisesRegex(ValueError, 'BENCH_NEED_GB'):
                quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
        self.assertEqual(list(self.engine.glob('seen-*')), [])

    def test_a_fill_waits_for_its_turn(self):
        locks = self.root / 'locks'
        (locks / 'queue').mkdir(parents=True)
        lock = locks / 'gpu.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('another lane\n')
        p = self.child('w = bench.window(sys.argv[1], at=(8, 8), size=16, turn=0)', self.shots, BENCH_LOCKS=str(locks))
        until = time.time() + 60
        while not list((locks / 'queue').glob('*.txt')) and p.poll() is None and time.time() < until:
            time.sleep(.05)
        time.sleep(3)
        self.assertEqual(list(self.engine.glob('seen-*')), [])              # not while somebody else has the card
        (lock / 'owner.txt').unlink()
        lock.rmdir()
        _, wrong = p.communicate(timeout=120)
        self.assertEqual(p.returncode, 0, wrong[-1500:])
        self.assertGreater(len(list(self.engine.glob('seen-*'))), 0)
        self.assertEqual([q.name for q in locks.rglob('*')], ['queue'])     # and it gave back what it took
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(locks), BENCH_HOME=str(self.root / 'home')), mock.patch.object(D.pace, 'SAY_S', 0), render.held('mine', need=0):
            quiet(bench.window, self.shots, at=(24, 8), size=16, turn=0)    # inside a hold of one's own it goes on

    def test_two_fills_at_once_do_not_read_each_others_log(self):
        (self.engine / 'slow').write_text('3')
        ask = ('w = bench.window(sys.argv[1], at=(int(sys.argv[2]), 8), size=16, turn=0)\nprint(w.folder.name)')
        many = [self.child(ask, self.shots, x) for x in (8, 24)]
        for x, p in zip((0, 16), many):
            out, wrong = p.communicate(timeout=120)
            self.assertEqual(p.returncode, 0, wrong[-1500:])
            self.assertEqual(out.split()[-1], f'kept-{x}-0')
        self.assertIn('kept window', (self.store / 'last-fill.log').read_text())

    def test_a_note_cut_short_is_no_end(self):
        for cut in (b'', b'{"kept": "kept-8', b'[]', b'{}'):
            with self.subTest(cut):
                quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
                note, = (self.store / 'asked').glob('*.json')
                note.write_bytes(cut)
                w, _ = quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
                self.assertTrue(w.folder.is_dir())

    def test_a_fill_that_ends_badly_leaves_nothing(self):
        (self.engine / 'engine.py').write_text('import sys; print("it broke"); sys.exit(4)')
        with self.assertRaisesRegex(RuntimeError, 'it broke') as told:
            quiet(bench.window, self.shots, at=(16, 16), size=16, turn=0)
        self.assertEqual([p.name for p in self.store.iterdir()], ['last-fill.log'])
        self.assertIn(str(self.store / 'last-fill.log'), str(told.exception))    # the file that it names is there
        self.untouched()

    def test_the_made_stack_written_twice_at_once(self):
        folder = self.root / 'made here'

        def write(part, crossed):
            waits.wait(20)
            (part / 'made.json').write_text('{"sharp": {}}')
        waits, wrong = threading.Barrier(2), []

        def one():
            try:
                bench.made_stack(folder)
            except BaseException as why:
                wrong.append(why)
        with mock.patch.object(made, '_write', write):
            two = [threading.Thread(target=one) for _ in range(2)]
            [t.start() for t in two]
            [t.join() for t in two]
        self.assertEqual(wrong, [])
        self.assertEqual([p.name for p in next(folder.iterdir()).iterdir() if p.name.endswith('.part')], [])

    # ---- 3 and 4. the rig, and everybody's Strehl: no door is open ---------------------------------------------

    def test_the_bench_starts_no_other_program_and_opens_no_line(self):
        """Every program that the bench starts, by the file and the function that starts it, and no way to a network."""
        starts = {}
        for file in sorted((HERE / 'bench').glob('*.py')):
            text = file.read_text('utf-8')
            self.assertIsNone(re.search(r'(?m)^\s*(?:import|from) +(?:urllib|http|socket|requests|ftplib|smtplib|webbrowser|serial|usb|'
                                        r'paramiko|asyncio)\b|os\.(?:system|startfile|popen|exec|spawn)', text), file.name)
            starts[file.name] = len(re.findall(r'(?:subprocess\.(?:run|Popen|call|check_\w+)|\bStarted|= _Born)\(', text))
        self.assertEqual({k: v for k, v in starts.items() if v},
                         # Two of pace.py are `Started` itself, on Windows and elsewhere, with what its caller gives. Its
                         # callers count too: a job of `pace.run`, a render, a study, a row of a finish. Two more are the watcher of
                         # a hold, which is this Python with render.py, and the program in between that starts it.
                         # The last asks Git Bash for its list of programs; it gets no words of ours and writes nothing.
                         # Two of taken.py: git, which it only asks, and this Python with the bench of the tree that is looked at. That
                         # one gets an empty folder as LOCALAPPDATA, no BENCH_ of anybody and the kept questions, and it answers them: test-asked.py
                         # holds that.
                         # The second of withstack_make.py is Windows' icacls, which marks the working folder of a row: it gets
                         # fixed words and one folder, which that same call made a moment before and which is still empty: never one
                         # that was there. It gets no settings folder at all, and knows nothing of the rig.
                         {'__init__.py': 1, 'history.py': 1, 'pace.py': 6, 'remake.py': 1, 'render.py': 2, 'shelf.py': 1, 'studies.py': 1,
                          'taken.py': 2, 'withstack.py': 1, 'withstack_make.py': 2},
                         'a new program is started: does it get a scratch LOCALAPPDATA, and can it reach the rig?')

    def test_no_call_writes_into_the_source(self):
        """Everybody's Strehl is this repository: a file of it is written by scripts/shelf.py alone, never by a call."""
        with mock.patch.object(S, '_save', side_effect=AssertionError('a file of the repository would be written')):
            for call in (lambda: bench.help(), lambda: bench.shelf('dull wings'), lambda: bench.use('haze')):
                quiet(call)


def _folder(p):
    p.mkdir(parents=True, exist_ok=True)
    return p


if __name__ == '__main__':
    unittest.main()

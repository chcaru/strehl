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
import subprocess
import sys
import tempfile
import textwrap
import threading
import types
import unittest
from unittest import mock

import numpy as np
import tifffile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TEMP = tempfile.TemporaryDirectory(prefix='bench-guards-', ignore_cleanup_errors=True)
ROOT = Path(TEMP.name).resolve()
os.environ['BENCH_STORE'] = str(ROOT / 'store')
os.environ['BENCH_LOCKS'] = str(ROOT / 'locks')     # without the name render.py goes to the locks of the PC it was written on
(ROOT / 'locks/queue').mkdir(parents=True)
for name in ('BENCH_SHELF', 'BENCH_AUTHOR', 'BENCH_HOME', 'BENCH_HISTORY'):
    os.environ.pop(name, None)
import bench                                                                                       # noqa: E402
from bench import history, look as _, made, offer as __, page, photograph as ph, place, render, small   # noqa: E402, F401
from bench import closed, develop as ___                                                           # noqa: E402, F401
S = sys.modules['bench.shelf']
D, LOOK, OFFER = (sys.modules[f'bench.{n}'] for n in ('develop', 'look', 'offer'))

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
                                  (OFFER, 'gone_black', lambda p: []), (render, 'available', lambda: 64), (D.pace, 'available', lambda: 64)):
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

    # ---- 1. the shots ------------------------------------------------------------------------------------------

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

    def test_a_recipe_names_no_place_to_write(self):
        """A recipe is a text that somebody hands on, and its arguments go to the engine as they stand."""
        recipe = self.mine / 'beetle.recipe.toml'
        for words in (['--sensor-master', str(self.shots / 'made-0001.ARW')], [f'--window-store={self.shots}'],
                      ['--region-only-photo', str(self.library / 'chosen.jpg')], ['-o', 'x.tiff'], ['-ox.tiff']):
            with self.subTest(words[0]), mock.patch.dict(os.environ, {'BENCH_HOME': str(self.root / 'lane')}):
                recipe.write_text(f'[engine]\narguments = {json.dumps(["--srgb", *words])}\n', 'utf-8')
                with self.assertRaisesRegex(render.Refused, 'a place to write'):
                    quiet(render.fold, self.shots, recipe=recipe, program=self.program)
                self.assertEqual(list(self.engine.glob('seen-*')), [], 'the engine was started')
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

    # ---- 2. the house ------------------------------------------------------------------------------------------

    def test_what_words_tell_whatever_they_are_written_in(self):
        S_ = types.SimpleNamespace(entry={}, folder=self.root, name='beetle')
        for text in ('//server/share/beetle', 'smb://nas/beetle', '%USERPROFILE%\\beetle', '$HOME/beetle', '${HOME}/beetle',
                     '\uff23\uff1a\uff3cUsers\uff3cme', 'C\u200b:\\Users\\me', '20\u200d26-12-24', 'at 192.168.1.4', '+1 555 123 4567'):
            with self.subTest(ascii(text)):
                with self.assertRaises(ValueError):
                    page.check_words(S_, the_question=text)
        for text in ('Which of the two would you keep?', 'A/B: the left or the right one?', 'Is 0.5 // 1 enough?', 'Is +20 better?',
                     'He asked: warmer // colder?', 'Version 1.2 or 1.3?'):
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
        p = self.child('bench.develop(bench.stack("beetle"), out=sys.argv[1])', self.mine / 'final.tiff')
        for _ in range(600):
            if (self.engine / 'started').exists():
                break
            threading.Event().wait(.05)
        import psutil
        for c in psutil.Process(p.pid).children(recursive=True):                # what this test started, and nothing else
            with contextlib.suppress(psutil.Error):
                c.kill()
        p.kill()
        p.communicate()
        self.assertTrue((self.engine / 'started').exists())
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
        self.untouched()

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
            starts[file.name] = len(re.findall(r'subprocess\.(?:run|Popen|call|check_\w+)\(', text))
        self.assertEqual({k: v for k, v in starts.items() if v},
                         {'__init__.py': 1, 'history.py': 1, 'pace.py': 1, 'render.py': 3, 'shelf.py': 1},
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

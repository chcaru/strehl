"""Jobs that have the program read a whole stack: one at a time on this PC, and never beside a small one.

Run: python scripts/test-bench-whole.py. No strehl, no graphics card, no capture and no real lock folder: a made-up engine
stands in, slowed, and each test has locks of its own. The lines (a) to (g), and what each must catch, were written before the
code: experiments/agent-toolbox-build/whole-jobs/README.md.

Other programs may work beside this. So no line here says that something is over within so many real seconds. A rule about time runs on a
planted clock (`on_a_clock`), where a second is a look. Else a test waits until a thing is so, for LONG at the most, and asks in what order
things came, how many there were, or that something did not come too early.
"""
import ast
import contextlib
import errno
import importlib.util
import io
import json
import os
import pathlib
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

import psutil

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
# A place of its own, and not the PC's TEMP: STREHL_TEST_TMP, or target/test-temp of this checkout. What a run that was killed left there goes now.
PLACE = Path(os.environ.get('STREHL_TEST_TMP') or HERE.parent / 'target' / 'test-temp')
PLACE.mkdir(parents=True, exist_ok=True)
for old in PLACE.glob('bench-whole-*-*'):
    if (number := old.name.split('-')[2]).isdigit() and not psutil.pid_exists(int(number)):
        shutil.rmtree(old, ignore_errors=True)
TEMP = tempfile.TemporaryDirectory(prefix=f'bench-whole-{os.getpid()}-', dir=PLACE, ignore_cleanup_errors=True)
os.environ['TEMP'] = os.environ['TMP'] = os.environ['TMPDIR'] = tempfile.tempdir = TEMP.name      # and so for each program that a test starts
for name in ('BENCH_LOCKS', 'BENCH_HOME', 'BENCH_LANE', 'BENCH_SHELF', 'BENCH_NEED_GB', 'BENCH_ROOM_GB', 'BENCH_FREE_GB', 'BENCH_SPARE_GB'):
    os.environ.pop(name, None)
os.environ['BENCH_STORE'] = TEMP.name
import bench                                                                                       # noqa: E402
from bench import pace, render, whole                                                              # noqa: E402
H = sys.modules['bench.help']
LONG = 600                                      # no rule: what has not come by then never will

ENGINE = next(ast.literal_eval(n.value) for n in ast.parse((HERE / 'test-bench-guards.py').read_text('utf-8')).body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'ENGINE')
for was, now in (("'rect': [0, 0, n, n], 'grid': [2 * n, 2 * n]", "'rect': [place[0] // 2, place[1] // 2, n, n], 'grid': [400, 400]"),
                 ("'at': [0, 0], 'size'", "'at': json.loads((pathlib.Path(words[1]) / 'window.json').read_text())['rect'][:2], 'size'")):
    assert ENGINE.count(was) == 1
    ENGINE = ENGINE.replace(was, now)           # a picture of 800 pixels, so that there are places enough
# Before the made-up engine does its work it writes down who else runs, and holds a file for as long as it lives. It reads its stack until
# nobody holds it: the file `hold`.
BESIDE = r'''
import atexit, os, pathlib, sys, time
import psutil
_here = pathlib.Path(__file__).resolve().parent
def _lives(mark):
    """Whether the program that wrote this file lives. Its number may have gone to another since: that one was born after the file."""
    try:
        return psutil.Process(int(mark.name.split('-')[2])).create_time() <= mark.stat().st_mtime
    except (psutil.NoSuchProcess, FileNotFoundError):
        return False
_alive = lambda: sorted(p.name for p in _here.glob('running-*') if _lives(p))
_mine = _here / ('running-%s-%d' % (sys.argv[1], os.getpid()))
_mine.write_text('')
atexit.register(lambda: _mine.unlink())
_began = time.time()
if sys.argv[1] == 'stack':
    time.sleep(.4)
    (_here / ('stack-%d.txt' % os.getpid())).write_text('%r %s' % (_began, ' '.join(n for n in _alive() if n != _mine.name)))
    while (_here / 'hold').exists():
        time.sleep(.02)
'''
HEAD = f'''
import sys, os, time, pathlib, threading
sys.path.insert(0, {str(HERE)!r})
import bench
from bench import pace, render, whole
pace.SAY_S, pace.STEADY, pace.NEAR = 1, 1, 1
pace.available = render.available = lambda: 64.
pace.room = lambda: (200., 200.)
bench.HEAVY = whole.HEAVY = 10
engine = pathlib.Path(os.environ['BENCH_PROGRAM']).parent
pace.ONE = 'strehl-bench-test-' + engine.parent.name
def small(what, seconds):
    with pace.held(what, need=0):
        mine = engine / f'running-small-{{os.getpid()}}-{{time.time_ns()}}'
        mine.write_text('')
        with open(engine / 'small.txt', 'a') as f:
            f.write(repr(time.time()) + chr(10))
        time.sleep(seconds)
        mine.unlink()
'''
# A small job that waits and looks twenty times a second and not once: no lock comes free unseen by all of them.
EAGER = 'import types\npace.time = types.SimpleNamespace(**vars(time) | {"sleep": lambda s: time.sleep(min(s, .05))})\n'
# One that counts its looks: what is to happen at each third look happens there, however far apart they are.
LOOKS = 'import types\nlooks = [0]\ndef nap(s):\n    looks[0] += s >= 1\n    time.sleep(s)\npace.time = types.SimpleNamespace(**vars(time) | {"sleep": nap})\n'
WINDOW = 'w = bench.window(sys.argv[1], at=(int(sys.argv[2]), 8), size=16, turn=0)\nprint("kept", w.folder.name)'


# Windows' two words for: there is no memory to give. Python's own is MemoryError.
NO_ROOM = {'12': lambda: OSError(errno.ENOMEM, 'Not enough space'), '1455': lambda: OSError(22, 'The paging file is too small', None, 1455)}
WAYS = NO_ROOM | {'MemoryError': MemoryError, 'denied': lambda: PermissionError(13, 'Access is denied')}
_planted = [None]                               # what is asked of each file that this program opens, names, lists or deletes
sys.addaudithook(lambda event, given: _planted[0] and _planted[0](event, given))


class Whole(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix='w-', dir=TEMP.name, ignore_cleanup_errors=True)
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.store, self.engine, self.locks, self.shots = (self.root / n for n in ('store', 'engine', 'locks', 'shots'))
        for folder in (self.store, self.engine, self.locks / 'queue', self.shots):
            folder.mkdir(parents=True)
        (self.locks / 'slots.txt').write_text('3')
        (self.engine / 'engine.py').write_text(BESIDE + ENGINE, 'utf-8')
        self.program = self.engine / ('strehl.cmd' if os.name == 'nt' else 'strehl')
        self.program.write_text(f'@"{sys.executable}" -B "%~dp0engine.py" %*\r\n' if os.name == 'nt' else
                                f'#!/bin/sh\nexec "{sys.executable}" -B "$(dirname "$0")/engine.py" "$@"\n')
        self.program.chmod(0o755)
        for k in range(2):
            (self.shots / f'made-{k}.ARW').write_bytes(b'a shot of a stack that takes a while')
        self.env = {'BENCH_STORE': str(self.store), 'BENCH_PROGRAM': str(self.program), 'LOCALAPPDATA': str(self.root),
                    'BENCH_LOCKS': str(self.locks), 'BENCH_HOME': str(self.root / 'home')}
        for patch in (mock.patch.dict(os.environ, self.env), *(mock.patch.object(*p) for p in (
                (bench, 'HEAVY', 10), (whole, 'HEAVY', 10), (pace, 'STEADY', 1), (pace, 'NEAR', 1), (pace, 'SAY_S', 0), (pace, 'guard', lambda root: None),
                (pace, 'available', lambda: 64.), (render, 'available', lambda: 64.), (pace, 'room', lambda: (200., 200.))))):
            patch.start()
            self.addCleanup(patch.stop)
        one = mock.patch.object(pace, 'ONE', 'strehl-bench-test-' + self.root.name, create=True)     # not the PC's own: a real job may run now
        one.start()
        self.addCleanup(one.stop)
        pace._forget()                                                          # what this PC could promise in the test before
        self.flag, self.kids = self.locks / 'quiet.flag', []
        self.addCleanup(self.end)

    def end(self):
        for p in self.kids:
            p.kill()
            p.wait()
            p.stdout.close()

    def child(self, text, *words, **env):
        return self.start([sys.executable, '-B', '-c', HEAD + textwrap.dedent(text), *words], **env)

    def start(self, command, **env):
        env = os.environ | {'OPENBLAS_NUM_THREADS': '1', 'OMP_NUM_THREADS': '1'} | env
        p = subprocess.Popen([*map(str, command)], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        p.said = []
        p.reader = threading.Thread(target=lambda: p.said.extend(iter(p.stdout.readline, '')), daemon=True)
        p.reader.start()
        self.kids.append(p)
        return p

    def done(self, *kids, seconds=LONG):
        for p in kids:
            p.wait(seconds)
            p.reader.join(5)
            self.assertEqual(p.returncode, 0, ''.join(p.said))

    def until(self, f, seconds=LONG):
        end = time.time() + seconds
        while time.time() < end:
            if got := f():
                return got
            time.sleep(.02)
        self.fail('it did not come')

    def stacks(self):
        """[(when it began, who ran beside it)] of the whole jobs that ran."""
        return sorted((float(row[0]), row[1:]) for p in self.engine.glob('stack-*.txt') for row in [p.read_text().split()])

    def left(self):
        """What lies in the lock folder, but for the empty folder of the whole jobs, with the file by which one program at a time sweeps."""
        return sorted(p.relative_to(self.locks).as_posix() for p in self.locks.rglob('*') if p.name not in ('whole', '.sweep.lock', '.pause', '.since')
                      and 'measured' not in p.parts)

    def small(self):
        """Whether a small job starts, as an older bench would let it: it counts the tickets in `queue` alone."""
        def one():
            with pace.held('small', need=0):
                return True
        return self.wait_for(one)[1]

    def alone(self):
        for _, beside in self.stacks():
            self.assertEqual(beside, [])

    def wait_for(self, call, seconds=LONG, until=None):
        """What a call printed that is stopped after so long, or once `until` says so of what it printed, and what it gave, or None."""
        out, began, sleep, got = io.StringIO(), time.time(), time.sleep, None
        pace._forget()

        def nap(s):
            if time.time() - began > seconds or until and until(out.getvalue()):
                raise KeyboardInterrupt
            sleep(min(s, .05))
        with mock.patch.object(pace.time, 'sleep', nap), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
                contextlib.suppress(KeyboardInterrupt):
            got = call()
        return out.getvalue(), got

    def on_a_clock(self, call, seconds, room=lambda t: 200., **more):
        """A call on a clock that goes on only while it sleeps. `room` says what can be promised after so many seconds. What it printed and
        gave, and whether the sign stood, at each look: a slow PC changes nothing of it."""
        began, out, signs, got = time.time(), io.StringIO(), [], None
        at, sleep = [began], time.sleep
        pace._forget()

        def nap(s):
            at[0] += s
            if s >= 1:
                signs.append(self.flag.exists())
            if at[0] - began > seconds:
                raise KeyboardInterrupt
            sleep(.002)
        clock = types.SimpleNamespace(**vars(time) | {'time': lambda: at[0], 'monotonic': lambda: at[0], 'sleep': nap})
        with contextlib.ExitStack() as all_, contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), contextlib.suppress(KeyboardInterrupt):
            for name, value in (more | {'time': clock, 'room': lambda: (room(at[0] - began), 200.)}).items():
                all_.enter_context(mock.patch.object(pace, name, value))
            got = call()
        return out.getvalue(), got, signs

    def times(self, signs):
        """How often the sign went up, and for how many looks it stood at the longest."""
        stood = [len(run) for run in ''.join('x' if up else ' ' for up in signs).split()]
        return len(stood), max(stood, default=0)

    def window(self, x=8, **named):
        return bench.window(self.shots, at=(x, 8), size=16, turn=0, **named)

    # ---- the lines ---------------------------------------------------------------------------------------------

    def test_a_two_ask_at_one_moment(self):
        for k in range(12):
            same, go = k % 2, self.root / f'go-{k}'
            (self.engine / 'slow').write_text('.3')
            before, x = len(self.stacks()), 8 + 32 * k
            two = [self.child(f'while not os.path.exists({str(go)!r}): time.sleep(.005)\n' + WINDOW, self.shots, x + (0 if same else 16 * j))
                   for j in range(2)]
            time.sleep(.2)
            go.touch()
            self.done(*two)
            for j, p in enumerate(two):
                self.assertIn(f'kept kept-{x - 8 + (0 if same else 16 * j)}-0\n', p.said)
            self.assertEqual(len(self.stacks()) - before, 1 if same else 2, [p.said for p in two])
        self.alone()
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_b_and_c_a_stream_of_small_jobs(self):
        """It gets in within one small job's length, beside none, and none starts while it waits or runs."""
        stop, long = self.root / 'stop', 6
        stream = [self.child(EAGER + f'time.sleep({k} * .4)\nwhile not os.path.exists({str(stop)!r}): small("small", {long if k == 1 else .7})') for k in range(5)]
        # Two more wait behind the three that run: they would start as soon as one of these ends.
        # One is long and has just begun: a whole job that did not look at every lock would start beside it.
        slow = f'running-small-{stream[1].pid}-*'
        self.until(lambda: len(list(self.engine.glob('running-small-*'))) == 3 and len(list((self.locks / 'queue').glob('*.txt'))) == 5
                   and any(time.time() - int(p.name.split('-')[3]) / 1e9 < 1 for p in self.engine.glob(slow)))
        (self.engine / 'slow').write_text('1.5')
        w = self.child(WINDOW, self.shots, 8)
        self.until(self.flag.exists)
        up = self.flag.stat().st_mtime
        began = self.until(self.stacks)[0][0]
        self.done(w)
        over = time.time()
        starts = lambda: [float(t) for t in (self.engine / 'small.txt').read_text().split()]
        self.until(lambda: max(starts()) > over - 1)                            # and they go on after it
        # It waits for those that run and for no other: so it begins within one small job's length. Two may have had their lock as the sign went up.
        self.assertLessEqual(sum(up < t < began for t in starts()), 2, (up, began))
        self.assertEqual([t for t in starts() if began <= t < began + 1.5], [])
        stop.touch()
        self.done(*stream)
        self.alone()
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_c_none_starts_between_two_whole_jobs(self):
        (self.engine / 'slow').write_text('1')
        (self.engine / 'hold').write_text('')
        first = self.child(WINDOW, self.shots, 8)
        self.until(self.stacks)
        second = self.child(WINDOW, self.shots, 24)
        self.until(lambda: len(pace.wholes(self.locks)) == 2)
        small = self.child(EAGER + 'nap = pace.time.sleep\npace.time.sleep = lambda s: (print("looks", flush=True), nap(s))\nsmall("small", .1)')
        self.until(lambda: any('looks' in line for line in small.said))         # twenty times a second, for a moment without the sign
        (self.engine / 'hold').unlink()
        self.done(first, second, small)
        self.assertGreater(float((self.engine / 'small.txt').read_text()), self.stacks()[1][0] + 1)
        self.alone()

    def test_d_six_of_24_are_ended_by_force(self):
        (self.engine / 'slow').write_text('1.5')
        kids = [self.child('small("small", 1)') for _ in range(9)]
        kids += [self.child(WINDOW, self.shots, 8 + 16 * k) for k in range(4)]
        kids += [self.child('small("small", 1)') for _ in range(11)]
        dead = [self.until(lambda: self.small_holder(kids))]
        dead[0].kill()
        reader = lambda: next((p for p in kids[9:13] if p.poll() is None and any(f'born {p.pid} ' in (pace._read(f) or '') for f in
                              self.locks.glob('gpu*.lock/owner.txt')) and list(self.engine.glob('running-stack-*'))), None)
        dead.append(self.until(reader))
        dead[1].kill()
        waits = [p for p in kids if p not in dead and p.poll() is None]
        dead += waits[:1] + waits[-3:]
        for p in dead[2:]:
            p.kill()
        self.assertEqual(len(set(dead)), 6)
        self.done(*[p for p in kids if p not in dead])
        last = self.child(WINDOW, self.shots, 200)
        self.done(last)
        self.assertIn('kept kept-192-0\n', last.said)
        self.alone()
        self.assertEqual(self.left(), ['queue', 'slots.txt'])
        self.assertIn('was taken over, for its program is gone', ''.join(''.join(p.said) for p in kids))

    def small_holder(self, kids):
        for file in self.locks.glob('gpu*.lock/owner.txt'):
            who = pace.written_by(file)
            for p in kids[:9]:
                if who and p.pid == who[0] and p.poll() is None:
                    return p

    def test_e_too_little_memory(self):
        for name, value, words in (('available', lambda: 14., '14 GB of memory are free, 27 are needed'),
                                   ('room', lambda: (20., 90.), '20 GB can still be promised to programs, 49 are needed')):
            with self.subTest(name), mock.patch.object(pace, name, value):
                said, got = self.wait_for(self.window, 1)
                self.assertIsNone(got)
                self.assertRegex(said, words + '.*; BENCH_ROOM_GB or BENCH_FREE_GB names another figure')
                self.assertFalse(self.flag.exists())                            # nobody could give it so much back: they go on
                os.environ['BENCH_NEED_GB'] = '12 anyway'
                self.assertIsNotNone(self.wait_for(self.window)[1])
                del os.environ['BENCH_NEED_GB']
                for p in [*self.store.glob('asked/*'), *self.locks.glob('measured/*')]:     # else it knows how little the made stack takes
                    p.unlink()
        pc = types.SimpleNamespace(total=16 * 2 ** 30, available=14 * 2 ** 30)
        ran = len(self.stacks())
        for patch in (mock.patch.object(pace.psutil, 'virtual_memory', lambda: pc), mock.patch.object(pace, 'room', lambda: (30., 30.))):
            with patch, mock.patch.object(pace.time, 'sleep', side_effect=AssertionError('it waits')), \
                    self.assertRaisesRegex(MemoryError, 'Nothing was started.*BENCH_ROOM_GB or BENCH_FREE_GB'):
                self.wait_for(self.window, 1)
        self.assertEqual((len(self.stacks()), self.left()), (ran, ['queue', 'slots.txt']))

    def test_e_what_the_memory_cannot_carry_does_not_stop_the_others(self):
        """The small jobs could give enough back, but do not: after a while they go again."""
        other = self.locks / 'gpu.lock'
        other.mkdir()
        (other / 'owner.txt').write_text('a lane that never ends\n')
        said, _, signs = self.on_a_clock(self.window, 9, SETTLE_S=3, BACK_S=60)
        self.assertIn('gpu.lock did not come free', said)
        self.assertEqual(self.times(signs)[0], 1)
        self.assertEqual(self.left(), ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
        (self.locks / 'whole/.pause').unlink()                                  # else the next would have to wait it out
        _, _, signs = self.on_a_clock(self.window, 50, SETTLE_S=3, BACK_S=60)
        ups, longest = self.times(signs)
        self.assertEqual((ups, longest <= 5, signs[-1], len(signs) > 40), (1, True, False, True), signs)

    def test_f_no_file_is_no_sign(self):
        """Whatever the environment says. A script beside the bench took a missing setting for somebody's sign and waited for ever."""
        for names in ({}, {'JOB_QUIET_MARK': ''}, {'JOB_QUIET_MARK': 'other', 'QUIET': '1', 'BENCH_QUIET': '1'}):
            with mock.patch.dict(os.environ, names):
                self.assertFalse(self.flag.exists())
                self.assertTrue(self.small(), names)
                said, got = self.wait_for(lambda: self.window(8 + 16 * len(names)))
                self.assertIsNotNone(got, said)
                self.assertNotIn('kept quiet', said)
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_f_the_keepers_sign(self):
        self.flag.write_text('raised by the waiter of the keeper\n')
        said, got = self.wait_for(self.window, 1.5)
        self.assertIsNone(got)
        self.assertIn('this PC is kept quiet: quiet.flag lies in its lock folder, and says: raised by the waiter', said)
        self.assertEqual(self.flag.read_text(), 'raised by the waiter of the keeper\n')
        for text in ('', 'raised by a whole job of the bench: a text that somebody copied\n'):
            self.flag.write_text(text)
            self.assertIsNone(self.wait_for(self.window, 1)[1])
            self.assertEqual(self.flag.read_text(), text)
        self.assertEqual(self.stacks(), [])
        threading.Timer(1, self.flag.unlink).start()
        said, got = self.wait_for(self.window)
        self.assertIsNotNone(got, said)

    def test_f_the_keeper_writes_over_the_sign_at_that_moment(self):
        """His script looks for the file and then writes it: the bench may have raised its own in between."""
        real = pace._all_locks

        def late(*given):
            got = real(*given)
            self.flag.write_text('of the keeper')
            return got
        with mock.patch.object(pace, '_all_locks', late):
            self.assertIsNone(self.wait_for(self.window, until=lambda _: pace._read(self.flag) == 'of the keeper')[1])
        self.assertEqual((self.flag.read_text(), self.stacks(), list(self.locks.glob('gpu*'))), ('of the keeper', [], []))

    def test_g_without_a_lock_folder(self):
        del os.environ['BENCH_LOCKS']
        before = self.left()
        said, got = self.wait_for(self.window)
        self.assertIsNotNone(got)
        self.assertRegex(said, 'this place is new, so the whole stack is read once: .*34 GB of memory and 1.5 to 3 minutes.*The window '
                               'will lie in .*store, about 0 GB')
        self.assertLess(said.index('this place is new'), len(said))
        self.assertEqual((self.left(), [p.name for p in self.root.rglob('*.lock') if p.is_dir()]), (before, []))
        said, _ = self.wait_for(self.window)
        self.assertNotIn('is new', said)                                        # it is kept now
        with mock.patch.object(pace, 'available', lambda: 11.), self.assertRaisesRegex(MemoryError, '11 GB of memory are free, 27'):
            self.wait_for(lambda: self.window(24), 5)

    def test_f_the_keeper_takes_his_sign_down_while_many_look_at_it(self):
        """On Windows a file that a program reads as Python does can be deleted by nobody at that moment."""
        stop = threading.Event()

        def look():
            while not stop.is_set():
                pace._read(self.flag)
        many = [threading.Thread(target=look) for _ in range(4)]
        for t in many:
            t.start()
        try:
            for _ in range(300):
                self.flag.write_text('kept quiet')
                self.flag.unlink()
        finally:
            stop.set()
            for t in many:
                t.join()

    # ---- beside the lines --------------------------------------------------------------------------------------

    def test_the_cost_is_said_before_the_wait_and_the_start(self):
        self.flag.write_text('kept quiet')
        self.assertIn('this place is new', self.wait_for(self.window, .5)[0])
        self.assertEqual(self.stacks(), [])

    def test_inside_a_small_hold_it_refuses_and_inside_a_whole_one_it_goes_on(self):
        with pace.held('folds', need=0), self.assertRaisesRegex(pace.Inside, 'render.whole'):
            self.window()
        self.assertEqual(self.stacks(), [])

        def two():
            with render.whole('two windows', self.shots) as cost:
                self.assertEqual(len(list(self.locks.glob('gpu*.lock'))), 3)
                self.assertIsNone(cost.planes)
                return self.window(8), self.window(24)
        said, got = self.wait_for(two)
        self.assertEqual(len(got), 2)
        self.assertIn('two windows: the whole stack is read once', said)
        self.assertEqual((self.left(), pace._mine, pace._whole), (['queue', 'slots.txt'], [], []))

    def test_a_whole_render_has_the_pc_to_itself(self):
        """By hand and by a recipe. The engine is not asked: what matters is what is held when it would start."""
        seen = []

        def watched(command, env, log, *_):
            seen.append((sorted(p.name for p in self.locks.glob('gpu*')), pace._read(self.flag).split(':')[0]))
            Path(command[command.index('--linear-master') + 1]).write_bytes(b'a master')
            return {'exit': 0, 'stopped': '', 'command': []}
        recipe = self.root / 'r.toml'
        recipe.write_text('[engine]\narguments = []\n[merge]\npits = "two-reads"\n')
        with mock.patch.object(render, 'watched', watched), mock.patch.object(
                render.subprocess, 'run', lambda *_, **__: types.SimpleNamespace(returncode=0)):
            by_hand, _ = self.wait_for(lambda: render.fold(self.shots, program=self.program))
            by_recipe, _ = self.wait_for(lambda: render.fold(self.shots, recipe, self.program))
        self.assertEqual(seen, [(['gpu.lock', 'gpu2.lock', 'gpu3.lock'], pace.FLAG)] * 2)
        self.assertIn('up to 34 GB', by_hand)
        self.assertRegex(by_recipe, 'every shot twice. That took up to 40 GB')
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_an_error_inside_is_the_callers_own(self):
        with self.assertRaisesRegex(MemoryError, 'of the caller'), contextlib.redirect_stdout(io.StringIO()):
            with render.whole('a job', self.shots):
                raise MemoryError('of the caller')
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_what_a_dead_job_of_another_kind_left_stays(self):
        """Nothing ends with a script that made its lock by hand: its strehl may still run."""
        gone, lock = self.buried(), self.locks / 'gpu2.lock'
        lock.mkdir()
        for more, stays in (('', True), (pace.ENDS + '\n', False)):
            (lock / 'owner.txt').write_text(f'a job\n{gone}{more}')
            with contextlib.redirect_stdout(io.StringIO()):
                pace.sweep(self.locks, print)
            self.assertEqual(lock.exists(), stays)

    @unittest.skipUnless(os.name == 'nt', 'elsewhere nothing says that it ends with its program')
    def test_one_that_waits_for_memory_keeps_no_small_job_back(self):
        """Not by its place in the queue either: with one lock only the oldest ticket may run."""
        (self.locks / 'slots.txt').write_text('1')
        w = self.child('pace.available = lambda: 14.\npace.SETTLE_S, pace.BACK_S = 2, 60\n' + WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks))
        time.sleep(1.5)
        self.assertEqual((self.flag.exists(), self.small()), (False, True))
        w.kill()
        w.wait()
        # And one that could have it, but does not get it: it raises the sign, then lets the others go.
        w = self.child('n = [0]\ndef free():\n    n[0] += 1\n    return 64. if n[0] < 4 else 14.\npace.available = free\n'
                       'pace.SETTLE_S, pace.BACK_S = 60, 60\n' + WINDOW, self.shots, 8)
        self.until(self.flag.exists)
        self.until(lambda: not self.flag.exists())
        self.until(lambda: pace._pause(self.locks))
        self.assertTrue(self.small())
        self.assertIn('Small jobs go before any whole one for', ' '.join(H.queue().split()))
        self.assertIn('The sign is down and small jobs go on', ''.join(w.said))

    def stands(self, seconds):
        """Whether the sign stood at any moment of so many seconds. Only a test that wants a no may ask so."""
        end = time.time() + seconds
        while time.time() < end:
            if self.flag.exists():
                return True
            time.sleep(.02)
        return False

    def test_an_instant_of_memory_raises_no_sign(self):
        """Seen on the real PC: the owner's build let 20 GB go for a second, and took them again."""
        _, got, signs = self.on_a_clock(self.window, 90, lambda t: 90. if t % 5 < 1.9 else 3., NEAR=3)
        self.assertEqual((got, self.times(signs), len(signs) > 60), (None, (0, 0), True))

    def test_the_sign_comes_down_when_the_memory_goes_again(self):
        """While a small job still runs, and with none: then nobody would stand still for a job that cannot begin."""
        lock = self.locks / 'gpu.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('a small job')
        for busy in (True, False):
            said, got, signs = self.on_a_clock(self.window, 55, lambda t: 3. if self.flag.exists() else 90., NEAR=1, STEADY=5, LOST=3, AGAIN_S=60)
            ups, longest = self.times(signs)
            self.assertEqual((got, ups, longest < 6, len(signs) > 40), (None, 1, True, True), (busy, signs))
            self.assertIn('The sign is down', said)
            self.assertEqual(self.stacks(), [])
            (self.locks / 'whole/.pause').unlink()
            if busy:
                (lock / 'owner.txt').unlink()
                lock.rmdir()

    def test_the_memory_is_asked_once_more_with_every_lock_in_hand(self):
        asked = []

        def room(t):
            asked.append(len(list(self.locks.glob('gpu*.lock'))))
            return 3. if asked[-1] == 3 else 90.
        _, got, _ = self.on_a_clock(self.window, 30, room)
        self.assertEqual((got, self.stacks(), max(asked)), (None, [], 3))

    def test_the_memory_has_to_stand_for_three_looks_before_it_starts(self):
        steady = [False]
        room = lambda t: 90. if steady[0] or not self.flag.exists() or int(t) % 3 else 3.
        _, got, signs = self.on_a_clock(self.window, 40, room, STEADY=3, LOST=99)
        self.assertEqual((got, self.stacks(), signs[-1]), (None, [], True))
        steady[0] = True
        _, got, signs = self.on_a_clock(self.window, LONG, room, STEADY=3, LOST=99)
        self.assertIsNotNone(got)
        self.assertLessEqual(self.times(signs)[1], 4)                           # and then it does not linger

    def test_a_lock_above_the_number_of_locks(self):
        """Whoever keeps the PC wrote a smaller number, and a job on the third lock still runs."""
        lock = self.locks / 'gpu3.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('a job that began before')
        (self.locks / 'slots.txt').write_text('2')
        w = self.child(WINDOW, self.shots, 8)
        self.until(self.flag.exists)
        time.sleep(4)
        self.assertEqual(self.stacks(), [])
        (lock / 'owner.txt').unlink()
        lock.rmdir()
        self.done(w)

    def test_one_whose_parent_holds_a_lock_refuses_at_once(self):
        """A lane's wrapper has a turn and starts the program that asks. Each would wait for the other, and all lanes with them."""
        lock = self.locks / 'gpu.lock'
        for text in (f'a lane its suite pid {os.getpid()} 2026-12-26 12:00:00\n', f'a lane its suite\n{pace.born()}\nthread 1\n'):
            lock.mkdir()
            (lock / 'owner.txt').write_text(text)
            w = self.child(WINDOW, self.shots, 8)
            self.assertFalse(self.stands(4))
            self.assertEqual(w.wait(LONG), 1)
            w.reader.join(5)
            self.assertRegex(' '.join(''.join(w.said).split()), 'gpu.lock.*Nothing was started.*give that lock back')
            self.assertEqual(self.left(), ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
            pace.give_back(lock)
        lock.mkdir()                                                            # taken by hand in this very program
        (lock / 'owner.txt').write_text(f'a lane by hand pid {os.getpid()} 2026-12-26 12:00:00\n')
        with self.assertRaisesRegex(pace.Inside, 'give that lock back'):
            self.wait_for(self.window, 5)
        pace.give_back(lock)
        stranger = self.child('time.sleep(600)')                                # and a stranger's is waited for
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'a lane by hand pid {stranger.pid} 2026-12-26 12:00:00\n')
        said, got = self.wait_for(self.window, until=lambda said: 'small jobs end first' in said)
        self.assertIsNone(got)
        self.assertIn('small jobs end first', said)

    def between(self, how):
        """A program that asks for a new place, with others between it and this one that Windows does not keep in the line of parents."""
        job = self.root / 'job.py'
        job.write_text(HEAD + 'up = os.getppid() if len(sys.argv) > 3 else 0\nprint("its", os.getpid(), flush=True)\n'
                       'while up and pace.psutil.pid_exists(up) or not (engine / "go").exists(): time.sleep(.05)\n' + WINDOW, 'utf-8')
        words = [sys.executable, '-B', job, self.shots, 8]
        if how == 'scripts':                        # a script that starts a script: the second takes the place of a program that ends
            bash = next((p / 'usr/bin/bash.exe' for p in Path(shutil.which('git') or 'git').resolve().parents if (p / 'usr/bin/bash.exe').is_file()), None)
            if not bash:
                self.skipTest('no Git Bash here')
            inner, outer = self.root / 'inner.sh', self.root / 'outer.sh'
            inner.write_text(' '.join(f"'{Path(str(w)).as_posix()}'" for w in words) + '\nx=$?\nexit $x\n', newline='\n')
            outer.write_text(f"\"$BASH\" '{inner.as_posix()}'\nx=$?\nexit $x\n", newline='\n')
            w = self.start([bash, outer])
        else:                                       # one that starts it and ends
            w = self.start([sys.executable, '-c', 'import subprocess, sys; subprocess.Popen(sys.argv[1:])', *words, 'wait'])
        its = self.until(lambda: [int(line.split()[1]) for line in w.said if line.startswith('its')])[0]
        its = pace.psutil.Process(its)
        self.addCleanup(lambda: its.is_running() and its.kill())
        return w, its

    @unittest.skipUnless(os.name == 'nt', 'elsewhere the line of parents does not break')
    def test_a_script_between_does_not_hide_the_parent(self):
        lock = self.locks / 'gpu.lock'
        for how, words in (('scripts', 'the program that started this one'), ('one that has ended', 'nobody can say')):
            for text in (f'a lane its suite pid {os.getpid()} 2026-12-26 12:00:00\n', f'a lane its suite\n{pace.born()}\nthread 1\n'):
                lock.mkdir()
                (lock / 'owner.txt').write_text(text)
                (self.engine / 'go').write_text('')
                w, its = self.between(how)
                self.assertFalse(self.stands(4), how)
                self.until(lambda: not its.is_running())
                w.wait(LONG)
                w.reader.join(5)
                self.assertRegex(' '.join(''.join(w.said).split()), f'gpu.lock.*{words}.*Nothing was started.*give that lock back')
                self.assertEqual(self.left(), ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
                pace.give_back(lock)
        # A stranger's is waited for: with the scripts between, whenever it was taken; else where it was taken after this one began.
        stranger = self.child('time.sleep(600)')

        def take():
            lock.mkdir()
            (lock / 'owner.txt').write_text(f'a lane by hand pid {stranger.pid} 2026-12-26 12:00:00\n')
        for how in ('scripts', 'one that has ended'):
            (self.engine / 'go').unlink()
            if how == 'scripts':
                take()
            w, its = self.between(how)
            if how != 'scripts':
                time.sleep(1)
                take()
            (self.engine / 'go').write_text('')
            time.sleep(4)
            self.assertTrue(its.is_running(), how + ''.join(w.said))
            its.kill()
            w.wait(LONG)
            self.until(lambda: self.left() == ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
            pace.give_back(lock)

    def test_two_lanes_that_ask_in_turn_do_not_shut_the_small_jobs_out(self):
        (self.engine / 'slow').write_text('.5')
        self.child(EAGER + 'while True: small("small", .1)')
        self.until(lambda: (self.engine / 'small.txt').exists())
        lanes = [self.child(f'pace.ROW_S, pace.REST_S = 4, 3\nfor k in range(7): bench.window(sys.argv[1], at=({8 + 160 * j} + 16 * k, 8), size=16, turn=0)', self.shots)
                 for j in range(2)]
        self.done(*lanes)
        began = [b for b, _ in self.stacks()]
        starts = [t for t in map(float, (self.engine / 'small.txt').read_text().split()) if began[0] < t < began[-1]]
        self.assertEqual(len(began), 14)
        # A row of 4 seconds holds four of them here at the most, and on a slower PC fewer. Without the rule it holds all.
        rows = [sum(a < b < c for b in began) for a, c in zip([0., *starts], [*starts, began[-1] + 1])]
        self.assertLessEqual(max(rows), 7, rows)
        self.alone()

    def test_it_ends_itself_when_nothing_can_be_promised_any_more(self):
        """While 60 GB are free. The programs of others go first."""
        (self.engine / 'slow').write_text('6')
        for left, ends in ((2.9, True), (3.1, False)):
            with mock.patch.object(pace, 'room', lambda: (left if list(self.engine.glob('running-stack-*')) else 200., 200.)):
                if ends:
                    with self.assertRaisesRegex(RuntimeError, 'the fill was ended: this PC could promise less than 3 GB more'):
                        self.wait_for(self.window)
                    self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])
                    for p in self.engine.glob('running-*'):
                        p.unlink()
                else:
                    self.assertIsNotNone(self.wait_for(self.window)[1])
            self.assertEqual(self.left(), ['queue', 'slots.txt'])
            self.assertEqual(list(self.store.glob('fill-*')), [])
        job = [sys.executable, '-c', 'import time; time.sleep(4)']               # a whole render, and a small job that may go on
        log = self.root / 'render.log'
        with mock.patch.object(pace, 'room', lambda: (2.9, 200.)):
            self.assertEqual(render.watched(job, dict(os.environ), log)['stopped'], '')
            with mock.patch.object(pace, '_whole', [threading.get_ident()]):
                self.assertIn('less than 3 GB', render.watched(job, dict(os.environ), log)['stopped'])
        for locks in (str(self.locks), ''):                                     # in a turn of its own, with a lock folder and without
            free = [200.]
            pace._forget()
            with self.subTest(locks=locks), mock.patch.dict(os.environ, BENCH_LOCKS=locks), mock.patch.object(
                    pace, 'room', lambda: (free[0], 200.)), contextlib.redirect_stdout(io.StringIO()), render.whole('a render', self.shots):
                free[0] = 2.9
                self.assertIn('less than 3 GB', render.watched(job, dict(os.environ), log)['stopped'])
        self.assertEqual(pace._whole, [])

    def lives(self, mark):
        its = {'pathlib': pathlib, 'psutil': pace.psutil}
        exec(BESIDE[BESIDE.index('def _lives'):BESIDE.index('_alive = ')], its)
        return its['_lives'](mark)

    def test_a_program_with_the_number_of_one_that_has_ended_is_another(self):
        mark = self.engine / f'running-small-{os.getpid()}-1'
        mark.write_text('')
        self.assertTrue(self.lives(mark))
        born = pace.psutil.Process().create_time()
        os.utime(mark, (born - .01, born - .01))
        self.assertFalse(self.lives(mark))

    def test_what_takes_no_turn_waits_for_the_sign_too(self):
        w = self.wait_for(self.window)[1]
        log = self.root / 'some.log'
        job = [sys.executable, '-c', 'print("it ran")']
        calls = {'fold': lambda: bench.fold(w), 'peek and lost': lambda: bench._run(job, dict(os.environ), log),
                 'look': lambda: pace.run(job, dict(os.environ), log)}
        self.flag.write_text('raised by the waiter of the keeper\n')
        for name, call in calls.items():
            said, got = self.wait_for(call, 1.5)
            self.assertIsNone(got, name)
            self.assertIn('this PC is kept quiet', said, name)
        with mock.patch.object(pace, '_mine', [threading.get_ident()]):         # a turn of its own covers it: who raised the sign waits for that
            for name, call in calls.items():
                self.assertIsNotNone(self.wait_for(call)[1], name)
        lock = self.locks / 'gpu.lock'                                          # so does a turn of the program that started it
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'a lane its suite pid {os.getpid()} 2026-12-26 12:00:00\n')
        self.assertIsNotNone(self.wait_for(calls['look'])[1])
        pace.give_back(lock)
        self.flag.unlink()
        for name, call in calls.items():
            self.assertIsNotNone(self.wait_for(call)[1], name)

    def test_the_watcher_of_a_dead_job_takes_nothing_of_the_living(self):
        """Another took the dead one's place just after the watcher had looked, once, twice, three times."""
        dead = f'a dead job\nborn 999999 1700000000.123\nthread 1\n{pace.ENDS}\n'
        real = pace._read
        for what, new in (('gpu.lock', f'a living job\n{pace.born()}\n'), ('quiet.flag', 'raised by the waiter of the keeper\n'),
                          ('quiet.flag', f'{pace.FLAG}: another\n{pace.born()}\n')):
            for at in (1, 2, 3):
                file, n = self.locks / what / 'owner.txt' if what == 'gpu.lock' else self.locks / what, [0]
                file.parent.mkdir(exist_ok=True)
                file.write_text(dead)

                def read(f):
                    said = real(f)
                    if f == file and said == dead:
                        n[0] += 1
                        if n[0] == at:
                            file.write_text(new)
                    return said
                with mock.patch.object(pace, '_read', read):
                    render._drop(999999, 1700000000.123)
                if n[0] >= at:
                    self.assertEqual(real(file), new, (what, at))
                    pace.give_back(file.parent) if what == 'gpu.lock' else file.unlink()
                self.assertEqual(self.left(), ['queue', 'slots.txt'], (what, at))

    def test_a_question_that_was_refused_ends_nobody(self):
        job = self.child('import subprocess\nb = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"])\n'
                         'print("child", b.pid, flush=True)\ntime.sleep(600)')
        self.until(lambda: any('child' in line for line in job.said))
        its = pace.psutil.Process(int(next(line for line in job.said if 'child' in line).split()[1]))
        lock = self.locks / 'gpu.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'a living job\n{pace.born(job.pid)}\n')
        P = pace.psutil.Process
        began = P(job.pid).create_time()
        with mock.patch.object(P, 'create_time', side_effect=pace.psutil.AccessDenied(job.pid)):
            self.assertFalse(pace.ended(job.pid, began))
        watchers = []
        for name in ('children', 'create_time', 'is_running'):
            real, n = getattr(P, name), [0]

            def refused(self, *a, real=real, n=n, **k):
                n[0] += self.pid == job.pid
                if self.pid == job.pid and n[0] % 3 == 2:
                    raise pace.psutil.AccessDenied(self.pid)
                return real(self, *a, **k)
            with mock.patch.object(P, name, refused):
                t = threading.Thread(target=render._watch, args=(job.pid, began), daemon=True)
                t.start()
                watchers.append(t)
                t.join(5)
            self.assertEqual((t.is_alive(), its.is_running(), lock.exists()), (True, True, True), name)
        job.kill()
        job.wait()
        for t in watchers:                                                      # each looks for its folder until it is done
            t.join(LONG)
        self.until(lambda: not its.is_running() and not lock.exists())

    def test_a_stack_given_to_run_is_a_whole_job(self):
        (self.engine / 'hold').write_text('')
        t = threading.Thread(target=lambda: render.run('a render by hand', 1, [self.program, 'stack', self.shots, '--out', self.root / 'a.tiff']))
        t.start()
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        self.assertEqual((len(list(self.locks.glob('gpu*.lock'))), self.flag.exists()), (3, True))
        (self.engine / 'hold').unlink()
        t.join(LONG)
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_two_that_forgot_the_lock_folder_do_not_run_at_once(self):
        (self.engine / 'slow').write_text('2')
        for names in (('', ''), ('', str(self.locks))):
            two = [self.child(WINDOW, self.shots, 8 + 16 * k + 64 * bool(names[1]), BENCH_LOCKS=name) for k, name in enumerate(names)]
            self.done(*two)
            self.alone()
            self.assertIn('BENCH_LOCKS names no lock folder', ''.join(two[0].said))
        self.assertEqual(len(self.stacks()), 4)

    # ---- what was measured before, and a PC that is steady ------------------------------------------------------

    def planted(self, at, *runs, stack=None):
        """Runs as they are written down: (GB, minutes) or (GB, minutes, why it was ended), of the kind `at`."""
        for gb, minutes, *why in runs:
            whole.learn(stack or self.shots, at, {'private_gb': gb, 'minutes': minutes, 'ended': why[0] if why else ''})

    def test_the_next_forecast_comes_from_what_this_stack_took(self):
        told = lambda **more: whole.foretell(self.shots, **({'job': 'fill', 'program': self.program} | more))
        self.assertEqual((told().private, told().room, told().least, told().runs), (34., 49., 37., ()))
        kind = told().kind
        self.planted(kind, (30.7, 2.3))
        self.assertEqual([round(v, 1) for v in told()[3:5]] + [round(told().least, 1), told().minutes], [32.7, 47.7, 35.7, '2.3'])
        self.assertIn('This stack took up to 30.7 GB of memory and 2.3 minutes when it was read like this before (1 time)', whole.words(told()))
        self.planted(kind, (29.9, 1.8))                                         # the greediest counts, and not the last
        self.assertEqual((round(told().private, 1), told().minutes), (32.7, '1.8 to 2.3'))
        self.planted(kind, (34.6, 2.))                                          # over the table by itself, and then without the 2 GB more
        self.assertEqual((told().private, round(told().least, 1)), (34.6, 37.6))
        self.planted(kind, (36., 1., 'ended'))                                  # one that was ended had come so far at least
        self.assertEqual((told().private, len(told().runs)), (36., 3))
        other = self.root / 'strehl-other.exe'
        other.write_text('another build')
        for name, more in (('a render', {'job': 'render'}), ('another build', {'program': other}), ('nobody says', {'job': None}),
                               ('a part of it', {'arguments': ('--limit', '8')}), ('the processor', {'settings': {'engine': {'settings': {'STREHL_GPU_FOLD': 'off'}}}})):
            self.assertEqual((told(**more).private, told(**more).runs), (34., ()), name)
        self.assertEqual(told(settings={'pits': 'two-reads'}).private, 40.)
        self.assertEqual(told(settings={'STREHL_SITE_HITS': 'reject'}).private, 36.)    # of these no difference was ever seen
        (self.shots / 'made-9.ARW').write_bytes(b'one more')
        self.assertEqual(told().runs, ())
        (self.shots / 'made-9.ARW').unlink()
        file, = (self.locks / 'measured').glob('*.jsonl')
        self.assertNotIn(self.shots.name, file.name + file.read_text())
        with open(file, 'a') as f:
            f.write('{"kind"\n[]\n{"kind": 1}\n\n{"kind": ' + json.dumps(kind) + ', "private_gb": "much", "minutes": 1}\n{"kind": ')
        self.assertEqual(len(told().runs), 3)

    def test_a_fill_and_a_render_write_down_what_they_took(self):
        (self.engine / 'slow').write_text('2')
        self.assertIsNotNone(self.wait_for(self.window)[1])
        cost = whole.foretell(self.shots, bench.PACE | bench.RENDER, 'fill', self.program, (16,))
        self.assertEqual(len(cost.runs), 1)
        self.assertTrue(.001 < cost.runs[0]['private_gb'] < 1, cost.runs)
        self.assertIn('This stack took up to', self.wait_for(lambda: self.window(24))[0])
        (self.engine / 'slow').write_text('600')                                 # one that was ended is no measure of the whole
        with mock.patch.object(pace, 'LIMIT_S', 2), self.assertRaisesRegex(RuntimeError, 'it took longer'):
            self.wait_for(lambda: self.window(40))
        rows = whole.measured(self.shots, cost.kind)
        self.assertEqual([bool(r['ended']) for r in rows], [False, False, True])
        # A whole render, by a program that writes a master and no more; and one that fails says nothing of what the job takes.
        tiny = self.root / 'strehl-tiny.py'
        tiny.write_text('import pathlib, sys, time\nx = bytearray(150 << 20)\ntime.sleep(4)\n'
                        'pathlib.Path(sys.argv[sys.argv.index("--linear-master") + 1]).write_bytes(b"a master")\nsys.exit(int(pathlib.Path(__file__).with_name("code").read_text()))')
        program = tiny.with_suffix('.cmd' if os.name == 'nt' else '')
        program.write_text(self.program.read_text().replace('engine.py', tiny.name))
        program.chmod(0o755)
        for fails in (True, False):
            (self.root / 'code').write_text('3' if fails else '0')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                r = render.fold(self.shots, program=program)
            self.assertEqual((r['exit'], r['peak_private_gb'] > .14, r['least_room_gb']), (3 if fails else 0, True, 200.), out.getvalue())
            self.assertIn('it failed with 3' if fails else ': it ended well', out.getvalue())
            self.assertEqual(len(whole.foretell(self.shots, render.MACHINE | render.DESKTOP, 'render', program, render.ARGUMENTS).runs), 1 - fails)
        with contextlib.redirect_stdout(out):
            render.fold(self.shots, program=program, switches={'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'})
        self.assertIn('This stack took up to 0.2 GB', out.getvalue())

    def copier(self):
        """A program whose master says which build made it, and what stood in the first shot and in the defect map that it was given."""
        code, program = self.root / 'strehl-copier.py', self.root / ('strehl-copier.cmd' if os.name == 'nt' else 'strehl-copier')
        code.write_text('import os, pathlib, sys\nmap = os.environ.get("STREHL_DEFECT_MAP")\n'
                        'pathlib.Path(sys.argv[sys.argv.index("--linear-master") + 1]).write_bytes(b"|".join([sys.argv[1].encode(), '
                        'min(pathlib.Path(sys.argv[3]).glob("*.ARW")).read_bytes(), pathlib.Path(map).read_bytes() if map else b""]))\n')
        def build(name):
            program.write_text(self.program.read_text().replace('engine.py"', code.name + '" ' + name))
            program.chmod(0o755)
        build('one')
        return program, build

    def rendered(self, program, **more):
        with contextlib.redirect_stdout(io.StringIO()):
            r = render.fold(self.shots, program=program, **more)
        self.assertEqual((r['exit'], r['stopped']), (0, ''))
        return r['again'], (Path(r['folder']) / 'master.tiff').read_bytes().split(b'|')

    def test_no_folder_of_a_whole_job_lies_among_shots(self):
        """Each name of such a folder, set to one with shots, to one below it, and to one that holds it: refused before anything is written."""
        program, starts = self.maker()
        captures = self.root / 'captures'
        shutil.copytree(self.shots, captures / 'one')
        (captures / 'one' / 'below').mkdir()
        seen = lambda: sorted((str(p.relative_to(self.root)), p.stat().st_size) for p in self.root.rglob('*'))
        render_ = lambda **more: render.fold(self.shots, program=program, **more)
        attended = lambda **more: bench.attend(lambda: None, trace=self.root / 'traces/trace.txt', **more)
        command = lambda: render.run('job', 2, [str(self.root / 'strehl-maker.cmd'), 'stack', str(self.shots)])
        before = seen()
        for at, words in ((captures / 'one', 'lies in the capture folder'), (captures / 'one/below', 'lies in the capture folder'),
                          (captures, 'holds the capture folder one')):
            for name in ('BENCH_MEASURED', 'BENCH_LOCKS', 'BENCH_HOME', 'BENCH_STORE'):
                for what, call in (('a window', self.window), ('a render', render_), ('attend', attended), ('run', command)):
                    with self.subTest(name, at=at.name, what=what), mock.patch.dict(os.environ, {name: str(at)}):
                        self.assertRaisesRegex((render.Refused, ValueError), words, self.wait_for, call)
            for what, call in (('out', lambda: render_(out=at)), ('trace', lambda: bench.attend(lambda: None, trace=at / 'trace.txt'))):
                with self.subTest(what, at=at.name):
                    self.assertRaisesRegex((render.Refused, ValueError), words, self.wait_for, call)
        self.assertEqual((seen(), starts(), self.stacks()), (before, 0, []))
        with mock.patch.dict(os.environ, BENCH_MEASURED=str(self.root / 'figures')):        # one that is not there yet is made
            self.wait_for(lambda: render.fold(self.shots, program=self.tiny()))
        self.assertEqual(len(list((self.root / 'figures').iterdir())), 1)

    def rig(self):
        """A folder of shots among others, and a look at all that lies there: names, sizes, times and what they hold."""
        one = self.root / 'captures' / 'one'
        shutil.copytree(self.shots, one)
        (one / 'notes.txt').write_text('of the day')
        return one, lambda: {p.relative_to(one.parent).as_posix(): p.is_file() and (p.stat().st_mtime_ns, p.read_bytes()) for p in one.parent.rglob('*')}

    def link(self, at, to):
        """A folder that is a link to another."""
        at.parent.mkdir(parents=True, exist_ok=True)
        if os.name == 'nt':
            import _winapi
            _winapi.CreateJunction(str(to), str(at))
        else:
            at.symlink_to(to, target_is_directory=True)
        return at

    def unread(self, program):
        """A render that ended well and could not be looked at: the file that says so."""
        real = pace.closed.sha

        def none(path):
            if Path(path).name == 'master.tiff':
                raise MemoryError('This PC can promise no more memory')
            return real(path)
        with mock.patch.object(pace.closed, 'sha', none):
            self.assertRegex(str(self.failing(lambda: render.fold(self.shots, program=program), lambda *_: None)), 'ended well')
        return next((self.root / 'home/renders').rglob(render.ENDED))

    def refused(self, call):
        """The words of a refusal; '' where it was none. `wait_for`, so that nothing hangs."""
        try:
            self.wait_for(call)
        except (render.Refused, ValueError) as why:
            return str(why)
        return ''

    def test_no_path_out_of_a_file_is_deleted(self):
        """An unread render said in its file where it had worked, and that folder was deleted. A file may say anything."""
        (one, seen), (program, starts) = self.rig(), self.maker()
        before = seen()
        for how in ('it is named in the file', 'the folder is a link to it', 'it is named, and the folder is a link'):
            with self.subTest(how):
                ended, count = self.unread(program), starts()
                its, work = json.loads(ended.read_text()), self.root / 'home/work' / ended.parent.name
                if 'named' in how:
                    ended.write_text(json.dumps(its | {'work': str(one)}))
                if 'link' in how:
                    shutil.rmtree(work)
                    self.link(work, one)
                got = self.wait_for(lambda: render.fold(self.shots, program=program))[1]
                self.assertEqual((seen(), got['again'], starts(), 'work' in json.loads(Path(got['folder'], 'run.json').read_text())), (before, False, count, False))
                self.assertEqual(os.path.lexists(work), 'link' in how)
                shutil.rmtree(got['folder'])
                if 'link' in how:
                    os.unlink(work) if os.path.islink(work) else os.rmdir(work)         # the link alone

    def test_the_script_for_the_one_real_fill_makes_nothing_among_shots(self):
        import hashlib
        one, seen = self.rig()
        before, its = seen(), hashlib.sha256(self.program.read_bytes()).hexdigest()
        for at in (one, one / 'new', one.parent):
            for more in ((), ('--trial',), ('--dry',)):
                with self.subTest(at=at.name, more=more):
                    said, code = self.fill('--sha256', its, '--store', at, *more)
                    self.assertEqual((seen(), self.stacks()), (before, []), said)
                    if more != ('--dry', ):
                        self.assertEqual(code, 1, said)
                        self.assertIn('Nothing was started', said)

    def test_a_recipe_that_is_laid_beside_a_render_is_no_change_of_the_capture(self):
        """The one folder that the bench lays into a stack. The engine reads no folder; all else there still counts."""
        def lay(name, folder=True):
            at = self.shots / name
            (at / 'one').mkdir(parents=True) if folder else at.write_text('x')
        cases = [('Recipe', lambda: lay('recipe'), True), ('a second one', lambda: lay('recipe/two'), True), ('notes', lambda: lay('notes'), False),
                 ('a file of that name', lambda: lay('recipe', False), False), ('a link', lambda: self.link(self.shots / 'recipe', self.root / 'far'), False)]
        (self.root / 'far').mkdir()
        for name, do, same in cases:
            with self.subTest(name):
                before = render.listing(self.shots)
                do()
                self.assertEqual(render.listing(self.shots) == before, same)
                if name != 'Recipe':
                    self.clear(self.shots / ('notes' if name == 'notes' else 'recipe'))
        program, starts = self.maker()                                          # and a whole render, with one laid while the engine reads
        real = render.watched

        def watched(*given, **named):
            lay('recipe')
            return real(*given, **named)
        with mock.patch.object(render, 'watched', watched):
            got = render.fold(self.shots, program=program)
        self.assertEqual((got['stopped'], got['capture_unchanged'], bool(got['master']), starts()), ('', True, True, 1))

    def clear(self, path):
        """Take away what a test made: a link itself, a file, or a folder."""
        if os.path.isjunction(path):
            os.rmdir(path)
        elif path.is_dir():
            shutil.rmtree(path)
        else:
            path.unlink()

    def test_a_label_is_a_plain_name(self):
        """It comes out of stacks.json, and the render lies in a folder that is called by it."""
        (one, seen), (program, starts) = self.rig(), self.maker()
        before, home = seen(), self.root / 'home'
        home.mkdir()
        out = home / 'renders'
        for label in (str(one), '../../captures/one', 'a/b', '..', '.', '', str(self.root / 'elsewhere')):
            (home / 'stacks.json').write_text(json.dumps({'stacks': {label: {'path': str(self.shots)}}}))
            for stack in (label, self.shots):
                with self.subTest(label, by=str(stack)):
                    self.assertIn('is no plain name', self.refused(lambda: render.fold(stack, program=program)))
        (home / 'stacks.json').write_text(json.dumps({'stacks': {'beetle': {'path': str(self.shots)}}}))
        for at in (out / 'beetle', home / 'work', home / 'local'):              # a plain one, whose folder is a link to somewhere else
            if at.is_dir():
                shutil.rmtree(at)
            self.link(at, one)
            with self.subTest(at.name):
                self.assertIn('the capture folder', self.refused(lambda: render.fold('beetle', program=program)))
            os.unlink(at) if os.path.islink(at) else os.rmdir(at)
        self.link(out / 'beetle' / 'deep', one)                                 # and one that holds shots
        self.assertIn('holds the capture folder', self.refused(lambda: render.fold('beetle', program=program)))
        self.assertEqual((seen(), starts()), (before, 0))

    def test_run_refuses_words_that_write_among_shots(self):
        (one, seen), (program, starts) = self.rig(), self.maker()
        before, mine = seen(), self.root / 'mine'
        mine.mkdir()
        master = ['--linear-master', mine / 'm.tiff']
        run = lambda *words, env=None, cwd=None: render.run('job', 2, [program, 'stack', self.shots, *words], env=env, cwd=cwd)
        for name, words, more in (
                ('--out', ['--out', one / 'p.tiff', *master], {}), ('-o', ['-o', one / 'p.tiff', *master], {}), ('-oX', [f'-o{one / "p.tiff"}', *master], {}),
                ('--out=X', [f'--out={one / "p.tiff"}', *master], {}), ('the second', ['--out', mine / 'p.tiff', '--linear-master', one / 'm.tiff'], {}),
                ('a folder', ['--out', mine / 'p.tiff', *master, '--window-store', one], {}), ('relative', ['--out', 'p.tiff', *master], {'cwd': one}),
                ('after a word without a value', ['--srgb', '--out', one / 'p.tiff', *master], {}), ('none that is known', ['--more', one / 'p.tiff'], {}),
                ('a switch by a word', ['--out', mine / 'p.tiff', *master, '--set', f'STREHL_FUSION_DUMP={one / "x"}'], {}),
                ('a setting folder', ['--out', mine / 'p.tiff', *master], {'env': {'LOCALAPPDATA': str(one)}}),
                ('a cache', ['--out', mine / 'p.tiff', *master], {'env': {'STREHL_CACHE_DIR': str(one / 'cache')}}),
                ('a map', ['--out', mine / 'p.tiff', *master], {'env': {'STREHL_WARPMAP': str(one / 'x.warpmap.txt')}}),
                ('after one that can do without its value', ['--photometric', '--out', one / 'p.tiff', *master], {}),
                ('the same, and short', ['--photometric', '-o', one / 'p.tiff', *master], {}),
                ('after one whose value is missing', ['--cover', '--linear-master', one / 'm.tiff', '--out', mine / 'p.tiff'], {}),
                ('after a file to read that is missing', ['--reuse-ca-from', '--out', one / 'p.tiff', *master], {}),
                ('a plain name for one that is not known', ['--more', 'p.tiff'], {'cwd': one}),
                ('after one that takes many', ['--gate', '1', '2', '--out', one / 'p.tiff', *master], {}),
                ('a plain folder name', ['--out', mine / 'p.tiff', *master], {'env': {'WHERE': one.name}, 'cwd': one.parent}),
                ('the same in another case', ['--out', mine / 'p.tiff', *master], {'env': {'strehl_fusion_dump': 'new'}, 'cwd': one})):
            with self.subTest(name):
                self.assertIn('lies in the capture folder', self.refused(lambda: run(*words, **more)))
        with self.subTest('the other name of `stack`'):
            self.assertIn('lies in the capture folder', self.refused(lambda: render.run('job', 2, [program, 'merge', self.shots, '--out', one / 'p.tiff', *master])))
        self.assertEqual((seen(), starts()), (before, 0))
        said = self.wait_for(lambda: run('--out', mine / 'p.tiff', *master, '--recipe', one / 'notes.txt', env={'STREHL_CAPTURE_CHECKS': str(one / 'notes.txt'), 'STREHL_GPU_FOLD': 'off'}))[0]
        self.assertEqual((seen(), starts()), (before, 1), said)                 # what is only read may lie there
        shutil.copytree(self.shots, self.root / 'log-of-another')
        self.link(self.root / 'home/log/deep', self.root / 'log-of-another')
        self.assertIn('lies in the capture folder', self.refused(lambda: render.run('deep/x', 2, [sys.executable, '-c', ''])))

    def test_which_options_of_the_engine_can_do_without_a_value(self):
        """The word after an option is its value, but where it is an option itself. This walks the engine's own list: every option before `--out`."""
        (one, _), known = self.rig(), render.options()
        source = render.OPTIONS.read_text('utf-8')
        stack = re.search(r'^    Stack \{\n(.*?)^    \}', source, re.M | re.S)[1]
        self.assertEqual(re.findall(r'num_args = ([^,\s)]+)', stack), ['1..', '0..=1'])      # --gate and --photometric: a new one is thought through
        self.assertNotRegex(stack, 'allow_hyphen_values|trailing_var_arg|require_equals|value_delimiter|visible_alias|aliases')
        self.assertEqual(re.findall(r'#\[command\(alias = "(\w+)"\)\]\n    Stack \{', source), ['merge'])
        self.assertGreater(len(known), 40)
        for name in known:
            for word in (name, '--gate', '--not-known'):
                with self.assertRaises(render.Refused, msg=(name, word)):
                    render.refuse_writes(['strehl', 'stack', self.shots, name, *([word] if word != name else []), '--out', one / 'p.tiff'], {})

    def blind(self, *folders):
        """(a question for `failing`, the times that it said no): these folders cannot be listed, the first `looks` times."""
        folders, told = [os.path.normcase(os.path.realpath(f)) for f in folders], [0]

        def ask(event, path, way='denied', looks=1e9):
            if event in ('os.scandir', 'os.listdir') and os.path.normcase(os.path.realpath(path)) in folders and told[0] < looks:
                told[0] += 1
                return WAYS[way]()
        return ask, told

    def test_who_cannot_look_writes_nothing_and_deletes_nothing(self):
        """A folder of shots that nobody can list now: what lies below it is closed all the same. It says so, after so many looks and no more."""
        (one, seen), (program, starts) = self.rig(), self.maker()
        below = one / 'deep' / 'mine'
        (below / 'made').mkdir(parents=True)
        (below / 'made' / 'x').write_text('mine')
        before, mine = seen(), self.root / 'mine'
        mine.mkdir()
        calls = {'refuse': lambda: pace.closed.refuse(below / 'x'), 'may': lambda: pace.closed.may(below), 'discard': lambda: pace.closed.discard(below / 'made'),
                 'a render': lambda: render.fold(self.shots, program=program, out=below), 'a window': lambda: self.window(store=below),
                 'run': lambda: render.run('job', 2, [program, 'stack', self.shots, '--out', below / 'p.tiff', '--linear-master', mine / 'm.tiff']),
                 'a home': lambda: mock.patch.dict(os.environ, BENCH_HOME=str(below))(lambda: render.fold(self.shots, program=program))(),
                 'locks': lambda: mock.patch.dict(os.environ, BENCH_LOCKS=str(below))(pace.locks)(),
                 'a folder beside it': lambda: render.fold(self.shots, program=program, out=one.parent)}
        for way in WAYS:
            for name, call in calls.items():
                with self.subTest(name, way=way), contextlib.redirect_stderr(io.StringIO()) as said:
                    ask, told = self.blind(one)
                    got = self.failing(call, lambda *what: ask(*what, way))
                    if name in ('may', 'discard'):
                        self.assertFalse(got)
                    if name != 'may':
                        self.assertRegex(said.getvalue() if name == 'discard' else str(got), r'one cannot be looked at now, so nobody can say whether shots lie there: \w+')
                    self.assertTrue(1 < told[0] <= 100, told)
        self.assertEqual((seen(), starts(), self.stacks()), (before, 0, []))
        ask, told = self.blind(one)                                             # and one that can be looked at again after a moment
        self.assertIn('lies in the capture folder', str(self.failing(calls['refuse'], lambda *what: ask(*what, looks=9))))
        self.assertEqual(told[0], 9)
        ask, told = self.blind(mine)
        self.assertEqual(self.failing(lambda: pace.closed.refuse(mine / 'x'), lambda *what: ask(*what, looks=9)), Path(os.path.realpath(mine / 'x')))
        for nothing in (mine / 'not' / 'there', self.program / 'x', *([mine / 'a|b'] if os.name == 'nt' else [])):
            self.assertFalse(pace.closed.is_capture(nothing))

    def test_a_name_that_cannot_be_read_is_no_plain_file(self):
        """Its other name may be that of a shot."""
        file, real, looks = self.root / 'mine.txt', os.stat, [0]
        file.write_text('mine')

        def closed(path, *a, **k):
            if str(path).endswith('mine.txt'):
                looks[0] += 1
                raise PermissionError(13, 'Access is denied')
            return real(path, *a, **k)
        with mock.patch.object(pace.closed.os, 'stat', closed):
            self.assertIn('cannot be looked at now', str(self.failing(lambda: pace.closed.safe(file), lambda *_: None)))
        self.assertTrue(1 < looks[0] <= 100)

    @unittest.skipUnless(os.name == 'nt', 'a drive of another PC has such a name in Windows')
    def test_a_road_over_the_network_that_cannot_be_compared_is_closed(self):
        with mock.patch.object(pace.closed.os.path, 'samefile', side_effect=PermissionError(13, 'Access is denied')):
            self.assertIn('cannot be looked at now', str(self.failing(lambda: pace.closed._by_another_road(Path('//pc/share/mine'), self.root), lambda *_: None)))

    def test_where_nobody_can_look_only_the_very_file_from_the_start_gets_its_name(self):
        part = self.root / 'part'
        part.mkdir()
        (part / render.BEGUN).write_text('mine')
        begun = os.stat(part / render.BEGUN)
        (part / render.BEGUN).rename(self.root / 'mine')
        (part / render.BEGUN).write_text("somebody's")
        ask, _ = self.blind(part)
        self.assertIsInstance(self.failing(lambda: render._mark(part, begun, {}, bool), ask), render.Refused)
        self.assertEqual([(p.name, p.read_text()) for p in part.iterdir()], [(render.BEGUN, "somebody's")])

    def test_a_job_whose_folder_cannot_be_looked_at_any_more_keeps_what_it_has(self):
        """The render has ended well, and then nobody can list the folder that it lies in, or one above it. Nothing new is written there and nothing is
        deleted: the file from before the start gets the name that says it. The next call takes it up when one can look, and starts no engine before."""
        program, starts = self.maker()
        for n, (above, way) in enumerate(((a, w) for a in (0, 1, 2) for w in WAYS), 1):
            out, exit_, kept, got = self.root / f'out-{n}', pace.Started.__exit__, {}, None
            ask, told = self.blind()
            fold = lambda: render.fold(self.shots, program=program, out=out)

            def ended(its, *given):
                nonlocal ask
                exit_(its, *given)
                part = next(out.rglob('master.tiff')).parent
                kept.update({p.name: p.read_bytes() for p in part.iterdir() if p.name != 'render.log'})
                ask, _ = self.blind([part, *part.parents][above])
            with self.subTest(above=above, way=way):
                with mock.patch.object(pace.Started, '__exit__', ended):
                    got = self.failing(fold, lambda *what: ask(*what, way))
                self.assertRegex(str(got), 'ended well.*cannot be looked at now.*\nNothing of it was deleted.*Type the same call again')
                part = next(out.rglob('master.tiff')).parent
                self.assertEqual({p.name: p.read_bytes() for p in part.iterdir() if p.name != 'render.log'},
                                 {render.ENDED if k == render.BEGUN else k: v for k, v in kept.items()})
                self.assertEqual((list(self.locks.glob('gpu*.lock')), list(self.locks.glob('queue/*.txt'))), ([], []))
                again = self.failing(fold, lambda *what: ask(*what, way))
                self.assertRegex(str(again), 'cannot be looked at now')
                with mock.patch.object(render.reads, 'apart', lambda path, name: Path(path)):          # and where it could be looked at a moment before
                    self.assertRegex(str(self.failing(fold, lambda *what: ask(*what, way))), 'cannot be looked at now')
                self.assertEqual(starts(), n)
                with contextlib.redirect_stdout(io.StringIO()):
                    then = fold()
                self.assertEqual((then['exit'], then['again'], then['capture_unchanged'], len(then['master']), starts()), (0, False, True, 64, n))

    def test_the_watcher_gives_back_when_it_can_look_again(self):
        """The lock of a job that was killed, in a folder below one that cannot be listed for a while; and one that never can be."""
        pid, born = self.dead(), time.time() - 9
        for looks, stays in ((250, False), (1e9, True)):
            lock, ticket = self.locks / 'gpu.lock', self.locks / 'queue' / '1-lane-1.txt'
            for at in (lock, ticket.parent):
                at.mkdir(parents=True, exist_ok=True)
            for file in (lock / 'owner.txt', ticket):
                file.write_text(f'a job\nborn {pid} {born}\n')
            ask, told = self.blind(self.locks.parent)
            with mock.patch.object(render.psutil, 'process_iter', lambda: ()):           # it ends what the dead one started: here nothing
                self.assertIsNone(self.failing(lambda: render._watch(pid, born), lambda *what: ask(*what, looks=looks)))
            self.assertEqual((lock.exists(), ticket.exists()), (stays, stays), told)

        def gate():
            with pace._gate(self.locks) as got:
                return got
        self.assertIs(self.failing(gate, ask), False)                           # who sweeps goes on without it, and comes again

    def test_a_place_is_judged_again_when_the_turn_has_come(self):
        """Shots came into the store, or into the folder for the render, while the job stood in the queue: no engine starts, and nothing is made there."""
        (program, starts), take = self.maker(), pace.take
        for name, heavy, call in (('a small fill', 1e12, lambda at: self.window(store=at)), ('a whole fill', 10, lambda at: self.window(store=at)),
                                  ('a small render', 1e12, lambda at: render.fold(self.shots, program=program, out=at)),
                                  ('a whole render', 10, lambda at: render.fold(self.shots, program=program, out=at))):
            at, came = self.root / 'captures' / name, []
            at.mkdir(parents=True)

            def come(*given, **named):
                (at / 'made-0.ARW').write_bytes(b'a shot')
                came.extend(p.name for p in at.rglob('*'))
                return take(*given, **named)
            with self.subTest(name), mock.patch.object(pace, 'take', come), mock.patch.object(bench, 'HEAVY', heavy), mock.patch.object(whole, 'HEAVY', heavy):
                self.assertIn('the capture folder', self.refused(lambda: call(at)))
                self.assertIn('made-0.ARW', came)
                self.assertEqual((starts(), self.stacks()), (0, []))
                self.assertFalse([p.name for p in at.rglob('*') if p.name not in came])

    def test_a_place_is_judged_at_every_call(self):
        """A store, a lock folder or a home that this process has used, into which shots came: nothing more is written there."""
        used = self.root / 'captures' / 'two'
        used.mkdir(parents=True)
        self.wait_for(lambda: self.window(store=used))
        self.wait_for(lambda: pace.closed.folder(used))
        w = self.wait_for(lambda: self.window(store=used))[1]
        (used / 'made-0.ARW').write_bytes(b'a shot')
        look = lambda: {p.relative_to(used).as_posix(): p.is_file() and p.read_bytes() for p in used.rglob('*')}
        before, count = look(), len(self.stacks())

        def small():
            with render.held('small', need=0):
                pass
        self.assertIn('holds the capture folder two', self.refused(lambda: self.window(store=used.parent)))
        for name, call in (('a kept window', lambda: self.window(store=used)), ('a new one', lambda: self.window(40, store=used)), ('a fold', lambda: bench.fold(w)),
                           ('one by its folder', lambda: bench.window(w.folder, store=used)),
                           *((n, lambda n=n: mock.patch.dict(os.environ, {n: str(used)})(small)()) for n in ('BENCH_LOCKS', 'BENCH_HOME'))):
            with self.subTest(name):
                self.assertIn('lies in the capture folder', self.refused(call))
        self.assertEqual((look(), len(self.stacks())), (before, count))

    def test_what_a_job_took_is_not_written_among_shots(self):
        """The folder is named while the engine runs; or the file has a second name, and that is a shot's."""
        (one, seen), (program, starts) = self.rig(), self.maker()
        code = self.root / 'strehl-maker.py'
        code.write_text(code.read_text() + 'import time\nkeep = bytearray(60 << 20)\ntime.sleep(1)\n')      # so much and so long that it is written down
        before, enter, places = seen(), pace.Started.__enter__, iter((one, one.parent, one / 'new'))

        def named(its):
            if at := next(places, None):
                os.environ['BENCH_MEASURED'] = str(at)
            return enter(its)
        with mock.patch.object(pace.Started, '__enter__', named), mock.patch.dict(os.environ):
            for n in range(1, 4):
                got = self.wait_for(lambda: render.fold(self.shots, program=program, out=self.root / f'out-{n}'))[1]
                self.assertEqual((seen(), got['exit'], starts()), (before, 0, n))
                os.environ.pop('BENCH_MEASURED')
        rows = self.locks / 'measured' / (whole.identity(self.shots)[:24] + '.jsonl')
        self.wait_for(lambda: render.fold(self.shots, program=program, out=self.root / 'out-4'))
        self.assertEqual(len(rows.read_text().splitlines()), 4)                 # each is long and large enough, and only the folder among shots lost its row
        rows.unlink()
        os.link(one / 'notes.txt', rows)
        for n in (5, ):
            self.assertEqual(self.wait_for(lambda: render.fold(self.shots, program=program, out=self.root / f'out-{n}'))[1]['exit'], 0)
        self.assertEqual(seen(), before)
        for file in (self.root / 'home/ledger.txt', self.root / 'home/log/job.log', self.root / 'traces/trace.txt'):       # and so of all that is written where it lies
            file.parent.mkdir(exist_ok=True)
            file.unlink(missing_ok=True)
            os.link(one / 'notes.txt', file)
            self.refused(lambda: render.run('job', 2, [sys.executable, '-c', 'print("words")']))
            self.refused(lambda: bench.attend(lambda: None, trace=self.root / 'traces/trace.txt'))
        self.assertEqual(seen(), before)

    def test_nothing_is_deleted_or_moved_in_a_closed_place(self):
        """`closed.discard` is the one place where a tree is deleted for a whole job, and each other delete asks `closed.may`."""
        one, seen = self.rig()
        closed, before = pace.closed, seen()
        for name in ('attend', 'pace', 'render', 'whole', 'closed', '__init__'):
            tree = ast.parse((HERE / 'bench' / f'{name}.py').read_text('utf-8'))
            trees = [f.name for f in ast.walk(tree) if isinstance(f, ast.FunctionDef) for c in ast.walk(f) if isinstance(c, ast.Attribute) and c.attr in ('rmtree', 'removedirs')]
            self.assertEqual(trees, ['discard'] if name == 'closed' else [], name)
        mine = self.root / 'mine'
        for what, at in (('it is one', one), ('it lies in one', one / 'below'), ('it holds one', one.parent), ('a link', self.link(self.root / 'a link', one)),
                         ('it holds one, deep', mine)):
            if what == 'it holds one, deep':
                shutil.copytree(one, mine / 'a/b/c')
            if what == 'it lies in one':
                at.mkdir()
                before = seen()
            with self.subTest(what), contextlib.redirect_stderr(io.StringIO()) as said:
                self.assertFalse(closed.discard(at))
                self.assertIn('stays where it is', said.getvalue())
        self.assertEqual((seen(), len(list(mine.rglob('*.ARW')))), (before, 2))
        real = os.scandir

        def denied(path='.'):
            if Path(path).name == 'b':
                raise PermissionError(13, 'Access is denied', str(path))
            return real(path)
        with mock.patch.object(os, 'scandir', denied), contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertFalse(closed.discard(mine))
        self.assertIn('nobody can say whether shots lie in it', said.getvalue())
        shutil.rmtree(mine / 'a/b/c')
        self.link(mine / 'a/link', one)                                         # what a link inside leads to stays, and the link goes
        self.assertTrue(closed.discard(mine) and not mine.exists() and closed.discard(mine))
        self.assertEqual(seen(), before)
        text = (one / 'notes.txt').read_text()                                  # what a lock's file says is of no weight there
        for call in (lambda: pace.away(one / 'notes.txt'), lambda: pace._take_away(one / 'notes.txt', text), lambda: pace._take_away(one, text, 'notes.txt'),
                     lambda: pace.give_back(one)):
            self.assertFalse(call())
        dead = one.parent / 'two' / '20200101T000000Z-a-1.txt'
        dead.parent.mkdir()
        dead.write_text('a job\nborn 999999 1700000000.123\n')
        (dead.parent / 'made-0.ARW').write_bytes(b'a shot')
        self.assertEqual((pace.turns(dead.parent, lambda line: None), dead.exists()), ([], True))
        (dead.parent / 'owner.txt').write_text(dead.read_text())
        self.assertFalse(pace.give_back(dead.parent))
        self.assertTrue((dead.parent / 'owner.txt').exists())
        plain = self.root / 'plain'                                             # a link to a folder of anybody's
        plain.mkdir()
        (plain / 'x.txt').write_text('x')
        with contextlib.redirect_stderr(io.StringIO()) as said:
            self.assertFalse(closed.discard(self.link(self.root / 'another link', plain)))
        self.assertIn('it is a link to somewhere else', said.getvalue())
        self.assertTrue((plain / 'x.txt').exists())
        with mock.patch.dict(os.environ, BENCH_LOCKS=str(one.parent)):          # and a lock folder that holds captures: `queue` would lie beside them
            for call in (self.small, self.window):
                self.assertIn('beside', self.refused(call))
        self.assertFalse((one.parent / 'queue').exists())
        for n in ('queue', 'whole'):                                            # a folder of tickets that is a link to somewhere else
            with self.subTest(n):
                shutil.rmtree(self.locks / n, ignore_errors=True)
                self.link(self.locks / n, one)
                for call in (self.small, self.window):
                    self.assertIn('the capture folder', self.refused(call))
                (os.unlink if os.path.islink(self.locks / n) else os.rmdir)(self.locks / n)
        shutil.rmtree(dead.parent)
        self.assertEqual(seen(), before)

    @unittest.skipUnless(os.name == 'nt', 'there a session is ended, and not a job')
    def test_the_end_of_a_job_is_the_end_of_all_that_it_started(self):
        """Windows ends them in a moment, not at once. Until the last has gone they hold their files, and the block is not over."""
        for lives, asked in ((40, 41), (10 ** 9, 1200)):                        # what never goes is waited for a minute, and no longer
            n, closed_, slept = [0], [], []

            def left(its, n=n, lives=lives):
                self.assertEqual(closed_, [])
                n[0] += 1
                return int(n[0] <= lives)
            with mock.patch.object(pace.Started, '_left', left), mock.patch.object(pace.time, 'sleep', slept.append):
                with pace.Started([sys.executable, '-c', '']) as program:
                    program.wait()
            closed_.append(True)
            self.assertEqual((n[0], round(sum(slept), 1)), (asked, round(.05 * min(lives, 1200), 1)))

    def test_a_kept_render_is_known_by_what_the_files_hold(self):
        program, build = self.copier()
        self.assertEqual([self.rendered(program)[0] for _ in range(2)], [True, False])
        build('two')                                                            # other bytes at the same path
        again, (made_by, *_) = self.rendered(program)
        self.assertEqual((again, made_by), (True, b'two'))
        spots = self.root / 'spots.txt'                                         # and so for a file that a switch names, or a recipe
        recipe = self.root / 'recipe.toml'
        recipe.write_text(f"[engine]\narguments = []\n[engine.settings]\nSTREHL_DEFECT_MAP = '{spots}'\n")
        ways = {'switches': {'STREHL_DEFECT_MAP': str(spots)}}, {'recipe': recipe}
        for way in ways:
            for text in ('here', 'gone', 'here'):
                spots.write_text(text)
                with mock.patch.dict(os.environ), mock.patch.object(render, 'clean', lambda: dict(os.environ, STREHL_DEFECT_MAP=str(spots))):
                    made = [self.rendered(program, **way) for _ in range(2)]
                self.assertEqual((made[0][1][2], made[1][0]), (text.encode(), False), way)

    def failing(self, call, ask):
        """What a call gave, or its refusal, while `ask(event, path)` may give an error for a file: that is raised in its place. No real wait."""
        me = threading.get_ident()

        def hook(event, given):
            if threading.get_ident() == me and event in ('open', 'os.rename', 'os.listdir', 'os.scandir', 'os.remove', 'os.rmdir', 'os.mkdir') and given and isinstance(
                    given[0], (str, bytes, os.PathLike)):
                if why := ask(event, os.fsdecode(given[0])):
                    raise why
        sleep = time.sleep
        with mock.patch.object(pace.time, 'sleep', lambda s: sleep(min(s, .002))), contextlib.redirect_stdout(io.StringIO()):
            _planted[0] = hook
            try:
                return call()
            except (render.Refused, RuntimeError, MemoryError, ValueError) as why:
                return why
            finally:
                _planted[0] = None

    def maker(self):
        """A program that writes a master and counts its starts."""
        code, program = self.root / 'strehl-maker.py', self.root / ('strehl-maker.cmd' if os.name == 'nt' else 'strehl-maker')
        code.write_text('import pathlib, sys\nopen(pathlib.Path(__file__).with_name("starts"), "a").write("x")\n'
                        'for w in ("--out", "--linear-master"):\n    pathlib.Path(sys.argv[sys.argv.index(w) + 1]).write_bytes(b"light" * 9)\n')
        program.write_text(self.program.read_text().replace('engine.py', code.name))
        program.chmod(0o755)
        return program, lambda: len((self.root / 'starts').read_text()) if (self.root / 'starts').exists() else 0

    def test_a_render_that_has_ended_well_is_never_deleted(self):
        """Each file that is touched from the end of the engine to the record fails from then on. The master stands, the refusal says where, and
        what to type, and the next call takes it up and starts no engine. Those of the render itself fail in four ways, the others in one."""
        program, starts = self.maker()
        exit_, n = pace.Started.__exit__, 0

        def planted(out, at=None, error=None):
            """(what the call gave, what was touched after the engine), with one of these failing."""
            on, touched = [False], {}

            def ended(its, *given):
                exit_(its, *given)
                on[0] = True

            def ask(event, path):
                if on[0]:
                    what = event, re.sub(r'(?<![0-9a-f])[0-9]+(?![0-9a-f])', '#', path.replace(str(out), 'OUT').replace(str(self.root), ''))
                    touched[what] = touched.get(what, 0) + 1
                    return error() if what == at else None
            with mock.patch.object(pace.Started, '__exit__', ended):
                return self.failing(lambda: render.fold(self.shots, program=program, out=out), ask), touched
        got, points = planted(self.root / 'out')
        self.assertEqual((got['exit'], got['again'], starts()), (0, True, 1))
        for name in ('master.tiff', 'run.json', render.ENDED, render.BEGUN, 'shots', 'ledger.txt', '.jsonl', 'gpu.lock'):
            self.assertTrue(any(name in path for _, path in points), (name, points))
        ways, unread = list(WAYS), 0
        plants = [(at, way) for k, at in enumerate(points) for way in (ways if 'OUT' in at[1] else [ways[k % 4]])]
        for n, (at, way) in enumerate(plants, 2):
            out, here = self.root / f'out-{n}', (at, way)
            got, _ = planted(out, at, WAYS[way])
            here += got,
            self.assertEqual(starts(), n, here)
            self.assertEqual([p.read_bytes() for p in out.rglob('master.tiff')], [b'light' * 9], here)
            if isinstance(got, dict):
                self.assertEqual((got['exit'], got['stopped'], got['again'], Path(got['folder'], 'run.json').is_file()), (0, '', True, True), here)
            else:
                self.assertIsInstance(got, render.Refused, here)
                self.assertRegex(str(got), 'ended well.*\nNothing of it was deleted: it stands in .*, unread', here)
                folder = Path(re.search('stands in (.*), unread', str(got))[1])
                self.assertTrue((folder / 'master.tiff').is_file(), here)
                marked = (folder / render.ENDED).exists()
                self.assertIn('Type the same call again' if marked else 'no call finds it by itself: its master.tiff is whole', str(got), here)
                # Only where that name itself cannot be given: what was written before the start needs no room now.
                self.assertTrue(marked or at[1].endswith(render.BEGUN), here)
                if marked:
                    unread += 1
                    with contextlib.redirect_stdout(io.StringIO()):
                        then = render.fold(self.shots, program=program, out=out)
                    self.assertEqual((then['exit'], then['stopped'], then['again'], then['capture_unchanged'], len(then['master']), starts()),
                                     (0, '', False, True, 64, n), here)
                    self.assertEqual(os.listdir(Path(then['folder']).parent), [Path(then['folder']).name], here)
                    self.assertEqual(sorted(os.listdir(then['folder'])), ['master.tiff', 'master.tiff.made.toml', 'render.log', 'run.json'], here)
            # A ticket or a lock that could not be taken away would keep back the next job of this same program: that is another matter.
            for file in (*self.locks.glob('whole/*.txt'), *self.locks.glob('queue/*.txt'), self.flag):
                file.unlink(missing_ok=True)
            for lock in self.locks.glob('gpu*.lock'):
                shutil.rmtree(lock)
        self.assertGreater(unread, 12)

    def test_a_render_that_stands_unread_is_taken_up_by_another_program(self):
        """The one that made it has gone. Another shot, or one that is changed, is another render: the finished one is left where it is."""
        program, starts = self.maker()
        fold = lambda: render.fold(self.shots, program=program)
        real = pace.closed.sha

        def none(path):
            if Path(path).name == 'master.tiff':
                raise MemoryError('This PC can promise no more memory')
            return real(path)
        with mock.patch.object(pace.closed, 'sha', none):
            for _ in range(3):                                                  # as often as it cannot be read
                self.assertRegex(str(self.failing(fold, lambda *_: None)), 'ended well.*no more memory')
                self.assertEqual(starts(), 1)
        shot, was = self.shots / 'made-0.ARW', (self.shots / 'made-0.ARW').stat()
        os.utime(shot, (1, 1))
        said, got = self.wait_for(fold)
        self.assertEqual((got['again'], starts()), (True, 2))
        self.assertIn('holds a finished render of shots or files that were changed since. It is left there', said)
        shutil.rmtree(got['folder'])
        os.utime(shot, ns=(was.st_atime_ns, was.st_mtime_ns))
        its = self.child('import json\nr = render.fold(sys.argv[1], program=sys.argv[2])\nprint(json.dumps([r["again"], r["exit"], r["folder"]]))', self.shots, program)
        self.done(its)
        again, code, folder = json.loads(its.said[-1])
        self.assertEqual((again, code, starts(), (Path(folder) / 'master.tiff').read_bytes()), (False, 0, 2, b'light' * 9))
        self.assertFalse(self.wait_for(fold)[1]['again'])

    def test_two_that_wait_for_one_render_do_not_make_it_twice(self):
        """The first has ended its engine and gives its turn back, and still reads its master. The second comes then, or waited while the engine
        ran and has its turn now."""
        for early in (False, True):
            with self.subTest(early=early):
                self.two(early)

    def two(self, early):
        program, starts = self.maker()
        before = starts()
        busy, go, real, exit_ = threading.Event(), threading.Event(), pace.closed.sha, pace.Started.__exit__
        runs, tickets = threading.Event(), lambda: [*self.locks.glob('whole/*.txt'), *self.locks.glob('queue/*.txt')]

        def ends(its, *given):
            if early and not runs.is_set():
                runs.set()
                self.assertTrue(self.until(lambda: len(tickets()) == 2))
            exit_(its, *given)

        def slow(path):
            if Path(path).name == 'master.tiff' and not busy.is_set():
                busy.set()
                go.wait(LONG)
            return real(path)
        got = []
        fold = lambda: got.append(render.fold(self.shots, program=program, out=self.root / f'out-{early}'))
        with (mock.patch.object(pace.closed, 'sha', slow), mock.patch.object(pace.Started, '__exit__', ends),
              contextlib.redirect_stdout(io.StringIO())):
            first, second = threading.Thread(target=fold), threading.Thread(target=fold)
            first.start()
            self.assertTrue((runs if early else busy).wait(LONG))
            second.start()
            self.assertTrue(busy.wait(LONG))
            second.join(3 if early else 1)
            self.assertTrue(second.is_alive())                                  # it waits for that one
            go.set()
            first.join(LONG)
            second.join(LONG)
        self.assertEqual((starts() - before, sorted(r['again'] for r in got), len({r['folder'] for r in got})), (1, [False, True], 1))

    def test_what_is_kept_and_cannot_be_read_now_starts_nothing(self):
        """A render's record, its master, its program, a file that a switch names, and a window's note: in each way in which a read fails."""
        program, starts = self.maker()
        spots = self.root / 'spots.txt'
        spots.write_text('here')
        fold = lambda: render.fold(self.shots, program=program, switches={'STREHL_DEFECT_MAP': str(spots)})
        self.assertTrue(self.wait_for(fold)[1]['again'])
        self.wait_for(self.window)
        fills = len(self.stacks())
        for way, error in WAYS.items():
            for call, names in ((fold, ('run.json', 'master.tiff', program.name, 'spots.txt')), (self.window, ('asked', self.program.name))):
                for name in names:
                    got = self.failing(call, lambda event, path: error() if event == 'open' and name in (Path(path).name, Path(path).parent.name) else None)
                    here = way, name, got
                    self.assertIsInstance(got, (render.Refused, RuntimeError, MemoryError), here)
                    self.assertEqual((starts(), len(self.stacks())), (1, fills), here)
                    self.assertRegex(str(got), 'cannot be read now' if way == 'denied' else 'This PC can promise no more memory.*call again', here)
        self.assertFalse(self.wait_for(fold)[1]['again'])
        (Path(self.wait_for(fold)[1]['folder']) / 'run.json').unlink()
        self.assertRegex(str(self.failing(fold, lambda *_: None)), 'stands there without its run.json.*Nothing was started')
        self.assertEqual((starts(), len(self.stacks())), (1, fills))

    def test_a_read_that_fails_for_a_moment_is_none(self):
        """Another program looks through each new file. A render that has just ended was refused for that."""
        program, _ = self.maker()
        for way, error in WAYS.items():
            n = [0]

            def ask(event, path):
                n[0] += event == 'open' and Path(path).name == 'master.tiff'
                return error() if event == 'open' and Path(path).name == 'master.tiff' and n[0] <= 5 else None
            with self.subTest(way):
                got = self.failing(lambda: render.fold(self.shots, program=program, out=self.root / way), ask)
                self.assertEqual((type(got), n[0] > 5), (dict, True), got)

    def test_a_program_that_no_memory_is_left_to_start(self):
        program, starts = self.maker()
        at = (pace, '_make') if os.name == 'nt' else (subprocess, 'Popen')      # what makes a program
        real = getattr(*at)
        for way, error in NO_ROOM.items():
            def none(*given, **named):
                if re.search(r'strehl(-maker)?(\.cmd)?\b', str(given)):
                    raise error()
                return real(*given, **named)
            for call, kind in ((lambda: render.fold(self.shots, program=program), render.Refused), (self.window, MemoryError)):
                with self.subTest(way, kind=kind), mock.patch.object(*at, none):
                    got = self.failing(call, lambda *_: None)
                    self.assertIsInstance(got, kind)
                    self.assertRegex(str(got), 'no more memory to any program, not even what it takes to start strehl.*call again')
        self.assertEqual((starts(), self.stacks(), self.left()), (0, [], ['queue', 'slots.txt']))

    def test_a_window_whose_note_cannot_be_written_is_named(self):
        real = sys.modules['bench.photograph'].write
        for way, error in WAYS.items():
            def none(path, what):
                if Path(path).parent.name == 'asked':
                    raise error()
                return real(path, what)
            with self.subTest(way), mock.patch.object(sys.modules['bench.photograph'], 'write', none):
                got = self.failing(self.window, lambda *_: None)
                self.assertRegex(str(got), 'the window is filled and lies whole in .*Nothing of it was deleted')
                folder = Path(re.search(r"window\('(.*?)'\) opens it", str(got))[1].replace('\\\\', '\\'))
                n = len(self.stacks())
                self.assertEqual(self.wait_for(lambda: bench.window(folder, turn=0))[1].folder.name, folder.name)
                self.assertEqual(len(self.stacks()), n)
                shutil.rmtree(folder)

    def test_a_window_that_is_filled_where_nobody_can_look_any_more_is_named(self):
        """The fill has ended well, and then the store cannot be listed. Nothing more is written there, and nothing is deleted: the window lies whole."""
        real, there = bench._run, lambda: sorted(p.relative_to(self.store).as_posix() for p in self.store.rglob('*'))
        for way in WAYS:
            ask, was = [lambda *_: None], []

            def run(*given, **named):
                said = real(*given, **named)
                was.extend(there())
                ask[0] = self.blind(self.store)[0]
                return said
            with self.subTest(way), mock.patch.object(bench, '_run', run), contextlib.redirect_stderr(io.StringIO()) as aloud:
                got = self.failing(self.window, lambda *what: ask[0](*what, *([way] if was else [])))
                self.assertRegex(str(got), 'the window is filled and lies whole in .*cannot be looked at now.*Nothing of it was deleted')
                self.assertEqual(there(), was)
                self.assertRegex(aloud.getvalue(), 'stays where it is: .*cannot be looked at now')
                folder = Path(re.search(r"window\('(.*?)'\) opens it", str(got))[1].replace('\\\\', '\\'))
                n = len(self.stacks())
                self.assertEqual((self.wait_for(lambda: bench.window(folder, turn=0))[1].folder.name, len(self.stacks())), (folder.name, n))
                shutil.rmtree(self.store)
                self.store.mkdir()

    def test_a_render_that_was_ended_keeps_its_folder_though_its_log_is_still_held(self):
        """Seen on a PC that was very busy: the program was ended, and Windows had not yet let go of the log that it wrote."""
        program = self.tiny(seconds=600)
        rename, n = Path.rename, [0]

        def held(at, to):
            n[0] += '.failed-' in str(to)
            if '.failed-' in str(to) and n[0] < 9:
                raise PermissionError(13, 'Access is denied', str(at))
            return rename(at, to)
        with mock.patch.object(Path, 'rename', held), mock.patch.object(pace, 'LIMIT_S', 1), contextlib.redirect_stdout(io.StringIO()):
            r = render.fold(self.shots, program=program)
        self.assertIn('it took longer', r['stopped'])
        self.assertIn('.failed-', r['folder'])
        self.assertTrue((Path(r['folder']) / 'render.log').is_file())

    def test_the_log_of_a_fill_that_was_ended_is_the_last_one(self):
        """It says: see last-fill.log. Where Windows still held the log for a moment, that was the one of an earlier fill."""
        (self.engine / 'slow').write_text('600')
        (self.store / 'last-fill.log').write_text('of an earlier fill')
        replace, n = Path.replace, [0]

        def held(at, to):
            n[0] += at.name.startswith('fill-')
            if at.name.startswith('fill-') and n[0] < 9:
                raise PermissionError(13, 'Access is denied', str(at))
            return replace(at, to)
        with mock.patch.object(Path, 'replace', held), mock.patch.object(pace, 'LIMIT_S', 4), self.assertRaisesRegex(RuntimeError, 'it took longer'):
            self.wait_for(self.window)
        self.assertNotIn('an earlier fill', (self.store / 'last-fill.log').read_text())
        self.assertEqual([p.name for p in self.store.glob('fill-*')], [])

    def test_to_know_a_file_takes_no_memory_that_counts(self):
        """A PC that could promise nothing for a moment refused 16 MB for a file of a few bytes, and a render ended in a traceback."""
        import hashlib
        import tracemalloc
        photograph, remake = (sys.modules[f'bench.{n}'] for n in ('photograph', 'remake'))
        big = self.root / 'strehl-big.exe'
        big.write_bytes(bytes(range(256)) * (40 << 12))
        its = hashlib.sha256(big.read_bytes()).hexdigest()
        ways = {'a render': lambda: render.sha(big), 'a photograph': lambda: photograph.fingerprint(big), 'a finish': lambda: remake._sha(big),
                'the kind of job': lambda: whole.kind_of('fill', big)['program']}
        for name, way in ways.items():
            tracemalloc.start()
            got = way()
            most = tracemalloc.get_traced_memory()[1]
            tracemalloc.stop()
            self.assertEqual((its.startswith(got), most < 2 << 20), (True, True), (name, most))
        real, n = hashlib.file_digest, [0]

        def none(*given, left=5):
            n[0] += 1
            if n[0] <= left:
                raise MemoryError
            return real(*given)
        with mock.patch.object(hashlib, 'file_digest', none), mock.patch.object(pace.time, 'sleep', lambda s: None):
            self.assertEqual(render.sha(big), its)                              # it is over in a moment
            program = self.copier()[0]
            with mock.patch.object(hashlib, 'file_digest', side_effect=MemoryError), self.assertRaisesRegex(
                    render.Refused, 'This PC can promise no more memory to any program.*strehl-copier.*call again'):
                self.rendered(program)

    def test_a_shot_that_was_changed_is_not_answered_from_a_kept_render(self):
        program, _ = self.copier()
        self.rendered(program)
        shot = self.shots / 'made-0.ARW'
        was, then = shot.read_bytes(), shot.stat()
        shot.write_bytes(was[::-1])                                             # as long as before, under the same name: a plane shot again
        os.utime(shot, ns=(then.st_atime_ns, then.st_mtime_ns + 10 ** 9))
        with self.assertRaisesRegex(render.Refused, 'shots .*changed since'):
            self.rendered(program)
        shot.write_bytes(was)
        os.utime(shot, ns=(then.st_atime_ns, then.st_mtime_ns))
        self.assertFalse(self.rendered(program)[0])
        for run in (self.root / 'home').rglob('run.json'):                      # one from before this was written down
            run.write_text(json.dumps({k: v for k, v in json.loads(run.read_text()).items() if k != 'shots'}))
        self.assertFalse(self.rendered(program)[0])
        os.utime(shot, ns=(then.st_atime_ns, time.time_ns() + 10 ** 10))
        with self.assertRaisesRegex(render.Refused, 'shots .*changed since'):
            self.rendered(program)

    def test_what_is_changed_while_a_job_waits_is_not_kept_under_the_old_name(self):
        program, build = self.copier()
        shot, turn = self.shots / 'made-0.ARW', pace.whole
        def waits(change):
            @contextlib.contextmanager
            def whole_(*a, **k):
                change()
                with turn(*a, **k) as got:
                    yield got
            return mock.patch.object(pace, 'whole', whole_)
        for change in (lambda: build('two'), lambda: os.utime(shot, (1, 1))):
            with waits(change), self.assertRaisesRegex(render.Refused, 'changed while this call waited'):
                self.rendered(program)
        self.assertEqual(list((self.root / 'home').rglob('run.json')), [])
        same = self.program.read_text()
        with waits(lambda: self.program.write_text(same + '\n')), self.assertRaisesRegex(RuntimeError, 'changed while this call waited'):
            self.wait_for(self.window)
        placed = self.root / 'map.txt'
        placed.write_text('a')
        with waits(lambda: placed.write_text('b')), self.assertRaisesRegex(RuntimeError, 'changed while this call waited'):
            self.wait_for(lambda: self.window(map=placed))
        self.assertEqual(list(self.store.glob('asked/*')), [])

    def test_room_and_free_memory_have_a_name_each(self):
        ask = lambda: whole.foretell(self.shots)[4:6] + (whole.foretell(self.shots).least,)
        self.assertEqual(ask(), (49., 27., 37.))
        for names, is_ in ((('ROOM', '36'), (36., 27., None)), (('FREE', '20'), (49., 20., 37.)), (('NEED', '30'), (30., 30., None)),
                           (('NEED', '30', 'ROOM', '36'), (36., 30., None)), (('NEED', '30', 'FREE', '20'), (30., 20., None)),
                           (('SPARE', '5'), (39., 27., None)), (('SPARE', '5', 'ROOM', '36'), (36., 27., None))):
            with self.subTest(names), mock.patch.dict(os.environ, {f'BENCH_{n}_GB': v for n, v in zip(names[::2], names[1::2])}):
                self.assertEqual(ask(), is_)
                self.assertEqual('asks for 30 GB of two things at once' in whole.words(whole.foretell(self.shots)), 'NEED' in names)
        for name in ('ROOM', 'FREE'):
            with mock.patch.dict(os.environ, {f'BENCH_{name}_GB': '12,5'}), self.assertRaisesRegex(ValueError, f'BENCH_{name}_GB'):
                whole.foretell(self.shots)
        with mock.patch.object(pace, 'room', lambda: (20., 90.)):
            self.assertIn('BENCH_ROOM_GB or BENCH_FREE_GB names another figure', self.wait_for(self.window, 1)[0])

    def beside(self, does):
        """A program of somebody else, and the words by which another program sees what it leaves of this PC: each of its MB counts for 20."""
        other = self.child(f'd = pathlib.Path(sys.argv[1])\nhas = []\ndef take(mb):\n    has[:] = [bytearray(mb << 20)] if mb else []\n'
                           f'print("there", flush=True)\n{does}', self.root)
        self.until(lambda: any('there' in line for line in other.said))
        return other, (f'other = pace.psutil.Process({other.pid})\nroom = lambda: ({{0}} - 20 * other.memory_info().private / 2 ** 30, 200.)\n'
                       'pace.room = room\npace.WATCH_S = 9\n')

    def test_one_that_lies_still_keeps_nothing_back(self):
        """Two idle programs with 6 GB of memory lay on the real PC for days. With 38 GB to be promised a whole job never began."""
        _, sees = self.beside('take(150)\ntime.sleep(600)')
        w = self.child(sees.format(41.5) + 'print("room", room()[0], flush=True)\n' + WINDOW, self.shots, 8)
        self.assertFalse(self.stands(4))                                        # it looks on first
        self.done(w)
        self.assertEqual(len(self.stacks()), 1)
        self.assertRegex(' '.join(''.join(w.said).split()), r'it ended well\. \d+\.\d minutes, after (0\.[1-9]|[1-9]\d*\.\d) of waiting')
        self.assertLess(float(next(line.split()[1] for line in w.said if line.startswith('room'))), 39)     # less than the 49 at once

    def test_one_that_takes_memory_in_bursts_keeps_it_back(self):
        """Between two bursts there is enough. A whole job that began there was ended after a minute, on the real PC."""
        other, sees = self.beside('while not (d / "stop").exists():\n    take(200)\n    time.sleep(3.5)\n    take(0)\n    time.sleep(3.5)\ntime.sleep(600)')
        w = self.child(sees.format(38.6) + 'pace.SAY_S, pace.WATCH_S = 24, 20\n' + WINDOW, self.shots, 8)
        self.assertFalse(self.stands(28))
        self.until(lambda: re.search(r'for other programs took or gave back [34] GB within 20 seconds', ' '.join(''.join(w.said).split())))
        self.assertIsNone(w.poll())
        (self.root / 'stop').write_text('')
        self.done(w)
        self.assertIsNone(other.poll())

    def test_a_look_between_two_states_is_no_burst(self):
        cost, at = whole.foretell(self.shots), [0.]
        with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'WATCH_S', 300):
            for name, rooms, asks in (('a steady one', [38., 37.3, 38.1, 36.9], 37.), ('one look', [38., 38., 8., 38.], 37.),
                                      ('two looks', [38., 38., 30., 30., 38.], 45.), ('one that went', [20., 25., 38.], 55.)):
                pace._forget()
                s = pace.Steady(cost)
                for k in range(320):
                    at[0] += 1
                    with mock.patch.object(pace, 'room', lambda: (rooms[k // 2 % len(rooms)] if name == 'a steady one' else (rooms[k - 100:k - 99] or [38.])[0]
                                                                  if k >= 100 else rooms[0], 200.)):
                        s.look()
                    if k == 200:
                        self.assertEqual(s.asks()[0], max(49., asks), name)     # not looked on for long enough
                self.assertEqual(s.asks()[0], asks, name)
            for k in range(320):                                                # and what is long ago is forgotten
                at[0] += 1
                with mock.patch.object(pace, 'room', lambda: (38., 200.)):
                    s.look()
            self.assertEqual((s.asks()[0], len(pace._rooms) < 310), (37., True))
            self.assertEqual(pace.Steady(cost).asks()[0], 37.)                  # the next job of this program need not look on anew
            at[0] += 70                                                         # a minute that nobody saw
            with mock.patch.object(pace, 'room', lambda: (38., 200.)):
                s.look()
            self.assertEqual(s.asks()[0], 49.)

    def test_a_greedy_program_ends_the_job_and_not_itself(self):
        attend = sys.modules['bench.attend'].attend
        (self.engine / 'slow').write_text('600')
        other, sees = self.beside('while not (d / "go").exists(): time.sleep(.05)\ntake(200)\ntime.sleep(600)')
        its = pace.psutil.Process(other.pid)

        def go():
            self.until(lambda: list(self.engine.glob('running-stack-*')))
            time.sleep(1.5)
            (self.root / 'go').write_text('')
        t = threading.Thread(target=go)
        t.start()
        out = io.StringIO()
        with mock.patch.object(pace, 'room', lambda: (6.5 - 20 * its.memory_info().private / 2 ** 30, 200.)), \
                mock.patch.dict(os.environ, BENCH_ROOM_GB='3 anyway'), contextlib.redirect_stderr(out), \
                self.assertRaisesRegex(RuntimeError, 'the fill was ended: this PC could promise less than 3 GB more'):
            attend(self.window)
        t.join()
        took, = attend.last
        self.assertEqual((took['how'], took['least_room_gb'] < 3), ('ended', True))
        self.assertRegex(' '.join(out.getvalue().split()), r'a window at 8, 8: it was ended: this PC could promise less than 3 GB more to programs\. '
                         r'\d+\.\d minutes, after \d+\.\d of waiting\. At its peak it had 0\.\d GB\. This PC could still promise [012]\.\d GB at the least\. For \d+ seconds')
        self.assertIsNone(other.poll())
        self.assertEqual(self.left(), ['queue', 'slots.txt'])
        self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])

    def tiny(self, mb=40, seconds=3.):
        """A program that takes so much memory, less where it is told to read a part, and writes a master."""
        code, program = self.root / 'strehl-part.py', self.root / ('strehl-part.cmd' if os.name == 'nt' else 'strehl-part')
        code.write_text(f'import pathlib, sys, time\nx = bytearray((20 if "--limit" in sys.argv else {mb}) << 20)\ntime.sleep({seconds})\n'
                        'pathlib.Path(sys.argv[sys.argv.index("--linear-master") + 1]).write_bytes(b"a master")\n')
        program.write_text(self.program.read_text().replace('engine.py', code.name))
        program.chmod(0o755)
        return program

    def test_a_job_that_read_a_part_does_not_speak_for_the_whole(self):
        """Eight shots of a stack took 5 GB. The whole one after it began with 14 GB promised, and takes 30."""
        program, out = self.tiny(), io.StringIO()
        with contextlib.redirect_stdout(out):
            part = render.run('a part', 1, [program, 'stack', self.shots, '--limit', '8', '--linear-master', self.root / 'x.tiff'])
        self.assertEqual(part['exit'], 0, out.getvalue())
        self.assertEqual(len(list(self.locks.glob('measured/*'))), 1)
        with mock.patch.object(pace, 'WATCH_S', 3), mock.patch.object(pace, 'room', lambda: (14., 200.)):
            for name, call in (('a render', lambda: render.fold(self.shots, program=program)),
                               ('the same with other shots', lambda: render.run('more', 1, [program, 'stack', self.shots, '--limit', '80', '--linear-master', self.root / 'y.tiff'])),
                               ('the very same', lambda: render.run('it', 1, [program, 'stack', self.shots, '--limit', '8', '--linear-master', self.root / 'y.tiff']))):
                said, got = self.wait_for(call, 8)
                self.assertIsNone(got, name)
                self.assertIn('are needed', said, name)
                self.assertEqual('This stack took up to' in said, name == 'the very same', name)
        # A figure under all that was ever measured is no whole job's, whatever its row says: a fill of this place, seen for a moment.
        self.assertIsNotNone(self.wait_for(self.window)[1])
        with mock.patch.object(pace, 'WATCH_S', 3), mock.patch.object(pace, 'room', lambda: (14., 200.)):
            self.assertIsNone(self.wait_for(lambda: self.window(40), 8)[1])
        with mock.patch.object(pace, 'WATCH_S', 3), mock.patch.object(pace, 'room', lambda: (27.5, 200.)):
            self.assertIsNotNone(self.wait_for(lambda: self.window(40))[1])
            self.assertIsNone(self.wait_for(lambda: bench.window(self.shots, at=(60, 16), size=24, turn=0), 8)[1])      # a larger place may take more

    def test_what_is_left_to_another_program_that_comes_in_bursts(self):
        """The memory of the one real render, with its peak where the forecast says, on a planted clock. Another program takes memory
        at a leap, too fast for the guard. What counts is the least that it is left with: under 0 it fails."""
        its = [v / 30.6 for v in (2.7, 26.1, 9.5, 26.5, 27.3, 26.7, 28.5, 28.8, 29.5, 30.6, 30., 16.1)]
        patterns = {'4 GB each 3 minutes': (180, lambda t: 4 * (t % 180 < 60)), '4 GB each 7 minutes': (420, lambda t: 4 * (t % 420 < 60)),
                    '8 GB each 7 minutes': (420, lambda t: 8 * (t % 420 < 60)), '4 GB once': (1200, lambda t: 4 * (1200 <= t < 1260)), 'none': (60, lambda t: 0)}
        least, began = {}, {}
        for name, (period, other) in patterns.items():
            for over in (3.1, 4.1, 6, 8.1, 9.6, 11.1, 14, 15.1):
                for phase in range(0, period, 40 if period < 1000 else 120):
                    at, near = [0.], 0
                    getattr(pace, '_forget', lambda: None)()
                    cost = whole.foretell(self.shots)
                    s = pace.Steady(cost)
                    with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (cost.private + over - other(at[0] + phase), 200.)):
                        while near < 3 and at[0] < 4500:
                            at[0] += 5
                            s.look()
                            near = 0 if s.short() else near + 1
                    if near == 3:
                        began.setdefault((name, over), []).append(at[0])
                        low = min(over + cost.private * (1 - its[h // 10]) - other(at[0] + phase + h) for h in range(120))
                        least[name] = min(least.get(name, 99), low)
        self.assertEqual({name: low for name, low in least.items() if low < 3}, {})
        self.assertEqual(len(least), 5)
        self.assertNotIn(('4 GB each 3 minutes', 4.1), began)
        self.assertLess(max(began['none', 3.1]), 1900)                          # and on a quiet PC it begins
        self.assertLess(max(began['none', 15.1]), 30)
        self.assertLess(max(began['8 GB each 7 minutes', 15.1]), 1900)

    def test_a_burst_that_was_there_before_the_wait(self):
        """It ends a minute after the wait began, and may come again."""
        cost, at = whole.foretell(self.shots), [0.]
        getattr(pace, '_forget', lambda: None)()
        s = pace.Steady(cost)
        with mock.patch.object(pace.time, 'monotonic', lambda: at[0]):
            for k in range(int(pace.WATCH_S * 1.01)):
                at[0] += 1
                with mock.patch.object(pace, 'room', lambda: (30. if k < 60 else 38., 200.)):
                    s.look()
                    lacks = s.short()
        self.assertIn('38 GB can still be promised to programs, 45 are needed', lacks)

    def test_a_figure_under_the_forecast_wants_a_second_word(self):
        for name, value, words in (('ROOM', '3', 'BENCH_ROOM_GB says 3 GB, and this job is expected to take 34'), ('NEED', '20', 'BENCH_NEED_GB says 20 GB, and this job is expected to take 34'),
                                   ('FREE', '5', 'BENCH_FREE_GB says 5 GB, and this job is expected to use 16')):
            with self.subTest(name), mock.patch.dict(os.environ, {f'BENCH_{name}_GB': value}):
                for p in self.locks.glob('measured/*'):
                    p.unlink()
                ran, x, out = len(self.stacks()), {'ROOM': 8, 'NEED': 24, 'FREE': 40}[name], io.StringIO()
                with self.assertRaisesRegex(MemoryError, f"{words}.*Nothing was started.*BENCH_{name}_GB='{value} anyway'"), contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
                    self.window(x)
                self.assertEqual((len(self.stacks()), self.left()), (ran, ['queue', 'slots.txt']))
                with contextlib.redirect_stdout(out), self.assertRaisesRegex(render.Refused, words):
                    render.fold(self.shots, program=self.program)
                os.environ[f'BENCH_{name}_GB'] = value + ' anyway'
                said, got = self.wait_for(lambda: self.window(x))
                self.assertIsNotNone(got, said)
                self.assertIn(words, said)                                      # and it is said aloud all the same
        with mock.patch.dict(os.environ, BENCH_SPARE_GB='1'):
            said, got = self.wait_for(lambda: self.window(56))
            self.assertIsNotNone(got, said)
            self.assertIn('BENCH_SPARE_GB leaves 1 GB to others', said)
        with mock.patch.dict(os.environ, BENCH_ROOM_GB='37'):
            self.assertFalse(whole.foretell(self.shots).under)
        with mock.patch.dict(os.environ, BENCH_ROOM_GB='36'):                   # it leaves 2, and the guard ends every whole job under 3
            cost = whole.foretell(self.shots)
            self.assertIn('BENCH_ROOM_GB says 36 GB, and this job is expected to take 34, and 3 more have to stay', cost.under)
            self.assertEqual((cost.second, cost.dares), ("BENCH_ROOM_GB='36 anyway'", False))
        for value in ('20 please', 'anyway', '20 anyway now'):
            with mock.patch.dict(os.environ, BENCH_ROOM_GB=value), self.assertRaisesRegex(ValueError, 'BENCH_ROOM_GB'):
                whole.foretell(self.shots)

    def test_a_small_job_of_the_parent_does_not_end_one_that_waits(self):
        """A program starts a whole job in a child and goes on with small jobs of its own. They end. One that stays is another matter."""
        w = self.child('pace.room = lambda: (30., 200.)\npace.STAYS_S = 12\n' + WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks))
        for _ in range(3):
            with pace.held('small', need=0):
                time.sleep(2)
            time.sleep(1.2)
        self.assertIsNone(w.poll(), ''.join(w.said))
        with pace.held('small', need=0):                                        # the parent waits for its child, and has the lock
            self.assertEqual(w.wait(LONG), 1)
            w.reader.join(5)
        self.assertRegex(' '.join(''.join(w.said).split()), 'gpu.*held by the program that started this one.*Nothing was started')
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_no_sign_goes_up_while_the_parent_has_a_lock(self):
        w = self.child(WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks) or w.poll() is not None)
        self.done(w)
        w = self.child('pace.room = lambda: (30. if not pathlib.Path(sys.argv[1], "../go").exists() else 200., 200.)\n' + WINDOW, self.shots, 24)
        self.until(lambda: pace.wholes(self.locks))
        with pace.held('small', need=0):
            (self.root / 'go').write_text('')
            self.assertFalse(self.stands(5))
            self.assertIsNone(w.poll(), ''.join(w.said))
        self.done(w)

    def test_attend_counts_for_a_job_in_a_thread_of_its_own(self):
        attend = sys.modules['bench.attend'].attend
        wrong = []

        def job():
            def its():
                try:
                    self.window()
                except BaseException as why:
                    wrong.append(why)
            t = threading.Thread(target=its, daemon=True)
            t.start()
            t.join(LONG)
            self.assertFalse(t.is_alive(), 'it waits without end')
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()) as out:
            attend(job)
            self.assertEqual([t['how'] for t in attend.last], ['well'])
            self.assertNotIn('no whole stack was read', out.getvalue())
            for p in self.locks.glob('measured/*'):
                p.unlink()
            wrong.clear()
            pace._forget()
            with mock.patch.object(pace, 'room', lambda: (20., 200.)):
                self.window_ = self.window
                self.window = lambda: self.window_(40)
                attend(job, hours=2 / 3600)
        self.assertEqual([type(w) for w in wrong], [pace.TooLate])
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_attend_waits_for_programs_that_work(self):
        """One that lies still for days is no matter. One that computes is, though its memory does not move: it was the other build."""
        attend = sys.modules['bench.attend'].attend
        name, home = 'planted-build', Path(sys.base_prefix)                     # Python under another name: many of its own name work here
        other = self.root / (name + Path(sys.executable).suffix)
        shutil.copyfile(sys._base_executable, other)
        other.chmod(0o755)
        for dll in home.glob('*.dll') if os.name == 'nt' else ():
            shutil.copyfile(dll, self.root / dll.name)
        other = self.start([other, '-c', f'import pathlib, time\ngo = pathlib.Path({str(self.root / "rest")!r})\nprint("there", flush=True)\n'
                            'while not go.exists(): sum(range(10000))\ntime.sleep(600)'], PYTHONHOME=str(home))
        self.until(lambda: any('there' in line for line in other.said))
        for locks in (str(self.locks), ''):
            # While it works half a second of nine is enough to see it, for others may leave it little of the processor. At rest a look a second.
            with mock.patch.dict(os.environ, BENCH_LOCKS=locks), mock.patch.object(pace, 'IDLE_S', 20 if locks else 4), \
                    mock.patch.object(pace, 'IDLE_LOOK_S', 9 if locks else 1), contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(err):
                if locks:
                    with self.assertRaisesRegex(pace.TooLate, 'has worked within'):
                        attend(self.window, hours=25 / 3600, beside=(name + '.exe',))
                    self.assertEqual((self.stacks(), self.left()), ([], ['queue', 'slots.txt']))
                    (self.root / 'rest').write_text('')
                    pace.IDLE_S, pace.IDLE_LOOK_S = 4, 1
                began = time.time()
                attend(lambda: self.window(8 if locks else 40), beside=name)
                self.assertGreater(time.time() - began, 4)
        self.assertEqual(len(self.stacks()), 2)
        self.assertIsNone(other.poll())

    def test_what_rests_and_what_works(self):
        """Planted programs, a look each second. One that computes, a new one and one whose memory moves begin the ten minutes anew."""
        def after(change, names=('cc1plus.exe',)):
            """The first second at which the programs of these names have rested, where `change` comes to their list after 500 seconds."""
            at = [0.]
            now = lambda: [types.SimpleNamespace(pid=pid, name=lambda name=name: name, create_time=lambda pid=pid: pid, cpu_times=lambda cpu=cpu: (cpu, 0.),
                                                 memory_info=lambda gb=gb: types.SimpleNamespace(private=gb * 2 ** 30, rss=0))
                           for pid, (name, cpu, gb) in ({1: ('cc1plus.exe', 9., 6.)} | (change if at[0] >= 500 else {})).items()]
            its = pace.Idle(names)
            with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace.psutil, 'process_iter', now):
                while its.works():
                    at[0] += 1
                    self.assertLess(at[0], 5000)
            return at[0]
        for name, change, rests in (('it lies still', {}, 600), ('it has computed', {1: ('cc1plus.exe', 10., 6.)}, 1110), ('a new one', {2: ('CC1PLUS.EXE', 0., .01)}, 1110),
                                    ('it took 1 GB', {1: ('cc1plus.exe', 9., 7.)}, 1110), ('it gave 1 GB', {1: ('cc1plus.exe', 9., 5.)}, 1110),
                                    ('a little of both', {1: ('cc1plus.exe', 9.4, 6.4)}, 600), ('another kind', {2: ('link.exe', 99., 9.)}, 600)):
            self.assertEqual(after(change), rests, name)
        self.assertEqual(after({2: ('link.exe', 99., 9.)}, ('cc1plus', 'link')), 1110)

    def test_attend_obeys_a_file_and_keeps_a_trace(self):
        attend = sys.modules['bench.attend'].attend
        stop, trace = self.root / 'stop', self.root / 'traces/trace.txt'

        def later(when):
            self.until(when)
            stop.write_text('')
        lines = lambda: trace.read_text().splitlines() if trace.exists() else []
        quiet = lambda: contextlib.redirect_stderr(io.StringIO())
        with mock.patch.object(pace, 'TRACE_S', .5), quiet(), contextlib.redirect_stdout(io.StringIO()):
            t = threading.Thread(target=later, args=(lambda: len(lines()) > 2,))
            t.start()
            with mock.patch.object(pace, 'room', lambda: (20., 200.)), self.assertRaisesRegex(pace.Stopped, 'Nothing was started'):
                attend(self.window, 1 / 30, stop=stop, trace=trace)         # where the file does nothing this ends all the same
            t.join()
            self.assertEqual((self.stacks(), self.left()), ([], ['queue', 'slots.txt']))
            rows = lines()
            self.assertGreater(len(rows), 2)
            self.assertRegex(rows[0], r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d waits\s+room 20\.0 free 64\.0 job 0\.0 processor +\d+ %')
            self.assertNotIn(self.shots.name, trace.read_text())
            with self.assertRaisesRegex(FileExistsError, 'lies there already'):
                attend(self.window, stop=stop)
            stop.unlink()
            pace._forget()                                                      # 180 GB that went and came: it would look on for half an hour
            (self.engine / 'slow').write_text('600')                             # and once it runs its own job is ended, and nothing else
            t = threading.Thread(target=later, args=(lambda: list(self.engine.glob('running-stack-*')),))
            t.start()
            with self.assertRaisesRegex(RuntimeError, 'the fill was ended: .*stop'):
                attend(self.window, 1 / 30, stop=stop)
            t.join()
        self.assertEqual(attend.last[0]['how'], 'ended')
        its = attend.trace.read_text()                                          # one of its own where nobody names a file
        self.assertIn(self.root / 'home', attend.trace.parents)
        self.assertRegex(its, r' runs +room 200\.0')
        self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])

    def fill(self, *words, program=None, shots=None, more={}, **env):
        """`real-fill.py` as its keeper starts it, with a made stack that counts for a large one: what it said, and how it ended."""
        script = HERE.parent / 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'
        stacks = self.root / 'stacks.json'
        stacks.write_text(json.dumps({'stacks': {'beetle': {'path': str(shots or self.shots)}, 'another': {'path': str(self.root / 'k8/zz 9')}, **more}}))
        p = self.child(f'import runpy\nsys.argv = [{str(script)!r}, *sys.argv[1:]]\nrunpy.run_path({str(script)!r}, run_name="__main__")', '--stacks', stacks, '--label', 'beetle',
                       '--at', 400, 400, '--size', 16, '--store', self.root / 'keeper', '--program', program or self.program, *words, **env)
        p.wait(LONG)
        p.reader.join(5)
        return ''.join(p.said), p.returncode

    def test_the_script_for_the_one_real_fill(self):
        import hashlib
        its = hashlib.sha256(self.program.read_bytes()).hexdigest()
        said, code = self.fill('--dry')
        self.assertEqual((code, (self.root / 'keeper').exists()), (0, False), said)
        self.assertIn(its, said)
        for more in ((), ('--sha256', 'ab' * 32), ('--sha256', its[:6])):       # none, another, and one too short to tell
            said, code = self.fill(*more)
            self.assertEqual((code, self.stacks()), (1, []), said)
            self.assertRegex(said, 'Nothing was started')
        said, code = self.fill('--sha256', its[:16].upper())
        self.assertEqual((code, len(self.stacks())), (0, 1), said)
        self.assertEqual(self.left(), ['queue', 'slots.txt'])                   # its turn is over
        rows = [[(p.name, p.read_bytes()) for p in folder.glob('*')] for folder in (self.root / 'keeper/measured', self.locks / 'measured')]
        self.assertEqual((rows[0], len(rows[0]), rows[0][0][1].count(b'\n')), (rows[1], 1, 1))      # what it took is there for all, once in each
        for name in (self.shots.name, self.root.name, self.program.stem):
            self.assertNotIn(name.encode(), rows[0][0][1])
        engine = self.engine / 'engine.py'                                       # one that keeps a place as large as the trial's
        text = engine.read_text('utf-8')
        for was, is_ in (("% tuple(place[:2])), 16, b''", "% tuple(place[:2])), 100, b''"), ("of('--out')), 16", "of('--out')), 100"),
                         ('[place[0] // 2, place[1] // 2, n, n]', '[(800 - place[1] - place[3]) // 2, place[0] // 2, n, n]')):       # and turns it, as the camera stood
            self.assertEqual(text.count(was), 1, was)
            text = text.replace(was, is_)
        engine.write_text(text, 'utf-8')
        said, code = self.fill('--sha256', its, '--trial')
        self.assertEqual((code, len(self.stacks()), [(p.name, p.read_bytes()) for p in (self.locks / 'measured').glob('*')]), (0, 2, rows[1]), said)
        self.assertEqual(len(list((self.root / 'keeper/measured').glob('*'))), 2)
        self.assertIn('took up to 0.0 GB of memory', said)
        for text in (said, self.fill('--dry')[0]):
            self.assertNotIn(self.shots.name, text.replace('the shots', ''))
        # An engine that fails names the folder in what it says, in all the ways in which a program writes a path.
        bad = self.root / 'strehl-bad.py'
        bad.write_text('import sys, json\nf = sys.argv[2]\nprint("cannot read", f, json.dumps(f), f.replace(chr(92), "/"), f.upper(), "\\\\\\\\?\\\\" + f)\nsys.exit(4)\n')
        program = bad.with_suffix('.cmd' if os.name == 'nt' else '')
        program.write_text(self.program.read_text().replace('engine.py', bad.name))
        program.chmod(0o755)
        said, code = self.fill('--sha256', hashlib.sha256(program.read_bytes()).hexdigest(), '--set', 'STREHL_GPU_FOLD=off', program=program)
        self.assertNotEqual(code, 0)
        self.assertIn('cannot read', said)
        self.assertIn('<the shots of beetle>', said)
        self.assertNotIn('<the <', said)                                        # the folder's own name stands in the label too
        self.assertNotIn(self.root.name.lower() + '\\shots', said.lower().replace('/', '\\').replace('\\\\', '\\'))

    def test_the_script_says_no_name_of_a_place_of_shots(self):
        """Short names and common ones, alone in a line: of the shots, of the folder above them, and of the other stacks of the file."""
        import hashlib
        shots = self.root / 'k7' / 'mai'
        shutil.copytree(self.shots, shots)
        bad = self.root / 'strehl-bad.py'
        bad.write_text('import sys, pathlib\nf = pathlib.Path(sys.argv[2])\nprint("cannot read:", f.name, "in", f.parent.name + ",", f.name.upper() + "_1.tiff", "nor", "zz 9", "of k8;", f.parent)\n'
                       'print("the main thing stays", len(f.name))\nsys.exit(4)\n')
        program = bad.with_suffix('.cmd' if os.name == 'nt' else '')
        program.write_text(self.program.read_text().replace('engine.py', bad.name))
        program.chmod(0o755)
        said, code = self.fill('--sha256', hashlib.sha256(program.read_bytes()).hexdigest(), program=program, shots=shots)
        self.assertNotEqual(code, 0)
        self.assertIn('cannot read: <the shots of beetle> in <the folder above the shots of beetle>, <the shots of beetle>_1.tiff nor <the shots of another> '
                      'of <the folder above the shots of another>; <the folder above the shots of beetle>', said)
        self.assertIn('the main thing stays 3', said)
        for name in ('k7', 'mai', 'k8', 'zz 9'):
            self.assertNotRegex(said.lower(), rf'(?<![a-z0-9]){name}(?![a-z0-9])')

    def runner(self, *given, room=lambda: 60., free=None, flag='', begins=0, ends=float('inf')):
        """with-a-program.py with these words, sets that do nothing, and a planted clock: (its code, the sets that ran and when, its lines).
        `flag` stands from `begins` until `ends`."""
        spec = importlib.util.spec_from_file_location('with_a_program', HERE.parent / 'experiments/agent-toolbox-build/with-a-program.py')
        its = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(its)
        now, ran, out = [0], [], io.StringIO()
        if flag and not begins:
            self.flag.write_text(flag)

        def sleep(s):
            now[0] += s
            if now[0] >= ends:
                self.flag.unlink(missing_ok=True)
            if now[0] > 1000:
                raise KeyboardInterrupt

        def run(name, logs):
            ran.append((name, now[0]))
            now[0] += 100
            if flag and now[0] >= begins > now[0] - 100:
                self.flag.write_text(flag)
            return 'well'
        code = None
        with (mock.patch.object(its, 'time', mock.Mock(monotonic=lambda: now[0], sleep=sleep)), mock.patch.object(its, 'run', run),
              mock.patch.object(its, 'lacking', list), mock.patch.object(pace, 'available', free or room), mock.patch.object(pace, 'room', lambda: (room(), 200.)),
              mock.patch.dict(os.environ, TEMP=str(self.root), BENCH_LOCKS=str(self.locks)), contextlib.redirect_stdout(out), contextlib.suppress(KeyboardInterrupt)):
            code = its.main(list(given))
        return code, ran, out.getvalue().splitlines()

    def test_the_run_with_a_program_starts_no_set_while_the_pc_is_kept_quiet(self):
        code, ran, said = self.runner('help', 'm1', flag='the keeper: other work\n')
        self.assertEqual((code, ran, len(said)), (None, [], 17), said)                      # 1000 seconds, a line a minute
        self.assertEqual(set(said), {'test-help.py waits: this PC is kept quiet: quiet.flag lies in its lock folder, and says: the keeper: other work'})
        code, ran, said = self.runner('help', 'm1', flag='the keeper: other work\n', ends=150)
        self.assertEqual((code, ran, len(said), said[-1]), (0, [('help', 150), ('bench-m1', 250)], 4, '2 of 2 sets well, 6 min.'), said)
        code, ran, said = self.runner('--no-wait', 'help', 'm1', flag='the keeper\n')
        self.assertEqual((code, ran), (3, []))
        self.assertIn('test-help.py was not started: this PC is kept quiet', said[0])
        self.assertEqual(said[1], '0 of 2 sets well, 2 NOT STARTED (help, bench-m1), 0 min.')
        self.flag.unlink()
        # One that comes while a set runs ends nothing, and keeps the next one back.
        code, ran, said = self.runner('help', 'm1', flag='the keeper\n', begins=50, ends=300)
        self.assertEqual((code, ran), (0, [('help', 0), ('bench-m1', 300)]), said)
        self.assertEqual(self.runner('--no-wait', 'help', 'm1', flag='the keeper\n', begins=50)[:2], (3, [('help', 0)]))
        self.flag.unlink()

    def test_the_run_with_a_program_writes_nothing_among_shots(self):
        one, seen = self.rig()
        before, root, self.root = seen(), self.root, one                        # `runner` names this folder as TEMP
        try:
            self.assertRaisesRegex(ValueError, 'lies in the capture folder', self.runner, 'help')
        finally:
            self.root = root
        self.assertEqual(seen(), before)

    def test_the_run_with_a_program_starts_no_set_without_room(self):
        code, ran, said = self.runner('help', room=lambda: 11.9)
        self.assertEqual((code, ran), (None, []))
        self.assertIn('test-help.py waits: 11.9 GB of memory are free and 11.9 can still be promised to programs, and a set wants 12 of both', said)
        self.assertEqual(self.runner('--no-wait', 'help', room=lambda: 11.9)[:2], (3, []))
        self.assertEqual(self.runner('help', room=lambda: 12.)[:2], (0, [('help', 0)]))
        for free, room in ((60., 11.), (11., 60.)):                             # both must be there
            code, ran, said = self.runner('--no-wait', 'help', free=lambda: free, room=lambda: room)
            self.assertEqual((code, ran), (3, []))
            self.assertIn(f'{free:.1f} GB of memory are free and {room:.1f} can still be promised', said[0])
        # One that runs is not stopped; the next one looks again.
        falls = iter([60., 60.])
        code, ran, said = self.runner('--no-wait', 'help', 'm1', 'p1', room=lambda: next(falls, 5.))
        self.assertEqual((code, ran, said[-1]), (3, [('help', 0)], '1 of 3 sets well, 2 NOT STARTED (bench-m1, bench-p1), 2 min.'), said)

    def test_the_run_with_a_program_takes_down_the_sign_of_a_dead_job(self):
        (self.locks / 'whole').mkdir()
        ticket = pace.take(self.locks / 'whole', 'a', 'a job', '{"room": 1, "free": 1, "after": 0}\n')
        pace._raise(self.flag, pace._sign(ticket))
        ticket.unlink()
        code, ran, said = self.runner('--no-wait', 'help')
        self.assertEqual((code, ran, self.flag.exists()), (0, [('help', 0)], False), said)

    def test_the_script_names_a_stack_by_its_label(self):
        """A placement lay in a folder called as the stack's label: so the label itself came out as "the folder above the placement"."""
        placed, others = self.root / 'maps' / 'beetle' / 'map.txt', self.root / 'Another' / 'sh'
        placed.parent.mkdir(parents=True)
        placed.write_text('a map')
        said, code = self.fill('--dry', more={'beetle': {'path': str(self.shots), 'map': str(placed)}, 'another': {'path': str(others)}})
        self.assertEqual(code, 0, said)
        self.assertRegex(said, r'(?m)^beetle: how many planes nobody wrote down')
        self.assertNotIn('the folder above', said)
        said, code = self.fill('--dry', '--set', f'STREHL_GPU_FOLD={placed} in Another, not {others}', more={'beetle': {'path': str(self.shots), 'map': str(placed)}, 'another': {'path': str(others)}})
        self.assertNotEqual(code, 0)
        self.assertIn('<the placement of beetle> in another, not <the shots of another>', said)

    def test_the_script_counts_the_planes_of_a_kept_window(self):
        """Where its shots lie the window says, or the notes of its store. Where nobody does its planes are counted all the same."""
        import hashlib
        script, its = HERE.parent / 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py', hashlib.sha256(self.program.read_bytes()).hexdigest()
        rows = [{'event': 'plane', 'data': {'response': {'files': [{'plane': k}]}}} for k in range(5)]
        (self.shots / 'events.jsonl').write_text(''.join(json.dumps(r) + '\n' for r in rows))
        w = self.wait_for(lambda: self.window(40))[1]
        self.assertEqual((w.stack, len(w.numbers), bench.window(w.folder, turn=0).stack), (self.shots, 2, self.shots))

        def fill(*words):
            p = self.child(f'import runpy\nsys.argv = [{str(script)!r}, *sys.argv[1:]]\nrunpy.run_path({str(script)!r}, run_name="__main__")', '--window', w.folder,
                           '--store', self.root / 'keeper', '--program', self.program, *words)
            p.wait(LONG)
            p.reader.join(5)
            return ''.join(p.said), p.returncode
        for old in (False, True):                                               # one of an older bench says nothing itself
            with self.subTest(old=old):
                if old:
                    (w.folder / 'fill.json').write_text('{"refused": [], "warnings": []}')
                said, code = fill('--dry')
                self.assertEqual(code, 0, said)
                self.assertRegex(said, r'(?m)^that-stack: 5 planes\. ')
                self.assertRegex(said, r'The window at \d+, \d+, 16 wide, takes about 0 GB')
                self.assertNotIn('not at hand', said)
                self.assertNotIn(str(self.shots), said)
        moved = self.shots.with_name('moved')
        self.shots.rename(moved)
        for note in (True, False):
            with self.subTest('the shots are gone', note=note):
                if not note:
                    shutil.rmtree(self.store / 'asked')
                said, code = fill('--dry', '--label', 'beetle', '--at', 400, 400, '--size', 100000)
                self.assertEqual(code, 0, said)
                self.assertRegex(said, r'(?m)^beetle: 2 planes, nor whether some have a shorter exposure\. ')
                self.assertRegex(said, r'takes about 153 GB of the disk\. The .* are not at hand')
                said, code = fill('--sha256', its)
                self.assertEqual((code, 'where the shots of that window lie nobody wrote down, or they are not there now' in said, len(self.stacks())), (1, True, 1), said)
        (moved / 'events.jsonl').unlink()
        moved.rename(self.shots)
        self.assertRegex(self.fill('--dry')[0], 'takes up to 0 GB of the disk, if each of the 2 .* there is a plane of its own')

    def test_the_script_masks_a_name_that_is_written_by_numbers(self):
        """A program that writes JSON says `ä` as a backslash, a `u` and four digits; Python and Rust have ways of their own."""
        import hashlib
        names = 'K\u00e4fer 7', '\u00dcbergr\u00f6\u00dfe', '\u7532\u866b \U0001fab2'
        shots, other = self.root / names[1] / names[0], self.root / names[2]
        shutil.copytree(self.shots, shots)
        bad = self.root / 'strehl-bad.py'
        bad.write_text('import json, sys, pathlib\nf = pathlib.Path(sys.argv[2])\nrust = lambda t: "".join(c if c < "\\x7f" else "\\\\u{%x}" % ord(c) for c in t)\n'
                       f'for t in (str(f), f.name, f.parent.name, {ascii(names[2])}):\n'
                       '    for t in (t, t.upper()):\n        print("line", json.dumps(t), json.dumps(json.dumps(t)), json.dumps(t).upper(), ascii(t), rust(t))\n'
                       'print("caf\\\\u00e9 stays")\nsys.exit(4)\n', 'utf-8')
        program = bad.with_suffix('.cmd' if os.name == 'nt' else '')
        program.write_text(self.program.read_text().replace('engine.py', bad.name))
        program.chmod(0o755)
        said, code = self.fill('--sha256', hashlib.sha256(program.read_bytes()).hexdigest(), program=program, shots=shots, more={'third': [str(other)]}, PYTHONUTF8='1')
        self.assertNotEqual(code, 0)
        self.assertGreaterEqual(said.count('line '), 8, said)
        self.assertIn('caf\\u00e9 stays', said)
        for name in names:                                                      # and one that the script itself says, with nothing started
            dry, code = self.fill('--dry', '--set', f'STREHL_GPU_FOLD={json.dumps(name)}', shots=shots, more={'third': [str(other)]}, PYTHONUTF8='1')
            self.assertNotEqual(code, 0)
            self.assertIn('STREHL_GPU_FOLD does not take', dry)
            said += dry
        plain = re.sub(r'\\+(?:u\{?|U|x)([0-9a-fA-F]{2,8})\}?', lambda m: chr(int(m[1], 16)) if int(m[1], 16) < 0x110000 else m[0], said).lower()
        for part in ('fer 7', 'k\u00e4', 'bergr', '\u7532', '\u866b', '\U0001fab2', '\ud83e'):
            self.assertNotIn(part, plain, said)

    def test_a_job_that_is_attended(self):
        attend = sys.modules['bench.attend'].attend
        out = io.StringIO()
        with contextlib.redirect_stderr(out):
            self.assertEqual(attend(self.window).folder.parent, self.store)
        self.assertEqual([(t['how'], t['back_seconds']) for t in attend.last], [('well', 0)])
        self.assertIn('a window at 8, 8: it ended well', out.getvalue())
        with contextlib.redirect_stdout(out):
            attend(self.window)                                                 # it is kept now
        self.assertEqual(attend.last, [])
        self.assertIn('no whole stack was read', out.getvalue())
        ran = len(self.stacks())
        for p in self.locks.glob('measured/*'):                                 # so little that it could always begin
            p.unlink()
        for locks in (str(self.locks), ''):                                     # with a lock folder and without
            for name, room in (('room', 20.), ('spare', 38.)) if locks else (('spare', 38.),):
                with self.subTest(name, locks=locks), mock.patch.dict(os.environ, BENCH_LOCKS=locks), mock.patch.object(pace, 'room', lambda: (room, 200.)), \
                        contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), self.assertRaisesRegex(
                            pace.TooLate, 'did not come free.*(37|49) are needed.*Nothing was started'):
                    pace._forget()
                    attend(lambda: self.window(56), hours=2 / 3600)
                self.assertEqual((len(self.stacks()), self.left()), (ran, ['queue', 'slots.txt']))
        self.assertEqual(pace._guests, [])
        for wrong, what in ((lambda: attend(3), TypeError), (lambda: attend(self.window, 0), ValueError), (lambda: attend(self.window, float('nan')), ValueError), (lambda: attend(self.window, beside=('lean', '')), TypeError), (lambda: attend(self.window, trace=self.shots / 'x'), ValueError),
                            (lambda: attend(lambda: attend(self.window)), RuntimeError)):
            with self.assertRaises(what):
                wrong()

    def test_without_a_lock_folder_it_looks_on_too(self):
        os.environ['BENCH_LOCKS'] = ''
        with mock.patch.object(pace, 'WATCH_S', 5), mock.patch.object(pace, 'room', lambda: (38., 200.)):
            said, got = self.wait_for(self.window)
            self.assertIsNotNone(got, said)
            self.assertIn('It looks on, and starts if nothing else takes much', said)
        pace._forget()
        with mock.patch.object(pace, 'room', lambda: (36., 200.)), mock.patch.object(pace.time, 'sleep', side_effect=AssertionError('it waits')), \
                contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()), self.assertRaisesRegex(MemoryError, '36 GB can still.*Nothing was started'):
            self.window(24, switches={'STREHL_GPU_FOLD': 'off'})

    def test_a_small_job_that_ends_does_not_make_the_whole_one_wait(self):
        """Fold after fold of others took 6 GB and gave them back. Those end when the sign goes up."""
        n = [0]

        def gives(_):
            n[0] += 1
            return 6. * (n[0] // 4 % 2), 0.
        with mock.patch.object(pace, '_gives', gives), mock.patch.object(pace, 'room', lambda: (38. - 6. * (n[0] // 4 % 2), 200.)), \
                mock.patch.object(pace, 'WATCH_S', 4):
            said, got = self.wait_for(self.window)
        self.assertIsNotNone(got, said)

    def test_its_own_memory_is_no_other_program(self):
        """What the engine takes itself lowers what this PC can promise, and is not somebody who came back."""
        at, came = [0.], [0.]
        its = lambda: 30. * min(1, max(0, at[0] - 1) / 2)                       # 30 GB within two seconds, after one

        def grows():
            at[0] += .02                                                        # it goes on while it is asked
            return types.SimpleNamespace(private=its() * 2 ** 30, rss=0, peak_pagefile=0, peak_wset=0)
        with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'room', lambda: (200. - its() - came[0], 200.)), \
                mock.patch.object(pace, '_whole', [threading.get_ident()]), contextlib.redirect_stdout(io.StringIO()):
            w = sys.modules['bench.attend'].Watch('a job', print)
            with w:
                for k in range(16):
                    came[0] = 4. * (k > 9)                                      # and then somebody did
                    self.assertEqual(w([types.SimpleNamespace(memory_info=grows)]), '')
                    at[0] += .46
                    if k == 9:
                        self.assertEqual((w.least, w.back), (170., 0.))
        self.assertAlmostEqual(w.back, 3.1, delta=.1)                             # six looks

    def test_the_small_jobs_of_the_bench_are_no_burst(self):
        """They end before a whole one starts. Theirs is counted as if it were free."""
        cost = whole.foretell(self.shots)
        s, at = pace.Steady(cost), [0.]
        with mock.patch.object(pace.time, 'monotonic', lambda: at[0]), mock.patch.object(pace, 'WATCH_S', 300):
            for k in range(320):
                at[0] += 1
                holds = 6. * (k // 20 % 2)
                with mock.patch.object(pace, 'room', lambda: (38. - holds, 200.)):
                    s.look(holds)
            self.assertEqual(s.asks()[0], 37.)

    def test_no_test_takes_the_name_that_a_real_job_waits_for(self):
        """Only a stack of 1 GB is a whole job. So each set that lowers that line, or takes such a turn itself, needs a name of its own."""
        its = re.search(r"(?m)^ONE = r'(.+?)'", (HERE / 'bench/pace.py').read_text('utf-8'))[1]
        self.assertNotEqual(pace.ONE, its)
        sets = {f.name: f.read_text('utf-8') for f in HERE.glob('test-*.py')}
        makes = {name for name, text in sets.items() if re.search(r'\bHEAVY\b|\b(?:render|pace)\.whole\(', text)}
        self.assertGreaterEqual(makes, {'test-bench-whole.py', 'test-bench-guards.py'})
        self.assertEqual([name for name in sorted(makes) if not re.search(r"pace\.ONE = |pace, 'ONE'", sets[name])], [])
        self.assertEqual([name for name, text in sets.items() if its.split(chr(92))[-1] in text], [])

    def test_what_the_running_jobs_give_back_is_what_they_hold(self):
        """Not a guess for each: a light one gives nothing, and would bring the sign up again and again."""
        holds = self.child('import subprocess\nwith pace.held("small", need=0):\n    b = subprocess.Popen([sys.executable, "-c", "x = bytearray(300 << 20); print(1, flush=True); input()"], '
                           'stdin=subprocess.PIPE, stdout=subprocess.PIPE)\n    b.stdout.readline(); print("big", flush=True); time.sleep(60)')
        self.until(lambda: any('big' in line for line in holds.said))
        for gb in pace._gives(self.locks):
            self.assertTrue(.28 < gb < .6, gb)
        (self.locks / 'gpu2.lock').mkdir()
        (self.locks / 'gpu2.lock/owner.txt').write_text((self.locks / 'gpu.lock/owner.txt').read_text())       # it holds two
        (self.locks / 'gpu3.lock').mkdir()
        (self.locks / 'gpu3.lock/owner.txt').write_text('made by hand')
        self.assertLess(pace._gives(self.locks)[0], .58)
        self.assertEqual(self.times(self.on_a_clock(self.window, 60, lambda t: 30.)[2]), (0, 0))

    def test_a_margin_that_the_caller_sets(self):
        with mock.patch.dict(os.environ, BENCH_SPARE_GB='12'):
            self.assertEqual(whole.foretell(self.shots)[4:6], (46., 27.))
            os.environ['BENCH_NEED_GB'] = '20'
            self.assertEqual(whole.foretell(self.shots)[4:6], (20., 20.))
            del os.environ['BENCH_NEED_GB']
            for said in ('-1', 'much', 'nan', 'inf'):
                os.environ['BENCH_SPARE_GB'] = said
                with self.assertRaisesRegex(ValueError, 'BENCH_SPARE_GB'):
                    whole.foretell(self.shots)
        self.assertEqual(whole.foretell(self.shots)[4:6], (49., 27.))

    def test_one_that_asks_too_much_keeps_none_of_its_kind_back(self):
        big = self.child('pace.room = lambda: (30., 200.)\n' + WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks))
        with mock.patch.dict(os.environ, BENCH_NEED_GB='17 anyway'), mock.patch.object(pace, 'room', lambda: (30., 200.)):
            said, got = self.wait_for(lambda: self.window(24))
        self.assertIsNotNone(got, said)
        self.assertIsNone(big.poll())

    def test_three_that_wait_for_a_lock_do_not_hand_the_sign_round(self):
        """A lock made by hand never comes free. Each gives up in its turn, and then small jobs go for the time that is said."""
        lock = self.locks / 'gpu3.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('made by hand')
        for k in range(3):
            self.child('pace.SETTLE_S, pace.BACK_S = 4, 5\n' + WINDOW, self.shots, 8 + 16 * k)
        self.until(lambda: len(pace.wholes(self.locks)) == 3 and self.flag.exists())
        stream = self.child(EAGER + 'while True: small("small", .1)')
        file = self.engine / 'small.txt'

        def phases():
            """Three times small jobs with a time without between them; and the one in the middle was as long as is said, but for a second."""
            starts, runs = [float(t) for t in file.read_text().split()] if file.exists() else [], [[]]
            for t in starts:
                if runs[-1] and t - runs[-1][-1] > 2:
                    runs.append([])
                runs[-1].append(t)
            return len(runs) > 2 and any(run[-1] - run[0] > 3.5 for run in runs[1:-1])
        self.until(phases)
        self.assertEqual(self.stacks(), [])
        self.assertIsNone(stream.poll())

    def test_who_leaves_without_having_run_hands_no_sign_on(self):
        """Another has made the window, or somebody pressed Ctrl+C. Each would begin a new wait with the sign of the one before."""
        lock = self.locks / 'gpu3.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('made by hand')
        kids = []
        for k in (1, 2, 3):                                                     # in turn: within one second the number of the program decides
            kids.append(self.child(f'def ready():\n    if (engine / "go-{k}").exists():\n        print("leaves", time.time(), flush=True)\n        return True\n'
                                   'pace.NEAR = 3\nwith pace.whole("a", whole.foretell(sys.argv[1]), ready=ready): pass', self.shots))
            self.until(lambda: len(pace.wholes(self.locks)) == k)
            time.sleep(1.1)
        for k in (1, 2):
            its = self.until(lambda: pace._read(self.flag))
            (self.engine / f'go-{k}').write_text('')
            self.until(lambda: pace._read(self.flag) not in (None, '', its))    # the sign of the next
            self.done(kids[k - 1])
            left = float(next(line for line in kids[k - 1].said if 'leaves' in line).split()[1])
            self.assertGreater(self.flag.stat().st_mtime - left, 1.9)           # three looks, a second apart, came in between

    def test_the_pause_outlives_the_job_that_gave_up(self):
        lock = self.locks / 'gpu3.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('made by hand')
        text = 'pace.SETTLE_S, pace.BACK_S = 3, 60\n' + WINDOW
        first = self.child(text, self.shots, 8)
        self.until(self.flag.exists)
        self.child(text, self.shots, 24)
        self.until(lambda: len(pace.wholes(self.locks)) == 2 and not self.flag.exists())
        first.kill()
        first.wait()
        self.assertFalse(self.stands(8))
        self.assertIn('Small jobs go before any whole one for', ' '.join(H.queue().split()))
        self.assertTrue(self.small())

    def test_an_older_one_in_reach_now_and_then_keeps_none_back(self):
        swing = LOOKS + 'pace.NEAR = 5\npace.room = lambda: (60. if looks[0] // 3 % 2 else 40., 200.)\n' + WINDOW
        older = self.child(swing, self.shots, 8, BENCH_NEED_GB='50')
        self.until(lambda: pace.wholes(self.locks))
        self.done(self.child(swing, self.shots, 24, BENCH_NEED_GB='20 anyway'))
        self.assertIsNone(older.poll())

    def test_a_sign_whose_job_is_over_comes_down(self):
        """Its program lives, and could not take it down."""
        (self.locks / 'whole').mkdir()
        ticket = pace.take(self.locks / 'whole', 'a', 'a job', '{"room": 1, "free": 1, "after": 0}\n')
        pace._raise(self.flag, pace._sign(ticket))
        said = []
        pace.sweep(self.locks, said.append)
        self.assertEqual((self.flag.exists(), said), (True, []))
        ticket.unlink()
        pace.sweep(self.locks, said.append)
        self.assertFalse(self.flag.exists())
        self.assertIn('its job is over', said[0])
        self.flag.write_text('ticket of the keeper\nticket 1.txt\n')
        pace.sweep(self.locks, said.append)
        self.assertTrue(self.flag.exists())

    @unittest.skipUnless(os.name == 'nt', 'taskkill')
    def test_a_window_ended_with_all_that_it_started(self):
        (self.engine / 'slow').write_text('600')
        w = self.child(WINDOW, self.shots, 8)
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(w.pid)], capture_output=True)
        self.until(lambda: self.left() == ['queue', 'slots.txt'])

    def test_a_window_ended_by_force_with_nobody_there_to_clear_up(self):
        """A lane on an older bench, a script and the keeper take nothing away: the watcher outside does it."""
        (self.engine / 'slow').write_text('600')
        w = self.child(WINDOW, self.shots, 8)
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        self.assertEqual(len(self.left()), 10)   # three locks, each with its note, the ticket, the sign, `queue` and `slots.txt`
        w.kill()
        self.until(lambda: self.left() == ['queue', 'slots.txt'])

    def lives_here(self):
        """The numbers of the programs that were started with a path in this test's folder, but for this one and what it started itself."""
        out, kids = [], {os.getpid(), *(p.pid for p in self.kids)}
        for p in psutil.process_iter(['cmdline']):
            if p.pid not in kids and str(self.root).lower() in ' '.join(p.info['cmdline'] or ()).lower():
                out.append(p.pid)
        return out

    @unittest.skipUnless(os.name == 'nt', 'elsewhere nothing ends an engine when the bench is killed')
    def test_a_bench_that_is_killed_leaves_no_engine(self):
        """The program of a test lay on a PC for a day: the bench had been killed when it had made its engine, and had not let it go yet. The
        bench is killed in that very moment here, and while the engine runs; as a fill, and by `Started` alone."""
        (self.engine / 'hold').write_text('')
        # Python wraps what Windows gave for a new program in this, before anybody else hears of it.
        stop = 'import subprocess\nreal = subprocess.Handle\ndef stay(its):\n    if "--keep-window" in str(sys._getframe(1).f_locals.get("args")):\n' \
               '        print("made", flush=True)\n        time.sleep(3600)\n    return real(its)\nsubprocess.Handle = stay\n'
        alone = f'import subprocess\nwith pace.Started([os.environ["BENCH_PROGRAM"], "stack", {str(self.shots)!r}, "--keep-window", "0,0,16,16,0"], stdout=subprocess.DEVNULL):\n    time.sleep(3600)\n'
        for what, text in (('a fill', WINDOW), ('alone', alone)):
            for when in ('when it was just made', 'while it runs'):
                with self.subTest(what, when=when):
                    for file in self.engine.glob('running-*'):
                        file.unlink()
                    p = self.child((stop if 'just' in when else '') + text, self.shots, 8, BENCH_LOCKS='')
                    self.until((lambda: any('made' in line for line in p.said)) if 'just' in when else (lambda: list(self.engine.glob('running-stack-*'))))
                    self.assertTrue(self.until(self.lives_here))
                    p.kill()
                    p.wait()
                    end, left = time.time() + 10, True
                    while left and time.time() < end:
                        left = self.lives_here()
                        time.sleep(.1)
                    for pid in left or ():                              # what this test itself has started
                        with contextlib.suppress(psutil.Error):
                            psutil.Process(pid).kill()
                    self.assertEqual(left, [])

    @unittest.skipIf(os.name != 'nt', 'elsewhere Python starts it itself')
    def test_whoever_listens_for_programs_hears_of_ours(self):
        """The guard of a stack listens so, while a recipe is laid. It lets this way of starting one through, and judges its words as ever."""
        p = self.child(f"""
from bench import withstack_make as make
heard = []
sys.addaudithook(lambda event, given: heard.append(given) if event == '_winapi.CreateProcess' else None)
def start(*words):
    with pace.Started([sys.executable, '-c', 'pass', *words]) as p:
        p.wait()
with make.guard({str(self.shots)!r}):
    start('a word')
print('heard', len(heard), 'a word' in heard[0][1], flush=True)
try:
    with make.guard({str(self.shots)!r}):
        start(os.path.join({str(self.shots)!r}, 'new.txt'))
except (PermissionError, make.Refused) as why:
    print('refused', why, flush=True)
""", self.shots, 8)
        p.wait(LONG)
        p.reader.join(5)
        self.assertRegex('\n'.join(p.said), '(?s)heard 1 True.*refused .*started a program that nobody named')

    def guarded(self, text):
        """What a program prints that takes these steps under the guard of a stack, `shots` being that stack."""
        p = self.child('import _winapi\nfrom bench import withstack_make as make\nshots = ' + repr(str(self.shots)) + """
def tries(what, do):
    try:
        with make.guard(shots):
            do()
        print(what, 'went through', flush=True)
    except (PermissionError, make.Refused) as why:
        print(what, 'refused', why, flush=True)
""" + textwrap.dedent(text), self.shots, 8)
        self.done(p)
        return ''.join(p.said)

    @unittest.skipIf(os.name != 'nt', 'elsewhere Python starts it itself')
    def test_the_call_that_makes_a_program_lies_ready_for_nobody(self):
        """`_job` gives its calls of Windows to whoever asks. The one that makes a program is not among them: another file has to ask Windows
        for it, and that is heard."""
        said = self.guarded("""
api, job = pace._job()
tries('ours', lambda: pace.Started([sys.executable, '-c', 'pass']).__exit__())
tries('by hand', lambda: api.CreateProcessW)
print('lies ready', 'CreateProcessW' in vars(api), flush=True)
""")
        self.assertRegex(said, '(?s)ours went through.*by hand refused .*asked Windows for CreateProcessW')
        self.assertIn('lies ready False', said)

    @unittest.skipIf(os.name != 'nt', 'elsewhere Python starts it itself')
    def test_a_program_that_is_made_by_hand_is_stopped_beside_a_stack(self):
        """Python's own call, without `subprocess`: of its words only a stray sign is told, so it is stopped whatever they are. The two that tell
        them go on."""
        new = self.shots / 'by-hand.txt'
        said = self.guarded("""
def by_hand(line):
    made = _winapi.CreateProcess(None, line, None, None, False, 0, None, None, None)
    _winapi.WaitForSingleObject(made[0], 60000)
tries('with a word of the stack', lambda: by_hand('cmd /c echo x> "' + os.path.join(shots, 'by-hand.txt') + '"'))
tries('without', lambda: by_hand('cmd /c exit'))
tries('subprocess', lambda: subprocess.run(['cmd', '/c', 'exit']))
tries('pace', lambda: pace.Started(['cmd', '/c', 'exit']).__exit__())
""".replace('def by_hand', 'import subprocess\ndef by_hand'))
        for what in ('with a word of the stack', 'without'):
            self.assertRegex(said, f'(?m)^{what} refused .*started a program by a way that nobody takes here')
        for what in ('subprocess', 'pace'):
            self.assertIn(f'{what} went through', said)
        self.assertFalse(new.exists())

    def test_the_watcher_ends_nothing_of_a_program_that_ended_by_itself(self):
        """Somebody opens a window, starts a viewer that is to stay, and is done."""
        w = self.child(WINDOW + "\nimport subprocess\np = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'], creationflags=0x8 | 0x200)\n"
                       "print('viewer', p.pid, flush=True)\ntime.sleep(3)", self.shots, 8)
        self.until(lambda: any('viewer' in line for line in w.said))
        viewer = pace.psutil.Process(int(next(line for line in w.said if 'viewer' in line).split()[1]))
        w.wait(LONG)
        time.sleep(4)
        lives = viewer.is_running()
        if lives:
            viewer.kill()
        self.assertTrue(lives)

    def test_only_a_whole_ticket_is_one(self):
        """A lane may be called `whole`, and somebody may lay anything there by hand."""
        with mock.patch.dict(os.environ, BENCH_LANE='whole'), pace.held('suite', need=0):
            self.assertEqual(pace.wholes(self.locks), [])
        (self.locks / 'whole').mkdir(exist_ok=True)
        for text in ('whole suite', 'whole suite\n{"room": 1, "free": 1, "after": 0}\n', f'a\n{pace.born()}\nwhole\n', f'a\n{pace.born()}\n[]\n'):
            (self.locks / 'whole/20000101T000000Z-hand-1.txt').write_text(text)
            self.assertEqual((pace.wholes(self.locks), pace._next(self.locks)), ([], None), text)
        self.assertIsNotNone(self.wait_for(self.window)[1])
        self.assertFalse(self.flag.exists())

    def test_the_sign_goes_to_nobody_who_has_left(self):
        """The one that waits leaves at the moment when the one that runs hands its sign on: whoever comes second finds it done."""
        (self.locks / 'whole').mkdir()
        for left_first in (True, False):
            mine, other = (pace.take(self.locks / 'whole', who, 'a job', '{"room": 1, "free": 1, "after": 0}\n') for who in ('a', 'b'))
            sign, its = pace._sign(mine), pace._sign(other)
            pace._raise(self.flag, sign)

            def goes(ticket, sign):
                pace.away(ticket)
                pace._pass_on(self.locks, sign, print)
            for who in ((other, its), (mine, sign)) if left_first else ((mine, sign), (other, its)):
                goes(*who)
            self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_a_sign_that_nobody_can_read_at_that_moment_comes_down(self):
        real, blind = pace._read, [3]

        def read(file):
            if file == self.flag and blind[0]:
                blind[0] -= 1
                return ''
            return real(file)
        self.flag.write_text('mine')
        with mock.patch.object(pace, '_read', read):
            pace._pass_on(self.locks, 'mine', print)
        self.assertFalse(self.flag.exists())

    def test_what_comes_there_at_the_last_moment_is_put_back(self):
        """The keeper's sign over a dead one, and the lock of a living job where a dead one's was."""
        rename = Path.rename
        lock = self.locks / 'gpu.lock'
        lock.mkdir()
        for what, inside in ((self.flag, ''), (lock, 'owner.txt')):
            file = what / inside if inside else what
            file.write_text('dead')

            def late(at, to):
                if at == what and file.read_text() == 'dead':
                    file.write_text('living')
                return rename(at, to)
            with mock.patch.object(Path, 'rename', late):
                self.assertFalse(pace._take_away(what, 'dead', inside))
            self.assertEqual(file.read_text(), 'living')
            self.assertEqual([p.name for p in self.locks.glob('.*')], [])

    def test_an_error_while_it_takes_the_locks(self):
        real = pace.enter

        def enter(root, who, what, only=None):
            if only and only.name == 'gpu3.lock':
                raise KeyboardInterrupt
            return real(root, who, what, only)
        with mock.patch.object(pace, 'enter', enter):
            self.assertIsNone(self.wait_for(self.window)[1])
        self.assertEqual((self.left(), pace._mine, pace._whole), (['queue', 'slots.txt'], [], []))

    def test_one_that_hangs_while_it_sweeps_ends_nobody(self):
        self.flag.write_text(f'dead\n{self.buried()}{pace.ENDS}\n')
        (self.locks / 'whole').mkdir()
        out = io.StringIO()
        real = pace.closed.alone
        with mock.patch.object(pace.closed, 'alone', lambda file, seconds: real(file, .2)), contextlib.redirect_stdout(out):
            with pace.closed.alone(self.locks / 'whole/.sweep', 1):
                pace.sweep(self.locks, print)
                self.assertTrue(self.flag.exists())
            pace.sweep(self.locks, print)
        self.assertFalse(self.flag.exists())

    def test_a_number_that_was_given_out_before_keeps_no_sign_up(self):
        """A living program names its parent by a number, and Windows gave that number out again: to a job of ours, which is dead now. The older one
        is no child of it. A sign with a birth of 1970 made all of them its children, and a test failed by that once in about 800 times."""
        text = 'import subprocess, sys\np = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"], stdout=subprocess.DEVNULL)\nprint(p.pid)'
        first = subprocess.Popen([sys.executable, '-c', text], stdout=subprocess.PIPE, text=True)
        older = pace.psutil.Process(int(first.communicate()[0]))
        try:
            for birth, stands in ((older.create_time() - 5, True), (older.create_time() + 5, False)):       # its child, and a stranger from before it
                self.flag.write_text(f'dead\nborn {first.pid} {birth!r}\n{pace.ENDS}\n')
                with contextlib.redirect_stdout(io.StringIO()):
                    pace.sweep(self.locks, print)
                self.assertEqual(self.flag.exists(), stands)
        finally:
            older.kill()

    def test_a_number_given_out_twice_holds_a_sign_no_longer_than_its_program(self):
        """A job of ours is dead, a stranger got its number, started a program and ended too. Nothing in Windows tells that program from one of ours, so
        the sign stands: until that program ends, or until the watcher of the dead job comes, which does not ask for its children again."""
        text = 'import subprocess, sys\np = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(600)"], stdout=subprocess.DEVNULL)\nprint(p.pid)'

        def look():
            with contextlib.redirect_stdout(io.StringIO()):
                pace.sweep(self.locks, print)
            return self.flag.exists()
        for how in ('it ends', 'the watcher comes'):
            stranger = subprocess.Popen([sys.executable, '-c', text], stdout=subprocess.PIPE, text=True)
            its = pace.psutil.Process(int(stranger.communicate()[0]))
            with self.subTest(how):
                try:
                    ours = its.create_time() - 3600                             # the job that had the number before the stranger
                    self.flag.write_text(f'dead\nborn {stranger.pid} {ours!r}\n{pace.ENDS}\n')
                    self.assertEqual((look(), look()), (True, True))
                    if how == 'it ends':
                        its.kill()
                        its.wait()
                        self.assertFalse(look())
                    else:
                        render._drop(stranger.pid, ours)
                        self.assertEqual((self.flag.exists(), its.is_running()), (False, True))
                finally:
                    with contextlib.suppress(pace.psutil.NoSuchProcess):
                        its.kill()

    def test_a_program_runs_and_ends_where_no_thread_can_be_started(self):
        """The one that watches it is no reason to leave it alone: it ran on, and nobody ended it."""
        real = threading.Thread.start
        for error in (RuntimeError("can't start new thread"), MemoryError()):
            def start(its):
                if getattr(its, '_target', None).__name__ == '_watch':
                    raise error
                real(its)
            with self.subTest(error=error), mock.patch.object(threading.Thread, 'start', start):
                its = pace.Started([sys.executable, '-c', 'import time; time.sleep(600)'])
                try:
                    with its as program:
                        self.assertIsNone(program.poll())
                    self.assertIsNotNone(program.poll())
                finally:
                    its.program.kill()

    def buried(self):
        """The line that a program wrote of itself which has ended, with its true birth."""
        p = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(600)'])
        line = f'born {p.pid} {pace.psutil.Process(p.pid).create_time()!r}\n'
        p.kill()
        p.wait()
        return line

    def dead(self):
        p = subprocess.Popen([sys.executable, '-c', ''])
        p.wait()
        return p.pid

    def test_a_fill_that_hangs_is_ended_and_leaves_no_half_window(self):
        (self.engine / 'slow').write_text('600')
        other = self.store / f'other.part-{self.dead()}'                        # it was there before: not ours to judge
        other.mkdir()

        def half():
            self.until(lambda: list(self.engine.glob('running-stack-*')))
            (self.store / f'key.part-{self.dead()}').mkdir()
            (self.store / f'key.part-{os.getpid()}').mkdir()                    # and one whose engine lives
            pace.LIMIT_S = 0
        t = threading.Thread(target=half)
        t.start()
        with mock.patch.object(pace, 'LIMIT_S', LONG), self.assertRaisesRegex(RuntimeError, 'it took longer than'):
            self.wait_for(self.window)
        t.join()
        self.assertEqual(sorted(p.name for p in self.store.glob('*.part-*')), [f'key.part-{os.getpid()}', other.name])
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_a_lock_is_not_taken_over_while_something_that_it_started_lives(self):
        parent = subprocess.Popen([sys.executable, '-c', 'import subprocess, sys, time\nsys.path.insert(0, sys.argv[1])\nfrom bench import '
                                   'pace\nprint(pace.born(), flush=True)\np = subprocess.Popen([sys.executable, "-c", "import time; '
                                   'time.sleep(60)"])\nprint(p.pid, flush=True)\ntime.sleep(60)', str(HERE)], stdout=subprocess.PIPE, text=True)
        born, child = parent.stdout.readline(), int(parent.stdout.readline())
        lock = self.locks / 'gpu.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'a job\n{born}{pace.ENDS}\n')
        parent.kill()
        parent.wait()
        parent.stdout.close()
        with contextlib.redirect_stdout(io.StringIO()):
            pace.sweep(self.locks, print)
            self.assertTrue(lock.exists())
            pace.psutil.Process(child).kill()
            self.until(lambda: not pace.psutil.pid_exists(child))
            pace.sweep(self.locks, print)
        self.assertFalse(lock.exists())

    def test_the_watcher_of_the_renderer_takes_the_sign_down(self):
        self.flag.write_text('raised by a whole job\nborn 7 17.5\n')
        render._drop(8, 17.5)
        self.assertTrue(self.flag.exists())
        render._drop(7, 17.5)
        self.assertFalse(self.flag.exists())

    def test_a_fill_ends_before_the_pc_runs_short(self):
        (self.engine / 'slow').write_text('600')
        reading = lambda: list(self.engine.glob('running-stack-*'))

        def free():
            return 5. if reading() else 64.
        with mock.patch.object(pace, 'available', free), self.assertRaisesRegex(RuntimeError, 'under 10 GB of memory were free'):
            self.wait_for(self.window)
        self.assertEqual([p.name for p in self.store.glob('fill-*')], [])
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_a_disk_that_is_full_stops_nobody(self):
        with mock.patch.object(bench.shutil, 'disk_usage', lambda *_: types.SimpleNamespace(free=2e9)), \
                mock.patch.object(pace, 'take', side_effect=AssertionError('it waits')), self.assertRaisesRegex(OSError, 'too little room'):
            self.wait_for(self.window, 5)

    def test_what_is_foretold(self):
        def journal(*tiers):
            rows = [{'event': 'capture_buffered', 'data': {'tier': t, 'response': {'files': [{'plane': k // 2, 'name': 'n'}]}}}
                    for k, t in enumerate(tiers)]
            (self.shots / 'events.jsonl').write_text('\n'.join(map(json.dumps, rows)) + '\n{"event": "files", "da')
            return whole.foretell(self.shots, {})
        self.assertEqual(journal('base', 'highlight', 'base')[:4], (2, True, False, 34.))
        self.assertEqual(journal('base', 'base', None, None)[:4], (2, False, False, 24.))
        for said in ({'STREHL_PYRAMID_PITS': 'two-reads'}, {'merge': {'pits': 'two-reads'}}):
            self.assertEqual(whole.foretell(self.shots, said).private, 30.)
        self.assertFalse(whole.foretell(self.shots, {'STREHL_PYRAMID_PITS': 'off', 'merge': {'pits': 'off'}}).twice)
        self.assertIn('2 planes, every shot twice. That took up to 30 GB of memory', whole.words(whole.foretell(self.shots, {'pits': 'two-reads'})))
        (self.shots / 'events.jsonl').unlink()
        self.assertEqual(whole.foretell(self.shots)[:4], (None, None, False, 34.))      # not known: the larger
        # Twelve windows that lay on this PC: size, planes, GB. Foretold a little too large, never too small.
        for size, planes, gb in ((2000, 182, 21.6), (1600, 181, 17.0), (800, 182, 9.8), (800, 131, 6.5)):
            self.assertTrue(-.25 < whole.window_gb(size, planes) - gb < 1.6, (size, planes, whole.window_gb(size, planes)))

    def test_who_waits_and_runs_now(self):
        (self.engine / 'hold').write_text('')
        runs = self.child(WINDOW, self.shots, 8, BENCH_LANE='one')
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        waits = self.child(WINDOW, self.shots, 24, BENCH_LANE='two')
        self.until(lambda: len(pace.wholes(self.locks)) == 2)
        files = self.left()
        page = ' '.join(H.queue().split())
        self.assertIn('NOW:', page)
        self.assertRegex(page, r'No small job starts: raised by a whole job of the bench: one a window at 8, 8')
        self.assertRegex(page, r'a whole job runs now: one a window at 8, 8\. It expects 34 GB and 1\.5 to 3 minutes, and starts with 27 GB free '
                               r'and 37 to be promised')
        lock = self.locks / 'gpu3.lock/owner.txt'                               # its locks may name two seconds
        lock.write_text(lock.read_text().replace('20', '19', 1))
        self.assertRegex(' '.join(H.queue().split()), 'a whole job runs now: one')
        lock.write_text(lock.read_text().replace('19', '20', 1))
        self.assertRegex(page, r'a whole job waits: two a window at 24, 8')
        self.assertIn('0 small jobs wait', page)
        self.assertEqual(self.left(), files)
        (self.engine / 'hold').unlink()
        self.done(runs, waits)
        del os.environ['BENCH_LOCKS']
        self.assertIn('NOW: BENCH_LOCKS is not set, so nobody can be listed here.', H.queue())


if __name__ == '__main__':
    unittest.main(verbosity=2)

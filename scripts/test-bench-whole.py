"""Jobs that have the program read a whole stack: one at a time on this PC, and never beside a small one.

Run: python scripts/test-bench-whole.py. No strehl, no graphics card, no capture and no real lock folder: a made-up engine
stands in, slowed, and each test has locks of its own. The lines (a) to (g), and what each must catch, were written before the
code: experiments/agent-toolbox-build/whole-jobs/README.md.
"""
import ast
import contextlib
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

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
TEMP = tempfile.TemporaryDirectory(prefix='bench-whole-', ignore_cleanup_errors=True)
for name in ('BENCH_LOCKS', 'BENCH_HOME', 'BENCH_LANE', 'BENCH_SHELF', 'BENCH_NEED_GB', 'BENCH_ROOM_GB', 'BENCH_FREE_GB', 'BENCH_SPARE_GB'):
    os.environ.pop(name, None)
os.environ['BENCH_STORE'] = TEMP.name
import bench                                                                                       # noqa: E402
from bench import pace, render, whole                                                              # noqa: E402
H = sys.modules['bench.help']

ENGINE = next(ast.literal_eval(n.value) for n in ast.parse((HERE / 'test-bench-guards.py').read_text('utf-8')).body
              if isinstance(n, ast.Assign) and getattr(n.targets[0], 'id', '') == 'ENGINE')
for was, now in (("'rect': [0, 0, n, n], 'grid': [2 * n, 2 * n]", "'rect': [place[0] // 2, place[1] // 2, n, n], 'grid': [400, 400]"),
                 ("'at': [0, 0], 'size'", "'at': json.loads((pathlib.Path(words[1]) / 'window.json').read_text())['rect'][:2], 'size'")):
    assert ENGINE.count(was) == 1
    ENGINE = ENGINE.replace(was, now)           # a picture of 800 pixels, so that there are places enough
# Before the made-up engine does its work it writes down who else runs, and holds a file for as long as it lives.
BESIDE = r'''
import atexit, os, pathlib, sys, time
import psutil
_here = pathlib.Path(__file__).resolve().parent
_alive = lambda: sorted(p.name for p in _here.glob('running-*') if psutil.pid_exists(int(p.name.split('-')[2])))
_mine = _here / ('running-%s-%d' % (sys.argv[1], os.getpid()))
_mine.write_text('')
atexit.register(lambda: _mine.unlink())
_began = time.time()
if sys.argv[1] == 'stack':
    time.sleep(.4)
    (_here / ('stack-%d.txt' % os.getpid())).write_text('%r %s' % (_began, ' '.join(n for n in _alive() if n != _mine.name)))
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
WINDOW = 'w = bench.window(sys.argv[1], at=(int(sys.argv[2]), 8), size=16, turn=0)\nprint("kept", w.folder.name)'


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

    def done(self, *kids, seconds=90):
        for p in kids:
            p.wait(seconds)
            p.reader.join(5)
            self.assertEqual(p.returncode, 0, ''.join(p.said))

    def until(self, f, seconds=45):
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

    def small(self, seconds=.05):
        """Whether a small job starts within so long, as an older bench would let it: it counts the tickets in `queue` alone."""
        def one():
            with pace.held('small', need=0):
                return True
        return self.wait_for(one, seconds)[1]

    def alone(self):
        for _, beside in self.stacks():
            self.assertEqual(beside, [])

    def wait_for(self, call, seconds):
        """What a call printed that is stopped after so long, and what it gave, or None."""
        out, began, sleep, got = io.StringIO(), time.time(), time.sleep, None
        pace._forget()

        def nap(s):
            if time.time() - began > seconds:
                raise KeyboardInterrupt
            sleep(min(s, .05))
        with mock.patch.object(pace.time, 'sleep', nap), contextlib.redirect_stdout(out), contextlib.redirect_stderr(out), \
                contextlib.suppress(KeyboardInterrupt):
            got = call()
        return out.getvalue(), got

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
        w = self.child('print("asks", time.time(), flush=True)\n' + WINDOW, self.shots, 8)
        self.until(self.flag.exists)
        up = self.flag.stat().st_mtime
        began = self.until(self.stacks)[0][0]
        self.done(w)
        over = time.time()
        self.assertLess(began - up, long + 3.5)                                 # the looks are a second apart
        starts = lambda: [float(t) for t in (self.engine / 'small.txt').read_text().split()]
        self.until(lambda: max(starts()) > over - 1)                            # and they go on after it
        kept = [t for t in starts() if up + .3 < t < began + 1.5]
        self.assertEqual(kept, [], (up, began))
        stop.touch()
        self.done(*stream)
        self.alone()
        self.assertEqual(self.left(), ['queue', 'slots.txt'])

    def test_c_none_starts_between_two_whole_jobs(self):
        (self.engine / 'slow').write_text('1')
        first = self.child(WINDOW, self.shots, 8)
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        second = self.child(WINDOW, self.shots, 24)
        self.until(lambda: len(pace.wholes(self.locks)) == 2)
        small, gaps = self.child(EAGER + 'small("small", .1)'), 0
        while len(self.stacks()) < 2:                                           # the sign goes from one to the other
            gaps += not self.flag.exists()
            time.sleep(.005)
        self.done(first, second, small)
        self.assertLessEqual(gaps, 1)                                           # one look may fall into the stroke that writes it over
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
        dead.append(self.until(reader, 90))
        dead[1].kill()
        waits = [p for p in kids if p not in dead and p.poll() is None]
        dead += waits[:1] + waits[-3:]
        for p in dead[2:]:
            p.kill()
        self.assertEqual(len(set(dead)), 6)
        self.done(*[p for p in kids if p not in dead], seconds=180)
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
                                   ('room', lambda: (20., 90.), '20 GB can still be promised to programs, 45 are needed')):
            with self.subTest(name), mock.patch.object(pace, name, value):
                said, got = self.wait_for(self.window, 1)
                self.assertIsNone(got)
                self.assertRegex(said, words + '.*; BENCH_ROOM_GB or BENCH_FREE_GB names another figure')
                self.assertFalse(self.flag.exists())                            # nobody could give it so much back: they go on
                os.environ['BENCH_NEED_GB'] = '12 anyway'
                self.assertIsNotNone(self.wait_for(self.window, 20)[1])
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
        with mock.patch.object(pace, 'SETTLE_S', 1), mock.patch.object(pace, 'BACK_S', 60):
            said, _ = self.wait_for(self.window, 3)
            self.assertIn('gpu.lock did not come free', said)
            self.assertEqual(self.left(), ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
            (self.locks / 'whole/.pause').unlink()                              # else the next would have to wait it out
            began, seen = time.time(), []

            def look():
                seen.append((time.time() - began, self.flag.exists()))
                return 64.
            with mock.patch.object(pace, 'available', look):
                self.wait_for(self.window, 4)
            self.assertTrue(any(up for t, up in seen if t < 1))
            self.assertFalse(any(up for t, up in seen if t > 2.5))

    def test_f_no_file_is_no_sign(self):
        """Whatever the environment says. A script beside the bench took a missing setting for somebody's sign and waited for ever."""
        for names in ({}, {'JOB_QUIET_MARK': ''}, {'JOB_QUIET_MARK': 'other', 'QUIET': '1', 'BENCH_QUIET': '1'}):
            with mock.patch.dict(os.environ, names):
                self.assertFalse(self.flag.exists())
                self.assertTrue(self.small(5), names)
                said, got = self.wait_for(lambda: self.window(8 + 16 * len(names)), 20)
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
        said, got = self.wait_for(self.window, 30)
        self.assertIsNotNone(got, said)

    def test_f_the_keeper_writes_over_the_sign_at_that_moment(self):
        """His script looks for the file and then writes it: the bench may have raised its own in between."""
        real = pace._all_locks

        def late(*given):
            got = real(*given)
            self.flag.write_text('of the keeper')
            return got
        with mock.patch.object(pace, '_all_locks', late):
            self.assertIsNone(self.wait_for(self.window, 2)[1])
        self.assertEqual((self.flag.read_text(), self.stacks(), list(self.locks.glob('gpu*'))), ('of the keeper', [], []))

    def test_g_without_a_lock_folder(self):
        del os.environ['BENCH_LOCKS']
        before = self.left()
        said, got = self.wait_for(self.window, 30)
        self.assertIsNotNone(got)
        self.assertRegex(said, 'this place is new, so the whole stack is read once: .*34 GB of memory and 1.5 to 3 minutes.*The window '
                               'will lie in .*store, about 0 GB')
        self.assertLess(said.index('this place is new'), len(said))
        self.assertEqual((self.left(), [p.name for p in self.root.rglob('*.lock') if p.is_dir()]), (before, []))
        said, _ = self.wait_for(self.window, 30)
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
        said, got = self.wait_for(two, 40)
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
            by_hand, _ = self.wait_for(lambda: render.fold(self.shots, program=self.program), 20)
            by_recipe, _ = self.wait_for(lambda: render.fold(self.shots, recipe, self.program), 20)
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
        gone = subprocess.Popen([sys.executable, '-c', ''])
        gone.wait()
        lock = self.locks / 'gpu2.lock'
        lock.mkdir()
        for more, stays in (('', True), (pace.ENDS + '\n', False)):
            (lock / 'owner.txt').write_text(f'a job\nborn {gone.pid} 17.5\n{more}')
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
        self.assertEqual((self.flag.exists(), self.small(5)), (False, True))
        w.kill()
        w.wait()
        # And one that could have it, but does not get it: it raises the sign, then lets the others go.
        w = self.child('n = [0]\ndef free():\n    n[0] += 1\n    return 64. if n[0] < 4 else 14.\npace.available = free\n'
                       'pace.SETTLE_S, pace.BACK_S = 60, 60\n' + WINDOW, self.shots, 8)
        self.until(self.flag.exists)
        self.until(lambda: not self.flag.exists())
        self.until(lambda: pace._pause(self.locks))
        self.assertTrue(self.small(5))
        self.assertIn('Small jobs go before any whole one for', ' '.join(H.queue().split()))
        self.assertIn('The sign is down and small jobs go on', ''.join(w.said))

    def swings(self, words, **more):
        """A whole job on a PC where another program's memory swings: `words` gives the room by how often it was asked, with `up`: does the sign stand."""
        w = self.child('n = [0]\nflag = pathlib.Path(os.environ["BENCH_LOCKS"]) / "quiet.flag"\ndef room():\n    n[0] += 1\n    up = flag.exists()\n'
                       f'    return ({words}), 200.\npace.room = room\n' + '\n'.join(f'pace.{k} = {v}' for k, v in more.items()) + '\n' + WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks))
        return w

    def stands(self, seconds):
        """The longest time that the sign stood, and how often it went up, in so many seconds."""
        end, since, longest, ups = time.time() + seconds, None, 0, 0
        while time.time() < end:
            if self.flag.exists():
                ups += since is None
                since = since or time.time()
                longest = max(longest, time.time() - since)
            else:
                since = None
            time.sleep(.02)
        return longest, ups

    def test_an_instant_of_memory_raises_no_sign(self):
        """Seen on the real PC: the owner's build let 20 GB go for a second, and took them again."""
        self.swings('90. if time.time() % 5 < 1.2 else 3.', NEAR=3)
        self.assertEqual(self.stands(15), (0, 0))
        self.assertTrue(self.small(5))

    def test_the_sign_comes_down_when_the_memory_goes_again(self):
        """While a small job still runs, and with none: then nobody would stand still for a job that cannot begin."""
        for busy in (True, False):
            if busy:
                holds = self.child('small("small", 60)')
                self.until(lambda: (self.locks / 'gpu.lock').exists())
            w = self.swings('3. if up or n[0] > 40 else 90.', NEAR=1, STEADY=5, LOST=3, AGAIN_S=60)
            self.until(self.flag.exists)
            longest, ups = self.stands(12)
            self.assertLess(longest, 6)
            self.assertEqual(ups, 1, 'it went up again at once')                    # it stood when the count began
            self.assertTrue(self.small(5))
            self.assertIn('The sign is down', ''.join(w.said))
            self.assertEqual(self.stacks(), [])
            for p in (w, holds):
                p.kill()
                p.wait()
            self.until(lambda: not pace.wholes(self.locks))
            (self.locks / 'whole/.pause').unlink()

    def test_the_memory_is_asked_once_more_with_every_lock_in_hand(self):
        w = self.swings('3. if len(list(flag.parent.glob("gpu*.lock"))) == 3 else 90.')
        self.until(self.flag.exists)
        time.sleep(5)
        self.assertEqual(self.stacks(), [])
        self.assertIsNone(w.poll())

    def test_the_memory_has_to_stand_for_three_looks_before_it_starts(self):
        self.swings('90. if not up or int(time.time() / 1.1) % 2 else 3.', STEADY=3, LOST=99)
        self.until(self.flag.exists)
        time.sleep(12)
        self.assertEqual(self.stacks(), [])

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
            self.assertEqual(self.stands(4), (0, 0))
            self.assertEqual(w.wait(20), 1)
            w.reader.join(5)
            self.assertRegex(' '.join(''.join(w.said).split()), 'gpu.lock.*Nothing was started.*give that lock back')
            self.assertEqual(self.left(), ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
            pace.give_back(lock)
        lock.mkdir()                                                            # taken by hand in this very program
        (lock / 'owner.txt').write_text(f'a lane by hand pid {os.getpid()} 2026-12-26 12:00:00\n')
        with self.assertRaisesRegex(pace.Inside, 'give that lock back'):
            self.wait_for(self.window, 5)
        pace.give_back(lock)
        stranger = self.child('time.sleep(60)')                                 # and a stranger's is waited for
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'a lane by hand pid {stranger.pid} 2026-12-26 12:00:00\n')
        said, got = self.wait_for(self.window, 3)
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
                self.assertEqual(self.stands(4), (0, 0), how)
                self.until(lambda: not its.is_running(), 20)
                w.wait(20)
                w.reader.join(5)
                self.assertRegex(' '.join(''.join(w.said).split()), f'gpu.lock.*{words}.*Nothing was started.*give that lock back')
                self.assertEqual(self.left(), ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
                pace.give_back(lock)
        # A stranger's is waited for: with the scripts between, whenever it was taken; else where it was taken after this one began.
        stranger = self.child('time.sleep(90)')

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
            w.wait(20)
            self.until(lambda: self.left() == ['gpu.lock', 'gpu.lock/owner.txt', 'queue', 'slots.txt'])
            pace.give_back(lock)

    def test_two_lanes_that_ask_in_turn_do_not_shut_the_small_jobs_out(self):
        (self.engine / 'slow').write_text('.5')
        self.child(EAGER + 'while True: small("small", .1)')
        self.until(lambda: (self.engine / 'small.txt').exists())
        lanes = [self.child(f'pace.ROW_S, pace.REST_S = 4, 3\nfor k in range(7): bench.window(sys.argv[1], at=({8 + 160 * j} + 16 * k, 8), size=16, turn=0)', self.shots)
                 for j in range(2)]
        self.done(*lanes, seconds=170)
        began = [b for b, _ in self.stacks()]
        starts = [t for t in map(float, (self.engine / 'small.txt').read_text().split()) if began[1] < t < began[-1]]
        self.assertEqual(len(began), 14)
        self.assertGreater(len(starts), 10)
        self.assertLess(max(b - a for a, b in zip([began[1], *starts], [*starts, began[-1]])), 15)
        self.alone()

    def test_it_ends_itself_when_nothing_can_be_promised_any_more(self):
        """While 60 GB are free. The programs of others go first."""
        (self.engine / 'slow').write_text('3')
        for left, ends in ((2.9, True), (3.1, False)):
            with mock.patch.object(pace, 'room', lambda: (left if list(self.engine.glob('running-stack-*')) else 200., 200.)):
                if ends:
                    with self.assertRaisesRegex(RuntimeError, 'the fill was ended: this PC could promise less than 3 GB more'):
                        self.wait_for(self.window, 40)
                    self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])
                    for p in self.engine.glob('running-*'):
                        p.unlink()
                else:
                    self.assertIsNotNone(self.wait_for(self.window, 40)[1])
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
        return pace.psutil.pid_exists(int(mark.name.split('-')[2]))

    def test_what_takes_no_turn_waits_for_the_sign_too(self):
        w = self.wait_for(self.window, 40)[1]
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
                self.assertIsNotNone(self.wait_for(call, 20)[1], name)
        lock = self.locks / 'gpu.lock'                                          # so does a turn of the program that started it
        lock.mkdir()
        (lock / 'owner.txt').write_text(f'a lane its suite pid {os.getpid()} 2026-12-26 12:00:00\n')
        self.assertIsNotNone(self.wait_for(calls['look'], 20)[1])
        pace.give_back(lock)
        self.flag.unlink()
        for name, call in calls.items():
            self.assertIsNotNone(self.wait_for(call, 20)[1], name)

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
        job = self.child('import subprocess\nb = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(90)"])\n'
                         'print("child", b.pid, flush=True)\ntime.sleep(90)')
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
            t.join(20)
        self.until(lambda: not its.is_running() and not lock.exists())

    def test_a_stack_given_to_run_is_a_whole_job(self):
        (self.engine / 'slow').write_text('2')
        t = threading.Thread(target=lambda: render.run('a render by hand', 1, [self.program, 'stack', self.shots, '--out', self.root / 'a.tiff']))
        t.start()
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        self.assertEqual((len(list(self.locks.glob('gpu*.lock'))), self.flag.exists()), (3, True))
        t.join(30)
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
        self.assertEqual((told().private, told().room, told().least, told().runs), (34., 45., 37., ()))
        kind = told().kind
        self.planted(kind, (30.7, 2.3))
        self.assertEqual([round(v, 1) for v in told()[3:5]] + [round(told().least, 1), told().minutes], [32.7, 43.7, 35.7, '2.3'])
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
        self.assertIsNotNone(self.wait_for(self.window, 20)[1])
        cost = whole.foretell(self.shots, bench.PACE | bench.RENDER, 'fill', self.program, (16,))
        self.assertEqual(len(cost.runs), 1)
        self.assertTrue(.001 < cost.runs[0]['private_gb'] < 1, cost.runs)
        self.assertIn('This stack took up to', self.wait_for(lambda: self.window(24), 20)[0])
        (self.engine / 'slow').write_text('60')                                 # one that was ended is no measure of the whole
        with mock.patch.object(pace, 'LIMIT_S', 2), self.assertRaisesRegex(RuntimeError, 'it took longer'):
            self.wait_for(lambda: self.window(40), 40)
        rows = whole.measured(self.shots, cost.kind)
        self.assertEqual([bool(r['ended']) for r in rows], [False, False, True])
        # A whole render, by a program that writes a master and no more; and one that fails says nothing of what the job takes.
        tiny = self.root / 'strehl-tiny.py'
        tiny.write_text('import pathlib, sys, time\nx = bytearray(150 << 20)\ntime.sleep(1.5)\n'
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
            self.wait_for(self.window, 20)
        placed = self.root / 'map.txt'
        placed.write_text('a')
        with waits(lambda: placed.write_text('b')), self.assertRaisesRegex(RuntimeError, 'changed while this call waited'):
            self.wait_for(lambda: self.window(map=placed), 20)
        self.assertEqual(list(self.store.glob('asked/*')), [])

    def test_room_and_free_memory_have_a_name_each(self):
        ask = lambda: whole.foretell(self.shots)[4:6] + (whole.foretell(self.shots).least,)
        self.assertEqual(ask(), (45., 27., 37.))
        for names, is_ in ((('ROOM', '36'), (36., 27., None)), (('FREE', '20'), (45., 20., 37.)), (('NEED', '30'), (30., 30., None)),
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
        _, sees = self.beside('take(150)\ntime.sleep(90)')
        w = self.child(sees.format(41.5) + 'print("room", room()[0], flush=True)\n' + WINDOW, self.shots, 8)
        self.assertEqual(self.stands(4), (0, 0))                                # it looks on first
        self.done(w, seconds=40)
        self.assertEqual(len(self.stacks()), 1)
        self.assertRegex(' '.join(''.join(w.said).split()), r'it ended well\. 0\.\d minutes, after 0\.[1-9] of waiting')
        self.assertLess(float(next(line.split()[1] for line in w.said if line.startswith('room'))), 39)     # less than the 45 at once

    def test_one_that_takes_memory_in_bursts_keeps_it_back(self):
        """Between two bursts there is enough. A whole job that began there was ended after a minute, on the real PC."""
        other, sees = self.beside('while not (d / "stop").exists():\n    take(200)\n    time.sleep(3.5)\n    take(0)\n    time.sleep(3.5)\ntime.sleep(90)')
        w = self.child(sees.format(38.6) + 'pace.SAY_S = 14\n' + WINDOW, self.shots, 8)
        self.assertEqual(self.stands(20), (0, 0))
        self.assertRegex(' '.join(''.join(w.said).split()), r'for other programs took or gave back [34] GB within 9 seconds')
        self.assertIsNone(w.poll())
        (self.root / 'stop').write_text('')
        self.done(w, seconds=40)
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
                        self.assertEqual(s.asks()[0], max(45., asks), name)     # not looked on for long enough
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
            self.assertEqual(s.asks()[0], 45.)

    def test_a_greedy_program_ends_the_job_and_not_itself(self):
        attend = sys.modules['bench.attend'].attend
        (self.engine / 'slow').write_text('30')
        other, sees = self.beside('while not (d / "go").exists(): time.sleep(.05)\ntake(200)\ntime.sleep(90)')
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
                         r'0\.\d minutes, after 0\.\d of waiting\. At its peak it had 0\.\d GB\. This PC could still promise [012]\.\d GB at the least\. For \d+ seconds')
        self.assertIsNone(other.poll())
        self.assertEqual(self.left(), ['queue', 'slots.txt'])
        self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])

    def tiny(self, mb=40, seconds=1.):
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
        self.assertIsNotNone(self.wait_for(self.window, 20)[1])
        with mock.patch.object(pace, 'WATCH_S', 3), mock.patch.object(pace, 'room', lambda: (14., 200.)):
            self.assertIsNone(self.wait_for(lambda: self.window(40), 8)[1])
        with mock.patch.object(pace, 'WATCH_S', 3), mock.patch.object(pace, 'room', lambda: (27.5, 200.)):
            self.assertIsNotNone(self.wait_for(lambda: self.window(40), 20)[1])
            self.assertIsNone(self.wait_for(lambda: bench.window(self.shots, at=(60, 16), size=24, turn=0), 8)[1])      # a larger place may take more

    def test_what_is_left_to_another_program_that_comes_in_bursts(self):
        """The memory of the one real render, with its peak where the forecast says, on a planted clock. Another program takes memory
        at a leap, too fast for the guard. What counts is the least that it is left with: under 0 it fails."""
        its = [v / 30.6 for v in (2.7, 26.1, 9.5, 26.5, 27.3, 26.7, 28.5, 28.8, 29.5, 30.6, 30., 16.1)]
        patterns = {'4 GB each 3 minutes': (180, lambda t: 4 * (t % 180 < 60)), '4 GB each 7 minutes': (420, lambda t: 4 * (t % 420 < 60)),
                    '8 GB each 7 minutes': (420, lambda t: 8 * (t % 420 < 60)), '4 GB once': (1200, lambda t: 4 * (1200 <= t < 1260)), 'none': (60, lambda t: 0)}
        least, began = {}, {}
        for name, (period, other) in patterns.items():
            for over in (3.1, 4.1, 6, 8.1, 9.6, 11.1, 14):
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
        self.assertLess(max(began['none', 11.1]), 30)
        self.assertLess(max(began['8 GB each 7 minutes', 11.1]), 1900)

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
                said, got = self.wait_for(lambda: self.window(x), 20)
                self.assertIsNotNone(got, said)
                self.assertIn(words, said)                                      # and it is said aloud all the same
        with mock.patch.dict(os.environ, BENCH_SPARE_GB='1'):
            said, got = self.wait_for(lambda: self.window(56), 20)
            self.assertIsNotNone(got, said)
            self.assertIn('BENCH_SPARE_GB leaves 1 GB to others', said)
        with mock.patch.dict(os.environ, BENCH_ROOM_GB='36'):
            self.assertNotIn('anyway', whole.words(whole.foretell(self.shots)))
        for value in ('20 please', 'anyway', '20 anyway now'):
            with mock.patch.dict(os.environ, BENCH_ROOM_GB=value), self.assertRaisesRegex(ValueError, 'BENCH_ROOM_GB'):
                whole.foretell(self.shots)

    def test_a_small_job_of_the_parent_does_not_end_one_that_waits(self):
        """A program starts a whole job in a child and goes on with small jobs of its own. They end. One that stays is another matter."""
        w = self.child('pace.room = lambda: (30., 200.)\npace.STAYS_S = 6\n' + WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks))
        for _ in range(3):
            with pace.held('small', need=0):
                time.sleep(2)
            time.sleep(1.2)
        self.assertIsNone(w.poll(), ''.join(w.said))
        with pace.held('small', need=0):                                        # the parent waits for its child, and has the lock
            self.assertEqual(w.wait(25), 1)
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
            self.assertEqual(self.stands(5), (0, 0))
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
            t.join(20)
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
                            'while not go.exists(): sum(range(10000))\ntime.sleep(90)'], PYTHONHOME=str(home))
        self.until(lambda: any('there' in line for line in other.said))
        for locks in (str(self.locks), ''):
            (self.root / 'rest').unlink(missing_ok=True) if locks else None
            with mock.patch.dict(os.environ, BENCH_LOCKS=locks), mock.patch.object(pace, 'IDLE_S', 4), mock.patch.object(pace, 'IDLE_LOOK_S', 1), \
                    contextlib.redirect_stderr(io.StringIO()) as err, contextlib.redirect_stdout(err):
                if locks:
                    with self.assertRaisesRegex(pace.TooLate, 'has worked within'):
                        attend(self.window, hours=6 / 3600, beside=(name + '.exe',))
                    self.assertEqual((self.stacks(), self.left()), ([], ['queue', 'slots.txt']))
                    (self.root / 'rest').write_text('')
                began = time.time()
                attend(lambda: self.window(8 if locks else 40), beside=name)
                self.assertGreater(time.time() - began, 4)
        self.assertEqual(len(self.stacks()), 2)
        self.assertIsNone(other.poll())

    def test_attend_obeys_a_file_and_keeps_a_trace(self):
        attend = sys.modules['bench.attend'].attend
        stop, trace = self.root / 'stop', self.root / 'trace.txt'

        def later(when):
            self.until(when)
            time.sleep(1.5)
            stop.write_text('')
        quiet = lambda: contextlib.redirect_stderr(io.StringIO())
        with mock.patch.object(pace, 'TRACE_S', .5), quiet(), contextlib.redirect_stdout(io.StringIO()):
            t = threading.Thread(target=later, args=(lambda: pace.wholes(self.locks),))
            t.start()
            with mock.patch.object(pace, 'room', lambda: (20., 200.)), self.assertRaisesRegex(pace.Stopped, 'Nothing was started'):
                attend(self.window, stop=stop, trace=trace)
            t.join()
            self.assertEqual((self.stacks(), self.left()), ([], ['queue', 'slots.txt']))
            rows = trace.read_text().splitlines()
            self.assertGreater(len(rows), 2)
            self.assertRegex(rows[0], r'^\d{4}-\d\d-\d\d \d\d:\d\d:\d\d waits\s+room 20\.0 free 64\.0 job 0\.0 processor +\d+ %')
            self.assertNotIn(self.shots.name, trace.read_text())
            with self.assertRaisesRegex(FileExistsError, 'lies there already'):
                attend(self.window, stop=stop)
            stop.unlink()
            pace._forget()                                                      # 180 GB that went and came: it would look on for half an hour
            (self.engine / 'slow').write_text('30')                             # and once it runs its own job is ended, and nothing else
            t = threading.Thread(target=later, args=(lambda: list(self.engine.glob('running-stack-*')),))
            t.start()
            with self.assertRaisesRegex(RuntimeError, 'the fill was ended: .*stop'):
                attend(self.window, stop=stop)
            t.join()
        self.assertEqual(attend.last[0]['how'], 'ended')
        its = attend.trace.read_text()                                          # one of its own where nobody names a file
        self.assertIn(self.root / 'home', attend.trace.parents)
        self.assertRegex(its, r' runs +room 200\.0')
        self.assertEqual([p.name for p in self.engine.glob('running-*') if self.lives(p)], [])

    def fill(self, *words, program=None, engine=None, **env):
        """`real-fill.py` as its keeper starts it, with a made stack that counts for a large one: what it said, and how it ended."""
        script = HERE.parent / 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py'
        stacks = self.root / 'stacks.json'
        stacks.write_text(json.dumps({'stacks': {'beetle': {'path': str(self.shots)}}}))
        p = self.child(f'import runpy\nsys.argv = [{str(script)!r}, *sys.argv[1:]]\nrunpy.run_path({str(script)!r}, run_name="__main__")', '--stacks', stacks, '--label', 'beetle',
                       '--at', 400, 400, '--size', 16, '--store', self.root / 'keeper', '--program', program or self.program, *words, **env)
        p.wait(90)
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
        self.assertEqual((self.left(), list(self.locks.glob('measured/*'))), (['queue', 'slots.txt'], []))     # its turn is over, and no row is left there
        self.assertEqual(len(list((self.root / 'keeper/measured').glob('*'))), 1)
        self.assertIn('This stack took up to', said)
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
        self.assertNotIn(self.root.name.lower() + '\\shots', said.lower().replace('/', '\\').replace('\\\\', '\\'))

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
                            pace.TooLate, 'did not come free.*(37|45) are needed.*Nothing was started'):
                    began = time.time()
                    pace._forget()
                    attend(lambda: self.window(56), hours=2 / 3600)
                self.assertLess(time.time() - began, 15)
                self.assertEqual((len(self.stacks()), self.left()), (ran, ['queue', 'slots.txt']))
        self.assertEqual(pace._guests, [])
        for wrong, what in ((lambda: attend(3), TypeError), (lambda: attend(self.window, 0), ValueError), (lambda: attend(self.window, float('nan')), ValueError), (lambda: attend(self.window, beside=('lean', '')), TypeError), (lambda: attend(self.window, trace=self.shots / 'x'), ValueError),
                            (lambda: attend(lambda: attend(self.window)), RuntimeError)):
            with self.assertRaises(what):
                wrong()

    def test_without_a_lock_folder_it_looks_on_too(self):
        os.environ['BENCH_LOCKS'] = ''
        with mock.patch.object(pace, 'WATCH_S', 5), mock.patch.object(pace, 'room', lambda: (38., 200.)):
            said, got = self.wait_for(self.window, 30)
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
            said, got = self.wait_for(self.window, 25)
        self.assertIsNotNone(got, said)

    def test_its_own_memory_is_no_other_program(self):
        """What the engine takes itself lowers what this PC can promise, and is not somebody who came back."""
        job = [sys.executable, '-c', 'import time; x = bytearray(300 << 20); time.sleep(4)']
        kids = lambda: sum(p.memory_info().private for p in pace.psutil.Process().children() if p.is_running()) / 2 ** 30
        came = [0.]
        with mock.patch.object(pace, 'room', lambda: (200. - 20 * kids() - came[0], 200.)), mock.patch.object(pace, '_whole', [threading.get_ident()]), contextlib.redirect_stdout(io.StringIO()):
            w = sys.modules['bench.attend'].Watch('a job', print)
            with pace.Started(job) as p, w:
                its = [pace.psutil.Process(p.pid)]
                real = its[0].memory_info
                its[0].memory_info = lambda: types.SimpleNamespace(private=20 * real().private, rss=0, peak_pagefile=0, peak_wset=0)
                while p.poll() is None and time.monotonic() - w.began < 2:
                    self.assertEqual(w(its), '')
                    time.sleep(.3)
                self.assertLess(w.least, 195)
                self.assertLess(w.back, .7)
                came[0] = 4.                                                    # and now somebody did
                while p.poll() is None:
                    w(its)
                    time.sleep(.3)
        self.assertGreater(w.back, 1)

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
        self.swings('30.')
        self.assertEqual(self.stands(6), (0, 0))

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
        self.assertEqual(whole.foretell(self.shots)[4:6], (45., 27.))

    def test_one_that_asks_too_much_keeps_none_of_its_kind_back(self):
        big = self.child('pace.room = lambda: (30., 200.)\n' + WINDOW, self.shots, 8)
        self.until(lambda: pace.wholes(self.locks))
        with mock.patch.dict(os.environ, BENCH_NEED_GB='17 anyway'), mock.patch.object(pace, 'room', lambda: (30., 200.)):
            said, got = self.wait_for(lambda: self.window(24), 30)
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
        time.sleep(40)
        starts = [float(t) for t in file.read_text().split()] if file.exists() else []
        phases = sum(b - a > 2 for a, b in zip(starts, starts[1:])) + bool(starts)
        self.assertGreaterEqual(phases, 3, starts)
        self.assertGreater(len(starts), 30)
        self.assertEqual(self.stacks(), [])
        self.assertIsNone(stream.poll())

    def test_who_leaves_without_having_run_hands_no_sign_on(self):
        """Another has made the window, or somebody pressed Ctrl+C. Each would begin a new wait with the sign of the one before."""
        lock = self.locks / 'gpu3.lock'
        lock.mkdir()
        (lock / 'owner.txt').write_text('made by hand')
        end = time.time() + 5
        for k in (1, 2, 3):                                                     # in turn: within one second the number of the program decides
            self.child(f'pace.NEAR = 3\nwith pace.whole("a", whole.foretell(sys.argv[1]), ready=lambda: time.time() > {end + k * 5}): pass', self.shots)
            self.until(lambda: len(pace.wholes(self.locks)) == k)
            time.sleep(1.1)
        self.until(self.flag.exists)
        longest, ups = self.stands(end + 17 - time.time())
        self.assertGreater(ups, 1)
        self.assertLess(longest, 9)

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
        self.assertEqual(self.stands(8), (0, 0))
        self.assertIn('Small jobs go before any whole one for', ' '.join(H.queue().split()))
        self.assertTrue(self.small(5))

    def test_an_older_one_in_reach_now_and_then_keeps_none_back(self):
        swing = 'pace.NEAR = 5\npace.room = lambda: (60. if int(time.time() / 3) % 2 else 40., 200.)\n' + WINDOW
        older = self.child(swing, self.shots, 8, BENCH_NEED_GB='50')
        self.until(lambda: pace.wholes(self.locks))
        self.done(self.child(swing, self.shots, 24, BENCH_NEED_GB='20 anyway'), seconds=60)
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
        (self.engine / 'slow').write_text('60')
        w = self.child(WINDOW, self.shots, 8)
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        subprocess.run(['taskkill', '/F', '/T', '/PID', str(w.pid)], capture_output=True)
        self.until(lambda: self.left() == ['queue', 'slots.txt'], 60)

    def test_a_window_ended_by_force_with_nobody_there_to_clear_up(self):
        """A lane on an older bench, a script and the keeper take nothing away: the watcher outside does it."""
        (self.engine / 'slow').write_text('60')
        w = self.child(WINDOW, self.shots, 8)
        self.until(lambda: list(self.engine.glob('running-stack-*')))
        self.assertEqual(len(self.left()), 10)   # three locks, each with its note, the ticket, the sign, `queue` and `slots.txt`
        w.kill()
        self.until(lambda: self.left() == ['queue', 'slots.txt'], 60)

    def test_the_watcher_ends_nothing_of_a_program_that_ended_by_itself(self):
        """Somebody opens a window, starts a viewer that is to stay, and is done."""
        w = self.child(WINDOW + "\nimport subprocess\np = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], creationflags=0x8 | 0x200)\n"
                       "print('viewer', p.pid, flush=True)\ntime.sleep(3)", self.shots, 8)
        self.until(lambda: any('viewer' in line for line in w.said))
        viewer = pace.psutil.Process(int(next(line for line in w.said if 'viewer' in line).split()[1]))
        w.wait(60)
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
        self.assertIsNotNone(self.wait_for(self.window, 20)[1])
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
            self.assertIsNone(self.wait_for(self.window, 20)[1])
        self.assertEqual((self.left(), pace._mine, pace._whole), (['queue', 'slots.txt'], [], []))

    def test_one_that_hangs_while_it_sweeps_ends_nobody(self):
        self.flag.write_text(f'dead\nborn {self.dead()} 17.5\n{pace.ENDS}\n')
        (self.locks / 'whole').mkdir()
        out = io.StringIO()
        real = pace.closed.alone
        with mock.patch.object(pace.closed, 'alone', lambda file, seconds: real(file, .2)), contextlib.redirect_stdout(out):
            with pace.closed.alone(self.locks / 'whole/.sweep', 1):
                pace.sweep(self.locks, print)
                self.assertTrue(self.flag.exists())
            pace.sweep(self.locks, print)
        self.assertFalse(self.flag.exists())

    def dead(self):
        p = subprocess.Popen([sys.executable, '-c', ''])
        p.wait()
        return p.pid

    def test_a_fill_that_hangs_is_ended_and_leaves_no_half_window(self):
        (self.engine / 'slow').write_text('60')
        other = self.store / f'other.part-{self.dead()}'                        # it was there before: not ours to judge
        other.mkdir()

        def half():
            self.until(lambda: list(self.engine.glob('running-stack-*')))
            (self.store / f'key.part-{self.dead()}').mkdir()
            (self.store / f'key.part-{os.getpid()}').mkdir()                    # and one whose engine lives
        t = threading.Thread(target=half)
        t.start()
        with mock.patch.object(pace, 'LIMIT_S', 6), self.assertRaisesRegex(RuntimeError, 'it took longer than'):
            self.wait_for(self.window, 60)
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
        (self.engine / 'slow').write_text('30')
        reading = lambda: list(self.engine.glob('running-stack-*'))

        def free():
            return 5. if reading() else 64.
        with mock.patch.object(pace, 'available', free), self.assertRaisesRegex(RuntimeError, 'under 10 GB of memory were free'):
            self.wait_for(self.window, 40)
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
        (self.engine / 'slow').write_text('6')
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
        self.done(runs, waits)
        del os.environ['BENCH_LOCKS']
        self.assertIn('NOW: BENCH_LOCKS is not set, so nobody can be listed here.', H.queue())


if __name__ == '__main__':
    unittest.main(verbosity=2)

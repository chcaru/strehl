"""Probes on the learning, the names and the cache, with the set's own made engine and folders."""
import importlib.util, sys, os, io, json, contextlib, time, pathlib, unittest, shutil
from unittest import mock
W = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts')
s = importlib.util.spec_from_file_location('tw', W / 'test-bench-whole.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
bench, pace, render, whole = T.bench, T.pace, T.render, T.whole
say = lambda *a: print('   ', *a, file=sys.__stdout__, flush=True)
class P(T.Whole):
    def test_scope(self):
        """the job is ended by its guard: what else runs, by the same program, started by this very program too, lives on"""
        import subprocess, psutil
        tiny = self.root / 'strehl-long.py'; tiny.write_text('import time; time.sleep(60)')
        mine = subprocess.Popen([sys.executable, str(tiny)]); same = subprocess.Popen([str(self.program), 'stack'] if False else [sys.executable, str(self.engine / 'engine.py'), 'nothing'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        orphan = self.child('import subprocess\nb = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])\nprint("its", b.pid, flush=True)\ntime.sleep(60)'); self.until(lambda: any('its' in l for l in orphan.said))
        (self.engine / 'slow').write_text('30'); t0 = time.time(); lo = [False]
        def room():
            if list(self.engine.glob('running-stack-*')): lo[0] = lo[0] or time.time()
            return (2.9 if lo[0] and time.time() - lo[0] > 2 else 60., 72.)
        out = io.StringIO(); A = sys.modules['bench.attend'].attend
        with mock.patch.object(pace, 'room', room), contextlib.redirect_stderr(out), contextlib.redirect_stdout(out):
            try: A(self.window)
            except Exception as e: say('attend raised', type(e).__name__, str(e)[:120])
        its = int(next(l for l in orphan.said if 'its' in l).split()[1])
        say('still alive: my own other child', mine.poll() is None, '; another program', orphan.poll() is None, '; its child', psutil.pid_exists(its), '| engine left', [p.name for p in self.engine.glob('running-*') if self.lives(p)], '| locks', self.left())
        mine.kill(); mine.wait(); say('last', sys.modules['bench.attend'].attend.last)
    def test_line(self):
        """the line against what was planted: 700 MB for 6 s; from the 2nd to the 5th second another takes 5 GB; at the least 60 - .7 - 5"""
        code = self.root / 'strehl-known.py'; code.write_text('import sys, time, pathlib\nx = bytearray(700 << 20)\ntime.sleep(6)\npathlib.Path(sys.argv[sys.argv.index("--linear-master") + 1]).write_bytes(b"m")\n')
        program = code.with_suffix('.cmd'); program.write_text(self.program.read_text().replace('engine.py', code.name))
        import psutil; me = psutil.Process(); began = [None]
        def room():
            kids = 0
            for p in me.children(recursive=True):
                try: kids += p.memory_info().private / 2 ** 30
                except psutil.Error: pass
            if kids > .5 and not began[0]: began[0] = time.time()
            s = time.time() - began[0] if began[0] else 0
            return 60 - kids - (5 if 2 < s < 5 else 0), 72.
        out = io.StringIO(); A = sys.modules['bench.attend'].attend
        with mock.patch.object(pace, 'room', room), contextlib.redirect_stdout(out): r = A(lambda: render.fold(self.shots, program=program))
        say([l for l in out.getvalue().splitlines() if 'ended' in l][-1][-330:]); say(A.last)
    def test_threads(self):
        """a job that starts its whole job in a thread of its own"""
        import threading; A = sys.modules['bench.attend'].attend; out = io.StringIO()
        def job():
            t = threading.Thread(target=self.window); t.start(); t.join()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out): A(job)
        say('in a thread of its own:', A.last, '|', out.getvalue().strip().splitlines()[-1][:120])
KEEP = ('test_scope', 'test_line', 'test_threads')
for name in [n for n in dir(P) if n.startswith('test_') and n not in KEEP]: setattr(P, name, None)
r = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(unittest.TestSuite(P(n) for n in (sys.argv[1:] or KEEP)))
for t, e in r.failures + r.errors: say('ERROR', t.id().split('.')[-1], e[-700:])

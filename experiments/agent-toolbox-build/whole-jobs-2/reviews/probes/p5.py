"""Probes on the learning, the names and the cache, with the set's own made engine and folders."""
import importlib.util, sys, os, io, json, contextlib, time, pathlib, unittest, shutil
from unittest import mock
W = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts')
s = importlib.util.spec_from_file_location('tw', W / 'test-bench-whole.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
bench, pace, render, whole = T.bench, T.pace, T.render, T.whole
say = lambda *a: print('   ', *a, file=sys.__stdout__, flush=True)
class P(T.Whole):
    A = property(lambda self: sys.modules['bench.attend'].attend)
    def quietly(self, f):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try: got = f(); return 'ran', out.getvalue()
            except BaseException as e: return f'{type(e).__name__}: {e}'[:200], out.getvalue()
    def busy(self, code):
        import shutil, sys as s_
        home = pathlib.Path(s_.base_prefix); exe = self.root / 'my-build.exe'
        if not exe.exists():
            shutil.copyfile(s_._base_executable, exe)
            for d in home.glob('*.dll'): shutil.copyfile(d, self.root / d.name)
        return self.start([exe, '-c', code], PYTHONHOME=str(home))
    def test_processor(self):
        import threading
        for what, code in (('lies still', 'import time; time.sleep(60)'), ('computes 3 s of each 5', 'import time\nwhile 1:\n t = time.time()\n while time.time() - t < 3: pass\n time.sleep(2)'),
                           ('takes and gives 700 MB, no processor time', 'import time\nwhile 1:\n x = bytearray(700 << 20); time.sleep(2); del x; time.sleep(2)'), ('starts a new one each 2 s', None)):
            on = [True]
            if code: ps = [self.busy(code)]
            else:
                ps = []
                def spawn():
                    while on[0]: ps.append(self.busy('import time; time.sleep(1.5)')); time.sleep(2)
                threading.Thread(target=spawn, daemon=True).start()
            time.sleep(1.5)
            with mock.patch.object(pace, 'IDLE_S', 5), mock.patch.object(pace, 'IDLE_LOOK_S', 1):
                for f in (self.store / 'asked').glob('*') if (self.store / 'asked').is_dir() else (): f.unlink()
                r = self.quietly(lambda: self.A(self.window, hours=11 / 3600, beside=['MY-BUILD.EXE']))
            say(f'beside a build that {what}:', r[0][:150], '| it lives:', ps[-1].poll() is None or not code); on[0] = False
            for p in ps: p.kill(); p.wait()
    def test_stop(self):
        import threading
        (self.engine / 'slow').write_text('30'); stop = self.root / 'halt'
        other = self.child('time.sleep(60)')
        def later(): self.until(lambda: list(self.engine.glob('running-stack-*'))); time.sleep(1); stop.write_text('')
        threading.Thread(target=later).start(); t = time.time(); r = self.quietly(lambda: self.A(self.window, stop=stop))
        say('stop while it runs:', r[0], '| engine left', [p.name for p in self.engine.glob('running-*') if self.lives(p)], '| another program lives', other.poll() is None, '| locks', self.left()); say('last', self.A.last[0]['why'], '| trace:', self.A.trace.read_text().splitlines()[-1])
        stop.unlink(); (self.engine / 'slow').unlink()
        # a small stack: a small job's turn
        said = self.quietly(lambda: self.A(self.window, stop=self.root / 'no/such/folder/halt')); say('a stop file in a folder that is not there:', said[0])
        say('trace in the folder of the shots:', self.quietly(lambda: self.A(self.window, trace=self.shots / 't.txt'))[0][:160])
        say('trace over an old file:', self.quietly(lambda: self.A(self.window, trace=self.program))[0][:160], '| program still whole:', len(self.program.read_text()) , 'letters')
    def test_threads(self):
        import threading; from concurrent.futures import ThreadPoolExecutor
        def job(x=8):
            t = threading.Thread(target=lambda: self.window(x)); t.start(); t.join()
        r = self.quietly(lambda: self.A(job)); say('its own thread:', r[0], len(self.A.last), 'seen; says none was read:', 'no whole stack' in r[1])
        pool = ThreadPoolExecutor(1); pool.submit(int).result()
        r = self.quietly(lambda: self.A(lambda: pool.submit(self.window, 24).result())); say('a pool that was there before:', r[0], len(self.A.last), 'seen; says:', r[1].strip().splitlines()[-1][:170])
        # two attends in two threads, each with a thread of its own: whose limit?
        for f in (self.locks / 'measured').glob('*'): f.unlink()
        pace._forget(); res = {}
        with mock.patch.object(pace, 'room', lambda: (20., 200.)):
            def one(name, h, x):
                t0 = time.time(); hit = []
                def j():
                    def its():
                        try: self.window(x)
                        except BaseException as e: hit.append(type(e).__name__)
                    t = threading.Thread(target=its); t.start(); t.join()
                try: self.A(j, hours=h / 3600)
                except BaseException as e: hit.append('outer ' + type(e).__name__)
                res[name] = (round(time.time() - t0), hit)
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                a = threading.Thread(target=one, args=('limit 4 s', 4, 40)); b = threading.Thread(target=one, args=('limit 14 s', 14, 56)); a.start(); time.sleep(.5); b.start(); a.join(); b.join()
        say('two at once:', res)
KEEP = ('test_processor', 'test_stop', 'test_threads')
for name in [n for n in dir(P) if n.startswith('test_') and n not in KEEP]: setattr(P, name, None)
r = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(unittest.TestSuite(P(n) for n in (sys.argv[1:] or KEEP)))
for t, e in r.failures + r.errors: say('ERROR', t.id().split('.')[-1], e[-700:])

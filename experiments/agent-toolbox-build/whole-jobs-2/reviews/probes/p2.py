"""Probes on the learning, the names and the cache, with the set's own made engine and folders."""
import importlib.util, sys, os, io, json, contextlib, time, pathlib, unittest, shutil
from unittest import mock
W = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs2/scripts')
s = importlib.util.spec_from_file_location('tw', W / 'test-bench-whole.py'); T = importlib.util.module_from_spec(s); s.loader.exec_module(T)
bench, pace, render, whole = T.bench, T.pace, T.render, T.whole
say = lambda *a: print('   ', *a, file=sys.__stdout__, flush=True)
class P(T.Whole):
    def told(self, job='fill', **k): return whole.foretell(self.shots, bench.RENDER, job, self.program)
    def show(self, name, c): say(f'{name}: forecast {c.private:.1f}, at once with {c.room:.1f}, after five minutes with {c.least and round(c.least, 1)}, free {c.free:.0f}; {whole.words(c)[-190:]}')
    def rows(self, *runs, job='fill'):
        for f in (self.locks / 'measured').glob('*') if (self.locks / 'measured').is_dir() else (): f.unlink()
        self.planted(self.told(job).kind, *runs)
    def test_learn(self):
        self.show('nothing', self.told())
        for name, r in (('the two real ones: render 30.7 / as a render', [(30.7, 2.3)]), ('30.4 ended', [(30.4, 1., 'this PC could promise less')]), ('one bad record of 5 GB', [(5., .3)]),
                        ('5 GB and then 30.7', [(5., .3), (30.7, 2.3)]), ('5 GB, then one ended at 9', [(5., .3), (9., .2, 'ended')]), ('absurd 900', [(900., 1.)]), ('nan', [(float('nan'), 1.)]), ('30.7 and an old 45', [(45., 3.), (30.7, 2.3)])):
            self.rows(*r); self.show(name, self.told())
        # does a job really start on the bad record with 11 GB of room?
        self.rows((5., .3))
        with mock.patch.object(pace, 'room', lambda: (11., 72.)), mock.patch.object(pace, 'WATCH_S', 3):
            said, got = self.wait_for(self.window, 25); say('with 11 GB promised and one record of 5 GB a fill', 'STARTS' if got else 'waits', said[-600:])
    def test_run_a_part(self):
        """`render.run` of a `strehl stack` that reads a part, and then a whole render of the same stack"""
        out = io.StringIO(); tiny = self.root / 'strehl-tiny.py'
        tiny.write_text('import pathlib, sys, time\nx = bytearray((40 if "--window" in sys.argv else 400) << 20)\ntime.sleep(1.5)\npathlib.Path(sys.argv[sys.argv.index("--linear-master") + 1]).write_bytes(b"a master")\n')
        program = tiny.with_suffix('.cmd'); program.write_text(self.program.read_text().replace('engine.py', tiny.name))
        with contextlib.redirect_stdout(out):
            render.run('part', 1, [program, 'stack', self.shots, '--window', '100,100,64,64', '--linear-master', self.root / 'x.tiff'])
        self.show('after render.run of a small part, a whole fold asks', whole.foretell(self.shots, {}, 'render', program))
        with contextlib.redirect_stdout(out), mock.patch.object(pace, 'room', lambda: (14., 72.)), mock.patch.object(pace, 'WATCH_S', 3):
            render.fold(self.shots, program=program)
        say(out.getvalue()[-900:].replace('\n', ' | '))
    def test_names(self):
        for env in ({'BENCH_ROOM_GB': '3'}, {'BENCH_FREE_GB': '5'}, {'BENCH_SPARE_GB': '0'}, {'BENCH_NEED_GB': '14'}, {'BENCH_NEED_GB': '14', 'BENCH_ROOM_GB': '40', 'BENCH_FREE_GB': '27'}, {'BENCH_ROOM_GB': '-1'}, {'BENCH_ROOM_GB': '40 GB'}, {'BENCH_ROOM_GB': '40000'}, {'BENCH_ROOMGB': '40'}):
            with mock.patch.dict(os.environ, env):
                try: self.show(str(env), whole.foretell(self.shots))
                except Exception as e: say(env, '->', type(e).__name__, str(e)[:140])
        with mock.patch.dict(os.environ, BENCH_ROOM_GB='3'), mock.patch.object(pace, 'room', lambda: (4., 72.)):
            said, got = self.wait_for(self.window, 15); say('BENCH_ROOM_GB=3 with 4 GB promised:', 'STARTS' if got else 'waits', '| warns:', 'BENCH_ROOM_GB' in said)
    def test_cache(self):
        program, build = self.copier(); r = lambda **k: self.rendered(program, **k)
        say('first', r()[0], 'again', r()[0]); was = program.read_bytes(); st = program.stat(); build('two'); os.utime(program, ns=(st.st_atime_ns, st.st_mtime_ns)); say('another build, same path and TIME:', r())
        shot = self.shots / 'made-1.ARW'; b = shot.read_bytes(); st = shot.stat(); shot.write_bytes(b'z' + b[1:]); os.utime(shot, ns=(st.st_atime_ns, st.st_mtime_ns + 1000))
        try: say('a shot changed:', r())
        except render.Refused as e: say('a shot changed: refused:', str(e).replace(str(self.root), '<>')[:200])
        os.utime(shot, ns=(st.st_atime_ns, st.st_mtime_ns)); say('a shot changed, old time back: rendered again?', r()[0])
        n = [p.name for p in (self.root / 'home/renders').rglob('run.json')]; say(len(n), 'renders kept')
    def test_window_with_a_file(self):
        """a window whose switch names a file: read, or written by the engine"""
        n = lambda: len(self.stacks()); f = self.root / 'spots.txt'; f.write_text('a')
        for k in range(2): self.wait_for(lambda: self.window(8, switches={'STREHL_DEFECT_MAP': str(f)}), 20)
        say('a file that is read, two calls:', n(), 'fills'); f.write_text('b'); self.wait_for(lambda: self.window(8, switches={'STREHL_DEFECT_MAP': str(f)}), 20); say('changed:', n(), 'fills')
        d = self.root / 'dump.bin'; a = n(); was = bench._fill
        def fill(*x, **y): d.write_text(str(time.time())); return was(*x, **y)
        with mock.patch.object(bench, '_fill', fill):
            for k in range(3):
                said, got = self.wait_for(lambda: self.window(8, switches={'STREHL_GLINT_LAYER_DUMP': str(d)}), 20)
        say('a file that the engine WRITES, three calls:', n() - a, 'fills', said[-200:] if not got else '')
for name in [n for n in dir(P) if n.startswith('test_') and n not in ('test_learn', 'test_run_a_part', 'test_names', 'test_cache', 'test_window_with_a_file')]: setattr(P, name, None)
r = unittest.TextTestRunner(verbosity=0, stream=io.StringIO()).run(unittest.TestSuite(P(n) for n in (sys.argv[1:] or ['test_learn', 'test_run_a_part', 'test_names', 'test_cache', 'test_window_with_a_file'])))
for t, e in r.failures + r.errors: say('ERROR', t.id().split('.')[-1], e[-700:])

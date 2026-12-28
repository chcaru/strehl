"""The merged tree: the cache rules of both lanes at once. render.fold with a restoration from a file, the made engine of test-bench-given.py."""
import importlib.util, os, pathlib, sys, unittest
sys.path.insert(0, 'G:/strehl-work/tb-review-wholejobs2/merged/scripts')
s = importlib.util.spec_from_file_location('g', 'G:/strehl-work/tb-review-wholejobs2/merged/scripts/test-bench-given.py'); T = importlib.util.module_from_spec(s); sys.modules['g'] = T; s.loader.exec_module(T)
say = lambda *a: print('   ', *a, file=sys.__stdout__, flush=True)
def caught(f):
    try: return f()
    except T.render.Refused as e: return str(e)
class B(T.Given):
    def test_x(self):
        f = lambda **k: self.heard(lambda: caught(lambda: T.render.fold(self.shots, program=self.program, switches={T.SWITCH: str(self.file)}, **k)))[0]
        short = lambda r: (('new' if r['again'] else 'kept') + ' ' + pathlib.Path(r['folder']).name[-34:] + ' ' + str(r['stopped'])[:60]) if isinstance(r, dict) else 'REFUSED ' + str(r)[:140]
        say('first', short(f())); say('again', short(f()))
        self.file.write_text('{"kernels": 4}'); say('other contents, same path', short(f())); say('again', short(f()))
        self.file.write_text('{"kernels": 3}'); say('the first contents back', short(f()))
        shot = self.shots / 'made-0.ARW'; t = shot.stat().st_mtime_ns; os.utime(shot, ns=(t + 5000, t + 5000)); say('a shot changed', short(f())); os.utime(shot, ns=(t, t))
        (self.engine / 'old').write_text(''); self.file.write_text('{"kernels": 5}'); say('an engine that passes over it', short(f()))
        (self.engine / 'old').unlink(); say('the same call, an engine that takes it', short(f()))
        # the file changes while the call waits its turn
        real = T.render.whole
        import contextlib
        @contextlib.contextmanager
        def late(*a, **k):
            with real(*a, **k) as c: self.file.write_text('{"kernels": 77}'); yield c
        self.file.write_text('{"kernels": 6}')
        with T.mock.patch.object(T.render, 'whole', late): say('changed while it waits', short(f()))
        r = T.render.home()/'renders'; say('all that lies there:', sorted(p.name[-30:] for p in r.rglob('hand-*') if p.is_dir()))
r = unittest.TextTestRunner(verbosity=0).run(unittest.TestSuite([B('test_x')]))

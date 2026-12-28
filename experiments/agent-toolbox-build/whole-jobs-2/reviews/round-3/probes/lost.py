"""Point 3: a render and a fill that are ended while a real reader holds the log (no mock), for 1 s and for 6 s."""
from base import *
import threading
class P(T.Whole):
    def hold(self, find, seconds):
        def f():
            p = self.until(find)
            with open(p, 'rb'): self.t0 = time.time(); held.set(); go_.wait(60); time.sleep(seconds)
        held, go_ = threading.Event(), threading.Event(); threading.Thread(target=f, daemon=True).start(); return go_
    def test_render(self):
        program = self.tiny(seconds=600)
        for s in (0, 1, 6):
            out = self.root / f'out{s}'; g = self.hold(lambda: next(iter(out.rglob('render.log')), None), s)
            real = pace.Started.__exit__
            def ex(self_, *a): r = real(self_, *a); g.set(); return r
            with mock.patch.object(pace.Started, '__exit__', ex), mock.patch.object(pace, 'LIMIT_S', 2), contextlib.redirect_stdout(io.StringIO()):
                try: r = render.fold(self.shots, program=program, out=out); got = 'gave ' + r['stopped']
                except BaseException as e: got = f'{type(e).__name__}: {e}'[:110]
            time.sleep(s); say(f'render ended, its log read for {s} s more:', got, '| on the disk', [str(p.relative_to(out))[-60:] for p in out.rglob('*') if p.is_file()])
    def test_fill(self):
        (self.engine / 'slow').write_text('600')
        for s in (0, 1, 6):
            (self.store / 'last-fill.log').write_text('OLD'); g = self.hold(lambda: next(iter(self.store.glob('fill-*.log')), None), s); real = pace.Started.__exit__
            def ex(self_, *a): r = real(self_, *a); g.set(); return r
            with mock.patch.object(pace.Started, '__exit__', ex), mock.patch.object(pace, 'LIMIT_S', 4), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                try: self.window(8 + 16 * s); got = 'gave'
                except BaseException as e: got = f'{type(e).__name__}: {e}'[:90]
            time.sleep(s); say(f'fill ended, its log read for {s} s more:', got, '| last-fill.log is', 'the OLD one' if (self.store / 'last-fill.log').read_text() == 'OLD' else 'its own', '| left', [p.name[:5] + '...' for p in self.store.glob('fill-*')])
go(P, 'test_render', 'test_fill')

"""Point 2: a read that fails for want of room, planted at one file at a time. Does render.fold, or window, start the engine?"""
from base import *
import errno
class P(T.Whole):
    def told(self, f):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            try: r = f(); return 'gave ' + str({k: r[k] for k in ('again', 'stopped')} if isinstance(r, dict) else type(r).__name__)
            except BaseException as e: return f'{type(e).__name__}: {e}'
    def test_fold(self):
        code, program = self.root / 'strehl-c.py', self.root / 'strehl-c.cmd'
        code.write_text('import pathlib, sys\nopen(pathlib.Path(__file__).with_name("starts"), "a").write("x")\npathlib.Path(sys.argv[sys.argv.index("--linear-master") + 1]).write_bytes(b"m" * 999)\n')
        program.write_text(self.program.read_text().replace('engine.py', code.name))
        starts = lambda: len((self.root / 'starts').read_text()) if (self.root / 'starts').exists() else 0
        fold = lambda: render.fold(self.shots, program=program, out=self.root / 'out')
        say('first:', self.told(fold), 'starts', starts()); say('again:', self.told(fold), 'starts', starts())
        real, rt = hashlib.file_digest, Path.read_text
        for what, err in (('no memory', MemoryError()), ('Windows: no memory (12)', OSError(errno.ENOMEM, 'Not enough space')), ('Windows 1455', OSError(22, 'The paging file is too small', None, 1455)), ('denied', PermissionError(13, 'denied'))):
            for name in ('master.tiff', 'strehl-c.cmd', 'run.json'):
                def fd(f, *a, _n=name, _e=err):
                    if Path(f.name).name == _n: raise _e
                    return real(f, *a)
                def rtx(self_, *a, _n=name, _e=err, **k):
                    if self_.name == _n: raise _e
                    return rt(self_, *a, **k)
                n = starts()
                with mock.patch.object(hashlib, 'file_digest', fd), mock.patch.object(Path, 'read_text', rtx), mock.patch.object(pace.time, 'sleep', lambda s: None):
                    say(f'kept render, {name} cannot be read, {what}:', self.told(fold)[:260], '| new starts', starts() - n)
        say('kept still:', self.told(fold), len(list((self.root / 'out').rglob('run.json'))))
        # a render that has just ended well, and whose master cannot be read at that moment
        fresh = lambda: render.fold(self.shots, program=program, out=self.root / 'out2')
        def fd(f, *a):
            if Path(f.name).name == 'master.tiff': raise MemoryError
            return real(f, *a)
        n = starts()
        with mock.patch.object(hashlib, 'file_digest', fd), mock.patch.object(pace.time, 'sleep', lambda s: None if s == 1 else time_sleep(s)): r = self.told(fresh)
        say('a whole render that ended WELL, its master unreadable then:', r, '| starts', starts() - n, '| left on the disk:', [str(p.relative_to(self.root)) for p in (self.root / 'out2').rglob('*') if p.is_file()], '| learnt:', len(list(self.locks.glob('measured/*'))))
        say('the same call again:', self.told(fresh), '| starts in all', starts() - n)
    def test_window(self):
        with contextlib.redirect_stdout(io.StringIO()): w = self.window()
        n = len(self.stacks()); rb = Path.read_bytes
        for what, err in (('MemoryError', MemoryError()), ('OSError 12', OSError(errno.ENOMEM, 'Not enough space')), ('denied', PermissionError(13, 'denied'))):
            for name in ('asked', 'window.json', 'fill.json'):
                def r(self_, *a, _e=err, _n=name, once=[0]):
                    if self_.parent.name == _n or self_.name == _n: raise _e
                    return rb(self_, *a)
                n = len(self.stacks())
                with mock.patch.object(Path, 'read_bytes', r): got = self.told(self.window)
                say(f'kept window, {name} unreadable, {what}:', got[:200], '| new fills', len(self.stacks()) - n)
time_sleep = time.sleep
go(P, 'test_fold', 'test_window')

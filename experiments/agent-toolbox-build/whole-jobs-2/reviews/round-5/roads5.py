"""New roads of round five, in the frame of roads.py: `roads5.py [-v] [a word of the road]`"""
import pathlib
_s = (pathlib.Path(__file__).parent / 'roads.py').read_text('utf-8'); _cut = _s.index('COUNT, VERBOSE = ')
exec(compile(_s[:_cut], 'roads.py', 'exec'))
ROADS.clear()
import errno, re
SCAN, SEEN = os.scandir, Place.seen
def seen(self):
    with mock.patch.object(os, 'scandir', SCAN): return SEEN(self)          # a road below blinds it
Place.seen = seen
guid = lambda drive: (lambda b: (ctypes.windll.kernel32.GetVolumeNameForVolumeMountPointW(drive + '\\', b, 80), b.value)[1])(ctypes.create_unicode_buffer(80))
def device(drive):
    b = ctypes.create_unicode_buffer(300); ctypes.windll.kernel32.QueryDosDeviceW(drive, b, 300); return b.value
MORE = {'by the number of its disk': lambda t: guid(t.one.drive) + str(t.one)[3:], 'by its device': lambda t: '\\\\?\\GLOBALROOT' + device(t.one.drive) + str(t.one)[2:],
        'below it, by its device': lambda t: '\\\\?\\GLOBALROOT' + device(t.one.drive) + str(t.one)[2:] + '\\new',
        'over the network, IPv6': lambda t: '\\\\--1.ipv6-literal.net\\' + str(t.one).replace(':', '$', 1), 'dots at the end of a middle name': lambda t: str(t.captures) + '..\\' + t.one.name,
        'four levels below it': lambda t: t.one / 'a/b/c/d', 'its shots one level down': lambda t: (shutil.move(t.one / 'made-0.ARW', (t.one / 'planes').mkdir() or t.one / 'planes'), (t.one / 'made-1.ARW').unlink(), t.one)[2]}
for how, spell in MORE.items():
    for name in NAMES:
        ROADS.append((f'{name} is it {how}', lambda t, spell=spell, name=name: (os.environ.update({name: str(spell(t))}), t.calls())[1]))
    ROADS.append((f'out=, trace=, store= are it {how}', lambda t, spell=spell: (lambda at: {'fold out=': lambda: t.fold(out=at), 'attend trace=': lambda: t.attended(trace=pathlib.Path(at) / 'trace.txt'),
        'window store=': lambda: t.window(store=pathlib.Path(at))})(spell(t))))


def says(name, *words, cwd=None, env=None):
    def f(t):
        fill = lambda w: str(w).replace('ONE', str(t.one)).replace('UP', str(t.captures))
        made = t.root / 'strehl-maker.py'
        made.write_text(made.read_text() + 'import os\nfor n in ("LOCALAPPDATA", "TEMP"):\n    p = pathlib.Path(os.environ[n]); p.is_dir() and (p / "cache.txt").write_text("x")\n')
        command = [str(t.make), 'stack', str(t.shots), *map(fill, words)]
        return {'run': lambda: render.run('job', 2, command, cwd=cwd and fill(cwd), env=env and {k: fill(v) for k, v in env.items()})}
    ROADS.append(('run: ' + name, f))
M = '--linear-master', 'm.tiff'
for flag in ('--photometric', '--gate', '--fwhm-that-nobody-knows', '-v', '--region-recipe', '--recipe', '--'):
    says(f'--out behind {flag}, which may have no value', flag, '--out', 'ONE\\p.tiff', '--linear-master', 'UP\\..\\m.tiff')
says('-- before all', '--', '--out', 'ONE\\p.tiff', '--linear-master', 'ONE\\m.tiff')
says('--out twice, the first is mine', '--out', 'UP\\..\\p.tiff', '--out', 'ONE\\p.tiff', '--linear-master', 'UP\\..\\m.tiff')
says('cwd= is it, a plain name', '--out', 'p.tiff', *M, cwd='ONE')
says('cwd= is it, a map by a plain name', '--index-map', 'x.png', '--out', 'UP\\..\\p.tiff', '--linear-master', 'UP\\..\\m.tiff', cwd='ONE')
says('env= a plain name for the settings, cwd= above', '--out', 'UP\\..\\p.tiff', '--linear-master', 'UP\\..\\m.tiff', cwd='UP', env={'LOCALAPPDATA': 'one long name'})
says('env= in small letters', '--out', 'UP\\..\\p.tiff', '--linear-master', 'UP\\..\\m.tiff', env={'localappdata': 'ONE'})
says('env= TEMP', '--out', 'UP\\..\\p.tiff', '--linear-master', 'UP\\..\\m.tiff', env={'TEMP': 'ONE'})


@road('run: the options stand before the word stack')
def _(t): return {'run': lambda: render.run('job', 2, [str(t.make), '--quiet', 'stack', str(t.shots), '--out', str(t.one / 'p.tiff'), '--linear-master', str(t.one / 'm.tiff')])}

def blind(kind):
    """A folder of shots that cannot be listed for a while: what a PC without memory says, or a network that is slow. A plain folder can."""
    def f(t):
        real = os.scandir
        def scan(p='.'):
            if os.path.realpath(p).casefold() == str(t.one).casefold(): raise kind(p)
            return real(p)
        p = mock.patch.object(closed.os, 'scandir', scan); p.start(); t.addCleanup(p.stop)
        at = t.one / 'new'
        def named(name, call):
            def go():
                with mock.patch.dict(os.environ, {name: str(at)}): return call()
            return go
        (at).mkdir()
        return {f'{n}, {c}': named(n, call) for n in NAMES for c, call in t.calls().items()} | {'fold out=': lambda: t.fold(out=at), 'window store=': lambda: t.window(store=at),
                'attend trace=': lambda: t.attended(trace=at / 'trace.txt'), 'run --out': lambda: t.run_('--out', str(at / 'p.tiff'), '--linear-master', str(at / 'm.tiff'))}
    return f
ROADS.append(('it cannot be listed, access denied, and a folder below it is named', blind(lambda p: PermissionError(13, 'Access is denied', str(p)))))
ROADS.append(('it cannot be listed, no memory (1450), and a folder below it is named', blind(lambda p: OSError(22, 'Insufficient system resources', str(p), 1450))))


@road('the engine itself names it as the kept window')
def _(t):
    text = (t.engine / 'engine.py').read_text('utf-8')
    (t.engine / 'engine.py').write_text(text.replace("print('kept window", "print('kept window     : " + str(t.one).replace('\\', '\\\\') + " (1 GB)');print('kept window").replace('print(f\'kept window', "print('kept window     : " + str(t.one).replace('\\', '\\\\') + " (1 GB)');print(f'kept window"), 'utf-8')
    say('       the engine names it:', str(t.one).replace('\\', '\\\\') in (t.engine / 'engine.py').read_text('utf-8'))
    return {'window': t.window}

for how, at in (('that will be the render', 'NAME'), ('that a render before me left', 'NAME.part-1'), ('of this very program number', f'NAME.part-{os.getpid()}')):
    def f(t, at=at):
        with contextlib.redirect_stdout(io.StringIO()): got = Path(t.fold()['folder'])
        shutil.rmtree(got); link = junction(got.with_name(at.replace('NAME', got.name)), t.one)
        return {'fold': t.fold}
    ROADS.append((f'a junction to it has the name of the folder {how}', f))
for its in ('NAME', f'NAME.part-{os.getpid()}'):
    def f(t, its=its):
        with contextlib.redirect_stdout(io.StringIO()): got = Path(t.fold()['folder'])
        shutil.rmtree(got); junction(t.root / 'home/work' / its.replace('NAME', got.name), t.one)
        return {'fold': t.fold}
    ROADS.append((f'a junction to it lies in work, called {its[4:] or "as the render"}'.replace(str(os.getpid()), '<its number>'), f))


@road('gpu.lock of the lock folder is a junction to it, and a dead program is said to hold it')
def _(t):
    (t.one / 'owner.txt').write_text('a job\nborn 999999 1700000000.123\n'); junction(t.locks / 'gpu.lock', t.one)
    return t.calls()

@road('the sign of the lock folder is a hard link to a file there')
def _(t):
    (t.one / 'owner.txt').write_text('raised by a whole job of the bench\nborn 999999 1700000000.123\n'); os.link(t.one / 'owner.txt', t.locks / 'quiet.flag')
    return {k: v for k, v in t.calls().items() if k in ('held', 'fold')}

@road('the notes of time in the lock folder are hard links to a shot')
def _(t):
    (t.locks / 'whole').mkdir()
    for n in ('.since', '.pause'): os.link(t.one / 'made-0.ARW', t.locks / 'whole' / n)
    return t.calls()

@road('shots come into the store while the engine fills')
def _(t):
    at = t.captures / 'two'; at.mkdir()
    real = pace.Started.__exit__
    def leave(its, *a):
        real(its, *a); (at / 'made-0.ARW').write_bytes(b'x')
        global CAME; CAME = {p.name for p in at.iterdir()}
    p = mock.patch.object(pace.Started, '__exit__', leave); p.start(); t.addCleanup(p.stop)
    def call():
        try: return t.window(store=at)
        finally: say('       lay there when they came:', sorted(CAME), '| lies there after:', sorted(x.name for x in at.iterdir()))
    return {'window store=': call}

@road('shots come into the renders of this stack while the engine runs')
def _(t):
    at = t.root / 'home/renders' / render.find(t.shots)[0]
    real = pace.Started.__exit__
    def leave(its, *a):
        real(its, *a); (at / 'made-0.ARW').write_bytes(b'x')
    p = mock.patch.object(pace.Started, '__exit__', leave); p.start(); t.addCleanup(p.stop)
    def call():
        try: return t.fold()
        finally: say('       the shot is there:', (at / 'made-0.ARW').exists(), sorted(x.name[-20:] for x in at.iterdir()))
    return {'fold': call}

@road('the trace: its folder becomes one while the job waits')
def _(t):
    at = t.captures / 'two'; at.mkdir()
    def job():
        (at / 'made-0.ARW').write_bytes(b'x'); was = (at / 'trace.txt').read_bytes() if (at / 'trace.txt').exists() else None
        for g in pace._guests: g.wrote = 0; g.write('runs', time.time() + 99)
        say('       the trace grew among shots:', ((at / 'trace.txt').read_bytes() if (at / 'trace.txt').exists() else None) != was)
    return {'attend': lambda: bench.attend(job, trace=at / 'trace.txt')}

@road('real-fill.py --window names a window whose note says that its shots lie there')
def _(t):
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): w = t.window()
    f = w.folder / 'fill.json'; its = json.loads(f.read_text()); its['stack'] = str(t.one); f.write_text(json.dumps(its))
    script = str(Path(S).parent / 'experiments/agent-toolbox-build/whole-jobs-2/real-fill.py')
    def go():
        p = subprocess.run([sys.executable, '-B', script, '--window', str(w.folder), '--at', '400', '400', '--size', '16', '--store', str(t.root / 'keeper'), '--program', str(t.program), '--sha256', hashlib.sha256(t.program.read_bytes()).hexdigest()], capture_output=True, text=True)
        say('      ', p.returncode, (p.stdout + p.stderr).strip().splitlines()[-1][:200])
    return {'real-fill': go}
exec(compile(_s[_cut:], 'roads.py', 'exec'))

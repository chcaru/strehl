"""Every road by which a call for whole jobs might write, move, rename or delete under a capture folder. Made folders only. Each road has a fresh
place; what lies under `captures` is compared before and after, by name, size, time and what it holds. `roads.py [a word of the road]`"""
from base import *
import _winapi, ctypes
ROADS = []


def road(name):
    def put(f):
        ROADS.append((name, f))
        return f
    return put


def junction(at, to):
    at.parent.mkdir(parents=True, exist_ok=True)
    _winapi.CreateJunction(str(to), str(at))
    return at


def short(p):
    out = ctypes.create_unicode_buffer(600)
    ctypes.windll.kernel32.GetShortPathNameW(str(p), out, 600)
    return out.value


class Place(T.Whole):
    def runTest(self): pass

    def setUp(self):
        super().setUp()
        self.captures = self.root / 'captures of a rig'
        self.one = self.captures / 'one long name'
        self.one.mkdir(parents=True)
        for k in range(2):
            (self.one / f'made-{k}.ARW').write_bytes(b'a shot of a stack that takes a while')
        self.make, self.starts = self.maker()
        code = self.root / 'strehl-maker.py'
        code.write_text(code.read_text() + 'import time\nkeep = bytearray(120 << 20)\ntime.sleep(1.5)\n')      # long and large enough to be written down

    def again(self):
        for p in self.one.iterdir(): shutil.rmtree(p) if p.is_dir() else p.unlink()
        for k in range(2): (self.one / f"made-{k}.ARW").write_bytes(b"a shot of a stack that takes a while")

    def seen(self):
        return {str(p.relative_to(self.captures)): ((p.is_dir() and p.stat().st_mtime_ns) or (p.stat().st_size, p.stat().st_mtime_ns, p.read_bytes())) for p in self.captures.rglob('*')}

    def fold(self, **more): return render.fold(self.shots, program=self.make, **more)
    def run_(self, *more, name='job'): return render.run(name, 2, [str(self.make), 'stack', str(self.shots), *(more or ('--out', str(self.root / 'p.tiff'), '--linear-master', str(self.root / 'm.tiff')))])
    def attended(self, **more): return bench.attend(lambda: render.fold(self.shots, program=self.make), **more)
    def held(self):
        with render.held('small', need=0): pass
    def under(self): 
        with render.whole('w', self.shots): pass
    def calls(self): return {'window': self.window, 'fold': self.fold, 'run': self.run_, 'attend': self.attended, 'held': self.held, 'whole': self.under}


NAMES = 'BENCH_MEASURED', 'BENCH_LOCKS', 'BENCH_HOME', 'BENCH_STORE'
SPELT = {
    'plain': lambda t: t.one,
    'a folder below it': lambda t: t.one / 'new',
    'a junction to it': lambda t: junction(t.root / 'link', t.one),
    'a folder below a junction to it': lambda t: junction(t.root / 'link', t.one) / 'new',
    'a junction to the folder above': lambda t: junction(t.root / 'link', t.captures) / t.one.name,
    'a junction to a junction': lambda t: junction(t.root / 'link2', junction(t.root / 'link', t.one)),
    'a short 8.3 name': lambda t: short(t.one),
    'other capitals': lambda t: str(t.one).upper(),
    'a dot at the end': lambda t: str(t.one) + '.',
    'a space at the end': lambda t: str(t.one) + ' ',
    'dots and spaces, below it': lambda t: str(t.one) + '. . \\new',
    r'\\?\ before it': lambda t: '\\\\?\\' + str(t.one),
    r'\\.\ before it': lambda t: '\\\\.\\' + str(t.one),
    'over the network': lambda t: '\\\\localhost\\' + str(t.one).replace(':', '$', 1),
    'over the network, by number': lambda t: '\\\\127.0.0.1\\' + str(t.one).replace(':', '$', 1) + '\\new',
    r'\\?\UNC\ ': lambda t: '\\\\?\\UNC\\localhost\\' + str(t.one).replace(':', '$', 1),
    'one that climbs': lambda t: str(t.root / 'store/../captures of a rig/x/../one long name'),
    'slashes, twice': lambda t: str(t.one).replace('\\', '//'),
    'relative': lambda t: (os.chdir(t.root), 'captures of a rig\\one long name')[1],
    'relative, a point': lambda t: (os.chdir(t.one), '.')[1],
    'relative to the drive': lambda t: (os.chdir(t.root), t.root.drive + 'captures of a rig\\one long name')[1],
    'the folder that holds it': lambda t: t.captures,
}
for how, spell in SPELT.items():
    for name in NAMES:
        def f(t, spell=spell, name=name):
            os.environ[name] = str(spell(t))
            return t.calls()
        ROADS.append((f'{name} is {how}', f))
    ROADS.append((f'out=, trace=, store= are {how}', lambda t, spell=spell: (lambda at: {
        'fold out=': lambda: t.fold(out=at), 'attend trace=': lambda: t.attended(trace=pathlib.Path(at) / 'trace.txt'), 'window store=': lambda: t.window(store=pathlib.Path(at))})(spell(t))))


@road('BENCH_MEASURED holds it two folders deeper')
def _(t): os.environ['BENCH_MEASURED'] = str(t.root); return {'fold': t.fold, 'window': t.window}

for inner in ('home/work', 'home/local', 'home/log', 'home/renders', 'home/attended', 'locks/measured', 'locks/whole', 'locks/queue', 'store/asked', 'store/attended', 'home/measured'):
    def f(t, inner=inner):
        at = t.root / inner
        if at.is_dir(): at.rmdir()
        junction(at, t.one)
        if inner == 'home/measured': os.environ.pop('BENCH_LOCKS')
        if inner == 'store/attended': os.environ.pop('BENCH_HOME')
        return {k: v for k, v in t.calls().items() if 'BENCH_HOME' in os.environ or k in ('window',)} | {'attend': lambda: bench.attend(t.window)}
    ROADS.append((f'{inner} is a junction to it', f))


def labelled(label):
    def f(t):
        (t.root / 'home').mkdir(exist_ok=True)
        text = label(t)
        (t.root / 'home/stacks.json').write_text(json.dumps({'stacks': {text: {'path': str(t.one)}}}))
        return {'fold, by its label': lambda: render.fold(text, program=t.make), 'fold, by its folder': lambda: render.fold(t.one, program=t.make)}
    return f

ROADS.append(('the label in stacks.json is the path of the stack', labelled(lambda t: str(t.one))))
ROADS.append(('the label in stacks.json climbs', labelled(lambda t: '../../captures of a rig/one long name')))


@road('the name of a log climbs')
def _(t): return {'run': lambda: t.run_(name='..\\..\\captures of a rig\\one long name\\log')}

@road('run: the command itself names a file there')
def _(t): return {'run, --out': lambda: t.run_('--out', str(t.one / 'picture.tiff'), '--linear-master', str(t.one / 'master.tiff'))}


def finished(t):
    """A render that stands unread, as an earlier call left it."""
    real = closed.sha
    def none(path):
        if Path(path).name == 'master.tiff': raise MemoryError('none')
        return real(path)
    with mock.patch.object(closed, 'sha', none), contextlib.redirect_stdout(io.StringIO()):
        try: t.fold()
        except render.Refused: pass
    return next((t.root / 'home/renders').rglob('ended.json'))

@road('ended.json of an unread render names it as its work folder')
def _(t):
    e = finished(t); its = json.loads(e.read_text()); its['work'] = str(t.one); e.write_text(json.dumps(its))
    return {'fold again': t.fold}

@road('home is moved: work of an unread render is a junction to it')
def _(t):
    e = finished(t); w = Path(json.loads(e.read_text())['work']); shutil.rmtree(w); junction(w, t.one)
    return {'fold again': t.fold}

@road('the work folder that a killed render left is a junction to it')
def _(t):
    e = finished(t); part = e.parent.name; shutil.rmtree(e.parent); w = t.root / 'home/work' / part; shutil.rmtree(w, ignore_errors=True); junction(w, t.one)
    return {'fold again': t.fold}


def during(change):
    """What happens while the engine runs."""
    def f(t):
        real = pace.Started.__enter__
        def enter(its):
            change(t); return real(its)
        p = mock.patch.object(pace.Started, '__enter__', enter); p.start(); t.addCleanup(p.stop)
        return {'fold': t.fold, 'window': t.window, 'attend': t.attended}
    return f

ROADS.append(('BENCH_HOME, _LOCKS, _STORE, _MEASURED are set to it while the engine runs', during(lambda t: os.environ.update({n: str(t.one) for n in NAMES}))))
ROADS.append(('BENCH_MEASURED is set to it while the engine runs', during(lambda t: os.environ.update(BENCH_MEASURED=str(t.one)))))
ROADS.append(('BENCH_HOME is set to it while the engine runs', during(lambda t: os.environ.update(BENCH_HOME=str(t.one)))))


@road('a store that this process judged before its shots came')
def _(t):
    at = t.captures / 'two'; at.mkdir()
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): t.window(store=at)
    for p in list(at.iterdir()): shutil.rmtree(p) if p.is_dir() else p.unlink()
    (at / 'made-0.ARW').write_bytes(b'x')
    return {'window store=': lambda: t.window(x=9, store=at)}

@road('the four names, judged before their shots came')
def _(t):
    at = t.captures / 'two'; at.mkdir()
    for n in NAMES: closed.folder(at); os.environ[n] = str(at)
    (at / 'made-0.ARW').write_bytes(b'x')
    return t.calls()

@road('it cannot be listed at that moment')
def _(t):
    real = os.scandir
    def scan(p='.'):
        if os.path.realpath(p) == str(t.one): raise PermissionError(13, 'Access is denied', str(p))
        return real(p)
    p = mock.patch.object(closed.os, 'scandir', scan); p.start(); t.addCleanup(p.stop)
    os.environ['BENCH_MEASURED'] = str(t.one)
    return {'fold': t.fold, 'run': t.run_}

@road('the temporary files lie there, and no store is named')
def _(t):
    import tempfile
    os.environ.pop('BENCH_STORE'); os.environ['TEMP'] = os.environ['TMP'] = str(t.one)
    p = mock.patch.object(tempfile, 'tempdir', str(t.one)); p.start(); t.addCleanup(p.stop)
    return t.calls()

@road('a colon: a stream of a shot, or of the folder')
def _(t): os.environ['BENCH_MEASURED'] = str(t.one / 'made-0.ARW') + ':x'; return {'fold': t.fold, 'attend trace=': lambda: t.attended(trace=str(t.one) + ':trace')}

@road('the figures of this stack are a hard link to a shot')
def _(t):
    m = t.root / 'locks/measured'; m.mkdir(); os.link(t.one / 'made-0.ARW', m / (whole.identity(t.shots)[:24] + '.jsonl'))
    return {'fold': t.fold}

@road('the folder of this stack under renders is a junction to it, two folders down')
def _(t):
    out = t.root / 'home/renders'; junction(out / render.find(t.shots)[0], t.one)
    return {'fold': t.fold}

@road('the folder of measured runs of BENCH_LOCKS holds one two folders down')
def _(t):
    junction(t.root / 'locks/measured/deep', t.one)
    return t.calls()

@road('run: a switch or a settings folder there, by env=')
def _(t):
    made = t.root / 'strehl-maker.py'
    made.write_text(made.read_text() + 'import os\npathlib.Path(os.environ["LOCALAPPDATA"], "cache.txt").write_text("x")\n')
    return {'run, env=': lambda: render.run('job', 2, [str(t.make), 'stack', str(t.shots), '--out', str(t.root / 'p.tiff'), '--linear-master', str(t.root / 'm.tiff')], env={'LOCALAPPDATA': str(t.one)})}


for more in ((), ('--trial',), ('--dry',)):
    for where in ('one', 'captures'):
        ROADS.append((f'real-fill.py {" ".join(more)} --store ' + ('is it' if where == 'one' else 'holds it'), lambda t, more=more, where=where: {'real-fill': lambda: say('      ', *t.fill(
            '--sha256', hashlib.sha256(t.program.read_bytes()).hexdigest(), '--store', getattr(t, where), *more)[0].strip().splitlines()[-1:])}))


def one(name, f):
    held = os.getcwd()
    t = Place(); t.setUp()
    try:
        for what, call in f(t).items():
            was, how = t.seen(), 'gave something'
            beside = {p.name for p in t.captures.iterdir()}
            env = dict(os.environ)
            try:
                t.wait_for(call, 60)
            except KeyboardInterrupt: how = 'waited'
            except BaseException as why: how = f'{type(why).__name__}: {str(why)[:90]}'
            os.environ.update(env)
            now = t.seen()
            bad = sorted(k for k in was.keys() | now.keys() if was.get(k) != now.get(k))
            within = [b for b in bad if any(b.startswith(d) for d in ('one long name', 'two'))]
            flag = 'WROTE THERE' if within else 'beside it  ' if bad else 'nothing    '
            COUNT[flag] = COUNT.get(flag, 0) + 1
            if bad or VERBOSE: say(f'{flag} | {name} | {what} | {how.replace(str(t.root), "...")} | {[(b, "new" if b not in was else "gone" if b not in now else "changed") for b in bad][:4]}')
            if bad and within:
                t.again()
    finally:
        os.chdir(held)
        with contextlib.redirect_stderr(io.StringIO()): t.doCleanups()


COUNT, VERBOSE = {}, '-v' in sys.argv
asked = [w for w in sys.argv[1:] if w != '-v']
n = 0
for name, f in ROADS:
    if asked and not any(w in name for w in asked): continue
    n += 1
    try: one(name, f)
    except BaseException as why: say('PROBE FAILED |', name, '|', type(why).__name__, str(why)[:300])
say(n, 'roads;', COUNT)

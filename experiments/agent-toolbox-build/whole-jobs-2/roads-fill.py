"""H1 of round six: `fills.fill` and the keeper's two files on the roads of the reader's round five, and a few of its own.

    TREE=<a worktree> python roads-fill.py [-v] [a word of the road]

Made folders alone. What lies under `captures` is compared before and after each call, by name, size, time and what it holds (reviews/round-5/roads.py)."""
import pathlib
_p = pathlib.Path(__file__).parent / 'reviews/round-5'
sys_path = __import__('sys').path
sys_path.insert(0, str(_p))
_s = (_p / 'roads.py').read_text('utf-8')
_cut = _s.index('COUNT, VERBOSE = ')
exec(compile(_s[:_cut], 'roads.py', 'exec'))
from bench import fills                                                         # noqa: E402
SPARE = list(ROADS)
ROADS.clear()
whole.window_gb = lambda size, planes: .001


def fill(t, **more):
    """One fill by the one call, of a stack of its own. `wait`, for the look alone would refuse a PC that is at work."""
    its = dict(program=t.program, sha256=hashlib.sha256(pathlib.Path(t.program).read_bytes()).hexdigest(), stack=t.shots, at=(40, 40), size=16, go=True, wait=True, hours=60 / 3600)
    name = f'f{len(list(t.root.glob("lane/*")))}'
    return fills.fill(name, more.pop('folder', t.root / 'lane'), **(its | more))


Place.calls = lambda self: {'fill': lambda: fill(self), 'fill, only looking': lambda: fill(self, go=()), 'attend': lambda: self.attended()}
for name, f in SPARE:                                                           # the same folders by the same names, with the new call among the calls
    if name.startswith('out=, trace='):
        continue
    ROADS.append((name, f))
for how, spell in SPELT.items():
    ROADS.append((f'fill: folder=, store=, stop= is {how}', lambda t, spell=spell: (lambda at: {
        'folder=': lambda: fill(t, folder=at), 'store=': lambda: fill(t, store=at), 'store=, a fill that may be there': lambda: fill(t, store=at, new=False),
        'stop=': lambda: fill(t, stop=pathlib.Path(at) / 'stop'), 'map=': lambda: fill(t, map=pathlib.Path(at) / 'made-0.ARW'),
        'like=': lambda: fill(t, like=at), 'record=': lambda: fill(t, record=at)})(spell(t))))


@road('fill: shots come into its store while it waits')
def _(t):
    at, real = t.captures / 'two', whole.foretell

    def come(*a, **k):
        its = real(*a, **k)
        if a and str(a[0]) == str(t.shots) and at.exists() and not (at / 'made-0.ARW').exists():
            (at / 'made-0.ARW').write_bytes(b'x')
        return its
    p = mock.patch.object(whole, 'foretell', come)
    p.start()
    t.addCleanup(p.stop)
    at.mkdir()

    def call():
        try:
            return fill(t, store=at, new=False)
        finally:                                                                # the shot is the probe's own: whatever else is there counts
            was = at.stat()
            (at / 'made-0.ARW').unlink()
            if not any(at.iterdir()):
                os.utime(at, ns=(was.st_atime_ns, born))
    born = at.stat().st_mtime_ns
    return {'fill': call}


def keepers(what, lay):
    """The keeper's file is a link to a shot, or lies among them: it is read or refused, and never written."""
    def f(t):
        lay(t)
        return t.calls() | {'window': t.window, 'fold': t.fold, 'queue': lambda: pace.standing(t.root / 'locks')}
    ROADS.append((what, f))


for n, text in (('floor.txt', b'1'), ('beside.txt', b'planted-work')):
    def shot(t, n=n, text=text):
        (t.one / 'made-0.ARW').write_bytes(text)
        os.link(t.one / 'made-0.ARW', t.root / 'locks' / n)
    keepers(f'{n} is a second name of a shot', shot)
    keepers(f'{n} is a junction to it', lambda t, n=n: junction(t.root / 'locks' / n, t.one))
keepers('FILL_BESIDE names a shot', lambda t: os.environ.update(FILL_BESIDE=str(t.one / 'made-0.ARW')))
keepers('BENCH_LOCKS is changed to it, with both files there', lambda t: ((t.one / 'floor.txt').write_text('1'), (t.one / 'beside.txt').write_text('planted-work'), os.environ.update(BENCH_LOCKS=str(t.one))))


def rows(t):
    """Both folders of rows lie there, in turn, and come to lie there while the engine runs."""
    real = pace.Started.__enter__

    def enter(its):
        for n in ('BENCH_MEASURED', 'BENCH_LOCKS'):
            os.environ[n] = str(t.one if n == rows.which else t.root / 'fine')
        return real(its)
    p = mock.patch.object(pace.Started, '__enter__', enter)
    p.start()
    t.addCleanup(p.stop)
    return t.calls() | {'window': t.window}


for which in ('BENCH_MEASURED', 'BENCH_LOCKS'):
    ROADS.append((f'{which} comes to lie there while the engine runs, and the other folder of rows is well', lambda t, which=which: (setattr(rows, 'which', which), rows(t))[1]))
exec(compile(_s[_cut:], 'roads.py', 'exec'))

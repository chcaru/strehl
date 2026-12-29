"""New roads of the delta, in the frame of roads5.py: `roads6.py [-v] [a word of the road]`. `run`, walked by the engine's own lists, and every look that is refused."""
import pathlib
_p = pathlib.Path(__file__).parent; _s = (_p / 'roads.py').read_text('utf-8'); _cut = _s.index('COUNT, VERBOSE = ')
_f = (_p / 'roads5.py').read_text('utf-8'); exec(compile(_f[:_f.index("M = '--linear-master'")], 'roads5.py', 'exec'))
ROADS.clear()
M = '--out', 'UP\\..\\p.tiff', '--linear-master', 'UP\\..\\m.tiff'
def many(name, rows):
    """One road, many calls: {what: (the word for stack, words, env, cwd)}"""
    def f(t):
        fill = lambda w: str(w).replace('ONE', str(t.one)).replace('UP', str(t.captures))
        made = t.root / 'strehl-maker.py'
        made.write_text(made.read_text() + 'import os, re\nfor n, v in os.environ.items():\n    if re.match("STREHL_", n) and v and n not in ("STREHL_CACHE_DIR",) and not v.isdigit():\n'
            '        try: p = pathlib.Path(v); (p / "x.txt" if p.is_dir() else p).write_text("x")\n        except OSError: pass\n')
        return {what: (lambda sub=sub, words=words, env=env, cwd=cwd: render.run('job', 2, [str(t.make), sub, str(t.shots), *map(fill, words)], cwd=cwd and fill(cwd), env=env and {k: fill(v) for k, v in env.items()}))
                for what, (sub, words, env, cwd) in rows.items()}
    ROADS.append((name, f))
KNOWN = render.options()
rows = {}
for o, kind in KNOWN.items():
    if o in ('--out', '-o'): continue
    rows[f'{o} --out='] = ('stack', [o, '--out=ONE\\p.tiff', '--linear-master=UP\\..\\m.tiff'], None, None)
    rows[f'merge {o} -oX'] = ('merge', [o, '-oONE\\p.tiff', '--linear-master=UP\\..\\m.tiff'], None, None)
many('run: --out= and -oX behind each option of the engine', rows)
many('run: twice, joined, quoted', {'first mine, then its': ('stack', ['--out=UP\\..\\p.tiff', '--out=ONE\\p.tiff', '--linear-master', 'UP\\..\\m.tiff'], None, None),
    'first its, then mine': ('stack', ['--out', 'ONE\\p.tiff', *M], None, None), '--photometric twice': ('stack', ['--photometric', '--photometric', '--out', 'ONE\\p.tiff', *M[2:]], None, None),
    '--photometric=on': ('stack', ['--photometric=on', '-o', 'ONE/p.tiff', *M[2:]], None, None), '--photometric= empty': ('stack', ['--photometric=', '--out', 'ONE\\p.tiff', *M[2:]], None, None),
    '--gate -1 --out': ('stack', ['--gate', '-1', '--out', 'ONE\\p.tiff', *M[2:]], None, None), '--gate 1 -2 3 --out': ('stack', ['--gate', '1', '-2', '3', '--out', 'ONE\\p.tiff', *M[2:]], None, None),
    'an empty word before': ('stack', ['--merge', '', '--out', 'ONE\\p.tiff', *M[2:]], None, None), 'a file of words, @x': ('stack', ['@ONE\\notes.txt', *M], None, None),
    'relative, and cwd= is it': ('stack', ['--out=.\\p.tiff', *M[2:]], None, 'ONE'), 'up and down': ('stack', ['--out', 'UP\\none\\..\\one long name\\p.tiff', *M[2:]], None, None),
    'the master alone': ('merge', ['--out', 'UP\\..\\p.tiff', '--linear-master', 'ONE\\m.tiff'], None, None), 'a slash that leads': ('stack', ['--out', '//?/ONE/p.tiff', *M[2:]], None, None)})
REG = closed._register(); PATHS = [n for n, v in REG.items() if isinstance(v, dict) and v.get('form') == 'path' and v.get('stage') == 'machine' and n not in closed.READ_ONLY]
many('run: each switch that names a place, five ways', {f'{n} {how}': ('stack', [*M], {n if how != 'small' else n.lower(): v}, cwd) for n in PATHS for how, v, cwd in (
    ('its file', 'ONE\\x.png', None), ('small', 'ONE\\x.png', None), ('a plain name, cwd=', 'x.png', 'ONE'), ('slashes', 'ONE/x.png', None), ('the folder', 'ONE', None))})
many('run: --set', {f'{n}': ('stack', [*M, '--set', f'{n}=ONE\\x.png'], None, None) for n in PATHS[:6]} | {'--set= joined': ('stack', [*M, f'--set={PATHS[0]}=ONE\\x.png'], None, None),
    '--set small': ('stack', [*M, '--set', f'{PATHS[0].lower()}=ONE\\x.png'], None, None)})
many('run: a switch that nobody registered, a plain name, cwd= is it', {'plain': ('stack', [*M], {'STREHL_SOMETHING_NEW': 'x.png'}, 'ONE')})


@road('run: the source of the engine cannot be read, and --window-store is it')
def _(t):
    real = pathlib.Path.read_text
    def read(p, *a, **k):
        if p.name == 'lib.rs': raise OSError(22, 'Insufficient system resources', str(p), 1450)
        return real(p, *a, **k)
    p = mock.patch.object(pathlib.Path, 'read_text', read); p.start(); t.addCleanup(p.stop)
    return {'--window-store': lambda: t.run_('--out', str(t.root / 'p.tiff'), '--linear-master', str(t.root / 'm.tiff'), '--window-store', str(t.one)),
            '--out': lambda: t.run_('--srgb', '--out', str(t.one / 'p.tiff'), '--linear-master', str(t.root / 'm.tiff'))}


def refused(what, patch):
    """Each look of the bench is refused with this error at the folder of shots; a place below it is named"""
    def f(t):
        at = t.one / 'new'; at.mkdir()
        for p in patch(t): p.start(); t.addCleanup(p.stop)
        def named(name, call):
            def go():
                with mock.patch.dict(os.environ, {name: str(at)}): return call()
            return go
        return {f'{n}, {c}': named(n, call) for n in NAMES for c, call in t.calls().items() if c in ('window', 'fold', 'held')} | {'fold out=': lambda: t.fold(out=at), 'window store=': lambda: t.window(store=at),
                'attend trace=': lambda: t.attended(trace=at / 'trace.txt'), 'discard': lambda: closed.discard(at), 'away': lambda: pace.away(at / 'x')}
    ROADS.append((what, f))
def scans(error):
    def patch(t):
        real = os.scandir
        def scan(p='.'):
            if os.path.realpath(p).casefold() == str(t.one).casefold(): raise error(p)
            return real(p)
        return [mock.patch.object(closed.os, 'scandir', scan), mock.patch.object(closed.time, 'sleep', lambda s: None)]
    return patch
for no in (5, 21, 32, 53, 59, 64, 121, 170, 1167, 1326, 1392, 1450, 1455, 4390):         # denied, not ready, shared, the network, a broken folder, no memory
    refused(f'it cannot be listed: Windows {no}', scans(lambda p, no=no: OSError(22, 'planted', str(p), no)))
refused('it cannot be listed: MemoryError', scans(lambda p: MemoryError()))
def files(t):
    """It is listed, but what a name is nobody says"""
    real = os.scandir
    class Entry:
        def __init__(s, e): s.e, s.name, s.path = e, e.name, e.path
        def is_file(s, **k): raise PermissionError(13, 'planted', s.path)
        def __getattr__(s, n): return getattr(s.e, n)
    @contextlib.contextmanager
    def both(it): yield it
    def scan(p='.'):
        if os.path.realpath(p).casefold() == str(t.one).casefold():
            with real(p) as its: its = [Entry(e) for e in its]
            return both(iter(its))
        return real(p)
    return [mock.patch.object(closed.os, 'scandir', scan), mock.patch.object(closed.time, 'sleep', lambda s: None)]
refused('it is listed, and what its names are cannot be asked', files)
exec(compile(_s[_cut:], 'roads.py', 'exec'))

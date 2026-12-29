"""closed.discard, handed what it did not make, and what changes between its look and its delete. Made folders only."""
from base import *
import shutil as _sh; RM = _sh.rmtree
import tempfile, _winapi, stat
TOP = Path(tempfile.mkdtemp(prefix='discard-'))
n = [0]
def place():
    n[0] += 1; d = TOP / str(n[0]); one = d / 'captures/one'; one.mkdir(parents=True); (one / 'made-0.ARW').write_bytes(b'shot'); (one / 'notes.txt').write_text('of the day')
    mine = d / 'mine'; (mine / 'a/b').mkdir(parents=True); (mine / 'a/b/x.txt').write_text('x'); (mine / 'y.txt').write_text('y')
    return d, one, mine
look = lambda one: {str(p.relative_to(one)): p.is_file() and p.read_bytes() for p in one.rglob('*')}
def tell(what, one, was, mine, more=''):
    say(f'{"SHOTS LOST" if one.exists() is False or look(one) != was else "shots stand"} | {what} | mine {"stands" if os.path.lexists(mine) else "gone"} {more}')
def quiet(f, *a):
    with contextlib.redirect_stderr(io.StringIO()) as e: r = f(*a)
    return r, e.getvalue().strip()[-90:]
def case(what, do, hook=None):
    d, one, mine = place(); was = look(one); target = do(d, one, mine) or mine
    try: r = quiet(closed.discard, target) if not hook else hook(d, one, mine, target)
    except BaseException as why: r = type(why).__name__, str(why)[:120]
    tell(what, one, was, mine, str(r).replace(str(TOP), '...'))
J = _winapi.CreateJunction
case('a junction to it, inside', lambda d, o, m: J(str(o), str(m / 'a/link')))
case('two junctions deep, to the folder above', lambda d, o, m: (J(str(o.parent), str(m / 'a/b/link')), None)[1])
case('a junction that leads back into itself', lambda d, o, m: J(str(m), str(m / 'a/round')))
case('a hard link to notes.txt of it, inside', lambda d, o, m: os.link(o / 'notes.txt', m / 'a/n.txt'))
case('a hard link to a shot under another name, inside', lambda d, o, m: os.link(o / 'made-0.ARW', m / 'a/n.txt'))
case('a path that climbs out of it', lambda d, o, m: m / 'a/../../captures/one')
case('an empty path in its parent: "."', lambda d, o, m: (os.chdir(o), Path('.'))[1]); os.chdir(TOP)
case('with a dot at the end', lambda d, o, m: str(o) + '.')
case('its 8.3 form', lambda d, o, m: str(o).upper())
case('as a text with \\\\?\\', lambda d, o, m: '\\\\?\\' + str(o))
case('a file, not a folder', lambda d, o, m: o / 'notes.txt')
case('a file of mine, not a folder', lambda d, o, m: m / 'y.txt')
case('a path longer than 260', lambda d, o, m: (os.makedirs('\\\\?\\' + str(m) + ('\\' + 'l' * 90) * 4), open('\\\\?\\' + str(m) + ('\\' + 'l' * 90) * 4 + '\\made-9.ARW', 'w').close())[2:] or None)
case('a folder called x.ARW', lambda d, o, m: (m / 'x.ARW').mkdir())
# what changes between the look and the delete
def between(change):
    def hook(d, o, m, target):
        real = closed.shutil.rmtree
        def late(at, *a, **k): change(d, o, m); return real(at, *a, **k)
        with mock.patch.object(closed.shutil, 'rmtree', late): return quiet(closed.discard, target)
    return hook
def swap(at, o): RM(at); J(str(o), str(at))
case('it becomes a junction to it after the look', lambda *_: None, between(lambda d, o, m: swap(m, o)))
case('a folder in it becomes a junction to it after the look', lambda *_: None, between(lambda d, o, m: swap(m / 'a', o)))
case('the folder above becomes a junction to a place with a capture of that name', lambda d, o, m: ((d / 'top/one').mkdir(parents=True), d / 'top/one')[1],
     between(lambda d, o, m: swap(d / 'top', o.parent)))
def comes(d, o, m): (m / 'a/made-7.ARW').write_bytes(b'late')
def hook(d, o, m, t):
    r = between(comes)(d, o, m, t); return (*r, 'the late shot stands: ', (m / 'a/made-7.ARW').exists())
case('a shot comes into it after the look', lambda *_: None, hook)
real = os.scandir
def blind(d, o, m, t):
    def scan(p='.'):
        if os.path.realpath(p).casefold() == str(o).casefold(): raise OSError(22, 'Insufficient system resources', str(p), 1450)
        return real(p)
    with mock.patch.object(os, 'scandir', scan): return quiet(closed.discard, t)
case('it lies below it, and it cannot be listed at that moment', lambda d, o, m: ((o / 'below').mkdir(), (o / 'below/plan.txt').write_text('p'), o / 'below')[2], blind)
case('it itself cannot be listed at that moment', lambda d, o, m: o, blind)
import timeit
d, one, mine = place()
for k in range(200): (mine / f'a/{k}.txt').write_text('x')
real = closed.shutil.rmtree; t = [0, 0]
def late(at, *a, **k): t[0] = time.perf_counter(); real(at, *a, **k); t[1] = time.perf_counter()
b = time.perf_counter()
with mock.patch.object(closed.shutil, 'rmtree', late): closed.discard(mine)
say(f'of 200 files: the look {1e3 * (t[0] - b):.1f} ms, the delete {1e3 * (t[1] - t[0]):.1f} ms')
os.chdir('G:/')

"""The closing look: four sentences of the pages, and whether the thread rule can leave a lock standing.

    python closing-probe.py <an empty folder of your own>        (BENCH_PROGRAM set)
"""
import contextlib, io, os, pathlib, shutil, subprocess, sys, textwrap, time
HERE = pathlib.Path(__file__).resolve()
SCRIPTS = str(HERE.parents[4] / 'scripts')
room = pathlib.Path(sys.argv[1])
shutil.rmtree(room, ignore_errors=True)
(room / 'store').mkdir(parents=True)
os.environ['BENCH_STORE'] = str(room / 'store')
os.environ.pop('BENCH_LOCKS', None)
sys.path.insert(0, SCRIPTS)
from bench import *


def quiet(f, *a, **k):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        r = f(*a, **k)
    return r, out.getvalue()


def tried(what, f):
    try:
        r, _ = quiet(f)
        print(f'{what}: went through')
        return r
    except Exception as e:
        print(f'{what}: REFUSED, {type(e).__name__}: {str(e)[:170]}')


S, _ = quiet(stack, 'made')
# 1. the kinds under a frame that is turned
for turn in (0, 90, 1.5, 90.0001):
    S.frame = dict(turn=turn)
    row = [quiet(look, S, at=(180, 430), size=200)[0].kinds, quiet(look, S, at='whole')[0].kinds, quiet(look, S, at=(180, 430), size=200, preset='Print')[0].kinds]
    print(f'1. turn {turn}: a place {row[0]}, the whole {row[1]}, a preset {row[2]}')
S.frame = None
# 3. the hunt
for k in (dict(size=300), dict(stops=1), dict(as_='height'), dict(outside=quiet(field, S, 'm', [(1, 1), (50, 1), (50, 50)])[0]), dict(blind=True), dict(quick=True),
          dict(preset='Web'), dict(size=0), dict(zoom=2), dict(over=field(S, 'm')), dict(beside=develop(S, {'exposure': .2})), dict(after='curve'), dict(margin=5)):
    tried(f'3. hunt with {next(iter(k))}={"" if hasattr(next(iter(k.values())), "shape") else next(iter(k.values()))}', lambda: look(S, at='all', **k))
# 5. what develop writes
master = pathlib.Path(S.master)
other = room / 'other'
other.mkdir()
shutil.copyfile(master, other / 'final.tiff')
tried("5. beside another photograph's master", lambda: develop(S, out=other / 'x.jpg'))
tried('5. in a new folder', lambda: develop(S, out=room / 'new' / 'x.jpg'))
tried("5. in a folder above, that holds the masters' folders", lambda: develop(S, out=master.parents[1] / 'x.jpg'))
# 7. a folder is renamed
A, _ = quiet(stack, other / 'final.tiff')
A.turn = 1
quiet(field, A, 'subject', [(150, 400), (210, 400), (210, 460)])
print('7. opened by a path:', A.name, list(A.state['masks']))
B, _ = quiet(stack, str(other / 'final.tiff').upper())
print('7. the same in capitals:', B.name == A.name)
other.rename(room / 'renamed')
C, said = quiet(stack, room / 'renamed' / 'final.tiff')
print(f'7. after its folder was renamed: masks {list(C.state.get("masks", {}))}, the old notes lie still: {A.folder.is_dir()}; what stack says:\n' + textwrap.indent(said, '     '))

# the queue: programs that end, each in a lock folder of its own; does a ticket or a lock stand?
HEAD = f'''
import sys, threading, time, os
sys.path.insert(0, {SCRIPTS!r})
from bench import pace, render
held = getattr(sys.modules['bench.' + sys.argv[1]], 'held')
def hold(s, what='x'):
    with held(what, need=0):
        time.sleep(s)
'''
ENDS = {
    'two threads, joined': 'a = [threading.Thread(target=hold, args=(1,)) for _ in range(3)]; [t.start() for t in a]; [t.join() for t in a]',
    'an error inside a thread': '''
def bad():
    with held('x', need=0): raise ValueError
t = threading.Thread(target=bad); t.start(); t.join(); hold(.1)''',
    'the main thread ends, a daemon thread holds': 'threading.Thread(target=hold, args=(60,), daemon=True).start(); time.sleep(4)',
    'the main thread ends, a daemon thread waits': 'threading.Thread(target=hold, args=(6,)).start(); time.sleep(3); threading.Thread(target=hold, args=(60,), daemon=True).start(); time.sleep(1)',
    'a hold begun in one thread, ended in another': '''
c = held('x', need=0)
t = threading.Thread(target=c.__enter__); t.start(); t.join(); c.__exit__(None, None, None); hold(.1)''',
    'a hold left open in a thread that ended': '''
kept = []
def open_():
    kept.append(held('x', need=0)); kept[0].__enter__()
t = threading.Thread(target=open_); t.start(); t.join()''',
    'a name with a carriage return in it': "hold(.1, 'two\\rlines')",
}
for which in ('pace', 'render'):
    for n, (what, code) in enumerate(ENDS.items()):
        box = room / f'{which}-{n}'
        (box / 'queue').mkdir(parents=True)
        (box / 'home').mkdir()
        env = os.environ | {'BENCH_LOCKS': str(box), 'BENCH_HOME': str(box / 'home'), 'BENCH_LANE': 'probe'}
        p = subprocess.Popen([sys.executable, '-c', HEAD + code, which], env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        try:
            said = p.communicate(timeout=45)[0]
            end = f'ended with {p.returncode}'
        except subprocess.TimeoutExpired:
            p.kill()
            said, end = p.communicate()[0], 'STOOD 45 s'
        time.sleep(4)                                     # render's watcher
        print(f'{which}, {what}: {end}; left behind: {[q.name for q in (box / "queue").glob("*")]}, the lock {"STANDS" if (box / "gpu.lock").exists() else "is given back"}', flush=True)

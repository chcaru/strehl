from kit import *
# the door, with a stand-in engine that writes down each start: a heavy stack (sparse shots of 1.2 GB in all), which calls start `stack`, and under what?
sys.path.insert(0, r'C:\strehl-scratch\impl\wt\tb-review-whole\scripts')
os.environ['BENCH_STORE'] = str(G / 'store'); d = Case('door').d; shots = d / 'shots'; shots.mkdir()
for i in range(4):
    with open(shots / f'S{i}.ARW', 'wb') as f: f.truncate(int(3e8))
import bench; from bench import pace, render
prog = d / 'engine.py'; prog.write_text('import sys, pathlib; open(pathlib.Path(__file__).with_name("starts.txt"), "a").write(sys.argv[1] + "\\n"); sys.exit(3)')
bat = d / 'strehl.bat'; bat.write_text(f'@"{sys.executable}" "{prog}" %*\n')
started = lambda: (d / 'starts.txt').read_text().split() if (d / 'starts.txt').exists() else []
def t(name, f):
    before = len(started())
    try: f(); r = 'ran'
    except BaseException as e: r = f'{type(e).__name__}: {" ".join(str(e).split())[:210]}'
    print(f'{name}: engine started {started()[before:]}; {r}', flush=True)
W = lambda **k: bench.window(shots, at=(3000, 3000), size=800, program=str(bat), **k)
os.environ.pop('BENCH_LOCKS', None); os.environ['BENCH_HOME'] = str(d / 'home')
room, avail = pace.room, pace.available
pace.room = lambda: (20., 72.); t('no lock folder, 20 GB promised, new place', W); pace.room, pace.available = (lambda: (60., 72.)), (lambda: 50.)
t('no lock folder, memory there, new place', W)
os.environ['BENCH_LOCKS'] = str(d)
def inside():
    with render.held('small', 1): W()
t('inside render.held, new place', inside)
def inside2():
    with render.held('small', 1): render.fold(shots, switches={}, program=str(bat))
t('inside render.held, whole render', inside2)
os.environ['BENCH_NEED_GB'] = '3'; t('BENCH_NEED_GB=3 takes the place of all', W)

from kit import *
import threading, contextlib, collections
import pace, render
pace.ONE = 'review-floor-' + str(os.getpid()); c = Case('floor'); T = c.d / 'room.txt'; T.write_text('200')
def room():
    for _ in range(50):
        try: return float(T.read_text()), 200.
        except Exception: time.sleep(.01)
pace.room = room; pace.available = render.available = lambda: 50.
Cost = collections.namedtuple('Cost', 'planes short twice private room free minutes said'); cost = Cost(9, True, False, 34, 42, 27, '1', None)
def job(where, how):
    os.environ.pop('BENCH_LOCKS', None); os.environ['BENCH_HOME'] = str(c.d / 'home'); os.environ['BENCH_LANE'] = 'x'
    if where == 'with a lock folder': os.environ['BENCH_LOCKS'] = str(c.d)
    T.write_text('200'); turn = {'whole render': lambda: pace.whole('w', cost), 'small job': lambda: render.held('s', 1)}[how]
    pace.NEAR = 1
    with contextlib.redirect_stdout(open(c.d / 'x.txt', 'a')), turn():
        threading.Timer(1.5, lambda: T.write_text('2.5')).start()
        seen = render.watched([sys.executable, '-c', 'import time; time.sleep(6)'], dict(os.environ), c.d / 'r.log')
    print(f'{how}, {where}: promise falls to 2.5 GB -> {seen["stopped"] or "NOT ENDED"}, {seen["seconds_not_a_timing"]} s', flush=True)
for w in ('with a lock folder', 'without'):
    for h in ('whole render', 'small job'): job(w, h)
# a fill (`_Watch` of window), with and without
sys.path.insert(0, str(pathlib.Path(pace.__file__).parents[1])); import bench
P = bench.pace; P.available = lambda: 50.
for v in (3.1, 2.9):
    P.room = lambda: (v, 200.); w = bench._Watch('strehl.exe')
    try: w('log'); print('fill at', v, 'goes on')
    except RuntimeError as e: print('fill at', v, '->', e)
# `clear`: a fold while the keeper's sign stands; its own wrapper holds a slot, seen or not
os.environ['BENCH_LOCKS'] = str(c.d); f = c.d / 'quiet.flag'; f.write_text('raised by the waiter of the root\n')
def waits(name, s=3):
    t = threading.Thread(target=lambda: pace.clear('a fold'), daemon=True); t.start(); t.join(s); print(f'{name}: {"waits" if t.is_alive() else "goes on"}', flush=True)
    f.unlink(); t.join(5); f.write_text('raised by the waiter of the root\n')
waits('sign of the keeper, no turn'); (c.d / 'gpu.lock').mkdir(); o = c.d / 'gpu.lock/owner.txt'
o.write_text(f'lane x pid {os.getpid()}\n'); waits('its own hand-made lock with a pid')
o.write_text('lane x\n'); waits('its own hand-made lock without a pid'); shutil.rmtree(c.d / 'gpu.lock'); print('the sign of the keeper is still there:', f.exists()); f.unlink()
# what one look costs now
(c.d / 'gpu.lock').mkdir(); o.write_text('x pid 999999\nborn 999999 1700000000.123\nthread 1\n' + pace.ENDS + '\n'); t = time.time(); r = pace._left(o); print('one look at what a dead job left: %.2f s' % (time.time() - t), r)

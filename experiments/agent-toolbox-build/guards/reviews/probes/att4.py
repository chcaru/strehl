"""A PC with a lock folder and less memory than a fill asks for: what does it say, and does it ever end?  And frames, and two exports for one name."""
import os, sys, pathlib, threading, io, contextlib, time
R = pathlib.Path('G:/strehl-work/tb-review-guards'); X = R/'tmp'/f'att4-{os.getpid()}'; (X/'locks/queue').mkdir(parents=True); (X/'store').mkdir()
os.environ.update(BENCH_LOCKS=str(X/'locks'), BENCH_STORE=str(X/'store'))
sys.path.insert(0, str(R/'tree/scripts'))
import numpy as np, bench
from bench import pace, closed, photograph as ph, small
pace.available = lambda: 14.0; pace.SAY_S = 3; got = []
def wait():
    with pace.held('a window at 5, 5', bench._memory(5e9)): got.append(1)
threading.Thread(target=wait, daemon=True).start(); time.sleep(150); print('- 14 GB free of a PC of 16, a lock folder: after 150 s it has begun:', bool(got), '; tickets:', len(list((X/'locks/queue').glob('*'))))
m = small.write(X/'masters/m/master.tiff', np.full((40,60,3), .2, np.float32)); ph.write(ph.home()/'stacks.json', {'stacks': {'m': {'renders': [str(m)]}}})
with contextlib.redirect_stdout(io.StringIO()): a = bench.stack('m', author='the first'); a.frame = {'crop': (4,4,20,20)}; b = bench.stack('m', author='the second'); b.frame = {'crop': (1,1,9,9)}
print('- the first author\'s crop after a second one set his:', a.state['frame'])
class S_: pass
out = X/'one.bin'; won = []
def put(k):
    try:
        with closed.new(out) as part: part.write_bytes(b'%d' % k * 200000); go.wait()
        won.append(k)
    except FileExistsError as e: lost.append(str(e))
for turn in range(100):
    lost, won, go = [], [], threading.Barrier(6); out.unlink(missing_ok=True)
    ts = [threading.Thread(target=put, args=(k,)) for k in range(6)]; [t.start() for t in ts]; [t.join() for t in ts]
    data = out.read_bytes()
    if len(won) != 1 or data != b'%d' % won[0] * 200000 or len(lost) != 5: print('BAD', turn, won, len(lost)); break
else: print('- six at once for one name, 100 times: one won each time, whole; five were told:', lost[0][-60:])
print('  left beside it:', [p.name for p in X.iterdir() if p.name.startswith('.part')])

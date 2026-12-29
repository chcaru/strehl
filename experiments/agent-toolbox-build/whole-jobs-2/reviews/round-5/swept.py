"""swept.py N: why the sign of a dead one can stay in test_one_that_hangs_while_it_sweeps_ends_nobody. (1) the lock file taken again at once after it was let go, beside eight busy
loops below normal; (2) the numbers of dead parents that programs of this PC still name; (3) the sweep with such a number, born at 17.5 as the test says and born a moment ago;
(4) the test N times, with the cause of each failure."""
from base import *
import psutil, tempfile
N = int(sys.argv[1]); d = Path(tempfile.mkdtemp(prefix='swept-'))
code = "import psutil,sys,time;psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS);t=time.time()\nwhile time.time()-t<%d and psutil.pid_exists(int(sys.argv[1])): sum(range(100000))"
load = [subprocess.Popen([sys.executable, '-c', code % 900, str(os.getpid())]) for _ in range(8)]
try:
    first, longest = 0, 0.
    for k in range(5000):
        with closed.alone(d / 'x', 1): pass
        t = time.perf_counter()
        with open(d / 'x.lock', 'a+b') as f:
            if not closed._locked(f, True):
                first += 1
                while not closed._locked(f, True): time.sleep(.001)
            longest = max(longest, time.perf_counter() - t); closed._locked(f, False)
    say(f'(1) 5000 times let go and taken at once: refused at the first try {first}, longest {1e3 * longest:.1f} ms')
    live = {p.pid: p.create_time() for p in psutil.process_iter() if p.pid > 4}
    stale = set()
    for p in psutil.process_iter():
        with contextlib.suppress(psutil.Error):
            up = p.ppid()
            if up > 4 and up not in live: stale.add(up)
    say(f'(2) {len(live)} programs; {len(stale)} numbers of dead parents that none has now; the numbers in use reach {max(live)}')
    kid = next(p for p in psutil.process_iter() if p.pid > 4 and p.ppid() in stale); up = kid.ppid()
    for began in ('17.5', repr(time.time() - 5)):
        root = Path(tempfile.mkdtemp(prefix='locks-')); (root / 'queue').mkdir(); (root / 'whole').mkdir()
        (root / 'quiet.flag').write_text(f'dead\nborn {up} {began}\n{pace.ENDS}\n')
        for _ in range(3): pace.sweep(root, lambda *_: None)
        say('(3) the number of a dead parent, born', 'at 17.5' if began == '17.5' else 'five seconds ago', '| the sign stands after three sweeps:', (root / 'quiet.flag').exists())
    bad = []
    gate, left, taken = pace._gate, pace._left, pace._take_away
    for k in range(N):
        seen = []
        @contextlib.contextmanager
        def g(root):
            with gate(root) as got: seen.append(('gate', got)); yield got
        def l(f):
            r = left(f)
            if f.name == 'quiet.flag':
                w = pace.written_by(f); seen.append(('left', r, 'programs whose parent had that number: %d' % sum(p.ppid() == w[0] for p in psutil.process_iter()) if w and not r else ''))
            return r
        def a(*x): r = taken(*x); seen.append(('taken', r)); return r
        with mock.patch.object(pace, '_gate', g), mock.patch.object(pace, '_left', l), mock.patch.object(pace, '_take_away', a):
            r = unittest.TestResult(); T.Whole('test_one_that_hangs_while_it_sweeps_ends_nobody').run(r)
        if r.failures or r.errors: bad.append(k); say('(4) failed', k, seen, (r.failures + r.errors)[0][1].splitlines()[-1][:100])
    say(f'(4) {len(bad)} of {N} failed')
finally:
    for p in load: p.kill(); p.wait()

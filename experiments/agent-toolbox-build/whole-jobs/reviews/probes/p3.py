from kit import *
import multiprocessing as mp
def setup(d): os.environ.update(BENCH_LOCKS=str(d), BENCH_HOME=str(d / 'home'), BENCH_LANE='x'); import pace, render; return pace, render
DEAD = (999999, 1700000000.123)
def dead(d):
    r = d / '.mk'; r.mkdir(exist_ok=True)
    (r / 'owner.txt').write_text(f'dead job pid {DEAD[0]} x\nborn {DEAD[0]} {DEAD[1]!r}\nthread 1\nall that it started ends with it\n'); r.rename(d / 'gpu.lock')
def watcher(d, b, e, n):
    pace, render = setup(d); random.seed(1)
    for _ in range(n): b.wait(); time.sleep(random.random() * .06); render._drop(*DEAD); e.wait()
def waiter(d, b, e, n, who, q):
    pace, render = setup(d); random.seed(who); lost = both = 0
    for _ in range(n):
        got = None; b.wait(); end = time.time() + 5
        time.sleep(random.random() * .01)
        while time.time() < end and not got:
            pace.sweep(d, lambda s: None); got = pace.enter(d, f'w{who}', 'job')
            if not got and time.time() > end - 4.5: break
        time.sleep(.08)                      # it works
        if got and pace._read(got[1] / 'owner.txt') != got[0]: lost += 1
        e.wait()                              # all looked
        if got: pace.drop(None, got[1], got[0])
        e.wait()
    q.put((who, lost))
if __name__ == '__main__':
    n = int(sys.argv[1]); c = Case('swap', '1'); d = c.d; k = 3
    b, e, q = mp.Barrier(k + 2), mp.Barrier(k + 1), mp.Queue()
    # the watcher joins e once; so it has its own small barrier
    e1 = mp.Barrier(2)
    ps = [mp.Process(target=watcher, args=(d, b, e1, n))] + [mp.Process(target=waiter, args=(d, b, e, n, i, q)) for i in range(1, k + 1)]
    [p.start() for p in ps]
    for i in range(n): dead(d); b.wait(); e1.wait(); e.wait(); e.wait(); shutil.rmtree(d / 'gpu.lock', ignore_errors=True)
    print('rounds', n, 'living locks lost', [q.get() for _ in range(k)]); [p.join() for p in ps]

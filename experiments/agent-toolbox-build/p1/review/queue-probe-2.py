"""Can a hold inside a hold let two programs in together? Own children, own lock folder only.

    python queue-probe-2.py <an empty folder of your own>
"""
import contextlib, io, os, pathlib, shutil, subprocess, sys, threading, time
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
if sys.argv[1] != 'child':
    room = pathlib.Path(sys.argv[1])
    shutil.rmtree(room, ignore_errors=True)
    (room / 'locks' / 'queue').mkdir(parents=True)
    (room / 'home').mkdir()
    os.environ |= {'BENCH_LOCKS': str(room / 'locks'), 'BENCH_HOME': str(room / 'home'), 'PYTHONUNBUFFERED': '1', 'BENCH_LANE': 'probe'}
from bench import pace, render
HOLD = {'pace': pace.held, 'render': render.held}

if sys.argv[1] == 'child':                              # child <module> <log> <seconds>: hold, note when
    _, _, which, log, seconds = sys.argv
    pace.SAY_S = 1
    with HOLD[which]('a child', need=0):
        a = time.time()
        time.sleep(float(seconds))
        with open(log, 'a') as f:
            f.write(f'{a} {time.time()}\n')
    sys.exit()

queue, lock, log = room / 'locks' / 'queue', room / 'locks' / 'gpu.lock', room / 'held'
start = lambda which, seconds=1: subprocess.Popen([sys.executable, str(HERE), 'child', which, str(log), str(seconds)],
                                                  env=os.environ | {'BENCH_LANE': 'other'}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
times = lambda: [tuple(map(float, l.split())) for l in log.read_text().split('\n') if l] if log.exists() else []

for which in ('pace', 'render'):
    held = HOLD[which]
    log.unlink(missing_ok=True)
    # 1. a second thread, inside the first one's hold and longer than it; another program waits
    seen = {}

    def work(name, before, long):
        time.sleep(before)
        with held(name, need=0):
            seen[name] = [time.time()]
            time.sleep(long)
            seen[name].append(time.time())
    with contextlib.redirect_stdout(io.StringIO()):
        a, b = threading.Thread(target=work, args=('first', 0, 6)), threading.Thread(target=work, args=('second', 4, 14))
        a.start(), b.start()
        time.sleep(5)
        other = start(which, 2)
        a.join(), b.join()
        other.communicate(timeout=60)
    f, s, (o, _) = seen['first'], seen['second'], times()[0]
    print(f'{which} 1. two threads: the second began {f[1] - s[0]:.1f} s before the first let go (above 0: two jobs together); another '
          f'program came in {s[1] - o:.1f} s before the second had ended (above 0: two PROGRAMS together)')
    # 2. a child process, started inside a hold, that takes the lock itself
    log.unlink(missing_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        with held('a parent', need=0):
            child = start(which)
            try:
                child.wait(12)
                stood = 'went in'
            except subprocess.TimeoutExpired:
                stood = 'stood 12 s until its parent let go'
    said = child.communicate(timeout=60)[0]
    print(f'{which} 2. a child that asks for the lock which its parent holds: {stood}. It said: {said.strip()[:230]!r}')
    # 3. the lock was taken away by hand, and another program has it when the first one ends
    log.unlink(missing_ok=True)
    with contextlib.redirect_stdout(io.StringIO()):
        with held('the first', need=0):
            for t in queue.glob('*.txt'):
                t.unlink()
            pace.give_back(lock)
            other = start(which, 5)
            while not (lock / 'owner.txt').exists():
                time.sleep(.1)
            theirs = (lock / 'owner.txt').read_text()
        after = (lock / 'owner.txt').read_text() if (lock / 'owner.txt').exists() else None
        other.communicate(timeout=60)
    print(f"{which} 3. the lock now belongs to another program; after the first ended it is {'still there' if after == theirs else 'GONE, taken from a living program'}")

# 4. a number given out again: the owner's number is that of a living program, its beginning is another
me = pace.born().split()
lock.mkdir()
(lock / 'owner.txt').write_text(f'x y\nborn {me[1]} {float(me[2]) - 500!r}\n')
t = queue / '20200101T000000Z-x-1.txt'
t.write_text(f'x y\nborn {me[1]} {float(me[2]) - 500!r}\n')
other = start('pace')
time.sleep(5)
print(f'4. a number given out again: the dead ticket is {"still there" if t.exists() else "gone"}, the lock {"stands" if lock.exists() else "GONE"}')
pace.give_back(lock)
print('   its words:', other.communicate(timeout=60)[0].strip()[:420])

# 5. a ticket without `born` in front
t = queue / '20200101T000000Z-lane-by-hand.txt'
t.write_text('lane-by-hand a render, my number is 1234\n')
for which in ('pace', 'render'):
    w = start(which)
    time.sleep(6)
    w.kill()
    print(f'5. {which}, waiting behind a ticket without born, said: {w.communicate()[0].strip()!r}')
t.unlink()
# 6. a hold inside a hold that needs more memory than there is
with contextlib.redirect_stdout(io.StringIO()):
    with pace.held('small', need=0):
        a = time.time()
        with pace.held('large', need=10000):
            print('', end='')
        took = time.time() - a
print(f'6. a hold for 10,000 GB inside a hold for none: went in after {took:.1f} s')
time.sleep(3)
print('left behind:', [p.name for p in queue.glob('*')], lock.exists())

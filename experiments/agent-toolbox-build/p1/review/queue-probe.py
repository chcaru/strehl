"""Can the queue's new code lose a ticket whose program is alive? Own children, own lock folder only.

    python queue-probe.py <an empty folder of your own> [<bash.exe>]
"""
import contextlib, io, json, os, pathlib, shutil, subprocess, sys, threading, time
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
from bench import pace

if sys.argv[1] == 'child':                              # one waiter: hold, note when, let go
    _, _, name, rounds, log = sys.argv
    pace.SAY_S = 1
    for _ in range(int(rounds)):
        with pace.held(name, need=0):
            a = time.time()
            time.sleep(.4)
            with open(f'{log}-{name}', 'a') as f:
                f.write(f'{a} {time.time()}\n')
    sys.exit()

room = pathlib.Path(sys.argv[1])
shutil.rmtree(room, ignore_errors=True)
queue = room / 'queue'
queue.mkdir(parents=True)
env = os.environ | {'BENCH_LOCKS': str(room), 'PYTHONUNBUFFERED': '1'}
stamp = lambda: time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
start = lambda name, rounds=1: subprocess.Popen([sys.executable, str(HERE), 'child', name, str(rounds), str(room / 'held')],
                                                env=env | {'BENCH_LANE': name}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

# 1. tickets of a Git Bash script named by its $$, as one lane's lockrun.sh names them; each script is alive
if len(sys.argv) > 2:
    kids = [subprocess.Popen([sys.argv[2], '-c', 'echo $$; read x'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True) for _ in range(16)]
    numbers = [k.stdout.readline().strip() for k in kids]
    lost = []
    for n in numbers:
        t = queue / f'{stamp()}-lane-by-hand-{n}.txt'
        t.write_text('lane-by-hand a render\n')
        if pace.gone(t):
            lost.append(n)
        t.unlink()
    print(f'1. 16 living Git Bash scripts, tickets named by $$ ({", ".join(numbers[:6])} ..): taken for dead {len(lost)}: {", ".join(lost)}')
    for k in kids:
        k.communicate('\n')

# 2. names that hold no program's number, in the form that the rules sheet gives: <UTC time>-<lane>.txt
for name in ('qf-review-1224', 'fixes-2028', 'qf-fix-2026', 'qf-c28'):
    t = queue / f'{stamp()}-{name}.txt'
    t.write_text(f'{name} a render\n')
    print(f'2. a lane called {name}, no number in its ticket: taken for dead {pace.gone(t)}')
    t.unlink()

# 3. a living child's ticket, as it is being written
child = subprocess.Popen([sys.executable, '-c', 'input()'], stdin=subprocess.PIPE)
import psutil
born = psutil.Process(child.pid).create_time()
t = queue / f'{stamp()}-x-{child.pid}.txt'
for what, text in (('empty', ''), ('without the last line', 'x y\n'), ('whole', f'x y\nborn {born}\n'), ('cut inside the number', f'x y\nborn {str(born)[:7]}')):
    t.write_text(text)
    print(f'3. a living program\'s ticket, {what}: taken for dead {pace.gone(t)}')
t.unlink()
child.communicate(b'\n')

# 4. eight waiters at once, three turns each
kids = [start(f'w{i}', 3) for i in range(8)]
said = [k.communicate(timeout=240)[0] for k in kids]
turns = sorted(tuple(map(float, l.split())) for i in range(8) for l in open(f'{room / "held"}-w{i}'))
print(f'4. eight waiters, three turns each: {len(turns)} of 24 turns had; two at once: {sum(b[0] < a[1] for a, b in zip(turns, turns[1:]))}; '
      f'tickets removed: {sum("was removed" in s for s in said)}; left behind: {[p.name for p in queue.iterdir()]}, lock left: {(room / "gpu.lock").exists()}')

# 5. what a waiter does whose own ticket was taken away, rightly or not
(room / 'gpu.lock').mkdir()
k = start('robbed')
while not (mine := list(queue.glob('*robbed*'))):
    time.sleep(.1)
mine[0].unlink()
(room / 'gpu.lock').rmdir()
try:
    k.communicate(timeout=25)
    print('5. a living waiter whose ticket was removed: goes on')
except subprocess.TimeoutExpired:
    print(f'5. a living waiter whose ticket was removed: still waits after 25 s, alone, before a free lock; tickets now: {len(list(queue.iterdir()))}')
    k.kill()
    k.communicate()

# 6. the holder is killed: does its lock stand, and is it named?
for f in queue.iterdir():
    f.unlink()
a = subprocess.Popen([sys.executable, '-c', 'import sys,time;sys.path.insert(0,sys.argv[1])\nfrom bench import pace\n'
                      'with pace.held("dies", need=0):\n print("held",flush=True); time.sleep(99)', str(HERE.parents[4] / 'scripts')],
                     env=env, stdout=subprocess.PIPE, text=True)
a.stdout.readline()
a.kill()
a.wait()
b = start('after')
said = []
threading.Thread(target=lambda: said.extend(iter(b.stdout.readline, '')), daemon=True).start()
time.sleep(6)
print(f'6. the holder was killed: the lock stands {(room / "gpu.lock").exists()}, the next waits {b.poll() is None} and says: {"".join(said).strip()[:330]}')
b.kill()
b.wait()

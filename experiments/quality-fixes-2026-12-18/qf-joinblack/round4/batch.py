"""Several of round 4's measures in one turn at the card, instead of one ticket each. This process holds the lock; each script runs in a process of its own that is told so (`_under`), its words in its own file.
    python -B batch.py <name of the hold> <folder for the words> <file of jobs: one a line, `file name | script | argument | ...`; `_run` for the script: the rest is a program> [how many at once, 2]"""
import contextlib
import os
import pathlib
import runpy
import subprocess
import sys
import threading
import time

HERE = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[3] / 'scripts')]
from bench import pace                                                           # noqa: E402

if sys.argv[1] == '_under':
    pace._mine.append(threading.get_ident())                                     # the parent holds the lock until this process has ended
    del sys.argv[:2]
    sys.path.insert(0, str(HERE))
    runpy.run_path(str(HERE / sys.argv[0]), run_name='__main__')
    sys.exit()


def room():
    """Commit room and free memory, GB."""
    import psutil
    said = subprocess.run(['powershell', '-NoProfile', '-Command', '(Get-CimInstance Win32_OperatingSystem).FreeVirtualMemory/1MB'], capture_output=True, text=True).stdout
    return min(float(said), psutil.virtual_memory().available / 2 ** 30)


@contextlib.contextmanager
def slot(what, need=14):
    """One of the card's three slots, when this one ticket is among the three oldest. BATCH_LONG: over five minutes, so not the third. BATCH_NEED: GB of memory to wait for, 14. BATCH_TICKET: a ticket of a stopped run of this same job, to go on with in its place."""
    root, got = pace.locks(), None
    queue = root / 'queue'
    old = os.environ.pop('BATCH_TICKET', '')
    if old:
        ticket = queue / old
        assert '-%s-' % pace.lane() in old and ticket.exists()
        ticket.write_text('%s %s\n%s\n' % (pace.lane(), what, pace.born()), 'utf-8')
    else:
        ticket = pace.take(queue, pace.lane(), what)
    try:
        while not got:
            if pace.turns(queue)[:3].count(ticket.name) and not (root / 'quiet.flag').exists() and room() >= need:
                for n in ('gpu.lock', 'gpu2.lock', 'gpu3.lock')[:2 if os.environ.get('BATCH_LONG') else 3]:
                    lock, ready = root / n, root / ('.%s-%d' % (pace.lane(), os.getpid()))
                    text = '%s %s pid %d %s\n%s\n' % (pace.lane(), what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S'), pace.born())
                    if lock.exists():
                        continue
                    ready.mkdir(exist_ok=True)
                    (ready / 'owner.txt').write_text(text, 'utf-8')
                    try:
                        ready.rename(lock)
                        got = text
                        break
                    except OSError:
                        pace.give_back(ready)
            if not got:
                time.sleep(3)
        print('slot', lock.name, time.strftime('%H:%M:%S'), flush=True)
        yield
    finally:
        pace.drop(ticket, lock if got else root / 'none', got)


name, out, jobs, *many = sys.argv[1:]
lines = [x for x in pathlib.Path(jobs).read_text(encoding='utf-8').splitlines() if x.strip()]
if not lines:
    sys.exit()
with slot(name, int(os.environ.get('BATCH_NEED', 14))):
    running = []
    for line in lines + [None] * int((many or [2])[0]):
        while running and (line is None or len(running) == int((many or [2])[0])):
            told, p = running.pop(0)
            print('exit %d:' % p.wait(), told, flush=True)
        if line:
            to, *command = [x.strip() for x in line.split('|')]
            with open(pathlib.Path(out, to), 'w', encoding='utf-8') as f:
                running.append((line, subprocess.Popen(command[1:] if command[0] == '_run' else [sys.executable, '-B', __file__, '_under', *command], cwd=HERE, stdout=f, stderr=subprocess.STDOUT, env=dict(os.environ))))

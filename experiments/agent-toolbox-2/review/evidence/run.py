"""Runs one command, writes its output to a log and says how much memory it took at most.

    python -B run.py <log> <command> [arguments ...]            outside the render lock
    python -B run.py --lock <log> <command> [arguments ...]     with a queue ticket, under the render lock

Refuses to start while the quiet flag is up. Private bytes are read every 0.2 s with psutil when it is there."""
import datetime
import os
import pathlib
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LANE = 'tb2-review-evidence'
a = sys.argv[1:]
locked = a[0] == '--lock'
a = a[locked:]
log, cmd = a[0], a[1:]
utc = lambda: datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ')  # noqa: E731


def go():
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.BELOW_NORMAL_PRIORITY_CLASS)
        q, top, t = psutil.Process(p.pid), 0, time.time()
        while p.poll() is None:
            try:
                top = max(top, q.memory_info().private)
            except psutil.Error:
                pass
            time.sleep(.2)
    print('exit %d, %.0f s, at most %.2f GB private' % (p.returncode, time.time() - t, top / 1e9))
    return p.returncode


if not locked:
    if (LOCKS / 'quiet.flag').exists():
        sys.exit('the quiet flag is up: nothing started')
    sys.exit(go())
ticket = LOCKS / 'queue' / ('%s-%s-%d.txt' % (utc(), LANE, os.getpid()))
ticket.write_text(' '.join(cmd))
lock, held, rc = LOCKS / 'gpu.lock', False, 1
try:
    while True:
        first = min((t.name for t in (LOCKS / 'queue').glob('*.txt')), default=ticket.name)
        if first == ticket.name and not (LOCKS / 'quiet.flag').exists():
            try:
                lock.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(5)
    (lock / 'owner.txt').write_text('%s pid %d %s' % (LANE, os.getpid(), utc()))
    rc = go()
finally:
    if held:
        (lock / 'owner.txt').unlink(missing_ok=True)
        lock.rmdir()
    ticket.unlink(missing_ok=True)
sys.exit(rc)

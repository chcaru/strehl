"""Runs one command under the lock of heavy work and gives lock and ticket back on every way out.

    python -I locked.py <tag> <needed GB> <log file> <command> [<argument> ...]

Ticket in locks/queue; waits until it is the oldest and neither gpu.lock nor quiet.flag stands; the lock folder is made under
another name with its owner inside and then renamed. Starts with the memory asked for, stops its own program under 10 GB
available. Starts nothing after HUNT_LATEST (hh:mm), where that is set. guard.py (another lane's, copied unchanged) cleans up if this process is ended.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
LANE = 'qf-hazerule'


def free():
    return psutil.virtual_memory().available / 2 ** 30


def late():
    return LATEST and time.strftime('%H:%M') >= LATEST


LATEST = os.environ.get('HUNT_LATEST', '')
tag, need, log, cmd = sys.argv[1], float(sys.argv[2]), sys.argv[3], sys.argv[4:]
ticket = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
ticket.write_text('%s %s pid %d\n' % (LANE, tag, os.getpid()))
subprocess.run([sys.executable, '-I', '-B', str(pathlib.Path(__file__).with_name('guard.py')), 'start', str(os.getpid()), str(ticket), str(LOCK)], check=True)
held, rc = False, 1
try:
    while True:
        if late():
            print('not started: past %s' % LATEST)
            sys.exit(3)
        names = sorted(t.name for t in QUEUE.iterdir())
        if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists() and free() >= need:
            mine = LOCK.with_name('gpu.lock.%d' % os.getpid())
            try:
                mine.mkdir()
                (mine / 'owner.txt').write_text('%s %s pid %d %s\n' % (LANE, tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                os.rename(mine, LOCK)
                held = True
                break
            except OSError:
                shutil.rmtree(mine, ignore_errors=True)
        time.sleep(5)
    print(time.strftime('%H:%M:%S'), 'lock held', flush=True)
    low = free()
    with open(log, 'w', encoding='utf-8') as f:
        p = subprocess.Popen(cmd, stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
        while p.poll() is None:
            low = min(low, free())
            if free() < 10:
                for c in psutil.Process(p.pid).children(recursive=True):
                    c.kill()
                p.kill()
                print('stopped: under 10 GB available')
            time.sleep(1)
        rc = p.returncode
    print(time.strftime('%H:%M:%S'), 'exit', rc, 'lowest available %.1f GB' % low)
finally:
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
    ticket.unlink(missing_ok=True)
print(open(log, encoding='utf-8').read()[-6000:])
sys.exit(rc)

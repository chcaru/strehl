"""Gives the lock and the ticket back when a run that holds or waits for them is ended from outside.

    python guard.py start <pid> <ticket> <lock folder>      starts the watcher outside the caller's process tree and returns
    python guard.py watch <pid> <started> <ticket> <lock folder>

The watcher looks every 2 s. When the process is gone it stops the programs that process had started and that still run (by process id
and start time, nothing else), removes the lock if `owner.txt` still carries that process id, and removes the ticket.
"""
import pathlib
import subprocess
import sys
import time

import psutil

if sys.argv[1] == 'start':
    pid = int(sys.argv[2])
    subprocess.Popen([sys.executable, '-I', '-B', __file__, 'watch', str(pid), repr(psutil.Process(pid).create_time()), *sys.argv[3:]],
                     creationflags=0x00000008 | 0x00000200, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    sys.exit()
pid, born, ticket, lock = int(sys.argv[2]), float(sys.argv[3]), pathlib.Path(sys.argv[4]), pathlib.Path(sys.argv[5])
kids = {}
while True:
    try:
        p = psutil.Process(pid)
        if abs(p.create_time() - born) > 1:
            break
        for c in p.children(recursive=True):
            kids[c.pid] = c.create_time()
    except psutil.Error:
        break
    time.sleep(2)
for k, t in kids.items():
    try:
        c = psutil.Process(k)
        if abs(c.create_time() - t) < 1:
            c.kill()
    except psutil.Error:
        pass
try:
    if (' pid %d ' % pid) in (lock / 'owner.txt').read_text() + ' ':
        (lock / 'owner.txt').unlink()
        lock.rmdir()
except OSError:
    pass
ticket.unlink(missing_ok=True)

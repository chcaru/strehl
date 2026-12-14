"""Lane f3-focus: the round's GPU lock with a queue ticket (as lane gate-windows' render.py).

  python gpulock.py <what> <command...>      run a command holding the lock

Ticket C:/strehl-scratch/impl/locks/queue/<yyyymmddHHMMSS>-f3-focus.txt; the lock is taken only when no
older ticket (under 20 minutes old) waits; the ticket is deleted once the lock is held; the lock is
released when the command ends, also on failure. Waits while the quiet flag exists. Optional free-memory
gate: F3_NEED_GB.
"""
import ctypes
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'


class MemStatus(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def free_gb():
    m = MemStatus()
    m.dwLength = ctypes.sizeof(MemStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


def acquire(what, need=0.0):
    """Take the lock (blocking); returns the ticket-free held state."""
    # Wait for the memory before queueing, so a ticket never holds other lanes back while this one
    # waits for room.
    while QUIET.exists() or free_gb() < need:
        time.sleep(60)
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-f3-focus.txt')
    ticket.write_text('f3-focus %s\n' % what)

    def older_waiting():
        now = time.time()
        for t in QUEUE.iterdir():
            try:
                if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                    return True
            except FileNotFoundError:
                pass
        return False

    try:
        while True:
            if QUIET.exists() or older_waiting():
                time.sleep(30)
                continue
            try:
                LOCK.mkdir()
            except FileExistsError:
                time.sleep(15)
                continue
            if free_gb() >= need:
                break
            LOCK.rmdir()
            time.sleep(60)
        (LOCK / 'owner.txt').write_text('f3-focus %s %s\n' % (what, time.strftime('%Y-%m-%d %H:%M:%S')))
    finally:
        ticket.unlink(missing_ok=True)


def release():
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()


if __name__ == '__main__':
    what, cmd = sys.argv[1], sys.argv[2:]
    acquire(what, float(os.environ.get('F3_NEED_GB', '0')))
    try:
        rc = subprocess.call(cmd)
    finally:
        release()
    sys.exit(rc)

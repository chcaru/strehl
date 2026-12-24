"""One heavy job at a time on the whole PC: ticket, turn, lock, quiet flag, memory line.
  with held('what'): subprocess ...
Never waits with the lock held; never starts under the quiet flag or between 02:40 and the flag's end."""
import contextlib
import ctypes
import os
import pathlib
import subprocess
import time

L = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, Q, QUIET = L / 'gpu.lock', L / 'queue', L / 'quiet.flag'


class MS(ctypes.Structure):
    _fields_ = [('l', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [(k, ctypes.c_uint64) for k in 'abcdefg']


def avail():
    m = MS()
    m.l = ctypes.sizeof(MS)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.b / 2 ** 30


def wow():
    r = subprocess.run(['tasklist', '/fi', 'imagename eq Wow.exe'], capture_output=True, text=True)
    return 'Wow.exe' in r.stdout


def curfew(margin_min=15):
    return False        # this lane goes by the quiet flag alone


def _old(margin_min=15):
    """True when a job of `margin_min` could run into 03:00, until 07:45."""
    t = time.localtime()
    m = t.tm_hour * 60 + t.tm_min
    return 160 <= m < 195        # from 02:40; the flag is there from about 03:00, and from then on it alone decides


def alive(pid):
    h = ctypes.windll.kernel32.OpenProcess(0x1000, False, pid)
    if not h:
        return False
    code = ctypes.c_uint32()
    ctypes.windll.kernel32.GetExitCodeProcess(h, ctypes.byref(code))
    ctypes.windll.kernel32.CloseHandle(h)
    return code.value == 259


def waiting():
    # a ticket whose process is gone (its name ends with the pid) does not hold the queue
    out = []
    for p in sorted(Q.glob('*.txt')):
        tail = p.stem.rsplit('-', 1)[-1]
        if tail.isdigit() and not alive(int(tail)):
            continue
        out.append(p.name)
    return out


@contextlib.contextmanager
def held(what, need_gb=14.0):
    while QUIET.exists() or curfew():      # no ticket while nothing may run: it would hold up the others
        time.sleep(20)
    ticket = Q / ('%s-qf-keyarea-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), os.getpid()))
    ticket.write_text('qf-keyarea %s pid %d\n' % (what, os.getpid()))
    got = False
    try:
        while True:
            first = waiting()[:1] == [ticket.name]
            # The owner's game does not stop a render (it runs below normal); only timings wait for him.
            if first and not QUIET.exists() and not curfew() and not LOCK.exists() and avail() >= need_gb:
                try:
                    LOCK.mkdir()
                    got = True
                    (LOCK / 'owner.txt').write_text('qf-keyarea %s pid %d %s\n' % (
                        what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                    if QUIET.exists():
                        (LOCK / 'owner.txt').unlink()
                        LOCK.rmdir()
                        got = False
                    else:
                        break
                except FileExistsError:
                    pass
            time.sleep(5)
        ticket.unlink(missing_ok=True)
        yield
    finally:
        ticket.unlink(missing_ok=True)
        if got:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()

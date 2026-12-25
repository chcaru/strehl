"""One job at a time under the PC's shared lock, with a ticket.    python -B lane.py <tag> <GB of memory> <GB of commit room> <seconds at the most> <command ...>
The way of taking the lock is the lane's own (qf-hazefine/scripts/lane.py); new here: the commit room is asked for too, and a job past its time is ended."""
import ctypes
import os
import pathlib
import shutil
import subprocess
import sys
import time
import psutil
LANE, G = 'qf-review-hazefine', pathlib.Path('G:/strehl-work/qf-review-hazefine')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'


class MS(ctypes.Structure):
    _fields_ = [('len', ctypes.c_uint32), ('load', ctypes.c_uint32)] + [(n, ctypes.c_uint64) for n in ('phys', 'free', 'page', 'commit', 'virt', 'vfree', 'ext')]


def room():
    m = MS()
    m.len = ctypes.sizeof(m)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free / 2 ** 30, m.commit / 2 ** 30


def note(s):
    s = time.strftime('%H:%M:%S ') + s
    print(s, flush=True)
    with open(G / 'ledger.txt', 'a') as f:
        f.write(s + '\n')


def acquire(tag, mem, com, until):
    """A ticket; at the head with no room for half a minute it goes to the back, so that others are not held up."""
    while True:
        t = QUEUE / ('%s-%s-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE, os.getpid()))
        t.write_text('%s %s\n' % (LANE, tag))
        subprocess.run([sys.executable, '-I', '-B', str(G / 'guard.py'), 'start', str(os.getpid()), str(t), str(LOCK)], check=True)
        short = None
        try:
            while True:
                if time.time() > until:
                    t.unlink(missing_ok=True)
                    note('%s: no room or no turn in time; memory %.1f, commit %.1f GB' % ((tag,) + room()))
                    sys.exit(7)
                names, (a, b) = sorted(x.name for x in QUEUE.iterdir()), room()
                enough = a >= mem and b >= com
                if names and names[0] == t.name and not LOCK.exists() and not QUIET.exists():
                    if enough:
                        tmp = LOCKS / ('.%s-%d' % (LANE, os.getpid()))
                        tmp.mkdir(exist_ok=True)
                        (tmp / 'owner.txt').write_text('%s %s pid %d %s\n' % (LANE, tag, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S')))
                        try:
                            tmp.rename(LOCK)
                            note('%s: has the lock; memory %.1f, commit %.1f GB' % (tag, a, b))
                            return t
                        except OSError:
                            shutil.rmtree(tmp, ignore_errors=True)
                    elif len(names) > 1:
                        short = short or time.time()
                        if time.time() - short > 30:
                            t.unlink(missing_ok=True)
                            break
                time.sleep(3)
        except BaseException:
            t.unlink(missing_ok=True)
            raise


def main(tag, mem, com, longest, *cmd):
    t = acquire(tag, float(mem), float(com), time.time() + float(os.environ.get('LANE_WAIT', 3600)))
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env |= dict(TEMP=str(G / 'tmp'), TMP=str(G / 'tmp'), LOCALAPPDATA=str(G / 'settings'), STREHL_CACHE_DIR=str(G / 'cache'),
                STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
    code, why, began, low = 1, '', time.time(), (99., 99.)
    try:
        with open(G / 'log' / (tag + '.txt'), 'w', encoding='utf-8') as f:
            p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
            while p.poll() is None:
                r = room()
                low = tuple(map(min, low, r))
                if time.time() - began > float(longest) or r[0] < 6 or r[1] < 2:
                    why = 'ENDED BY ME: %.0f s, memory %.1f, commit %.1f GB' % ((time.time() - began,) + r)
                    for q in psutil.Process(p.pid).children(recursive=True) + [psutil.Process(p.pid)]:
                        q.kill()
                    p.wait()
                time.sleep(1)
            code = p.returncode
    finally:
        try:
            if ' pid %d ' % os.getpid() in (LOCK / 'owner.txt').read_text():
                (LOCK / 'owner.txt').unlink()
                LOCK.rmdir()
        except OSError as e:
            note('lock: %s' % e)
        t.unlink(missing_ok=True)
        note('%s: exit %s %s; least memory %.1f, commit %.1f GB' % ((tag, code, why) + low))
    sys.exit(code)


if __name__ == '__main__':
    main(*sys.argv[1:])

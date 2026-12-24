"""One heavy job at a time, on a PC that several agents share.

A PC with that custom names its lock folder in BENCH_LOCKS. Then a heavy job takes a ticket, waits its turn, needs
memory to start and is ended when memory runs short. Without BENCH_LOCKS nothing waits.
"""
import contextlib
import os
import pathlib
import subprocess
import time

import psutil

START_GB, STOP_GB, LIMIT_S, SHORT_S = 27.0, 10.0, 15 * 60, 90
BELOW_NORMAL = 0x4000 if os.name == 'nt' else 0
_mine = []                                          # held already: a heavy job inside a heavy job does not wait for itself


def locks():
    return pathlib.Path(os.environ['BENCH_LOCKS']) if os.environ.get('BENCH_LOCKS') else None


def lane():
    return os.environ.get('BENCH_LANE') or 'bench'


def available():
    return psutil.virtual_memory().available / 2 ** 30


def _drop(ticket, lock=None):
    if lock:
        with contextlib.suppress(OSError):
            (lock / 'owner.txt').unlink()
            lock.rmdir()
    if ticket:
        ticket.unlink(missing_ok=True)


@contextlib.contextmanager
def held(what, need=START_GB):
    """Hold the PC's one lock while the block runs. `what` says for what; None holds nothing."""
    root = locks()
    if root is None or _mine or not what:
        yield
        return
    queue, lock, quiet = root / 'queue', root / 'gpu.lock', root / 'quiet.flag'
    ticket, short, got = None, None, False
    try:
        while not got:
            if ticket is None:
                if not quiet.exists():
                    stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
                    ticket = queue / f'{stamp}-{lane()}-{os.getpid()}.txt'
                    ticket.write_text(f'{lane()} {what}\n', 'utf-8')
            elif sorted(p.name for p in queue.glob('*.txt'))[:1] == [ticket.name] and not quiet.exists():
                if available() >= need:
                    with contextlib.suppress(FileExistsError):
                        lock.mkdir()
                        got = True
                        (lock / 'owner.txt').write_text(
                            f'{lane()} {what} pid {os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}\n', 'utf-8')
                        break
                else:                               # the queue never waits on one that cannot start
                    short = short or time.time()
                    if time.time() - short > SHORT_S:
                        _drop(ticket)
                        ticket = short = None
                        time.sleep(20)
                        continue
            time.sleep(1)
        _mine.append(1)
        yield
    finally:
        if got:
            _mine.clear()
        _drop(ticket, lock if got else None)


def run(command, env, log, heavy=None):
    """Run a program and return what it printed. `heavy` names a job that takes the lock. A job that the PC cannot
    carry any longer (under 10 GB of memory, or a quarter of an hour) is ended, and says so."""
    with held(heavy):
        started, stopped, peak = time.time(), '', 0
        with open(log, 'w', encoding='utf-8') as out:
            p = subprocess.Popen([str(c) for c in command], env=env, stdout=out, stderr=subprocess.STDOUT,
                                 stdin=subprocess.DEVNULL, creationflags=BELOW_NORMAL)
            try:
                seen = psutil.Process(p.pid)
                while True:
                    try:
                        p.wait(.2)
                        break
                    except subprocess.TimeoutExpired:
                        pass
                    with contextlib.suppress(psutil.Error):
                        peak = max(peak, seen.memory_info().rss)
                    if available() < STOP_GB:
                        stopped = f'stopped: under {STOP_GB:.0f} GB of memory were free'
                    elif time.time() - started > LIMIT_S:
                        stopped = 'stopped after a quarter of an hour'
                    if stopped:
                        break
            finally:
                if p.poll() is None:
                    p.kill()
                    p.wait()
    said = pathlib.Path(log).read_text('utf-8', errors='replace')
    run.last = {'seconds': round(time.time() - started, 1), 'peak_gb': round(peak / 2 ** 30, 2)}
    if stopped or p.returncode:
        raise RuntimeError(f'{pathlib.Path(str(command[0])).name} {command[1]}: '
                           f'{stopped or "ended with " + str(p.returncode)}. It said:\n{said[-1500:]}')
    return said


run.last = {}

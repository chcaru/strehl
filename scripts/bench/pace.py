"""One heavy job at a time, on a PC that several agents share.

A PC with that custom names its lock folder in BENCH_LOCKS. Then a heavy job takes a ticket, waits its turn, needs
memory to start and is ended when memory runs short. Without BENCH_LOCKS nothing waits.

A ticket is a file `queue/<UTC time>-<lane>-<number>.txt`. The bench writes two lines: who and what for, and
`born <number of the process> <when it began>`. A ticket with that line whose program is gone is removed by the next that
waits, which says so. Any other ticket is named to those who wait and never touched. Who loses a ticket takes a new one.
"""
import contextlib
import os
import pathlib
import re
import shutil
import subprocess
import time

import psutil

START_GB, STOP_GB, LIMIT_S, SHORT_S, SAY_S = 27.0, 10.0, 15 * 60, 90, 20
BELOW_NORMAL = 0x4000 if os.name == 'nt' else 0
_mine = []                                          # held already: a heavy job inside a heavy job does not wait for itself


def locks():
    return pathlib.Path(os.environ['BENCH_LOCKS']) if os.environ.get('BENCH_LOCKS') else None


def lane():
    return os.environ.get('BENCH_LANE') or 'bench'


def available():
    return psutil.virtual_memory().available / 2 ** 30


def born(pid=None):
    """The line by which a ticket of the bench names its program: its number, and when that program began."""
    p = psutil.Process(pid)
    return f'born {p.pid} {p.create_time()!r}'


def written_by(file):
    """The number and the beginning of the program that wrote this file; None without a whole line of `born`."""
    try:
        line = re.search(r'^born (\d+) (\d+\.\d+)\n', file.read_text('utf-8', errors='replace'), re.M)
    except OSError:
        return None
    return line and (int(line[1]), float(line[2]))


def gone(file):
    """Whether the program that wrote a ticket has ended. Only a whole line of `born` can tell. A number in a ticket's name
    cannot: a Git Bash script calls itself by a number that is not Windows's, and a lane's name may end in digits."""
    who = written_by(file)
    if not who:
        return False
    try:                                            # the number may have been given out again since
        return abs(psutil.Process(who[0]).create_time() - who[1]) > 2
    except psutil.NoSuchProcess:
        return True
    except psutil.Error:
        return False


def turns(queue, say=print):
    """The names of the tickets, in turn. Those whose program is gone are taken away first, and `say` is told."""
    out = []
    for t in sorted(queue.glob('*.txt'), key=lambda p: p.name):
        if gone(t):
            with contextlib.suppress(OSError):
                t.unlink()
                say(f'  the queue: {t.name} was removed, for its program is gone')
        else:
            out.append(t.name)
    return out


def ahead(queue, ticket):
    """What stands before this ticket, in words. Of a ticket without a line of `born` nobody can tell whether it lives."""
    first = [t for t in sorted(queue.glob('*.txt'), key=lambda p: p.name) if t.name < ticket.name]
    blind = [t.name for t in first if not written_by(t)]
    return f'{len(first)} in the queue before it' + (
        f'. These do not say which program wrote them, so they stand until their owner takes them away: {", ".join(blind)}'
        if blind else '')


def _why(queue, lock, ticket, need):
    """What a waiting job waits for, in one line."""
    try:
        holds = (lock / 'owner.txt').read_text('utf-8', errors='replace').split('\n')[0].strip()
    except OSError:
        holds = ''
    left = ' THAT PROGRAM IS GONE AND LEFT THE LOCK: tell whoever keeps this PC' if gone(lock / 'owner.txt') else ''
    before = ahead(queue, ticket) if ticket else 'no ticket yet: this PC is kept quiet'
    return f'{before}; ' + (f'now: {holds}.{left}' if holds else
                            f'{available():.0f} GB of memory are free, {need:.0f} are needed')


def _say(line):
    print(line, flush=True)


def write(ticket, text):
    """Write a ticket in one stroke: nobody reads the half of it."""
    ready = ticket.with_suffix(f'.{os.getpid()}')
    ready.write_text(text, 'utf-8')
    ready.replace(ticket)


def away(file):
    """Remove a file of our own. Windows refuses while another waiter reads it, so it is tried again."""
    for _ in range(100):
        try:
            return file.unlink(missing_ok=True)
        except PermissionError:
            time.sleep(.05)


def give_back(lock):
    away(lock / 'owner.txt')
    with contextlib.suppress(OSError):
        lock.rmdir()


def _drop(ticket, lock=None):
    if lock:
        give_back(lock)
    if ticket:
        away(ticket)


@contextlib.contextmanager
def held(what, need=START_GB):
    """Hold the PC's one lock while the block runs. `what` says for what; None holds nothing."""
    root = locks()
    if root is None or _mine or not what:
        yield
        return
    queue, lock, quiet = root / 'queue', root / 'gpu.lock', root / 'quiet.flag'
    ticket, short, got, began, told = None, None, False, time.time(), False
    try:
        while not got:
            if not told and time.time() - began > SAY_S:
                told = True
                print(f'  waiting for this PC\'s turn: {_why(queue, lock, ticket, need)}', flush=True)
            if ticket and not ticket.exists():
                print(f'  the queue: {ticket.name}, the ticket of this job, was taken away by somebody. It takes a new one',
                      flush=True)
                ticket, told = None, False
            if ticket is None:
                if not quiet.exists():
                    stamp = time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
                    ticket = queue / f'{stamp}-{lane()}-{os.getpid()}.txt'
                    write(ticket, f'{lane()} {what}\n{born()}\n')
            elif turns(queue, _say)[:1] == [ticket.name] and not lock.exists() and not quiet.exists():
                if available() >= need:
                    ready = root / f'.{lane()}-{os.getpid()}'
                    ready.mkdir(exist_ok=True)
                    (ready / 'owner.txt').write_text(
                        f'{lane()} {what} pid {os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}\n{born()}\n', 'utf-8')
                    try:
                        ready.rename(lock)          # whole or not at all
                        got = True
                        break
                    except OSError:
                        shutil.rmtree(ready, ignore_errors=True)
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

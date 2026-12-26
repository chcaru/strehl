"""One heavy job at a time, or as many as the PC allows, on a PC that several agents share.

A PC with that custom names its lock folder in BENCH_LOCKS. Then a heavy job takes a ticket, waits its turn, needs
memory to start and is ended when memory runs short, with all that it started. Without BENCH_LOCKS nothing waits.

The lock is a folder that a job makes, `gpu.lock`. Where the PC carries more jobs at once, whoever keeps it writes their number,
1 to 9, into `slots.txt` in the lock folder: with 3 there are also `gpu2.lock` and `gpu3.lock`, and the oldest three tickets
may run, each on whichever it can make. It is read anew at every look, so a waiting job follows a change.

A ticket is a file `queue/<UTC time>-<lane>-<number>.txt`. The bench writes two lines: who and what for, and
`born <number of the process> <when it began>`. A ticket with that line whose program is gone is removed by the next that
waits, which says so. Any other ticket is named to those who wait and never touched. Who loses a ticket takes a new one.

A hold belongs to the thread that took it. A hold inside it, in the same thread, goes on at once, and does not ask for memory
of its own. Another thread waits its turn as another program does, and so does a program started inside a hold. Where no
other lock is free, or too little memory, it waits for its parent, and if the parent waits for it, neither ever goes on. So
let a program that you start under a hold take none, and wait inside a hold for no thread of your own that holds too.

Memory is looked at when a job may start. What a job that began just before will still take, nobody knows then.
"""
import contextlib
import ctypes
import os
import pathlib
import re
import shutil
import signal
import subprocess
import threading
import time

import psutil

try:
    from . import closed
except ImportError:                                 # beside render.py, run as a script
    import closed

START_GB, STOP_GB, LIMIT_S, SHORT_S, SAY_S = 27.0, 10.0, 15 * 60, 90, 20
BELOW_NORMAL = 0x4000 if os.name == 'nt' else 0
_mine = []                                          # the threads of this program that hold the lock, by number
_naming = threading.Lock()


def locks():
    return closed.folder(os.environ['BENCH_LOCKS']) if os.environ.get('BENCH_LOCKS') else None


def lane():
    return tidy(os.environ.get('BENCH_LANE') or 'bench')


def tidy(name):
    """A lane's name as a file name can hold it."""
    return re.sub(r'[^\w.-]+', '-', name).strip('-') or 'bench'


class NoFolder(FileNotFoundError):
    """BENCH_LOCKS names no folder."""


def _slots(root):
    """How many jobs may run at once, and what is wrong with the file that says so."""
    try:
        data = (root / 'slots.txt').read_bytes()
    except OSError:
        return 1, ''
    text = data.decode('utf-16' if data[:2] in (b'\xff\xfe', b'\xfe\xff') else 'utf-8-sig', 'replace').split()
    n = int(text[0]) if text and re.fullmatch('[0-9]{1,4}', text[0]) else 0
    return min(max(n, 1), 9), '' if 1 <= n <= 9 else (
        f'{root / "slots.txt"} begins with no number from 1 to 9: {min(max(n, 1), 9)} is taken')


def doors(root):
    """The locks of this PC, one for each job that may run at once: `gpu.lock`, `gpu2.lock` and so on."""
    return [root / f'gpu{k if k > 1 else ""}.lock' for k in range(1, _slots(root)[0] + 1)]


def free(root, ticket, line):
    """Whether it is this ticket's turn: a lock is free, and no more tickets stand before it than may run beside it."""
    locks_ = doors(root)
    return ticket.name in line[:len(locks_)] and not all(lock.exists() for lock in locks_)


def line_of(root):
    """The folder of tickets, made if the lock folder has none yet."""
    if not root.is_dir():
        raise NoFolder(f'BENCH_LOCKS names {root}, and there is no such folder. Name the one that this PC keeps for its '
                       'lock, or take the name away: then nothing waits')
    queue = root / 'queue'
    queue.mkdir(exist_ok=True)
    return queue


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
    out = f'{len(first)} in the queue before it'
    for t in first:
        if not written_by(t):
            try:
                words, old = t.read_text('utf-8', errors='replace').split('\n')[0].strip(), _age(t.stat().st_mtime)
            except OSError:
                continue                            # taken away meanwhile
            out += (f'.\n    {t}, {old} old, says: {words or "nothing"}. Nothing tells whether its program lives. Ask that lane; '
                    'if nobody of it works, remove this one file')
    return out


def _age(then):
    s = max(0, time.time() - then)
    n, unit = next((s / k, u) for k, u in ((86400, 'day'), (3600, 'hour'), (60, 'minute'), (1, 'second')) if s >= k or k == 1)
    return f'{n:.0f} {unit}{"" if round(n) == 1 else "s"}'


def _own(lock):
    """Whether the lock is held by this program, in another thread, or by one that started it: in words; else nothing."""
    who = written_by(lock / 'owner.txt')
    with contextlib.suppress(psutil.Error):
        me = psutil.Process()
        for p in [me, *me.parents()] if who else []:
            if p.pid == who[0] and abs(p.create_time() - who[1]) < 2:
                return ' ANOTHER THREAD OF THIS PROGRAM HOLDS IT.' if p.pid == me.pid else ' THAT PROGRAM STARTED THIS ONE.'
    return ''


def never(what, need, setting=''):
    """Refuse what this PC could not begin if it were empty: it would wait for ever. `setting` names another figure."""
    whole = psutil.virtual_memory().total / 2 ** 30
    if need > whole:
        raise MemoryError(f'{what} asks for {need:.0f} GB of free memory to begin, and this PC has {whole:.0f} GB in all: it would wait '
                          'for ever. Nothing was started. ' + (f'Name another figure in {setting}' if setting else
                          'Do it on a larger PC; or, where nobody shares this one, take BENCH_LOCKS away: then nothing waits'))


def _why(root, ticket, need, free_gb, setting=''):
    """What a waiting job waits for, in words."""
    taken, out, ours = sorted(root.glob('gpu*.lock')), [], 0
    for lock in taken:                              # also one above the number of slots, if that went down
        try:
            holds = (lock / 'owner.txt').read_text('utf-8', errors='replace').split('\n')[0].strip()
        except OSError:
            holds = ''
        if not holds:
            out.append(f'{lock.name} is held, and nobody wrote who holds it. If that stays so, tell whoever keeps this PC')
            continue
        left = ' THAT PROGRAM IS GONE AND LEFT THE LOCK: tell whoever keeps this PC' if gone(lock / 'owner.txt') else _own(lock)
        ours += bool(_own(lock))
        out.append(f'now: {holds}.{left}')
    if ours and ours == len(taken) >= len(doors(root)):
        out.append('If who holds waits for this one to end, neither ever goes on: stop, and take the hold in one of the two only')
    if (root / 'quiet.flag').exists():
        out.append('this PC is kept quiet: quiet.flag lies in its lock folder')
    elif len(taken) < len(doors(root)):
        n, line = len(doors(root)), sorted(p.name for p in (root / 'queue').glob('*.txt'))
        out.append(f'{free_gb:.0f} GB of memory are free, {need:.0f} are needed{_or(setting)}' if ticket and ticket.name in line[:n] else
                   f'a lock is free, but only the oldest {n} tickets may run, and this is not one of them' if n > 1 else
                   'the lock is free, but only the oldest ticket may run, and this is not that one')
    before = ahead(root / 'queue', ticket) if ticket else 'no ticket yet'
    return f'{before}.\n    ' + '\n    '.join(out)


def _or(setting):
    return f'; {setting} names another figure' if setting else ''


def _say(line):
    print(line, flush=True)


def take(queue, who, what):
    """Write a ticket, in one stroke, so that nobody reads the half of it. Two threads never get the same one."""
    with _naming:
        while True:
            ticket = queue / f'{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}-{who}-{os.getpid()}.txt'
            if not ticket.exists():
                break
            time.sleep(.1)
        ready = ticket.with_suffix(f'.{os.getpid()}')
        ready.write_text(f'{who} {what}\n{born()}\n', 'utf-8')
        ready.replace(ticket)
    return ticket


def enter(root, who, what):
    """Take a free lock, whole or not at all. Gives back the text that says who holds it, and the lock; or None."""
    ready = root / f'.{who}-{os.getpid()}-{threading.get_ident()}'
    ready.mkdir(exist_ok=True)
    text = f'{who} {what} pid {os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}\n{born()}\nthread {threading.get_ident()}\n'
    (ready / 'owner.txt').write_text(text, 'utf-8')
    for lock in doors(root):
        with contextlib.suppress(OSError):
            ready.rename(lock)
            return text, lock
    shutil.rmtree(ready, ignore_errors=True)
    return None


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


def drop(ticket, lock, text):
    """Give back one's own ticket, and the lock if it is still one's own: somebody may have taken it away by hand, and
    another program have it now. `text` is what `enter` gave."""
    with contextlib.suppress(OSError):
        if text and (lock / 'owner.txt').read_text('utf-8') == text:
            give_back(lock)
    if ticket:
        away(ticket)


@contextlib.contextmanager
def held(what, need=START_GB, setting=''):
    """Hold the PC's lock, or one of its locks, while the block runs. `what` says for what; None holds nothing. Start no
    program inside a hold that takes one too, and wait there for no thread of your own that does. Where no other lock is
    free, or too little memory, it waits for you, and if you wait for it, neither ever goes on. `setting`: the
    name of the variable that changes `need`, for whoever waits."""
    root = locks()
    if root is None or threading.get_ident() in _mine or not what:
        yield
        return
    never(what, need, setting)
    with turn(root, lane(), what, need, _say, available, SAY_S, setting=setting):
        yield


@contextlib.contextmanager
def turn(root, who, what, need, say, free_gb, patience, most=None, setting=''):
    """The one way to a lock, for `held` here and in render.py. `say` prints a line, `free_gb` tells the free memory, after
    `patience` seconds it says what it waits for, and `most` tickets of one lane may stand in the queue, or as many as there
    are slots. `setting` as for `held`."""
    queue, quiet, me = line_of(root), root / 'quiet.flag', threading.get_ident()
    ticket, short, got, lock, began, told, many, back = None, None, None, None, time.time(), False, False, False
    if _slots(root)[1]:
        say(f'  the queue: {_slots(root)[1]}')
    try:
        while True:
            if ticket and not ticket.exists():
                say(f'  the queue: {ticket.name}, the ticket of this job, was taken away by somebody. It takes a new one')
                ticket, told = None, False
            if ticket is None:
                short = None
                mine = [n for n in turns(queue, say) if re.fullmatch(rf'\d+T\d+Z-{re.escape(who)}-\d+\.txt', n)]
                if most and len(mine) >= max(most, len(doors(root))):
                    if not many:
                        say(f'  the queue: {what} takes no ticket yet, for {who} has {len(mine)} there. It waits until one is gone')
                        many = told = True
                elif not quiet.exists():
                    ticket, told = take(queue, who, what), told and not many
                    continue                        # it may be its turn already
            elif quiet.exists() or not free(root, ticket, turns(queue, say)):
                short = None
            elif free_gb() >= need:
                short = None
                got, lock = enter(root, who, what) or (None, None)
                if got and not quiet.exists():      # the flag may have gone up in between
                    break
                if got:                             # the lock only: the place in the queue is kept
                    drop(None, lock, got)
                    got = lock = None
            elif any(not gone(d / 'owner.txt') for d in root.glob('gpu*.lock')):    # another job has the memory:
                short = None                        # this one keeps its place
            else:                                   # the queue never waits on one that cannot start
                short = short or time.time()
                if time.time() - short > SHORT_S:
                    if not back:
                        say(f'  {what}: {free_gb():.0f} GB of memory are free, {need:.0f} are needed{_or(setting)}. To the back of the '
                            'queue, and so on until they are there')
                    back = True
                    away(ticket)
                    ticket = None
                    time.sleep(20)
                    continue
            if not told and time.time() - began >= patience:
                told = True
                say(f'  {what}: waiting for its turn. {_why(root, ticket, need, free_gb(), setting)}')
            time.sleep(1)
        _mine.append(me)
        yield
    finally:
        if got and me in _mine:
            _mine.remove(me)
        drop(ticket, lock, got)


def too_old(program, said):
    """What to do, in words, where a program does not know what this bench asks of it; '' for every other failure."""
    lacks = re.search(r"unexpected argument '(.+?)'|unrecognized subcommand '(.+?)'|unknown (?:field|variant) `(.+?)`|no question is called “(.+?)”", said)
    if not lacks:
        return ''
    history = 'history' in pathlib.Path(str(program)).stem
    name, package, binary = ('BENCH_HISTORY', 'strehl-edit', 'strehl-history') if history else ('BENCH_PROGRAM', 'strehl-cli', 'strehl')
    return (f'{program} is older than this bench: it does not know {next(q for q in lacks.groups() if q)}. Build one from this source, '
            f'cargo build --locked --release -p {package} --bin {binary}, which puts it in target/release (it needs NASM, and in a '
            'sparse checkout first git sparse-checkout add third-party experiments/native-gpu-gather), and name it in '
            f'{name}. Nothing was made. ')


class Started:
    """A program, and all that it starts, for as long as the block runs: at its end none of them lives, however it ended.

    On Windows they are in one job object, which ends them all, also when this program is ended by force. A list of children
    would not do: whose parent has ended (Git Bash's children, for one) is in no list. Elsewhere they are one session."""

    def __init__(self, command, **named):
        self._job = None
        if os.name != 'nt':
            self.program = subprocess.Popen(command, start_new_session=True, **named)
            return
        self._api, self._job = _job()
        # It stands still until it is in the job, else what it starts in its first moment is outside.
        named['creationflags'] = named.get('creationflags', 0) | 0x4
        try:
            self.program = subprocess.Popen(command, **named)
            try:
                if not self._api.AssignProcessToJobObject(self._job, int(self.program._handle)):
                    raise ctypes.WinError(ctypes.get_last_error())
                psutil.Process(self.program.pid).resume()
            except BaseException:
                self.program.kill()
                self.program.wait()
                raise
        except BaseException:
            self._api.CloseHandle(self._job)
            raise

    def __enter__(self):
        return self.program

    def __exit__(self, *_):
        if self._job is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self.program.pid, signal.SIGKILL)
            self.program.wait()
            return
        self._api.TerminateJobObject(self._job, 1)
        self.program.wait()
        for _ in range(200):                        # they go in a moment, not at once
            if not self._left():
                break
            time.sleep(.05)
        self._api.CloseHandle(self._job)

    def _left(self):
        """How many programs of the job still live; 0 where Windows does not say."""
        told = (ctypes.c_uint32 * 12)()             # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION: ActiveProcesses is the eleventh
        good = self._api.QueryInformationJobObject(self._job, 1, told, ctypes.sizeof(told), None)
        return told[10] if good else 0


def _job():
    """The calls of Windows, and a new job object that ends its programs when nobody holds it any more."""
    from ctypes import wintypes as W
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateJobObjectW.restype, api.CreateJobObjectW.argtypes = W.HANDLE, [ctypes.c_void_p, W.LPCWSTR]
    api.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    api.QueryInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.c_void_p]
    api.AssignProcessToJobObject.argtypes, api.TerminateJobObject.argtypes = [W.HANDLE, W.HANDLE], [W.HANDLE, W.UINT]
    api.CloseHandle.argtypes = [W.HANDLE]

    class Limits(ctypes.Structure):                 # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [('times', ctypes.c_int64 * 2), ('flags', W.DWORD), ('sets', ctypes.c_size_t * 2), ('programs', W.DWORD),
                    ('affinity', ctypes.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD),
                    ('io', ctypes.c_uint64 * 6), ('memory', ctypes.c_size_t * 4)]
    limits = Limits(flags=0x2000)                   # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    job = api.CreateJobObjectW(None, None)
    if not job:
        raise ctypes.WinError(ctypes.get_last_error())
    if not api.SetInformationJobObject(job, 9, ctypes.byref(limits), ctypes.sizeof(limits)):
        why = ctypes.WinError(ctypes.get_last_error())
        api.CloseHandle(job)
        raise why
    return api, job


def look_first(need):
    """Without a lock folder nobody waits, so look at the memory once and refuse what would push the PC over."""
    if locks() is None and available() < need:
        raise MemoryError(f'{available():.0f} GB of memory are free, and this asks for {need:.0f} to begin. Nothing was started. End what '
                          'nobody needs, or name another figure in BENCH_NEED_GB')


def run(command, env, log, heavy=None):
    """Run a program and return what it printed. `heavy` names a job that takes the lock. A job that the PC cannot
    carry any longer (under 10 GB of memory, or a quarter of an hour) is ended, and says so. All that the program started
    ends with it, stopped or not, before the lock is given back."""
    with held(heavy):
        started, stopped, peak = time.time(), '', 0
        with open(log, 'w', encoding='utf-8') as out:
            with Started([str(c) for c in command], env=env, stdout=out, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, creationflags=BELOW_NORMAL) as p:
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
    said = pathlib.Path(log).read_text('utf-8', errors='replace')
    run.last = {'seconds': round(time.time() - started, 1), 'peak_gb': round(peak / 2 ** 30, 2)}
    if stopped or p.returncode:
        raise RuntimeError(too_old(command[0], '' if stopped else said) + f'{pathlib.Path(str(command[0])).name} {command[1]}: '
                           f'{stopped or "ended with " + str(p.returncode)}. It said:\n{said[-1500:]}')
    return said


run.last = {}

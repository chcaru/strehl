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

A WHOLE JOB has the program read every shot of a stack: a new window, a whole render. Two at once are more than a PC of 64 GB has.
It says what it expects, takes a ticket in a folder of its own, `whole`, and raises a sign: the file `quiet.flag`. Its ticket does
not lie in `queue`, for every ticket there keeps a later one back, and a whole job may wait long for memory. While the sign
stands no small job starts, nor what starts the engine without a turn (`clear`). Those that run end; then the whole job takes every lock there is. The sign is older than the
bench: whoever keeps the PC raises it by hand or by a script, and nobody else takes that one down. The bench's own says so in its
first line, and has the line `born`. A whole job that could not have its memory lowers the sign for a while, or nobody would work.

What a killed job of the bench left is taken away by the next that waits, which says so: ticket, lock and sign. On Windows
all that such a job started ends with it (`Started`), and the lock says that in a line; a lock without it is only named.
"""
import contextlib
import ctypes
import functools
import json
import os
import pathlib
import re
import signal
import subprocess
import sys
import threading
import time
import types

import psutil

try:
    from . import closed, whole as reads, withstack_make
except ImportError:                                 # beside render.py, run as a script
    import closed
    import whole as reads
    import withstack_make

START_GB, STOP_GB, LIMIT_S, SHORT_S, SAY_S = 27.0, 10.0, 15 * 60, 90, 20
STILL_S, STILL_CPU, STILL_IO = 60., .01, 2e7    # seconds after which a program of ours that stands still is spoken of: under so much of one core, and under so many bytes a minute
SETTLE_S, BACK_S = 12 * 60, 15 * 60                  # so long a whole job holds the sign and waits; so long it lets the others go then
# Looks, a second apart: so many with the memory in reach before the sign goes up, so many without it before it comes down, and so many
# with every lock free and the memory there before it starts. Then the seconds without a sign after the memory went away again.
NEAR, LOST, STEADY, AGAIN_S = 10, 3, 3, 60
ROW_S, REST_S = 15 * 60, 5 * 60                     # so long whole jobs may follow one another; so long the small ones go then
PROMISE_GB = 3.0                                    # a whole job is ended when this PC can promise less: the programs of others go first
WATCH_S, WANDER_GB = 30 * 60, 1.5                    # so long it looks before less is enough; so much moves while nobody does anything
GAP_S = 60                                          # after so long without a look nobody knows what came in between
STAYS_S = LIMIT_S                                   # a lock of the parent's that stays so long is no small job's that ends by itself
IDLE_S, IDLE_LOOK_S, TRACE_S = 10 * 60, 30, 10      # for `attend`: so long a program named to it must rest; a look at it; a line of the trace
ONE = r'Global\strehl-bench-whole-stack'            # a name in Windows: whoever has it reads a whole stack, with a lock folder or without
FLAG = 'raised by a whole job of the bench'
ENDS = 'all that it started ends with it'
BELOW_NORMAL = 0x4000 if os.name == 'nt' else 0
NORMAL, FULL = 0x20 if os.name == 'nt' else 0, 85        # the priority of other programs; and from how many % on a PC is full
_mine = []                                          # the threads of this program that hold the lock, by number
_whole = []                                         # and those of them that hold all of them, for a whole job
_waited, _guests = {}, []                           # by thread: how long its last whole job waited; the calls of `attend` that run now
_rooms = []                                         # [(when, GB that this PC could promise without the bench)], of the last half hour
_naming = threading.Lock()


def locks():
    if not os.environ.get('BENCH_LOCKS'):
        return None
    at = closed.folder(os.environ['BENCH_LOCKS'])
    for its in 'queue', 'whole':                    # either may be a link to somewhere else
        closed.refuse(at / its)
    try:
        withstack_make.apart(at, 'BENCH_LOCKS')         # nor one that holds captures: `queue` would come to lie beside them
    except withstack_make.Refused as why:
        raise closed.Closed(str(why)) from None
    return at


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


def room():
    """GB that this PC can still promise to programs, and the most that it could if none ran. It is not the free memory: a program
    may ask for much more than it uses, and when the promises are at an end every program fails, not that one alone."""
    if os.name != 'nt':
        m, s = psutil.virtual_memory(), psutil.swap_memory()
        return (m.available + s.free) / 2 ** 30, (m.total + s.total) / 2 ** 30

    class Memory(ctypes.Structure):                 # MEMORYSTATUSEX
        _fields_ = [('size', ctypes.c_uint32), ('load', ctypes.c_uint32), ('all', ctypes.c_uint64 * 7)]
    m = Memory(size=ctypes.sizeof(Memory))
    if not ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)):
        raise ctypes.WinError()
    return m.all[3] / 2 ** 30, m.all[2] / 2 ** 30


def born(pid=None):
    """The line by which a ticket of the bench names its program: its number, and when that program began."""
    p = psutil.Process(pid)
    return f'born {p.pid} {p.create_time()!r}'


def names(text):
    """The number and the beginning of the program that wrote this text; None without a whole line of `born`."""
    line = re.search(r'^born (\d+) (\d+\.\d+)\n', text or '', re.M)
    return line and (int(line[1]), float(line[2]))


def written_by(file):
    return names(_read(file))


def gone(file):
    """Whether the program that wrote a ticket has ended. Only a whole line of `born` can tell. A number in a ticket's name
    cannot: a Git Bash script calls itself by a number that is not Windows's, and a lane's name may end in digits."""
    who = written_by(file)
    return bool(who) and ended(*who)


def ended(pid, began):
    """Whether this program has ended. False where Windows does not say: a question that was refused is no answer."""
    try:                                            # the number may have been given out again since
        return abs(psutil.Process(pid).create_time() - began) > 2
    except psutil.NoSuchProcess:
        return True
    except psutil.Error:
        return False


def _read(file):
    """The text of a file; None where there is none, and '' where nobody can read it now. On Windows a file that Python reads
    can be deleted by nobody at that moment, and whoever keeps the PC would fail to take his sign down. So it is opened to be shared."""
    try:
        with open(file, encoding='utf-8', errors='replace', opener=_shared if os.name == 'nt' else None) as f:
            return f.read()
    except FileNotFoundError:
        return None
    except OSError:
        return ''


def _shared(path, _):
    import msvcrt
    from ctypes import wintypes as W
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateFileW.restype = W.HANDLE
    api.CreateFileW.argtypes = [W.LPCWSTR, W.DWORD, W.DWORD, ctypes.c_void_p, W.DWORD, W.DWORD, W.HANDLE]
    handle = api.CreateFileW(str(path), 0x80000000, 7, None, 3, 0x80, None)       # to read; others may read, write and delete; it must exist
    if handle == W.HANDLE(-1).value:
        raise ctypes.WinError(ctypes.get_last_error())
    return msvcrt.open_osfhandle(handle, os.O_RDONLY)


def _left(file):
    """Whether a job of the bench left this behind: its program is gone, and nothing that it started lives."""
    who = written_by(file)
    if not who or f'\n{ENDS}\n' not in (_read(file) or '') or not gone(file):
        return False
    again = float('inf')                            # its number may have been given out again: what that one starts is not ours
    with contextlib.suppress(psutil.Error):
        again = psutil.Process(who[0]).create_time()
    for p in psutil.process_iter():                 # first when it began: a parent costs a list of all programs each time
        try:
            try:
                if not who[1] <= p.create_time() < again:
                    continue
            except psutil.AccessDenied:             # not known: then its parent decides
                pass
            if p.ppid() == who[0]:
                return False
        except psutil.NoSuchProcess:
            continue
        except psutil.Error:
            return False
    return True


@contextlib.contextmanager
def _gate(root):
    """One program at a time takes away what is left, and hands the sign on. False where somebody has been at it for long."""
    (root / 'whole').mkdir(exist_ok=True)           # not in `queue`: there are scripts that take the first file there for a ticket
    with contextlib.ExitStack() as at:
        try:
            at.enter_context(closed.alone(root / 'whole' / '.sweep', 10))
            got = True
        except (OSError, closed.Closed):            # TimeoutError too; and nobody can look there now
            got = False
        yield got


def _over(file):
    """Whether this is the sign of a whole job whose ticket is gone: it could not take its sign down when it left."""
    said = _read(file) or ''
    ticket = re.search(r'^ticket (.+)$', said, re.M) if file.name == 'quiet.flag' and said.startswith(FLAG) else None
    return bool(ticket) and not (file.parent / 'whole' / ticket[1]).exists()


def sweep(root, say):
    """Takes away the locks and the sign that killed jobs of the bench left, and says so. One program at a time does it, and
    looks again when it is its turn: else a slow one would take away what somebody has made there meanwhile."""
    for file in (*root.glob('gpu*.lock/owner.txt'), *root.glob('.*/owner.txt'), *root.glob('.sign-*'), *root.glob('.gone-*'), root / 'quiet.flag'):
        if not _left(file) and not _over(file):
            continue
        with _gate(root) as mine:
            text, why = _read(file), 'program is gone' if gone(file) else 'job is over'
            if not mine or not (_left(file) or _over(file)) or not (_take_away(file, text) if file.parent == root else give_back(file.parent, text)):
                continue                            # the next look comes in a second
            sign = file.name == 'quiet.flag'
            if sign or file.parent.name.startswith('gpu'):
                say(f'  the queue: {file.name if sign else file.parent.name} was taken over, for its {why}: {text.splitlines()[0]}')


def turns(queue, say=print):
    """The names of the tickets, in turn. Those whose program is gone are taken away first, and `say` is told."""
    out = []
    for t in queue.glob('*.*'):                     # half a ticket: its program was ended while it wrote it
        if t.suffix[1:].isdigit() and gone(t) and closed.may(t):
            with contextlib.suppress(OSError):
                t.unlink()
    for t in sorted(queue.glob('*.txt'), key=lambda p: p.name):
        if gone(t):
            with contextlib.suppress(OSError):
                if not closed.may(t):
                    continue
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
                words, old = (_read(t) or '').split('\n')[0].strip(), _age(t.stat().st_mtime)
            except OSError:
                continue                            # taken away meanwhile
            out += (f'.\n    {t}, {old} old, says: {words or "nothing"}. Nothing tells whether its program lives. Ask that lane; '
                    'if nobody of it works, remove this one file')
    return out


def _age(then):
    s = max(0, time.time() - then)
    n, unit = next((s / k, u) for k, u in ((86400, 'day'), (3600, 'hour'), (60, 'minute'), (1, 'second')) if s >= k or k == 1)
    return f'{n:.0f} {unit}{"" if round(n) == 1 else "s"}'


def _line():
    """This program and those that started it, the nearest first: [(number, when it began)]. Found once, for one between may end."""
    if os.getpid() not in _lines:
        line, p = [], psutil.Process()
        while p:
            up = None
            with contextlib.suppress(psutil.Error, OSError, subprocess.SubprocessError):
                line.append((p.pid, p.create_time()))
                up = p.parent() or _shell_above(p)
            p = up if up and up.pid not in [pid for pid, _ in line] else None
        _lines[os.getpid()] = line
    return _lines[os.getpid()]


_lines = {}


def _shell_above(p):
    """The program that started `p`, a program of Git Bash whose parent has ended for Windows. A script that starts a script leaves such
    a gap: the second takes the place of a program that ends. The shell's own list of programs still knows."""
    ps = pathlib.Path(p.exe()).with_name('ps.exe')
    if os.name != 'nt' or not ps.is_file() or not ps.with_name('msys-2.0.dll').is_file():
        return None
    rows = re.findall(r'(?m)^\S?\s+(\d+)\s+(\d+)\s+\d+\s+(\d+)\s', subprocess.run(
        [str(ps), '-l'], stdin=subprocess.DEVNULL, capture_output=True, text=True, errors='replace', timeout=20, creationflags=0x08000000).stdout)
    above = next((up for _, up, number in rows if int(number) == p.pid), None)
    number = next((number for its, _, number in rows if its == above), None)
    return number and psutil.Process(int(number))


def _holder(lock):
    """Whose lock it is: 'thread', another one of this program; 'hand', this program without the bench; 'parent', one that started
    this one; '?' where nobody can say, for the line of parents ends at a program that began after the lock was taken; '' anybody
    else's. A lock made by hand has no line of `born`, but its first line may say `pid 123`."""
    text = _read(lock / 'owner.txt') or ''
    who = names(text)
    with contextlib.suppress(psutil.Error, OSError):
        said = who or re.search(r' pid (\d+)\b', text.split('\n')[0])
        if not said:
            return ''
        pid, since, line = who[0] if who else int(said[1]), (lock / 'owner.txt').stat().st_mtime, _line()
        its = lambda began: abs(began - who[1]) < 2 if who else began < since + 2
        for number, began in line:
            if number == pid and its(began):
                return 'parent' if pid != os.getpid() else 'thread' if who else 'hand'
        # The first of all programs began long before any lock. One that began later was started by one that is gone.
        if line[-1][1] > since - .1 and its(psutil.Process(pid).create_time()):
            return '?'
    return ''


def _own(lock):
    """Whether the lock is held by this program or by one that started it: in words; else nothing."""
    return {'thread': ' ANOTHER THREAD OF THIS PROGRAM HOLDS IT.', 'hand': ' THIS PROGRAM HOLDS IT, TAKEN BY HAND.',
            'parent': ' THAT PROGRAM STARTED THIS ONE.'}.get(_holder(lock), '')


def clear(what):
    """Wait while the sign stands, for what starts the engine without a turn of its own, as a fold does: a whole job counts on the
    memory. Inside a turn of this thread, or where this program or one that started it holds a lock, it goes on: who raised the sign
    waits for that turn to end, and each would wait for the other."""
    root = locks()
    if root is None or threading.get_ident() in _mine:
        return
    began, told = time.monotonic(), False
    while (root / 'quiet.flag').exists():
        if any(_holder(lock) not in ('', '?') for lock in root.glob('gpu*.lock')):
            return
        sweep(root, _say)
        if not told and time.monotonic() - began >= SAY_S:
            told = True
            _say(f'  {what}: waiting, for this PC is kept quiet: {_flag_says(root)}')
        time.sleep(1)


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
        holds = (_read(lock / 'owner.txt') or '').split('\n')[0].strip()
        if not holds:
            out.append(f'{lock.name} is held, and nobody wrote who holds it. If that stays so, tell whoever keeps this PC')
            continue
        left = ' THAT PROGRAM IS GONE AND LEFT THE LOCK: tell whoever keeps this PC' if gone(lock / 'owner.txt') else _own(lock)
        ours += bool(_own(lock))
        out.append(f'now: {holds}.{left}')
    if ours and ours == len(taken) >= len(doors(root)):
        out.append('If who holds waits for this one to end, neither ever goes on: stop, and take the hold in one of the two only')
    if (root / 'quiet.flag').exists():
        out.append(f'this PC is kept quiet: {_flag_says(root)}')
    elif len(taken) < len(doors(root)):
        n, line = len(doors(root)), sorted(p.name for p in (root / 'queue').glob('*.txt'))
        out.append(f'{free_gb:.0f} GB of memory are free, {need:.0f} are needed{_or(setting)}' if ticket and ticket.name in line[:n] else
                   f'a lock is free, but only the oldest {n} tickets may run, and this is not one of them' if n > 1 else
                   'the lock is free, but only the oldest ticket may run, and this is not that one')
    before = ahead(root / 'queue', ticket) if ticket else 'no ticket yet'
    return f'{before}.\n    ' + '\n    '.join(out)


def _flag_says(root):
    words = (_read(root / 'quiet.flag') or '').lstrip('\ufeff').split('\n')[0].strip()          # a script of Windows writes a mark first
    return words if words.startswith(FLAG) else f'quiet.flag lies in its lock folder{", and says: " + words if words else ""}'


def _or(setting):
    return f'; {setting} names another figure' if setting else ''


def _say(line):
    print(line, flush=True)


def take(queue, who, what, more=''):
    """Write a ticket, in one stroke, so that nobody reads the half of it. Two threads never get the same one. `more`: a third line."""
    closed.refuse(queue)                            # it may have waited for hours since that was asked
    with _naming:
        while True:
            ticket = queue / f'{time.strftime("%Y%m%dT%H%M%SZ", time.gmtime())}-{who}-{os.getpid()}.txt'
            if not ticket.exists():
                break
            time.sleep(.1)
        ready = ticket.with_suffix(f'.{os.getpid()}')
        ready.write_text(f'{who} {what}\n{born()}\n{more}', 'utf-8')
        ready.replace(ticket)
    return ticket


def enter(root, who, what, only=None):
    """Take a free lock, or the one named `only`, whole or not at all. Gives back the text that says who holds it, and the lock; or None."""
    closed.refuse(root)
    ready = root / f'.{who}-{os.getpid()}-{threading.get_ident()}'
    ready.mkdir(exist_ok=True)
    text = f'{who} {what} pid {os.getpid()} {time.strftime("%Y-%m-%d %H:%M:%S")}\n{born()}\nthread {threading.get_ident()}\n' + (
        f'{ENDS}\n' if os.name == 'nt' else '')      # elsewhere nothing ends them when this program is killed
    (ready / 'owner.txt').write_text(text, 'utf-8')
    for lock in [only] if only else doors(root):
        with contextlib.suppress(OSError):
            ready.rename(lock)
            return text, lock
    closed.discard(ready)
    return None


def away(file):
    """Remove a file of our own. Windows refuses while another waiter reads it, so it is tried again. What came to lie among shots stays."""
    for _ in range(100 if closed.may(file) else 0):
        try:
            return file.unlink(missing_ok=True)
        except PermissionError:
            time.sleep(.05)


def _sure(file):
    """What stands in a file. Looks again where nobody could read it at that moment."""
    for _ in range(20):
        text = _read(file)
        with contextlib.suppress(OSError):
            if text != '' or not file.stat().st_size:
                break
        time.sleep(.05)
    return text


def _take_away(what, text, inside=''):
    """Take away a file, or a folder whose file `inside` tells, if that says `text` and nothing else: whether it did. In one stroke, so
    that a program ended in the middle leaves nothing of which nobody can tell whose it was. What came there at the last moment is
    looked at once more and put back. Windows refuses while somebody reads in it, so it is tried again."""
    aside = what.with_name(f'.gone-{os.getpid()}-{threading.get_ident()}')
    told = lambda at: _sure(at / inside if inside else at)
    for _ in range(100 if closed.may(what) else 0):
        if told(what) != text:
            return False
        try:
            what.rename(aside)
        except FileNotFoundError:
            return False
        except OSError:
            time.sleep(.05)
            continue
        same = told(aside) == text
        if not same:
            with contextlib.suppress(OSError):
                if inside or os.name == 'nt':
                    aside.rename(what)
                else:
                    os.link(aside, what)
        closed.discard(aside) if aside.is_dir() else away(aside)
        return same
    return False


def give_back(lock, text=None):
    """Take a lock away, if it still says `text`: whether it did."""
    text = _sure(lock / 'owner.txt') if text is None else text
    if _take_away(lock, text, 'owner.txt'):
        return True
    if text is None or _read(lock / 'owner.txt') != text or not closed.may(lock):
        return False
    away(lock / 'owner.txt')                        # somebody reads in it without an end
    with contextlib.suppress(OSError):
        lock.rmdir()
    return True


def drop(ticket, lock, text):
    """Give back one's own ticket, and the lock if it is still one's own: somebody may have taken it away by hand, and
    another program have it now. `text` is what `enter` gave."""
    if text:
        give_back(lock, text)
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
            sweep(root, say)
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


# ---- a job that reads a whole stack ----

def guard(root):
    """Start a watcher outside this process tree, one for each lock folder: render.py `_watch`. A program in between starts it and
    ends at once, so that it lives on when somebody ends this one with all that it started. If this program is ended by force it
    ends what that had started and gives back what it held. Others would do so too, but only on this code: a lane on an older one,
    a script and whoever keeps the PC would wait for a dead job's sign."""
    if str(root) in guard.done:
        return
    me = psutil.Process()
    apart = {'creationflags': 0x8 | 0x200} if os.name == 'nt' else {'start_new_session': True}
    subprocess.run([sys.executable, '-I', '-S', '-c', f'import subprocess, sys; n = subprocess.DEVNULL; '
                    f'subprocess.Popen(sys.argv[1:], stdin=n, stdout=n, stderr=n, close_fds=True, **{apart!r})', sys.executable, '-B',
                    str(pathlib.Path(__file__).resolve().with_name('render.py')), '_watch', str(me.pid), repr(me.create_time())],
                   stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, **apart)
    guard.done.add(str(root))


guard.done = set()


class Inside(RuntimeError):
    """A whole job was asked for inside a small one's turn."""


def _refuse_inside(root, what, seen=None):
    """Refuse where this program, or one that started it, holds a lock: it would wait for that, and that for it, and all others for both.
    With `seen`, a dict, the job waits already: the parent may do a small job of its own meanwhile, and that ends. So it is refused only
    when one lock has stayed for STAYS_S; until then this gives back, in words, what it waits for."""
    now, waits, there = time.monotonic(), '', set()
    for lock in root.glob('gpu*.lock'):
        who = {'parent': 'the program that started this one', 'hand': 'this very program, by hand',
               '?': 'a program that may have started this one: nobody can say, for one between them has ended'}.get(whose := _holder(lock))
        if who and seen is not None:
            its = lock.name, _read(lock / 'owner.txt')
            there.add(its)
            if now - seen.setdefault(its, now) < STAYS_S:
                waits = f'{lock.name} is held by {who}, for a small job as it seems'
                continue
        if who:
            raise Inside(f'{what} has the program read a whole stack, and wants the PC to itself. But {lock.name} is held by {who}. Each would '
                         'wait for the other, and all other jobs with them. Nothing was started. First give that lock back, or open the place '
                         'before the lock is taken' + ('. If it is not yours, ask again when it is free' if whose == '?' else ''))
    for its in set(seen or ()) - there:
        del seen[its]
    return waits


def _claim():
    """Take the name ONE, by which no two jobs of this PC read a whole stack at once, though one knows no lock folder: what gives it
    back, or None where another has it. It is no file, and it is free again when its program ends, however that ends."""
    if os.name != 'nt':
        import fcntl
        import tempfile
        f = open(pathlib.Path(tempfile.gettempdir()) / f'{ONE.rsplit(chr(92), 1)[-1]}.lock', 'w')
        try:
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            f.close()
            return None
        return f.close
    from ctypes import wintypes as W
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateMutexW.restype, api.CreateMutexW.argtypes = W.HANDLE, [ctypes.c_void_p, W.BOOL, W.LPCWSTR]
    api.WaitForSingleObject.restype, api.WaitForSingleObject.argtypes = W.DWORD, [W.HANDLE, W.DWORD]
    api.ReleaseMutex.argtypes = api.CloseHandle.argtypes = [W.HANDLE]
    it = api.CreateMutexW(None, False, ONE)
    if it and api.WaitForSingleObject(it, 0) in (0, 0x80):      # free, or left by a program that was ended
        return lambda: (api.ReleaseMutex(it), api.CloseHandle(it))
    if it:
        api.CloseHandle(it)
    return None


def _taken():
    """Whether another job has the name ONE now."""
    back = _claim()
    if back:
        back()
    return not back


def _since(root, now=None):
    """When the first of a row of whole jobs raised the sign."""
    file = root / 'whole' / '.since'
    with contextlib.suppress(OSError, ValueError):
        if now:
            closed.safe(file).write_text(repr(now), 'utf-8')
        return float(_read(file) or '')
    return time.time()


def wholes(root, say=print):
    """The tickets of the whole jobs, in turn: [(name, what its third line says)]. A file there that is not whole is none."""
    out, queue = [], root / 'whole'
    for name in turns(queue, say) if queue.is_dir() else ():
        said = (_read(queue / name) or '').split('\n')
        with contextlib.suppress(ValueError, KeyError, TypeError, IndexError):
            told = json.loads(said[2])
            float(told['room']), float(told['free'])
            if written_by(queue / name):
                out.append((name, told))
    return out


def _pause(root, more=0):
    """Seconds for which no whole job may raise a sign, for one has let the small jobs go; `more` makes it so many at least. It lies in
    the lock folder and not in a ticket: whoever let them go may be gone himself."""
    file, now = root / 'whole' / '.pause', time.time()
    try:
        left = float(_read(file) or 0) - now
    except ValueError:                              # somebody writes it at this moment
        left = 0
    left = left if 0 < left < max(BACK_S, AGAIN_S) + 60 else 0       # more than that: the clock was set back
    if more > left:
        left = more
        with contextlib.suppress(OSError, closed.Closed):
            closed.safe(file).write_text(repr(now + more), 'utf-8')
    return left


def _next(root, say=print, more=(0., 0.)):
    """The name of the whole job whose turn it is: the oldest that could have its memory, if `more` came free, as for `_short`. One
    that asks for more than there is keeps back none of its kind. In a pause it is nobody's turn: else three of them would hand the
    sign round, and no small job would ever start."""
    if _pause(root):
        return None
    return next((name for name, told in wholes(root, say) if not _short(told['room'], told['free'], more)), None)


def _sign(ticket):
    """What the sign says while this whole job holds it. '' where the ticket is gone."""
    said = (_read(ticket) or '').split('\n')
    return f'{FLAG}: {said[0]}\n{said[1]}\n{ENDS if os.name == "nt" else ""}\nticket {ticket.name}\n' if len(said) > 2 else ''


def _raise(flag, sign):
    """Raise the sign, whole or not at all, and never over another."""
    if not closed.may(flag.parent):
        return
    ready = flag.with_name(f'.sign-{os.getpid()}-{threading.get_ident()}')
    ready.write_text(sign, 'utf-8')
    try:
        ready.rename(flag) if os.name == 'nt' else os.link(ready, flag)         # both refuse where one stands
    except OSError:
        pass
    away(ready)


def _pass_on(root, sign, say, on=True):
    """Take one's own sign down, or hand it to the whole job that comes next, if `on`: only one that has run hands it on, for with a
    handed sign a new wait begins. Another's stays. Under `_gate`, and when one's own
    ticket is gone: so nobody hands it to a job that is just leaving."""
    flag = root / 'quiet.flag'
    if sign and _take_away(flag, sign):
        after = _next(root, say) if on else None
        to = after and _sign(root / 'whole' / after)
        if to:
            _raise(flag, to)


def _all_locks(root, who, what, got):
    """Every lock of this PC, or none: puts (text, lock) of each into `got`, so that whoever is stopped in the middle gives them back."""
    for lock in doors(root):
        one = enter(root, who, what, lock)
        if not one:
            return False
        got.append(one)
    return {lock for _, lock in got} == set(root.glob('gpu*.lock'))


def _each(*steps):
    """Every step, though somebody presses Ctrl+C in one: that one is taken again, and he is heard at the end."""
    wrong = None
    for step in steps:
        for _ in range(3):
            try:
                step()
                break
            except BaseException as why:
                wrong = wrong or why
    if wrong:
        raise wrong


def _gives(root):
    """GB that the running jobs give back when they end, of what can be promised and of the free memory: what the programs that they
    started hold now. A job that nobody can find by its lock gives nothing."""
    private = used = 0
    for who in {written_by(lock / 'owner.txt') for lock in root.glob('gpu*.lock')} - {None}:        # one may hold two of them
        with contextlib.suppress(psutil.Error):
            holder = psutil.Process(who[0])
            for child in holder.children(recursive=True) if abs(holder.create_time() - who[1]) < 2 else ():
                with contextlib.suppress(psutil.Error):
                    m = child.memory_info()
                    private, used = private + getattr(m, 'private', m.rss), used + m.rss
    return private / 2 ** 30, used / 2 ** 30


def _short(asks_room, asks_free, more=(0., 0.), why=''):
    """What of its memory is not there, in words, if `more` came free: GB that can be promised, and GB of free memory. '' if all is."""
    (now, _), free = room(), available()
    return ' and '.join([f'{has:.0f} GB {what}, {need:.0f} are needed{also}' for has, need, what, comes, also in (
        (now, asks_room, 'can still be promised to programs', more[0], why), (free, asks_free, 'of memory are free', more[1], ''))
        if has + comes < need])


def _forget():
    """As if nobody had looked at this PC yet."""
    _rooms.clear(), _three.clear(), _keepers.clear()


_keepers = {}                                       # what `_others` looks with
_works = {}                                         # by thread: what `foretell` said of its whole job, at the pace that was taken
_three = []                                         # the last looks as they were: one alone may meet a small job between two states


def _noted(left):
    """Write down what this PC can promise now, without what the bench has. The middle one of three looks counts."""
    now = time.monotonic()
    with _naming:
        if _rooms and not 0 <= now - _rooms[-1][0] <= GAP_S:
            _forget()
        _three.append(left)
        del _three[:-3]
        _rooms.append((now, sorted(_three)[len(_three) // 2]))
        while len(_rooms) > 3 and _rooms[1][0] <= now - WATCH_S:
            _rooms.pop(0)


class Steady:
    """How far other programs move what this PC can promise. As much has to be left over beside a whole job, and 3 GB: then who came
    once within the last half hour may come again while it runs, and nobody fails. A program that lies still counts for nothing, however
    large it is. The looks belong to this program and not to the job: the second place that it opens need not look on anew."""

    def __init__(self, cost, say=lambda text: None):
        """`cost.slower` is the same job at lesser paces. `cost` becomes the fullest that may start at this look. Only the last may start with the
        smaller spare: the full pace is worth seconds, and wants the larger one. What others took within the half hour counts at each pace."""
        every = [cost, *getattr(cost, 'slower', ())]
        fits = [c for c in every if not getattr(c, 'under', '') or c.dares and not c.second] or every[-1:]
        if len({c.room for c in fits}) == 1 and cost.least is None:             # somebody named the figure: the fullest that it is enough for
            fits = fits[:1]
        self.costs, self.cost, self.say, self.said = fits, fits[0], say, ''

    def look(self, more=0., still=None):
        """`more`: GB that the jobs of the bench hold now, for they end before a whole one starts. `still`: whether they hold as much
        after the look: one that grows by a GB while it is asked would look like a burst of somebody else."""
        left = room()[0] + more
        if still is None or still():
            _noted(left)

    def swing(self):
        """GB between the most and the least within the time that is looked at. What was there when the wait began and went counts too."""
        its = [gb for _, gb in list(_rooms)]
        return max(its) - min(its) if its else 0.

    def long(self):
        return bool(_rooms) and _rooms[-1][0] - _rooms[0][0] >= WATCH_S * .98

    def _asks(self, cost):
        """GB that must be promised to begin like this, and why, in words. The floor of this PC's keeper raises that, and never lowers it."""
        lowest = reads.floor()
        need, why = self._demand(cost, lowest)
        return (lowest, ', for the keeper of this PC lets no whole job start with less') if lowest > need else (need, why)

    def _demand(self, cost, lowest):
        if cost.least is None:
            return cost.room, ''
        burst = its if (its := self.swing()) > WANDER_GB else 0.
        enough, last = cost.least + burst, cost is self.costs[-1]
        took = f', for other programs took or gave back {burst:.0f} GB within {_span(WATCH_S)}' if burst else ''
        if last and self.long() or enough > cost.room:                          # a burst of over 12 GB asks for more than the larger spare, at any pace
            return enough, took
        return cost.room, f' now, or {max(enough, lowest):.0f} when it has looked on for {_span(WATCH_S)}{took}' if last else ''

    def asks(self):
        """The same of the pace that asks for the least."""
        return self._asks(self.costs[-1])

    def short(self, more=(0., 0.)):
        """What is not there of its memory, in words, or '': then `cost` says at which pace it may start."""
        try:                                        # what the keeper wrote was well when the wait began: it waits until it is again
            reads.floor(), reads.beside()
        except ValueError as broken:
            if self.said != (said := str(broken)):
                self.said = said
                self.say(f'  It waits: {said}')
            return said
        for self.cost in self.costs:
            need, why = self._asks(self.cost)
            if not (lacks := _short(need, self.cost.free, more, why)):
                break
        return lacks


# ---- what `attend` asks of a wait ----

class TooLate(TimeoutError):
    """A whole job did not get this PC in the time that `attend` gave it. Nothing was started."""


class Stopped(RuntimeError):
    """The file that `attend` was told to obey came while a whole job waited. Nothing was started."""


class Idle:
    """Whether programs of these names rest: for ten minutes none is new, none has computed for more than half a second of thirty,
    and their memory has not moved by half a GB. One that lies still for days rests. Nobody touches them. `called`: how they are called in
    words, where their names are not to be said."""

    def __init__(self, names_, called=''):
        self.names = {re.sub(r'\.exe$', '', pathlib.PurePath(n).name.lower()) for n in names_}
        self.called = called or ' or '.join(sorted(self.names))
        self.was, self.since, self.next = None, 0., 0.

    def _look(self):
        out = {}
        for p in psutil.process_iter():
            with contextlib.suppress(psutil.Error):
                if re.sub(r'\.exe$', '', p.name().lower()) in self.names:
                    m = p.memory_info()
                    out[p.pid, p.create_time(), re.sub(r'\.exe$', '', p.name().lower())] = sum(p.cpu_times()[:2]), getattr(m, 'private', m.rss) / 2 ** 30
        return out

    def works(self):
        """What keeps the job back, in words, or ''."""
        now = time.monotonic()
        if now >= self.next:
            is_, was = self._look(), self.was
            if was is None or set(is_) - set(was) or any(cpu - was[k][0] > .5 for k, (cpu, _) in is_.items()) or abs(
                    sum(gb for _, gb in is_.values()) - sum(gb for _, gb in was.values())) >= .5:
                self.since = now
            self.was, self.next = is_, now + IDLE_LOOK_S
        return '' if now - self.since >= IDLE_S else (
            f'{self.called} has worked within {_span(IDLE_S)}, or nobody has looked on for so long yet')


OTHERS = "this PC's other heavy work"


def _least(cost):
    """GB of room with which such a job starts at the least."""
    with contextlib.suppress(ValueError):
        return max(cost.least or cost.room, reads.floor())
    return cost.least or cost.room


def keepers():
    """What the two files of this PC's keeper say, for a trace: figures, and never a name."""
    try:
        return f' floor {reads.floor():g} list {len(reads.beside())}'
    except ValueError:
        return ' the floor or the list cannot be read'


def _others():
    """What looks after the programs that the keeper of this PC wrote down, or None. One for this program: a second job need not begin anew."""
    names_ = reads.beside()
    if names_ and _keepers.get('names') != names_:
        _keepers.update(names=names_, idle=Idle(names_, OTHERS))
    return _keepers['idle'] if names_ else None


def at_work(seconds=None, root=None):
    """(how many names the keeper wrote down as this PC's other heavy work, how many of them compute now), by the rule of `Idle` over so many seconds."""
    seconds = seconds or IDLE_LOOK_S
    if not (names_ := reads.beside(root)):
        return 0, 0
    its = Idle(names_)
    was = its._look()
    time.sleep(seconds)
    is_, busy = its._look(), set()
    for k, (cpu, gb) in is_.items():
        if k not in was or cpu - was[k][0] > .5 * seconds / 30 or abs(gb - was[k][1]) >= .5:
            busy.add(k[2])
    return len(names_), len(busy)


def chosen():
    """What `foretell` said of the whole job that this thread runs, at the pace that was taken for it; None outside of one."""
    return _works.get(threading.get_ident())


class Guest:
    """One call of `attend`: until when its whole jobs may wait, the file that stops them, the programs that must rest, and the trace. It
    counts for the thread that called it and for each that began after it."""

    def __init__(self, hours, beside=(), stop=None, trace=None, heed=None):
        self.thread, self.until, self.stop, self.trace = threading.current_thread(), time.monotonic() + hours * 3600, stop, trace
        self.heed = heed
        self.before = set(threading.enumerate())
        self.idle, self.seen, self.wrote, self.load = Idle(beside) if beside else None, [], float('-inf'), psutil.cpu_times()

    def told(self):
        return bool(self.stop) and self.stop.exists()

    def heard(self, log):
        """Why the job is to end, by what the engine has said so far; '' where nobody asked for that, or it says nothing against it."""
        if not self.heed or not log:
            return ''
        with contextlib.suppress(FileNotFoundError):
            return self.heed(closed.read(log).decode('utf-8', 'replace').replace('\r\n', '\n')) or ''
        return ''

    def write(self, state, job=0.):
        """A line of the trace every ten seconds. It names no program and no folder."""
        now = time.monotonic()
        if not self.trace or now - self.wrote < TRACE_S:
            return
        t, was = psutil.cpu_times(), self.load
        idle, every = t.idle - was.idle, t.idle - was.idle + t.user - was.user + t.system - was.system
        self.wrote, self.load = now, t
        with contextlib.suppress(OSError, closed.Closed), open(closed.safe(self.trace), 'a', encoding='utf-8') as f:
            f.write(f'{time.strftime("%Y-%m-%d %H:%M:%S")} {state:5} room {room()[0]:.1f} free {available():.1f} job {job:.1f} '
                    f'processor {100 * (1 - idle / every) if every > 0 else 0:4.0f} %{keepers()}\n')


def guest():
    """The call of `attend` that this thread's jobs belong to, or None."""
    me = threading.current_thread()
    return next((g for g in _guests if g.thread is me), None) or min(
        (g for g in _guests if me not in g.before), key=lambda g: g.until, default=None)


def _work():
    """What of other work keeps a whole job back, in words, or '': what the keeper of this PC wrote down, and what `attend` was told."""
    its = guest()
    try:
        others = _others()
    except ValueError as broken:
        return str(broken)
    return next(filter(None, [idle.works() for idle in (others, its and its.idle) if idle]), '')        # both are asked at every look


def _late(what, lacks):
    """What a waiting job lacks, with what `attend` asks for as well. Raises where that says that the wait is over."""
    its, work = guest(), _work()                    # asked at every look: its rest is counted while memory is short too
    lacks = lacks or work
    if its is None:
        return lacks
    its.write('waits')
    if its.told():
        raise Stopped(f'{what}: {its.stop} told it to stop. Nothing was started')
    if time.monotonic() > its.until:
        raise TooLate(f'{what}: this PC did not come free for it in the time that was given{": " + lacks if lacks else ""}. Nothing was started')
    return lacks


@contextlib.contextmanager
def whole(what, cost, setting='', say=_say, who=None, ready=None):
    """The whole PC for a job that has the program read every shot of a stack: one at a time, and no small job beside it. `cost`
    is what `foretell` in whole.py gives. Without a lock folder it waits for another job of its kind alone. Where the memory is then
    there but for the larger spare, it looks on for half an hour, and else refuses. Where `cost.slower` names lesser paces it starts at the
    fullest that may start, and `chosen()` says which. A figure that somebody named and that is under the forecast is refused,
    but where he wrote `anyway` behind it. `ready` is asked while it waits: if that says that another has made the thing meanwhile, the block runs with False, and no turn is taken. Inside another whole
    hold of this thread it goes on at once. Inside a small one it refuses: two that did so would wait for each other for ever."""
    root, me = locks(), threading.get_ident()
    if me in _whole:
        yield True
        return
    if me in _mine:
        raise Inside(f'{what} has the program read a whole stack, and wants the PC to itself. This thread holds the turn of a small job. '
                     "Nothing was started. Do it before that `with`, or take the turn for both: with render.whole('what for', the folder "
                     'of the shots):')
    steady, first = Steady(cost, say), cost
    cost = steady.costs[-1]                         # what it asks for at the least: at another pace, or at its own
    if getattr(cost, 'under', '') and not cost.dares:
        raise MemoryError(f'{what}: {cost.under}. Nothing was started. Take the figure away, or write {cost.second} if you mean it')
    most, least, began = room()[1], _least(cost), time.monotonic()
    if least > most or cost.free > psutil.virtual_memory().total / 2 ** 30:
        whole_ = psutil.virtual_memory().total / 2 ** 30
        raise MemoryError(f'{what} asks for {cost.free:.0f} GB of free memory to begin, and for {least:.0f} GB that it may use. This PC has '
                          f'{whole_:.0f} GB in all, and can promise {most:.0f} to programs. It would wait for ever. Nothing was started. '
                          f'Do it on a larger PC{_or(setting)}')
    if root is None:
        say(f'  {what}: BENCH_LOCKS names no lock folder. So this waits for no small job, and none waits for it, but no two such jobs run at once')
        told = back = None
        try:
            while not (back := _claim()):
                if ready and ready():
                    yield False
                    return
                if not told:
                    told = True
                    say(f'  {what}: another job reads a whole stack now. It waits for the end of that')
                _late(what, 'another job reads a whole stack')
                time.sleep(1)
            looks_on = False
            while True:
                steady.look()
                lacks = steady.short()
                if lacks and (steady.long() or _short(_least(cost), cost.free)):
                    break
                lacks = _late(what, lacks)
                if not lacks:
                    break
                if not looks_on:
                    looks_on = True
                    say(f'  {what}: {lacks}. It looks on, and starts if nothing else takes much')
                time.sleep(1)
            if lacks:
                raise MemoryError(f'{what}: {lacks} to begin. Nothing was started. End what nobody needs{_or(setting)}')
            _waited[me] = time.monotonic() - began
            _begins(what, steady, first, say)
            _whole.append(me)                       # so a render that it starts is ended too when this PC can promise nothing more
            yield True
        finally:
            _works.pop(me, None)
            if me in _whole:
                _whole.remove(me)
            if back:
                back()
        return
    _refuse_inside(root, what)
    with _whole_turn(root, who or lane(), what, first, say, setting, ready) as turned:
        yield turned


def _begins(what, steady, first, say):
    """Write down at which pace a whole job starts, and say so where that is not the first that it would take."""
    _works[threading.get_ident()] = steady.cost
    if steady.cost is not first:
        say(f'  {what}: {reads.stepped(steady.cost, first, room()[0], steady._asks(first)[0])}')


@contextlib.contextmanager
def _whole_turn(root, who, what, first, say, setting, ready):
    line_of(root)
    queue, flag, me = root / 'whole', root / 'quiet.flag', threading.get_ident()
    queue.mkdir(exist_ok=True)
    guard(root)
    ticket, sign, got, raised, began, told, away_told, turned, ran = None, '', [], None, time.monotonic(), False, False, True, False
    one, watched, parents = None, Steady(first, say), {}
    cost = watched.costs[-1]                        # the ticket names the least that it asks for
    near = lost = steady = 0

    def leave(on=False, pause=0):
        """The ticket and the sign, in one stroke for all who look by `_gate`."""
        if on and not 0 <= time.time() - _since(root) <= ROW_S:     # a long row of them: the small jobs have their time
            on, pause = False, REST_S
        with _gate(root):
            _pause(root, pause)
            if ticket:
                away(ticket)
            _pass_on(root, sign, say, on)
    try:
        while True:
            if ready and ready():
                turned = False
                break
            sweep(root, say)
            if ticket and not ticket.exists():
                say(f'  the queue: {ticket.name}, the ticket of this job, was taken away by somebody. It takes a new one')
                leave()
                ticket = None
            if ticket is None:
                ticket = take(queue, who, what, json.dumps({'private': cost.private, 'room': _least(cost), 'free': cost.free,
                                                            'minutes': cost.minutes}) + '\n')
                sign, raised = _sign(ticket), None
            parent = _refuse_inside(root, what, parents)
            stands, now, taken = _read(flag), time.monotonic(), list(root.glob('gpu*.lock'))
            back = _gives(root)
            if back[0] or not _taken():             # a whole job that knows no lock folder is no burst, and nobody can tell what it holds
                watched.look(back[0], lambda: not back[0] or abs(_gives(root)[0] - back[0]) < .5)
            lacks = _late(what, watched.short(back) or parent)
            lacks = lacks + _or(setting) if lacks else 'another job reads a whole stack, and knows no lock folder' if _taken() else ''
            if stands and stands == sign:
                raised = raised or now
                steady = 0 if taken or lacks else steady + 1
                lost = lost + 1 if lacks else 0
                if steady >= STEADY:
                    # Whoever keeps the PC may have raised his sign in between, and another program may have taken the memory.
                    if _all_locks(root, who, what, got) and _read(flag) == sign and not watched.short() and not _work() and (one := _claim()):
                        break
                    while got:
                        drop(None, *got[-1][::-1])
                        got.pop()
                if lost >= LOST:                                # nobody stands still for one that cannot begin
                    if not away_told:
                        say(f'  {what}: its memory went away again: {lacks}. The sign is down and small jobs go on. It looks again '
                            f'in {_span(AGAIN_S)}, and so each time')
                    away_told = True
                    leave(pause=AGAIN_S)
                    ticket = None
                    continue
                if now - raised > SETTLE_S:
                    names = ', '.join(sorted(lock.name for lock in taken))
                    say(f'  {what}: {names + " did not come free" if taken else lacks or "a lock could not be taken"}. No small job started for '
                        f'{_span(SETTLE_S)}. They may go now, and it tries again in {_span(BACK_S)}')
                    leave(pause=BACK_S)
                    ticket = None                               # a new one, behind the others of its kind
                    continue
            else:
                raised, steady, lost = None, 0, 0
                # An instant of memory is none. Each counts for itself: an older one in reach now and then does not keep it back for good.
                near = near + 1 if stands is None and not lacks and not _pause(root) else 0
                if near >= 2 * NEAR or near >= NEAR and _next(root, say, back) == ticket.name:
                    near = 0
                    _since(root, time.time())
                    _raise(flag, sign)
                    continue
            if not told and now - began >= SAY_S:
                told = True
                say(f'  {what}: waiting for the PC to itself. {_why_whole(root, ticket, sign, watched, setting, parent or _work())}')
            time.sleep(1)
        if turned:
            ran, _waited[me] = True, time.monotonic() - began
            _begins(what, watched, first, say)
            _mine.append(me)
            _whole.append(me)
        yield turned
    finally:
        _works.pop(me, None)
        if me in _whole:
            _whole.remove(me)
            _mine.remove(me)
        # The sign goes on while the locks are still held, so that nobody slips in between.
        _each(functools.partial(leave, ran), *(functools.partial(drop, None, lock, text) for text, lock in got), *([one] if one else []))


def _span(s):
    return f'{s / 60:.0f} minutes' if s >= 90 else f'{s:.0f} seconds'


def _why_whole(root, ticket, sign, watched, setting, also=''):
    """What a whole job waits for, in words."""
    taken, stands = sorted(root.glob('gpu*.lock')), _read(root / 'quiet.flag')
    before = [n for n, _ in wholes(root) if n < ticket.name] if _next(root) not in (None, ticket.name) else []
    lacks, setting = (short, setting) if (short := watched.short((0, 0) if stands == sign else _gives(root))) else (also, '')
    if before:
        out = [f'{len(before)} of its kind before it']
    elif stands is not None and stands != sign:
        out = [f'this PC is kept quiet: {_flag_says(root)}']
    elif stands is None and lacks:
        out = [f'{lacks}{_or(setting)}. Small jobs go on until it could have that']
    elif taken:
        out = ['small jobs end first, and no new one starts']
    else:
        out = [lacks + _or(setting) if lacks else 'it is its turn in a moment']
    for lock in taken:
        words = (_read(lock / 'owner.txt') or '').split('\n')[0].strip()
        out.append(f'{lock.name}: {words or "nobody wrote who holds it. If that stays so, tell whoever keeps this PC"}')
    return '\n    '.join(out)


def standing(root):
    """What `python scripts/bench queue` says of this moment: lines. It takes nothing away and starts nothing."""
    queue, out = root / 'queue', []
    (now, most), free = room(), available()
    out.append(f'{free:.0f} GB of memory are free, and {now:.0f} of {most:.0f} GB can still be promised to programs')
    try:
        lowest, leap, (names_, busy) = reads.floor(root), reads.burst(root), at_work(2, root)
        if leap != reads.BURST:
            out.append(f'the keeper of this PC has a start at once keep room for a burst of {leap:g} GB')
        if lowest or names_:
            out.append(f'the floor is {lowest:g} GB: with less room no whole job starts' if lowest else 'there is no floor')
            out.append(f'the list of the other heavy work of this PC has {names_} name{"s" if names_ != 1 else ""}, {busy} at work now')
    except ValueError as broken:
        out.append(f'No whole job starts: {broken}')
    if (root / 'quiet.flag').exists():
        out.append(f'No small job starts: {_flag_says(root)}')
    if _pause(root):
        out.append(f'Small jobs go before any whole one for {_span(_pause(root))} more: one let them go, for its turn did not come')
    runs = {}                                       # by the program: a whole job wrote its locks one after the other
    for lock in sorted(root.glob('gpu*.lock')):
        runs.setdefault(written_by(lock / 'owner.txt') or lock.name, []).append(lock)
    for who, at in runs.items():
        words = (_read(at[0] / 'owner.txt') or '').split('\n')[0].strip() or 'nobody wrote who holds it'
        dead = '. ITS PROGRAM IS GONE' if gone(at[0] / 'owner.txt') else ''
        out.append(f'runs: {words} ({", ".join(lock.name for lock in at)}){dead}')
    small = sum(written_by(t) not in runs for t in queue.glob('*.txt'))
    for t in sorted((root / 'whole').glob('*.txt')):
        said = (_read(t) or '').split('\n')
        with contextlib.suppress(ValueError, KeyError, IndexError, TypeError):
            c = json.loads(said[2])
            state = 'runs now' if len(runs.get(written_by(t), ())) >= len(doors(root)) else 'waits' + (', but ITS PROGRAM IS GONE' if gone(t) else '')
            out.append(f'a whole job {state}: {said[0]}. It expects {c["private"]:.0f} GB and {c["minutes"]} minutes, and starts with '
                       f'{c["free"]:.0f} GB free and {c["room"]:.0f} to be promised')
    out.append(f'{small} small job{"s wait" if small != 1 else " waits"}')
    return out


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


@contextlib.contextmanager
def _in_words(command):
    """Where this PC has no memory left to start a program, that is said."""
    try:
        yield
    except OSError as why:
        if closed.no_room(why):
            raise MemoryError(closed.none_for(f'start {pathlib.Path(str(command[0])).name}')) from None
        raise


class Started:
    """A program, and all that it starts, for as long as the block runs: at its end none of them lives, however it ended.

    On Windows they are in one job object, which ends them all, also when this program is ended by force. A list of children
    would not do: whose parent has ended (Git Bash's children, for one) is in no list. Elsewhere they are one session.

    The program is born in the job. It used to be made standing still, put into the job and then let go: whoever ended the bench in that
    moment left a program that stood still for ever and held its files. One of a test lay on a PC for a day.

    What the bench starts goes below normal priority, so that the PC stays smooth. Beside many programs at normal priority it may then get no time at all, and a call
    that waits without a word is taken for one that hangs. So whoever stands still for a minute is spoken of: `what` names it."""

    def __init__(self, command, what=None, **named):
        self._job, self._over, self._eye = None, threading.Event(), None
        self._below = bool(named.get('creationflags', 0) & 0x4000)
        self._what = what or ' '.join(pathlib.Path(str(c)).name if n == 0 else str(c) for n, c in enumerate(command[:2]))
        if os.name != 'nt':
            with _in_words(command):
                self.program = subprocess.Popen(command, start_new_session=True, **named)
            return
        self._api, self._job = _job()
        try:
            with _in_words(command):
                self.program = _Born(self._api, self._job, command, **named)
        except BaseException:
            self._api.CloseHandle(self._job)
            raise

    def __enter__(self):
        eye = threading.Thread(target=self._watch, daemon=True)
        with contextlib.suppress(RuntimeError, MemoryError):        # no room for a thread: then nobody speaks of it, but it runs, and ends with the block
            eye.start()
            self._eye = eye
        return self.program

    def _spent(self):
        """Seconds of processor and bytes read and written so far, of the program and of all that it started; None where nobody says."""
        if self._job is not None:
            told = (ctypes.c_uint64 * 12)()         # JOBOBJECT_BASIC_AND_IO_ACCOUNTING_INFORMATION: two times of 100 ns; two of a period, four counts of 32 bits; then six of the disk
            if not self._api.QueryInformationJobObject(self._job, 8, told, ctypes.sizeof(told), None):
                return None
            return (told[0] + told[1]) / 1e7, told[9] + told[10]
        with contextlib.suppress(psutil.Error):
            p = psutil.Process(self.program.pid)
            return sum(sum(q.cpu_times()[:2]) for q in [p, *p.children(recursive=True)]), 0
        return None

    def _watch(self):
        """Says so when the program had no processor and moved no bytes for STILL_S, and again each time that this has doubled."""
        since, last, wait = time.monotonic(), self._spent(), STILL_S
        while not self._over.wait(min(1., STILL_S / 4)):
            now, spent = time.monotonic(), self._spent()
            if spent is None or last is None or self.program.poll() is not None:
                return
            if spent[0] - last[0] > STILL_CPU * STILL_S or spent[1] - last[1] > STILL_IO:
                since, last, wait = now, spent, STILL_S                         # it goes on
            elif now - since >= wait:
                load, wait = psutil.cpu_percent(.5), 2 * wait
                _say(f'  {self._what}: {spent[0] - last[0]:.1f} s of processor in {_span(now - since)}. ' + (
                     f'It has not stopped: other programs take {load:.0f} % of this PC{", and it runs below their priority" if self._below else ""}. It goes on by itself when they let go, so do not end it. To give it its '
                     f'turn beside them now: python -c "import psutil; p = psutil.Process({self.program.pid}); [q.nice({NORMAL}) for q in [p, *p.children(recursive=True)]]"' if load >= FULL else
                     f'This PC is not full ({load:.0f} %), so perhaps it waits for the disk, the graphics card or memory. Or for its turn all the same, where the cores that it may use are taken. It is process {self.program.pid}'))

    def __exit__(self, *_):
        self._over.set()
        if self._eye:
            self._eye.join()                        # it asks the job, which goes now
        if self._job is None:
            with contextlib.suppress(ProcessLookupError):
                os.killpg(self.program.pid, signal.SIGKILL)
            self.program.wait()
            return
        self._api.TerminateJobObject(self._job, 1)
        self.program.wait()
        for _ in range(1200):                       # they go in a moment, not at once: on a PC that is very busy that takes longer
            if not self._left():
                break
            time.sleep(.05)
        self._api.CloseHandle(self._job)

    def _left(self):
        """How many programs of the job still live; 0 where Windows does not say."""
        told = (ctypes.c_uint32 * 12)()             # JOBOBJECT_BASIC_ACCOUNTING_INFORMATION: ActiveProcesses is the eleventh
        good = self._api.QueryInformationJobObject(self._job, 1, told, ctypes.sizeof(told), None)
        return told[10] if good else 0


class _Born(subprocess.Popen):
    """A program that is in a job object from its first moment. Python has no word for that. So it starts it as ever, and only the one call
    of Windows that makes the program is made here, with the job in its list."""

    def __init__(self, api, job, command, **named):
        self._make = functools.partial(_make, api, job)
        super().__init__(command, **named)

    def _execute_child(self, *given):
        its = super()._execute_child.__func__
        known = its.__globals__ | {'_winapi': types.SimpleNamespace(**vars(subprocess._winapi) | {'CreateProcess': self._make})}
        return types.FunctionType(its.__code__, known, its.__name__, its.__defaults__, its.__closure__)(self, *given)


def _make(api, job, program, line, _, __, inherits, flags, env, folder, start):
    """`CreateProcess` as Python's own calls it, and gives back what that does, with the job in the list of the new program's attributes."""
    from ctypes import wintypes as W

    class Start(ctypes.Structure):                  # STARTUPINFOEXW
        _fields_ = [('cb', W.DWORD), ('words', W.LPWSTR * 3), ('place', W.DWORD * 7), ('flags', W.DWORD), ('show', W.WORD), ('more', W.WORD),
                    ('bytes', ctypes.c_void_p), ('streams', W.HANDLE * 3), ('attributes', ctypes.c_void_p)]

    class Made(ctypes.Structure):                   # PROCESS_INFORMATION
        _fields_ = [('program', W.HANDLE), ('thread', W.HANDLE), ('pid', W.DWORD), ('tid', W.DWORD)]
    handles = [int(h) for h in (getattr(start, 'lpAttributeList', None) or {}).get('handle_list') or ()]
    lists, long = [(0x2000D, (W.HANDLE * 1)(job))], ctypes.c_size_t()               # PROC_THREAD_ATTRIBUTE_JOB_LIST
    lists += [(0x20002, (W.HANDLE * len(handles))(*handles))] if handles else []    # PROC_THREAD_ATTRIBUTE_HANDLE_LIST
    api.InitializeProcThreadAttributeList(None, len(lists), 0, ctypes.byref(long))
    room = ctypes.create_string_buffer(long.value)
    if not api.InitializeProcThreadAttributeList(room, len(lists), 0, ctypes.byref(long)):
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        for what, its in lists:
            if not api.UpdateProcThreadAttribute(room, 0, what, its, ctypes.sizeof(its), None, None):
                raise ctypes.WinError(ctypes.get_last_error())
        s, made = Start(cb=ctypes.sizeof(Start), attributes=ctypes.addressof(room)), Made()
        if start:
            s.flags, s.show, s.streams = start.dwFlags, start.wShowWindow, (W.HANDLE * 3)(*(int(h) if h else None for h in (
                start.hStdInput, start.hStdOutput, start.hStdError)))
        said = env and ctypes.create_unicode_buffer(''.join(f'{k}={v}\0' for k, v in sorted(env.items(), key=lambda kv: kv[0].upper())) + '\0')
        begin = api['CreateProcessW']               # by [...] Python keeps nothing: `_job` hands out no way to start a program that nobody hears of
        begin.argtypes = [W.LPCWSTR, W.LPWSTR, ctypes.c_void_p, ctypes.c_void_p, W.BOOL, W.DWORD, ctypes.c_void_p, W.LPCWSTR, ctypes.c_void_p, ctypes.c_void_p]
        sys.audit('_winapi.CreateProcess', program, line, folder)       # as Python's own does: who listens for programs hears of this one too
        # 0x80000: the longer form of `Start`; 0x400: the environment in wide letters
        if not begin(program, ctypes.create_unicode_buffer(line), None, None, bool(inherits or handles), flags | 0x80000 | 0x400, said,
                     folder and os.fspath(folder), ctypes.byref(s), ctypes.byref(made)):
            raise ctypes.WinError(ctypes.get_last_error())
    finally:
        api.DeleteProcThreadAttributeList(room)
    return made.program, made.thread, made.pid, made.tid


def _job(gb=0):
    """The calls of Windows, and a new job object that ends its programs when nobody holds it any more. `gb`: the memory that all its
    programs together may take; beyond that Windows gives them none."""
    from ctypes import wintypes as W
    api = ctypes.WinDLL('kernel32', use_last_error=True)
    api.CreateJobObjectW.restype, api.CreateJobObjectW.argtypes = W.HANDLE, [ctypes.c_void_p, W.LPCWSTR]
    api.SetInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD]
    api.QueryInformationJobObject.argtypes = [W.HANDLE, ctypes.c_int, ctypes.c_void_p, W.DWORD, ctypes.c_void_p]
    api.AssignProcessToJobObject.argtypes, api.TerminateJobObject.argtypes = [W.HANDLE, W.HANDLE], [W.HANDLE, W.UINT]   # the first: taken.py
    api.InitializeProcThreadAttributeList.argtypes = [ctypes.c_void_p, W.DWORD, W.DWORD, ctypes.c_void_p]
    api.UpdateProcThreadAttribute.argtypes = [ctypes.c_void_p, W.DWORD, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_size_t, ctypes.c_void_p, ctypes.c_void_p]
    api.DeleteProcThreadAttributeList.argtypes, api.DeleteProcThreadAttributeList.restype = [ctypes.c_void_p], None
    api.CloseHandle.argtypes = [W.HANDLE]

    class Limits(ctypes.Structure):                 # JOBOBJECT_EXTENDED_LIMIT_INFORMATION
        _fields_ = [('times', ctypes.c_int64 * 2), ('flags', W.DWORD), ('sets', ctypes.c_size_t * 2), ('programs', W.DWORD),
                    ('affinity', ctypes.c_size_t), ('priority', W.DWORD), ('scheduling', W.DWORD),
                    ('io', ctypes.c_uint64 * 6), ('memory', ctypes.c_size_t * 4)]
    limits = Limits(flags=0x2000 | (0x200 if gb else 0))        # JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE, JOB_OBJECT_LIMIT_JOB_MEMORY
    limits.memory[1] = int(gb * 2 ** 30)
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
        clear(f'{pathlib.Path(str(command[0])).name} {command[1]}')
        started, stopped, peak = time.time(), '', 0
        with open(closed.safe(log), 'w', encoding='utf-8') as out:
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

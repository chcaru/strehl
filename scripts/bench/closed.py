"""Where the bench writes nothing, and how it writes a new file: whole, or not at all, and never over another. No call lives here.

Three kinds of place are closed: a capture folder, whoever's it is; the library and the captures of Strehl's desktop; the
installed program with its settings. A path is judged by where it leads and not by how it is spelt: a link, a path that climbs,
other capitals and the long form of Windows lead to the same folder. `render.py` asks here too, so all doors say the same.
"""
import contextlib
import errno
import functools
import hashlib
import os
import pathlib
import re
import shutil
import stat
import sys
import tempfile
import threading
import time
import tomllib

# What cameras call a shot. One of these, or the journal of a capture, makes a folder a capture.
SHOTS = tuple('.arw .straw .dng .cr2 .cr3 .nef .nrw .raf .orf .rw2 .pef .srw .iiq .3fr .fff .x3f'.split())
JOURNAL = 'events.jsonl'
CAPTURES = 'strehlcaptures'                          # the folder where the receiver lays them, on whatever disk
# The one switch of a path that is only read, among those that change no pixel.
READ_ONLY = ('STREHL_CAPTURE_CHECKS',)
REGISTER = pathlib.Path(__file__).resolve().parents[2] / 'crates/strehl-cli/src/switches.toml'
NO_ROOM = 8, 14, 1450, 1455                         # Windows' numbers for: there is no memory to give
NO_NAME = 123, 161                                  # and for: nothing can have such a name
_told = set()                                       # what a person was told in it


class Closed(ValueError):
    """Nothing is written there."""


class Unseen(Closed):
    """Nobody can look there now. So nobody can say that no shots lie there, and nothing is written or deleted there either."""


def _look(at, do):
    """What `do` sees, None where there is nothing. A look that is refused says nothing about what lies there. So it looks again, for two seconds,
    and for half a minute where this PC has no memory to give; then it refuses."""
    n = 0
    while True:
        try:
            return do()
        except (FileNotFoundError, NotADirectoryError):
            return None
        except (OSError, MemoryError) as why:
            if getattr(why, 'winerror', None) in NO_NAME or getattr(why, 'errno', None) == errno.ENAMETOOLONG:
                return None
            n += 20 if no_room(why) else 1
            if n >= 600 or n >= 100 and not no_room(why):
                raise Unseen(f'{at} cannot be looked at now, so nobody can say whether shots lie there: {type(why).__name__}: {why}. Nothing is '
                             'written or deleted there. Call again; if it stays so, see who may list that folder, or name another place') from None
            time.sleep(1 if no_room(why) else .02)


def areas():
    """The desktop's own folders. Under a scratch LOCALAPPDATA the real ones stay closed."""
    home = pathlib.Path.home()
    local = {str(home / 'AppData/Local'), os.environ.get('LOCALAPPDATA') or str(home / 'AppData/Local')}
    return [home / 'Pictures/Strehl', *(pathlib.Path(at, name) for at in sorted(local) for name in ('strehl', 'StrehlCaptureReceiver', 'Programs/Strehl'))]


def is_capture(folder):
    """Whether shots lie in a folder. Unseen where nobody can say it."""
    def ask():
        with os.scandir(folder) as there:
            return any(_shot(p.name) and (p.name.lower() == JOURNAL or p.is_file()) for p in there)
    return bool(_look(folder, ask))


def listed(folder):
    """What lies in a folder; nothing where there is none. Unseen where nobody can say it."""
    return _look(folder, lambda: list(os.scandir(folder))) or []


def _shot(name):
    return name.lower() == JOURNAL or name.lower().endswith(SHOTS)


def refuse(path):
    """Refuse a path in a closed place. Gives back where the path leads."""
    real = _look(path, lambda: pathlib.Path(os.path.realpath(path)))
    if os.name == 'nt' and any(':' in part for part in real.parts[1:]):
        raise Closed(f'{path} names a place behind a colon, which Windows hides inside another file. Take a plain name')
    if CAPTURES in (part.casefold() for part in real.parts):
        raise Closed(f'{path} lies among the captures of the rig. They are only read; write to a folder of your own')
    for area in areas():
        if real.is_relative_to(os.path.realpath(area)) or _by_another_road(real, area):
            raise Closed(f'{path} lies in {area}, which is closed: it is the desktop\'s own. Write to a folder of your own')
    if folder := captured(real):
        raise Closed(f'{path} lies in the capture folder {folder}. Captures are only read; write to a folder of your own')
    return real


def captured(path):
    """The capture folder that a path leads into, or None."""
    real = pathlib.Path(os.path.realpath(path))
    home = pathlib.Path(os.path.realpath(pathlib.Path.home()))      # one lost shot beside it does not close all that lies below
    return next((folder for folder in (real, *real.parents)
                 if (folder in (real, real.parent) or folder not in (home, *home.parents)) and is_capture(folder)), None)


def folder(path):
    """A folder of the caller's own, refused as `refuse` does. Judged at every call, for one or two thousandths of a second: it may have
    become a link meanwhile, or shots may have come into it."""
    refuse(path)
    return pathlib.Path(path)


def safe(file):
    """A file that is written where it lies, or added to: refused as `refuse` does, and where it has a second name, a hard link. That may be the
    name of a shot, and no path tells."""
    real = refuse(file)
    its = _look(file, lambda: os.stat(real))
    if its and stat.S_ISREG(its.st_mode) and its.st_nlink > 1:
        raise Closed(f'{file} has a second name somewhere, a hard link, so what is written into it is written there too. Move it away, and call again')
    return pathlib.Path(file)


def may(path):
    """Whether the bench may delete or move what lies there: not in a closed place. The deletes and moves of whole jobs ask this at the moment
    when they do it, wherever the path came from."""
    try:
        return bool(refuse(path))
    except (OSError, MemoryError, ValueError):
        return False


def _within(folder, unread):
    """(a folder, the names of its files) of `folder` and of all below it, but for what a link leads to: a delete goes no further either.
    `unread` is told of one that cannot be listed."""
    for at, folders, files in os.walk(folder, onerror=unread):
        folders[:] = [n for n in folders if not os.path.isjunction(os.path.join(at, n))]        # `walk` goes into those
        yield at, files


def discard(folder):
    """Take away a folder that the bench made, with all that lies in it: whether it did. The one place where a whole tree is deleted for a whole
    job. One in a closed place stays, and so does one that is a link, one in which shots lie at any depth, and one that cannot be listed to
    the end; that is said."""
    folder, why, unread = pathlib.Path(folder), '', []
    try:
        if not _look(folder, lambda: os.lstat(folder)):
            return True
        refuse(folder)
    except Unseen as unseen:
        why = str(unseen)
    except (OSError, MemoryError, ValueError):
        why = 'nothing is deleted there'
    if os.path.islink(folder) or os.path.isjunction(folder):
        why = 'it is a link to somewhere else'
    elif why:
        pass
    elif shots := next((at for at, files in _within(folder, unread.append) if any(_shot(n) for n in files)), None):
        why = f'{shots} holds shots'
    elif unread:
        why = f'nobody can say whether shots lie in it: {unread[0]}'
    if why:
        print(f'bench: {folder} stays where it is: {why}', file=sys.stderr, flush=True)
        return False
    shutil.rmtree(folder, ignore_errors=True)
    return not folder.exists()


def home(tell=True):
    """Where the bench keeps what it makes: BENCH_STORE, or a folder of its own among the temporary files. Who named none is told once in each
    process where that is, when something is first kept there."""
    given = os.environ.get('BENCH_STORE')
    at = folder(given or pathlib.Path(tempfile.gettempdir()) / 'strehl-bench')
    if tell and not given and not _told:
        _told.add('home')
        print(f'bench: BENCH_STORE is not set, so what the bench keeps goes to {at}. To have it elsewhere, set BENCH_STORE to a folder of yours.', file=sys.stderr)
    at.mkdir(parents=True, exist_ok=True)
    return at


@functools.lru_cache(1)
def _register():
    try:
        return tomllib.loads(read(REGISTER).decode('utf-8'))
    except FileNotFoundError:
        return {}


def _by_another_road(real, area):
    """The same folder over the network, as //localhost/c$/..., which no spelling tells."""
    if not real.drive.startswith('\\\\') or not area.is_dir():
        return False
    for folder in (real, *real.parents):
        if _look(folder, lambda: os.path.samefile(folder, area)):
            return True
    return False


def switches(given):
    """Refuse a switch that would have the engine write where nobody meant. `given`: {name: value}, laid over what the bench sets
    itself. The engine is started with them as its environment, so another name than a switch's would be taken too: LOCALAPPDATA
    leads it to the settings of a person."""
    for name, value in (given or {}).items():
        if not re.fullmatch('STREHL_[A-Z0-9_]+', str(name)):
            raise Closed(f'{name!r} is no switch of the engine: the name of one is STREHL_ and capitals')
        if not isinstance(value, str):
            raise TypeError(f'{name}={value!r}: the value of a switch is a text, as {str(value)!r}')
        if name == 'STREHL_WARPMAP':
            raise Closed('STREHL_WARPMAP names a file that the engine may write into. Give the map as map=, or in stacks.json: '
                         'then it gets a copy')
        if name == 'STREHL_CACHE_DIR':
            raise Closed('STREHL_CACHE_DIR is not taken: the engine gets an empty folder of its own, so that nothing of anybody '
                         'plays a part')
        about = _register().get(name)               # one that it does not know is taken for a file where it looks like one
        if (about.get('form') == 'path' and about.get('stage') == 'machine' and name not in READ_ONLY if about else
                re.search(r'[\\/]', value) or os.path.isfile(value)):
            at = refuse(value)
            if at.is_file() or at.is_dir() and any(at.iterdir()):
                raise Closed(f'{name}: {value} is there already, and the engine would write over it. Name a new one')


def patiently(do):
    """Windows refuses a file for the moment in which another program reads it or gives it its name. After two seconds the
    refusal counts."""
    for _ in range(100):
        try:
            return do()
        except PermissionError:
            time.sleep(.02)
    return do()


def no_room(why):
    """Whether an error says that this PC has no memory to give. Python has a name for it; what Windows says itself comes as an OSError."""
    return isinstance(why, MemoryError) or isinstance(why, OSError) and (why.errno == errno.ENOMEM or getattr(why, 'winerror', None) in NO_ROOM)


def none_for(what):
    return f'This PC can promise no more memory to any program, not even what it takes to {what}. End what nobody needs, and call again'


def _of(path, do):
    """What `do` makes of an open file. Where this PC cannot promise even that it tries again for half a minute, for a build beside it lets
    go in a moment, and then says so in words."""
    for _ in range(30):
        try:
            with patiently(lambda: open(path, 'rb')) as f:
                return do(f)
        except (MemoryError, OSError) as why:
            if not no_room(why):
                raise
        time.sleep(1)
    raise MemoryError(none_for(f'read {pathlib.Path(path).name}'))


def sha(path):
    """The SHA-256 of a file, whatever its size, for a quarter of a MB."""
    return _of(path, lambda f: hashlib.file_digest(f, 'sha256').hexdigest())


def read(path):
    return _of(path, lambda f: f.read())


def keep(file, write):
    """`write(f)` into a file, whole or not at all. For one whose name says what is in it: where one is, it holds the same, and
    whoever reads it now is left alone."""
    file = pathlib.Path(file)
    if file.is_file():
        return
    folder(file.parent)
    part = file.with_name(f'{file.name}.{os.getpid()}-{threading.get_ident()}.part')
    try:
        with open(part, 'wb') as f:
            write(f)
        with contextlib.suppress(FileExistsError):
            named(part, file)
    finally:
        part.unlink(missing_ok=True)


def free(name, n=1):
    """The first of the files name(n), name(n + 1), ... that nobody has, made empty at once: two callers never get the same."""
    while True:
        try:
            open(name(n), 'xb').close()
            return pathlib.Path(name(n)), n
        except FileExistsError:
            n += 1


@contextlib.contextmanager
def new(out):
    """A new file: gives a path of the same name in an empty folder beside it. What was written there gets its place at the end, in
    one stroke, with what the engine wrote beside it; where a file of that name has come meanwhile, FileExistsError. A block that
    ends badly leaves nothing; a program that is ended by force leaves a folder `.part-...`, and no file under the name."""
    out = pathlib.Path(out)
    refuse(out)
    room = pathlib.Path(tempfile.mkdtemp(prefix='.part-', dir=out.parent))
    try:
        yield room / out.name
        put = []
        try:
            for file in sorted(room.iterdir(), key=lambda p: p.name == out.name):       # the file itself comes last
                named(file, out.with_name(file.name))
                put.append(out.with_name(file.name))
        except OSError:
            for file in put:
                file.unlink(missing_ok=True)
            raise
    finally:
        discard(room)


def named(file, name):
    """Give a file its name, if nobody has it: in one stroke, so that it is there whole or not at all."""
    if os.name == 'nt':
        try:
            os.rename(file, name)                       # Windows refuses where one is
        except FileExistsError:
            raise FileExistsError(f'{name} is there already. Take a new name: nothing is written over') from None
    else:
        try:
            os.link(file, name)
        except FileExistsError:
            raise FileExistsError(f'{name} is there already. Take a new name: nothing is written over') from None
        os.unlink(file)


@contextlib.contextmanager
def alone(file, seconds=60):
    """One writer at a time, of all programs and threads: what is read inside is still true when it is written. The lock is a file
    beside `file` that stays; it falls with the program that holds it. Never one inside another of the same file."""
    file = pathlib.Path(file)
    with open(folder(file.parent) / (file.name + '.lock'), 'a+b') as f:
        until = time.monotonic() + seconds
        while not _locked(f, True):
            if time.monotonic() > until:
                raise TimeoutError(f'{file} is held by another program for {seconds} seconds. Nothing was written; try again')
            time.sleep(.02)
        try:
            yield
        finally:
            _locked(f, False)


def _locked(f, on):
    try:
        if os.name == 'nt':
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK if on else msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, (fcntl.LOCK_EX | fcntl.LOCK_NB) if on else fcntl.LOCK_UN)
        return True
    except OSError:
        return False

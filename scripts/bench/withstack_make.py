"""Makes the picture of this folder again, from the shots of the stack that the folder lies in, and says how alike it is.

    python make.py --kept FOLDER --out NEW          FOLDER holds the kept Strehls, each as <its SHA-256>/strehl.exe
    python make.py --strehl PROGRAM --out NEW       the Strehl by its own name
    python make.py                                  only says whether anything here, or a shot, is another than it was

    --shots FOLDER      where the shots lie, if this folder does not lie in recipe/ of its stack
    --because WORDS     goes on although a part was changed, or although it comes out as another picture; the record says so

It needs Python and the packages that recipe.toml names, and no other file of Strehl's source. It writes NEW, and working folders
strehl-recipe-... among the temporary files, which hold copies and no links. At the end it takes away, name by name, what it laid down
there; what a row left there besides stays, and is named. It refuses a TEMP that lies in a folder of shots, or holds one, and a NEW in a
folder of shots, whoever's. It takes no turn on a PC that others share: there, `run_recipe` of Strehl's toolbox starts it. What the parts
of the folder are: recipe.toml.
"""
import argparse
import ast
import atexit
import contextlib
import csv
import hashlib
import importlib.metadata
import json
import os
import pathlib
import platform
import re
import shutil
import stat
import subprocess
import sys
import time
import tomllib
import uuid

FORMAT = 'strehl stack recipe 2'                        # its files lie side by side in one folder: `data-mask.npy`, not `data/mask.npy`
STEP = 16                                               # a merge's proof keeps one pixel of so many, across and down
RAW = ('.arw', '.straw')
OWN = ('STREHL_WARPMAP', 'STREHL_CACHE_DIR')            # this program names these two, never a recipe
OPTIONS = {'--merge': 1, '--srgb': 0}                   # what a recipe may ask of `strehl stack`, and how many words follow: none is a place
CAPTURES, SHOTS = 'strehlcaptures', (*RAW, '.dng', '.cr2', '.cr3', '.nef', '.nrw', '.raf', '.orf', '.rw2', '.pef', '.srw', '.iiq', '.3fr', '.fff', '.x3f')
# What a row knows of the PC: where Windows, Python and its packages lie. A variable that nobody names could change the picture in silence.
KNOWS = ('SYSTEMROOT', 'WINDIR', 'SYSTEMDRIVE', 'COMSPEC', 'PATH', 'PATHEXT', 'USERPROFILE', 'HOME', 'APPDATA', 'PROGRAMDATA', 'PROGRAMFILES', 'LD_LIBRARY_PATH')

# What Strehl lays beside a picture and a master. In its cache it keeps more, some 11 MB for the graphics card and small lists: `Own.came`.
BESIDE = ('evidence.strehl', 'live.strehl', 'picture.depth.json', 'picture.depth.tif', 'picture.four-shot-groups.json', 'picture.tiff.made.toml',
          'master.tiff.made.toml')
JOURNAL, SEALED = 'laying.json', ('recipe.toml', 'seal.json', 'laying.json')      # a list of what was laid down; and what is no part by itself
CACHE = "of Strehl's own cache this goes again"
# How the files end that a merge lays there: read by hand in Strehl's source, each use of `cache_root()`. Another one stays, and is named.
CACHED = ('', '.txt', '.json', '.jsonl', '.tsv', '.bin', '.survey', '.ok')
WORK, LIST = 'strehl-recipe-', 'laid.txt'               # each working folder is called so, and holds a list of what was laid into it
# What the desktop's Compact did to a shot, and what follows from it.
COMPACTED = ' was compacted: its values were rounded for good, so this picture cannot be made of it again'
# Modules by which a program speaks to the system itself: nobody hears then what it opens.
UNHEARD = ('ctypes', '_ctypes', 'cffi', '_winapi', 'winreg', 'win32file', 'win32api')
ANOTHER = 'it came out as ANOTHER PICTURE than the kept one, so nothing was given. {}. To have it all the same: because='


class Refused(Exception):
    """A plain reason, and what to do."""


# ---- what is in the folder, and whether it is what it was ----

def sha(what):
    if isinstance(what, pathlib.Path):
        with open(what, 'rb') as f:
            return hashlib.file_digest(f, 'sha256').hexdigest()
    return hashlib.sha256(json.dumps(what, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def recipe(folder):
    try:
        r = tomllib.loads((folder / 'recipe.toml').read_text('utf-8'))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as why:
        raise Refused(f'recipe.toml cannot be read: {why}') from None
    if r.get('format') != FORMAT:
        raise Refused(f'this recipe is of the form {r.get("format")!r}, and this program knows {FORMAT!r} alone')
    return r


def truly(path):
    """Where a path leads, over all links. Python leaves Windows' long form, `\\\\?\\`, where a file goes away while it asks, and then no
    comparison would hold."""
    at = os.path.realpath(path)
    if at.startswith('\\\\?\\') and not str(path).startswith('\\\\?\\'):
        at = '\\\\' + at[8:] if at[4:8].upper() == 'UNC\\' else at[4:]
    return at


def plain(name):
    """Whether this is the name of one file or folder and no way: no separator, no step up, no drive, nothing that Windows reads as another name."""
    return isinstance(name, str) and bool(re.fullmatch(r'[^\\/:*?"<>|\x00-\x1f]{0,199}[^\\/:*?"<>|\x00-\x1f. ]', name)) and not re.match(
        r'(?:con|prn|aux|nul|com\d|lpt\d)(?:\.|$)', name, re.I)


def within(folder, name):
    """A file of a folder by its name, and never one outside it."""
    at = pathlib.Path(truly(folder / name))
    if not at.is_relative_to(truly(folder)) or at == pathlib.Path(truly(folder)):
        raise Refused(f'{name} leads out of its folder')
    return at


KINDS = {'data': 'the datum', 'placement': 'the placement', 'proof': 'the proof', 'chosen': 'the chosen picture'}


def _kind(name):
    if name.endswith('.py'):
        return 'the program'
    return 'the list of shots' if name == 'shots.json' else KINDS.get(name.partition('-')[0] if '-' in name else '', 'the file')


def programs_of(folder):
    """The rows' own programs: every one in the folder but this one."""
    return [p for p in sorted(folder.glob('*.py')) if p.name != 'make.py']


def parts(folder):
    """{a part in words: its fingerprint}. Every switch and every row is a part, so that a change is told by its name."""
    r, out = recipe(folder), {}
    for m in r.get('merge', []):
        of = f'of the merge {m["name"]}'
        for k, v in m.items():
            if k in ('switches', 'how_to_work'):
                out |= {f'the switch {n} {of}': sha(x) for n, x in v.items()}
            elif k != 'name':
                out[f'{ {"strehl": "the Strehl", "arguments": "the arguments"}.get(k, f"the line {k}")} {of}'] = sha(v)
    out |= {f'the row {q["name"]}': sha(q) for q in r.get('row', [])}
    out['the order of the merges and rows'] = sha([q['name'] for k in ('merge', 'row') for q in r.get(k, [])])
    out |= {f'the line {k} of recipe.toml': sha(v) for k, v in r.items() if k not in ('merge', 'row')}
    for file in sorted(folder.iterdir()):
        if os.path.islink(file) or os.path.isjunction(file):
            out[f'the link {file.name}'] = ''
        elif file.is_dir():                                 # no file of a recipe lies in one
            out[f'the folder {file.name}'] = ''
        elif file.name not in SEALED:
            out[f'{_kind(file.name)} {file.name}'] = sha(file)
    return out


def changed(folder):
    """What in the folder is another than when it was sealed, in words; [] where nothing is."""
    try:
        was = json.loads((folder / 'seal.json').read_text('utf-8'))
    except (OSError, ValueError):
        return ['seal.json cannot be read, so nobody can tell what is as it was']
    now = parts(folder)
    return ([f'{k} was changed' for k in was if k in now and was[k] != now[k]] + [f'{k} is gone' for k in was if k not in now]
            + [f'{k} is new' for k in now if k not in was])


def raws(shots):
    return sorted(p for p in pathlib.Path(shots).iterdir() if p.is_file() and p.suffix.lower() in RAW)


def shots_of(shots, digests=None):
    """[name, size, SHA-256] of each shot, and for a packed one the SHA-256 of the RAW in it."""
    return [[p.name, p.stat().st_size, (digests or {}).get(p.name) or sha(p), *([_straw(p)[1]] if p.suffix.lower() == '.straw' else [])]
            for p in raws(shots)]


def _straw(file):
    """What a packed shot says of itself: (whether it is the shot whole, the SHA-256 of the RAW that it gives, that of the shot it was made
    from). A compacted one holds other values than the shot, so no hash of its values could match either; but it says which shot it was."""
    with open(file, 'rb') as f:
        head = f.read(88)
    gives, whole = head[16:48].hex(), head[:8] in (b'STRHARC1', b'STRHARC2')
    return whole, gives, head[56:88].hex() if head[:8] == b'STRHARC3' else gives


def shots_changed(folder, shots):
    """What of the shots is another than when the recipe was kept, in words. Names and sizes first; the bytes only where those hold."""
    was = {n: (size, digest, *raw) for n, size, digest, *raw in json.loads((folder / 'shots.json').read_text('utf-8'))}
    now, out = {p.name: p for p in raws(shots)}, []
    for name, (size, digest, *raw) in was.items():
        file = now.pop(name, None)
        if file is None:
            # Strehl adds .straw to the name. Older ones, and people, may put it in the place of the ending.
            packed = next((now.pop(n) for n in (name + '.straw', pathlib.PurePath(name).with_suffix('.straw').name) if n in now), None)
            plain = next((now.pop(n) for n in (name.removesuffix('.straw'),) if n in now), None) if raw else None
            if packed:
                whole, _, of = _straw(packed)
                out.append(name + COMPACTED if of == digest and not whole else f'{name} was packed. ' + (
                    'Nothing of it is lost: unpacked under its old name it is the same shot' if whole and of == digest
                    else 'It does not give back the shot that it was, so this picture cannot be made of it again'))
            elif plain:
                out.append(f'{name} was unpacked. ' + ('Packed again it is the shot that was kept' if sha(plain) == raw[0] else
                                                       'What lies there is not the shot that was in it'))
            else:
                out.append(f'{name} is gone')
        elif file.stat().st_size != size:
            whole, _, of = _straw(file) if raw else (True, '', '')
            out.append(f'{name} was changed: it has another size' if whole else name + COMPACTED if of == raw[0] else
                       f'{name} was made smaller, and that is not the shot any more')
    out += [f'{name} is new' for name in now]
    return out or [f'{n} was changed: its size is the same, its bytes are not' for n, (_, digest, *_) in was.items()
                   if sha(pathlib.Path(shots, n)) != digest]


def bound(moved):
    """Refuse a stack whose shots were packed or compacted since, in words that name the cause, and whatever reason was given: the kept
    placement knows its stack by the names and sizes of the shots, and Strehl refuses it beside others."""
    if n := sum(COMPACTED in m for m in moved):
        raise Refused(f'THIS STACK WAS COMPACTED since the recipe was kept, {n} of its shots, the first {moved[0].split(" was ")[0]}. That rounded their '
                      'values for good, so the kept picture cannot be made of them again, and because= does not help. The picture itself is not '
                      'lost: it lies in the recipe, as chosen-...')
    if packed := [m for m in moved if ' was packed. ' in m or ' was unpacked. ' in m]:
        raise Refused(f'{len(packed)} shots of this stack were packed or unpacked since the recipe was kept, and because= does not help. '
                      + '; '.join(packed[:3]))


# ---- nothing changes in the stack: a net for mistakes. What Python tells of before it is done is stopped. It is no wall: it does not hear C code
# that writes by itself, nor another program, and a line that means to can switch it off. The wall is `withstack_lay.py` and the rules around it ----

_guarded = []                                           # one for each stack that is named just now
STARTS = tuple(f'os.{n}' for n in ('system', 'startfile', 'startfile/2', 'exec', 'spawn', 'posix_spawn'))      # by other ways
_let = []                                               # the programs that this file and `withstack.py` start, each whole, word for word
WRITES = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND | getattr(os, 'O_TEMPORARY', 0)      # the last deletes at the end
# What Python tells before it is done, and which of its words are places that would change. Of a link and of a new name both ends count.
TOLD = {f'os.{n}': (0,) for n in ('remove', 'mkdir', 'rmdir', 'utime', 'chmod', 'chown', 'lchmod', 'chflags', 'truncate', 'setxattr', 'removexattr')} | dict.fromkeys(
    ('os.rename', 'os.link', 'os.symlink', '_winapi.CreateJunction'), (0, 1)) | {'_winapi.CopyFile2': (1,), 'sqlite3.connect': (0,)}
# By these a program changes a file through Windows, and Python tells only that it asked for one by its name.
WINDOWS = re.compile(r'(?:Create|Copy|Delete|Move|Remove|Replace|Set|Write|Open|Lock|Encrypt|Decrypt)\w*(?:File|Directory|Link|Stream|Security)|^(?:Nt|Zw)|ShellExecute|WinExec|'
                     r'CreateProcess|DeviceIoControl|^_?w?(?:unlink|remove|rename|rmdir|mkdir|s?open|fopen|freopen|creat|chmod|utime|system|popen|exec\w*|spawn\w*)$', re.I)
DOES = {'open': 'open', 'mkdir': 'os.mkdir', 'rename': 'os.rename', 'unlink': 'os.remove', 'rmdir': 'os.rmdir', 'utime': 'os.utime'}      # as the head of `withstack_lay.py` says it
UNTOLD = ('cv2', 'h5py')                                # they write files and tell nobody
SPOKEN_FOR = {'cv2': ('imwrite', 'imwritemulti', 'imwriteanimation', 'FileStorage', 'VideoWriter'), 'h5py': ('File',)}      # where one was loaded before


def _number(path):
    """What a disk calls a file or folder, by whatever way one came to it: another case, a short name, a link, the network. None where it is not there."""
    try:
        at = os.stat(path)
        return at.st_dev, at.st_ino
    except (OSError, ValueError):
        return None


def _stands(stack):
    """A quick look at what stands in a stack and in its recipe/: {name: (size, time)}."""
    out = {}
    for at in ('', 'recipe/'):
        with contextlib.suppress(OSError):
            for n in os.listdir(os.path.join(stack, at)):
                s = os.lstat(os.path.join(stack, at, n))
                out[at + n] = (s.st_size, s.st_mtime_ns) if at + n.lower() != 'recipe' else ()
    return out


class Guard:
    """One stack in which this process changes nothing. `listed`: (a file, {line: what it does}), the calls that may: `withstack_lay.py` has them,
    and nobody else. `row`: this process runs a row. Packages in C and
    calls of Windows are not asked about there: `_row` speaks for the first, and Windows has taken its right to write anywhere but at home."""

    def __init__(self, stack, listed=('', {}), row=False):
        self.stack, self.listed, self.stopped, self.row = os.path.normcase(truly(stack)), listed, [], row
        self.number, self.holds, self.was = _number(stack), {_number(p) for p in pathlib.Path(self.stack).parents} - {None}, _stands(stack)
        if _heard not in _guarded[:1]:                  # once in a process: Python never takes it off again
            _guarded.insert(0, _heard)
            sys.addaudithook(_heard)
        _guarded.append(self)

    def below(self, path, above=False):
        """Whether a path leads into the stack, or is one of it by its name. `above`: or to a folder that holds the stack. Its name is asked first, and
        then the number of each folder on the way, which is the same however one came there."""
        path = os.path.abspath(os.fsdecode(path))
        if os.name == 'nt':
            drive, rest = os.path.splitdrive(path)
            path = drive + rest.partition(':')[0]           # `folder:note` is written into the folder itself
        for at in {path, truly(path), os.path.join(truly(os.path.dirname(path)), os.path.basename(path))}:
            at = os.path.normcase(at.removeprefix('\\\\?\\'))
            if f'{at}{os.sep}'.startswith(self.stack + os.sep) or above and self.stack.startswith(at.rstrip(os.sep) + os.sep):
                return True
        if above and _number(path) in self.holds:
            return True
        return self.number is not None and any(_number(p) == self.number for p in (path, *pathlib.Path(path).parents))

    def stop(self, what):
        self.stopped.append(what)
        raise PermissionError(f'STOPPED: {what} in the stack, and nothing but the laying changes anything there')

    def end(self):
        """Say it, where somebody took the refusal for an error like others and went on; and say what stands in the stack now, for a laying may have ended well."""
        if self.stopped:
            now = _stands(self.stack)
            new, other = sorted(now.keys() - self.was.keys()), sorted(k for k, v in self.was.items() if now.get(k) != v)
            raise Refused(f'STOPPED: a step of this process would have changed the stack, or might have, and was not done: {self.stopped[0]}. '
                          + (f'New in the stack since the call began: {", ".join(new[:6])}. ' if new else '')
                          + (f'Changed or gone since then: {", ".join(other[:6])}. ' if other else '')
                          + f'By names, sizes and times {"all else" if new or other else "all"} in its folder and in recipe/ is as it was then')


def _heard(event, given):
    if len(_guarded) < 2 or event not in TOLD and event not in ('open', 'import', '_winapi.CreateFile', 'ctypes.dlsym', 'subprocess.Popen', '_winapi.CreateProcess', *STARTS):
        return
    places = [given[k] for k in TOLD.get(event, (0,)) if isinstance(given[k], (str, bytes, os.PathLike))]
    for one in _guarded[1:]:
        if event == 'import':
            if given[0].split('.')[0] in UNTOLD and not one.row:
                raise ImportError(f'{given[0]} writes files and tells nobody: it is not loaded while a stack is named')
        elif event == 'ctypes.dlsym':
            # `pace.py` reads its tickets so, with a call that opens only what is there and only to read. It makes its programs so too, and tells of
            # each as Python's own call does: what is asked below of a program is asked of those.
            if not one.row and WINDOWS.search(str(given[1])) and not (given[1] in ('CreateFileW', 'CreateProcessW') and _who('ctypes').f_globals.get('__name__') == 'bench.pace'):
                one.stop(f'it asked Windows for {given[1]}, by which a file is changed unheard,')
        elif event in STARTS or event == '_winapi.CreateProcess' and _who('').f_globals.get('__name__') not in ('subprocess', 'bench.pace'):
            one.stop('it started a program by a way that nobody takes here')            # of Python's own call by hand not even the words are told
        elif event in ('subprocess.Popen', '_winapi.CreateProcess'):
            words, at = (given[1], given[2]) if event == 'subprocess.Popen' else (given[1] or given[0], given[2])
            words = words if isinstance(words, str) else subprocess.list2cmdline(map(os.fsdecode, words))
            # Where the program will stand is no harm by itself: a word that names something of the stack from there is, or a new name in a folder of it.
            stands = os.fsdecode(at) if at else ''
            named = lambda: any(one.below(p) and (os.path.isabs(w) or os.path.lexists(p) or os.path.dirname(w) and os.path.isdir(os.path.dirname(p)))
                                for w in {*words.split('"'), *re.split(r'[\s"]+', words)} if w for p in [os.path.join(stands, w)])
            if words not in _let and (one.stack in os.path.normcase(words) or at and one.below(at) or named()):
                one.stop('it started a program that nobody named here')
        elif event == 'open' and not (set(given[1] or '') & set('wax+') or (given[2] or 0) & WRITES):
            continue
        elif event == '_winapi.CreateFile' and given[1] in (0, 0x80000000) and given[3] == 3:       # to read what is there
            continue
        elif any(one.below(p, event in ('os.rename', 'os.rmdir')) for p in places):
            by = _who('pathlib')
            if one.listed[1].get(by.f_lineno) != event or by.f_code.co_filename != one.listed[0]:
                one.stop(f'{event} of {os.path.basename(os.fsdecode(places[0]))}')


def _who(but):
    """Whose line it is that Python tells of: the first above this file's own that is not of the module `but`."""
    at = sys._getframe(2)
    while at.f_back and at.f_globals.get('__name__', '').split('.')[0] == but:
        at = at.f_back
    return at


def listed(file, head):
    """The calls that the head of a source lists, {line: what Python calls it}, for its own `Guard`; refused where that list does not fit the source."""
    lines, said = pathlib.Path(file).read_text('utf-8').splitlines(), re.findall(r'(?m)^    line +(\d+)  ((?:\w+\.)?(\w+)\S*)', head)
    if len(said) != 8 or not all(f'{call}(' in lines[int(n) - 1] for n, call, _ in said):
        raise Refused(f'STOPPED: the head of {pathlib.Path(file).name} does not say where its eight calls stand. Nothing was written')
    return file, {int(n): DOES[of] for n, _, of in said}


@contextlib.contextmanager
def guard(stack):
    """`Guard` for as long as one call runs, in the process of whoever makes that call: what he does afterwards is his own. What the call left
    for the end of the process is heard too, for these two stand before and behind it."""
    was = [(sys.modules[m], n, getattr(sys.modules[m], n)) for m, names in SPOKEN_FOR.items() if m in sys.modules for n in names if hasattr(sys.modules[m], n)]
    one = Guard(stack)
    over = lambda: _guarded.remove(one) if one in _guarded else None
    atexit.register(over)
    for m, n, do in was:
        setattr(m, n, lambda *a, _do=do, _n=n, **k: one.stop(f'{_n} wrote a file') if any(isinstance(p, (str, bytes, os.PathLike)) and one.below(p) for p in (*a, *k.values())) else
                _do(*a, **k))
    try:
        yield one
    finally:
        over()
        atexit.register(_guarded.append, one)
        for m, n, do in was:
            setattr(m, n, do)
    one.end()


@contextlib.contextmanager
def let(command):
    """While this very command starts, the guard lets it."""
    words = subprocess.list2cmdline([str(c) for c in command])
    _let.append(words)
    try:
        yield
    finally:
        _let.remove(words)


# ---- where it writes, and how: nothing outside this part writes, copies, names or deletes ----

def _shots_in(folder):
    """Whether a folder is one of shots, or one that holds recipes."""
    try:
        return any(n.lower() == 'events.jsonl' or n.lower() == 'recipe' and os.path.isdir(os.path.join(folder, n))
                   or n.lower().endswith(SHOTS) and os.path.isfile(os.path.join(folder, n)) for n in os.listdir(folder))
    except OSError:                                         # not there, no folder, or closed to us
        return False


def outside(path):
    """Refuse a place to write that lies in any folder of shots, whoever's. A lost shot in a person's home closes only itself."""
    real, home = pathlib.Path(truly(path)), pathlib.Path(truly(pathlib.Path.home()))
    if CAPTURES in (part.casefold() for part in real.parts):
        raise Refused('nothing is written among the captures of the rig: name another place')
    if any(_shots_in(at) for at in (real, *real.parents) if at in (real, real.parent) or at not in (home, *home.parents)):
        raise Refused('nothing is written among shots: name another place')
    return real


def _person():
    """The home of the person whose program this is, asked of Windows by the program's own token: a name in a path proves nothing, and USERPROFILE, which
    Python goes by, can be set by anybody. '' where it does not say."""
    import ctypes
    from ctypes import wintypes
    kernel, token, size, home = ctypes.WinDLL('kernel32'), wintypes.HANDLE(), wintypes.DWORD(1024), ctypes.create_unicode_buffer(1024)
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    if not ctypes.WinDLL('advapi32').OpenProcessToken(wintypes.HANDLE(kernel.GetCurrentProcess()), 8, ctypes.byref(token)):               # to look
        return ''
    ctypes.WinDLL('userenv').GetUserProfileDirectoryW(token, home, ctypes.byref(size))
    kernel.CloseHandle(token)
    return home.value


def _for_everybody(real):
    """Whether this is Windows' own folder for temporary files, of this person, and no link. Every program leaves its things there, folders of shots
    too; it is no folder of captures. On another system no folder counts as that."""
    if os.name != 'nt' or not (home := _person()):
        return False
    same = lambda a: os.path.normcase(os.path.abspath(a))
    at = os.path.join(home, 'AppData/Local/Temp')
    return same(at) == same(truly(at)) == same(real)


def apart(path, what):
    """Refuse a folder for the bench's own work that lies in a folder of shots or of recipes, or that holds one, wherever a link leads. What lies in
    Windows' own folder for temporary files does not hinder TEMP: a new folder there comes to lie among no captures. It hinders each other place."""
    real, names = pathlib.Path(truly(path)), {'TEMP': ('TEMP', 'TMP'), 'TMP': ('TEMP', 'TMP'), '/tmp': ('TMPDIR',)}.get(what, (what,))
    how = 'Name another place' if what == 'this working folder' else (
        'Make an empty folder, away from all shots, and name it, before the call: ' + ''.join(f'os.environ[{n!r}] = ' for n in names) + 'its path')
    if CAPTURES in (part.casefold() for part in real.parts):
        raise Refused(f'nothing is written among the captures of the rig, and {what} lies there. {how}')
    if any(_shots_in(at) for at in (real, *real.parents)):
        raise Refused(f'nothing is written among shots: {what} lies under a folder that holds shots or a recipe. {how}')
    if real.is_dir() and not (what in ('TEMP', 'TMP') and _for_everybody(real)) and any(_shots_in(os.path.join(real, n)) for n in os.listdir(real)):
        raise Refused(f'nothing is written beside shots: {what} holds a folder of shots or of recipes. {how}')
    return real


def rooms():
    """The places for the bench's own work, each looked at: Python itself, asked where its temporary files go, would write one there first. Those in
    which no working folder is made are looked at with them, for the bench writes there too: tickets, kept Strehls, what a job took."""
    for n in ('BENCH_LOCKS', 'BENCH_KEPT', 'BENCH_MEASURED'):
        if os.environ.get(n):
            apart(os.environ[n], n)
    named = {n: os.environ[n] for n in ('BENCH_HOME', 'BENCH_STORE', *(('TEMP', 'TMP') if os.name == 'nt' else ('TMPDIR',))) if os.environ.get(n)}
    return [apart(v, n) for n, v in named.items()] + ([] if os.name == 'nt' or 'TMPDIR' in named else [apart('/tmp', '/tmp')])


def temporary():
    """The place for temporary files, and the bench's own two looked at with it."""
    at = rooms()
    if not any(os.environ.get(n) for n in ('TEMP', 'TMP')) and os.name == 'nt':
        raise Refused('TEMP names no folder for temporary files')
    return at[-1]


def place(at):
    """Refuse a working folder that does not lie in one of those places, or that a link leads to."""
    given = pathlib.Path(os.path.abspath(at))
    if any(os.path.islink(p) or os.path.isjunction(p) for p in (given, *given.parents)):
        raise Refused('the way to this working folder goes over a link: name the folder where it truly lies')
    real, among = apart(given, 'this working folder'), rooms()
    if not any(real != r and real.is_relative_to(r) for r in among):
        raise Refused('a working folder is made in BENCH_HOME, in BENCH_STORE or among the temporary files of the system, and nowhere else')
    return real


def new_name():
    return f'{WORK}{uuid.uuid4().hex[:12]}'


class Own:
    """A folder of the bench's own, and the only hand that writes: every call of this program and of `withstack.py` that writes, copies,
    names, marks or deletes stands in this class. A name leads downwards from the folder and over no link. A file is always a new one:
    nothing that is there is opened for writing, and nothing is linked, only copied. It holds a list of what was laid down, which lies in
    the folder too, for the day that the power goes; and it takes away that alone, one by one."""

    def __init__(self, at, judge=place, new=True, listed=True, shut=False, of=None):
        self.top, self.laid, self.list, self.of, self.born = judge(at), {}, None, of, time.time_ns()
        if new:
            try:
                self.top.mkdir(parents=judge is outside)
            except FileExistsError:
                raise Refused('this folder is there already. It is made by the call itself: name a new one') from None
            except FileNotFoundError:
                raise Refused('the folder above this working folder is not there. Make it: BENCH_HOME or TEMP names it') from None
            if shut:
                try:
                    self._shut()
                except BaseException:
                    self.top.rmdir()                        # it is empty: this very call made it a moment ago
                    raise
        elif not self.top.is_dir():
            raise Refused('this working folder is not there')
        self.number = self._number()
        if new and listed:
            self.list = open(self.top / LIST, 'x', encoding='utf-8')
            self.list.write(f'{self.number} {self.born}\n')
            self.list.flush()

    @classmethod
    def again(cls, at):
        """One that a call left which was ended by force, with the list that lies in it. Refused while its program runs: that holds the list open."""
        old = cls(at, new=False)
        try:
            os.rename(old.top / LIST, old.top / LIST)       # Windows refuses it for an open file, and it changes nothing
            first, *rows = (old.top / LIST).read_text('utf-8').splitlines()
            number, old.born = first.split()[0], int(first.split()[1])
        except FileNotFoundError:
            raise Refused('it has no list of what was laid down there') from None
        except (OSError, ValueError, IndexError):
            raise Refused('its program runs still, or its list cannot be read') from None
        if number != old.number or not all(row[:2] in ('f ', 'd ', '- ') and all(map(plain, row[2:].split('/'))) for row in rows):
            raise Refused('its list is spoilt, or was made for another folder')
        old.laid = {row[2:]: row[0] for row in rows}
        return old

    def _number(self):
        of = self.top.stat()
        return f'{of.st_dev:x}-{of.st_ino:x}'

    def _note(self, name, kind='f'):
        self.laid[name] = kind
        if self.of:
            self.of[0]._note(f'{self.of[1]}/{name}', kind)
        if self.list:
            self.list.write(f'{kind} {name}\n')
            self.list.flush()

    def at(self, name):
        """The path of a name, if it leads there and this folder is still the one that it was."""
        path = self.top.joinpath(*name.split('/'))
        if not all(map(plain, name.split('/'))) or os.path.normcase(truly(path)) != os.path.normcase(path):
            raise Refused(f'{name} leads out of its folder')
        if self._number() != self.number:
            raise Refused(f'{self.top.name} is not the folder that it was')
        return path

    def folder(self, name):
        path = self.at(name)
        if self.laid.get(name) != 'd':
            if '/' in name:
                self.folder(name.rpartition('/')[0])
            path.mkdir()
            self._note(name, 'd')
        return path

    def sub(self, name):
        """A folder in this one as an `Own`; what is laid into it stands in the list of this one."""
        return Own(self.folder(name), new=False, of=(self, name))

    def new(self, name):
        """A path for one new file, which another program will write: Strehl, a row, or `render.watched` its log."""
        path = self.at(name)
        if name.lower().endswith(SHOTS):                    # none is ever laid down, so none is ever taken away
            raise Refused(f'{path.name} is called as a shot is, and the bench lays down none')
        if '/' in name:
            self.folder(name.rpartition('/')[0])
        if os.path.lexists(path):
            raise Refused(f'{path.name} is there already, and nothing is written over')
        self._note(name)
        return path

    def open(self, name):
        path = self.new(name)
        try:
            return open(path, 'x+b')
        except FileExistsError:
            self._note(name, '-')                           # somebody else laid it there just now: it is not ours to take away
            raise Refused(f'{path.name} is there already, and nothing is written over') from None

    def write(self, name, what):
        with self.open(name) as f:
            f.write(what.encode() if isinstance(what, str) else what)

    def copy(self, source, name):
        with open(source, 'rb') as a, self.open(name) as b:
            shutil.copyfileobj(a, b, 1 << 22)

    def take(self, other, its, name):
        """A file out of another of these folders, under a new name."""
        source, path = other.at(its), self.new(name)
        try:
            os.rename(source, path)                         # Windows refuses a name that is there
        except FileExistsError:
            self._note(name, '-')
            raise Refused(f'{path.name} is there already, and nothing is written over') from None

    def drop(self, name):
        if self.laid.get(name) == 'f' and os.path.lexists(path := self.at(name)) and not name.lower().endswith(SHOTS):
            path.unlink()

    def came(self, name):
        """Write into the list what Strehl laid into the folder `name` here, and one step below it, and give those names. It is called the moment that Strehl ends,
        for it does not say what it lays; what comes later is not in the list, and stays. The folder was new and empty before. What cannot be
        Strehl's is not taken even so: a file older than this folder, one with a second name, a shot, one in a folder of shots, one with an ending that
        Strehl gives to nothing in its cache: so no .tif, .png or .npy."""
        top, was = self.at(name), len(self.laid)
        folders = [f'{name}/{n}' for n in os.listdir(top) if plain(n) and (top / n).is_dir() and truly(top / n) == str(top / n)]
        mine = lambda s, n: stat.S_ISREG(s.st_mode) and s.st_nlink == 1 and s.st_mtime_ns >= self.born and plain(n) and not n.lower().endswith(SHOTS) \
            and pathlib.PurePath(n).suffix.lower() in CACHED
        for at in (name, *folders):
            if not _shots_in(self.top / at):
                if at != name:
                    self._note(at, 'd')
                for n in sorted(os.listdir(self.top / at)):
                    if mine((self.top / at / n).lstat(), n):
                        self._note(f'{at}/{n}')
        return [n for n in [*self.laid][was:] if self.laid[n] == 'f']

    def clear(self):
        """Take away what was laid down here, name by name, and each folder that is empty then. In words what stays, or ''."""
        if self.list:
            self.list.close()
        try:
            for name in [n for n in self.laid if self.laid[n] == 'f']:
                with contextlib.suppress(OSError):
                    self.drop(name)
            for name in sorted((n for n in self.laid if self.laid[n] == 'd'), key=lambda n: -n.count('/')):
                with contextlib.suppress(OSError):
                    self.at(name).rmdir()                   # that takes an empty one alone
            if (left := sorted(n for n in os.listdir(self.top) if n != LIST)) or self.of:
                return f'{self.top.name}: {", ".join(left[:4])}' if left else ''
            with contextlib.suppress(FileNotFoundError):
                self.at(LIST).unlink()
            self.top.rmdir()
        except (Refused, OSError) as why:
            return f'{self.top.name}: it is not the folder that it was, or cannot be taken away ({type(why).__name__})'
        return ''

    def _shut(self):
        """Make this folder one that a row may write into: the row's process gives up the right to write into any other, whatever call it
        makes. Windows does that by a mark on the process and on the folder. Elsewhere there is only what Python tells of a program. Only
        a folder that was made a moment ago and that is empty is ever marked: a mark goes down to all that lies in a folder."""
        if os.listdir(self.top):
            raise Refused('only an empty folder that this call made is marked as one that a row may write into')
        if os.name != 'nt':
            return
        unguarded = 'so nothing would keep a row from writing elsewhere, and the row was not run'
        tool = os.path.join(os.environ.get('SYSTEMROOT', ''), 'System32', 'icacls.exe')
        for words in (('/grant', '*S-1-3-4:(OI)(CI)F'), ('/setintegritylevel', '(OI)(CI)L')):    # the owner, for he may not set the mark at once
            try:
                ran = subprocess.run([tool, str(self.top), *words], env={'SYSTEMROOT': os.environ.get('SYSTEMROOT', '')},
                                     stdin=subprocess.DEVNULL, capture_output=True)
            except OSError:
                raise Refused(f'icacls.exe of Windows is not there or does not start, {unguarded}') from None
            if ran.returncode:
                raise Refused(f'the working folder of the rows cannot be marked as theirs, {unguarded}. The disk may be of a form that keeps no such marks: '
                              'NTFS and ReFS keep them, FAT does not. Let BENCH_HOME, or TEMP, lie on another disk')


@contextlib.contextmanager
def own(at, **more):
    """An `Own` for one job, and what it laid down goes at the end."""
    it = Own(at, **more)
    try:
        yield it
    finally:
        if left := it.clear():
            print(f'left, for this call did not lay it there: {left}. Look at it: somebody laid it there, and it may be the only one', flush=True)


def cached(names, stack=None):
    """What is taken away of Strehl's cache, every name. What Strehl calls by the stack's folder is said without that."""
    if stack:
        names = [n.replace(pathlib.Path(truly(stack)).name, '...') for n in names]
    return f'{CACHE}: {", ".join(re.sub(r"[^/]*-(?=[0-9a-f]{16}[^/]*$)", "...", n) for n in names)}'


def judged(m):
    """Refuse a merge that asks for a place to write, whoever wrote it. Asked each time and not only of a recipe that was changed."""
    words, left = m['arguments'], 0
    for w in words:
        if left:
            left -= 1
            if not re.fullmatch(r'[A-Za-z0-9_.-]+', w) or w[0] == '-':
                raise Refused(f'the merge {m["name"]} has the word {w!r}, which is no plain word')
        elif w in OPTIONS:
            left = OPTIONS[w]
        else:
            raise Refused(f'the merge {m["name"]} asks for {w!r}. A recipe may ask for {", ".join(OPTIONS)}, and for nothing that names a place')
    for n, v in (m.get('how_to_work', {}) | m['switches']).items():
        if not re.fullmatch('STREHL_[A-Z0-9_]+', n) or n in OWN:
            raise Refused(f'the merge {m["name"]} names {n}, which is no switch that a recipe may set')
        if not isinstance(v, str) or re.search(r'[\\/:]', v):
            raise Refused(f'the merge {m["name"]}: {n} names a place, and a recipe names none')
    return m


def files_of(record):
    """The fingerprint of a package's own files, from the list with their hashes that every package brings. It is the same for the file that
    pip fetches and for what pip made of it, so a kept file can be held against a recipe. That nobody changed a file since is not looked at."""
    rows = [r for r in csv.reader(record.splitlines()) if len(r) > 1 and r[1] and not r[0].startswith('..') and not re.match(r'[^/]*\.(dist-info|data)/', r[0])]
    return hashlib.sha256('\n'.join(sorted(f'{r[0]} {r[1]}' for r in rows)).encode()).hexdigest()[:16]


def versions(names):
    """The Python with its last number, the system, and each package: its version and the fingerprint of its files."""
    out = {'python': '.'.join(map(str, sys.version_info[:3])), 'system': f'{platform.system()} {platform.machine()}'}
    for n in names:
        try:
            of = importlib.metadata.distribution(n)
            out[n] = f'{of.version}, files {files_of(of.read_text("RECORD") or "")}'
        except importlib.metadata.PackageNotFoundError:
            out[n] = 'not here'
    return out


def others(r):
    """Which Python or package is another here than where the recipe was kept. That refuses nothing: the pixels decide."""
    was = r.get('python', {})
    now = versions([n for n in was if n not in ('python', 'system')])
    return [f'{n} was {v}, and is {now[n]}' for n, v in was.items() if now[n] != v]


def strehl_of(m, kept, given=None):
    """The program that makes a merge: the kept one, known by its bytes, or none."""
    if given:
        if not pathlib.Path(given).is_file():
            raise Refused(f'{given} is not there')
        return pathlib.Path(given)
    if not kept:
        raise Refused(f'where does the kept Strehl lie? Name the folder that holds {m["strehl"]}/strehl.exe')
    here = [p for p in sorted(pathlib.Path(kept, m['strehl']).glob('strehl*')) if p.is_file()]
    if not here:
        raise Refused(f'the kept Strehl of the merge {m["name"]} is not in that folder: {m["strehl"]}. It was made by '
                      'that one alone; no other is taken in its place')
    if sha(here[0]) != m['strehl']:
        raise Refused(f'the kept Strehl of the merge {m["name"]} is not the one that it was: its bytes do not give its name, {m["strehl"]}')
    return here[0]


# ---- pictures ----

def pixels(file):
    if str(file).lower().endswith(('.tif', '.tiff')):
        import tifffile
        return tifffile.imread(file)
    if str(file).lower().endswith('.npy'):
        import numpy as np
        return np.load(file)
    import numpy as np
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    return np.asarray(Image.open(file))


def fingerprint(a):
    """Of the pixels and not of the file: a file may hold a date."""
    import numpy as np
    h = hashlib.sha256(f'{a.dtype.str} {a.shape}'.encode())
    h.update(memoryview(np.ascontiguousarray(a)).cast('B'))
    return h.hexdigest()


def alike(a, b):
    """(whether every value is the same, how alike two pictures are in words)."""
    import numpy as np
    if a.shape != b.shape or a.dtype != b.dtype:
        return False, f'it is {a.shape} {a.dtype}, and was {b.shape} {b.dtype}'
    a, b = (v if v.ndim == 3 else v[..., None] for v in (a, b))
    off, most, whole = 0, 0., a.dtype.kind in 'ui'
    for y in range(0, len(a), 256):
        p, q = a[y:y + 256], b[y:y + 256]
        d = p != q
        if not whole:
            d &= ~(np.isnan(p) & np.isnan(q))
        if d.any():
            off += int(d.any(-1).sum())
            apart = np.abs(p.astype(np.float64) - q)
            most = max(most, float(np.nanmax(apart if whole else apart / np.maximum(np.abs(q), 1e-6))))
    if not off:
        return True, f'every one of {a.shape[0] * a.shape[1]} px is the same'
    far = f'{most:.0f} of {np.iinfo(a.dtype).max}' if whole else f'{most:.2g} times its value'
    return False, f'{off} of {a.shape[0] * a.shape[1]} px differ, at most by {far}'


# ---- making it ----

def _ran(command, env, own, log):
    """Run a program in a working folder, with its words in a new file there."""
    with own.open(log) as out, let(command):
        try:
            code = subprocess.run([str(c) for c in command], env=env, cwd=own.top, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT).returncode
        except OSError as why:
            code = f'{why}'
    return code, ' | '.join(own.at(log).read_text('utf-8', 'replace').strip().splitlines()[-3:])


def merge(folder, m, shots, program, room, work):
    """One merge by its program, under the switches that stand in the recipe and no other, into `room`. The shots are read where they lie. `work`: a
    new folder for what Strehl writes beside."""
    settings = judged(m).get('how_to_work', {}) | m['switches']
    with own(work) as mine:
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))} | settings
        env |= {'LOCALAPPDATA': str(mine.top), 'STREHL_CACHE_DIR': str(mine.folder('cache'))}
        if 'placement' in m:                                # a copy: the program may write into it
            mine.copy(within(folder, m['placement']), 'placement.txt')
            env['STREHL_WARPMAP'] = str(mine.at('placement.txt'))
        picture, master = mine.new('picture.tiff'), mine.new('master.tiff')
        for name in BESIDE:
            mine.new(name)
        try:
            code, last = _ran([program, 'stack', shots, *m['arguments'], '--out', picture, '--linear-master', master], env, mine, 'strehl.log')
        finally:
            if went := mine.came('cache'):
                print(cached(went, shots), flush=True)
        if code != 0 or not master.is_file():
            raise Refused(f'the Strehl of the merge {m["name"]} did not make it ({code}): {last}. No other is taken in its place')
        room.take(mine, 'master.tiff', f'{m["name"]}.tiff')


def _lower():
    """Inside the row's process: from here on Windows refuses it every write but into a folder that `_shut` marked. It cannot be undone."""
    import ctypes
    from ctypes import wintypes
    kernel, security = ctypes.WinDLL('kernel32', use_last_error=True), ctypes.WinDLL('advapi32', use_last_error=True)

    class Mark(ctypes.Structure):
        _fields_ = [('sid', ctypes.c_void_p), ('attributes', wintypes.DWORD)]
    kernel.GetCurrentProcess.restype = wintypes.HANDLE
    token, sid = wintypes.HANDLE(), ctypes.c_void_p()
    if not (security.OpenProcessToken(wintypes.HANDLE(kernel.GetCurrentProcess()), 0x88, ctypes.byref(token))           # look and adjust
            and security.ConvertStringSidToSidW('S-1-16-4096', ctypes.byref(sid))                                       # "low"
            and security.SetTokenInformation(token, 25, ctypes.byref(Mark(sid, 0x20)), ctypes.sizeof(Mark) + security.GetLengthSid(sid))):
        raise PermissionError(f'Windows does not take the right to write from this row: {ctypes.WinError(ctypes.get_last_error())}')


def _seen(work):
    return {p.relative_to(work).as_posix(): (p.stat().st_size, p.stat().st_mtime_ns) for p in work.rglob('*') if p.is_file()}


def row(folder, q, room, work, shots):
    """One row in a process of its own, which opens only what the row names, and can write nowhere but in its working folder: a new one, made
    here and marked while it is empty. Copies of what the row reads come in after that, and what it gives goes into `room`."""
    with own(work, shut=True) as mine:
        mine.folder('tmp')
        for name in q['reads']:
            source = within(folder, name.replace('/', '-', 1)) if name.startswith('data/') else within(room.top, name)
            if not source.is_file():
                raise Refused(f'the row {q["name"]} reads {name}, which is not there')
            mine.copy(source, name)
        for name in q['gives']:
            mine.new(name)
        env = {k: v for k, v in os.environ.items() if k.upper() in KNOWS} | dict.fromkeys(('TEMP', 'TMP', 'TMPDIR', 'LOCALAPPDATA'), str(mine.at('tmp')))
        env |= {'PYTHONUTF8': '1', 'PYTHONHASHSEED': '0', 'OPENBLAS_NUM_THREADS': '4', 'OMP_NUM_THREADS': '4', 'MKL_NUM_THREADS': '4'}
        command, log = [sys.executable, '-E', '-B', folder / 'make.py', '--row', q['name'], '--at', mine.top, '--shots', shots], f'row-{q["name"]}.log'
        before = _seen(mine.top)
        code, last = _ran(command, env, mine, log)
        if code != 0:
            raise Refused(f'the row {q["name"]} did not end well ({code}): {last}')
        for name in q['gives']:
            if not mine.at(name).is_file():
                raise Refused(f'the row {q["name"]} did not write {name}, which it says it gives')
        after = _seen(mine.top)
        if more := sorted(n for n in before.keys() | after.keys() if before.get(n) != after.get(n) and n not in (log, LIST, *q['gives']) and not n.startswith('tmp/')):
            raise Refused(f'the row {q["name"]} wrote {more[0]}, which it does not name')
        for name in q['gives']:
            room.copy(mine.at(name), name)                  # a rename would bring the mark along, and a later row could write into it


def _row(folder, name, work):
    """Inside that process. No cage, for a program can do more than open files: a check that the recipe says all it is made of."""
    q = next(q for q in recipe(folder)['row'] if q['name'] == name)
    program = within(folder, q['program'])
    sys.path[0], sys.argv = str(folder), [str(program), *map(str, q.get('arguments', []))]
    named = set().union(*(imports(p.read_text('utf-8')) for p in programs_of(folder)))
    if unheard := named & {*UNHEARD}:
        raise PermissionError(f'it imports {sorted(unheard)[0]}, by which a program opens files unheard')
    if os.name == 'nt':
        _lower()
    if 'cv2' in named:
        import cv2                                      # it opens files without a word to Python
        for n in dir(cv2):
            if n.startswith(('imread', 'imwrite', 'imcount')) or n in ('VideoCapture', 'VideoWriter', 'FileStorage'):
                setattr(cv2, n, lambda f, *a, _do=getattr(cv2, n), _w=not n.startswith(('imread', 'imcount', 'VideoC')), **k: (ask(f, _w), _do(f, *a, **k))[1])
    real = lambda p: os.path.normcase(truly(p))
    reads, gives = ({real(work / n) for n in q.get(k, [])} for k in ('reads', 'gives'))
    room, here, programs = real(work / 'tmp') + os.sep, (real(work) + os.sep, real(folder) + os.sep), {real(p) for p in programs_of(folder)}
    python = tuple(real(p) + os.sep for p in {sys.prefix, sys.base_prefix, sys.exec_prefix, os.path.dirname(os.__file__),
                                             *(p for p in sys.path if p and os.path.isdir(p))})

    def ask(path, writes):
        at = real(path)
        if at in gives or at.startswith(room) or not writes and (at in reads or at in programs
                                                                 or at.startswith(python) and not at.startswith(here)):
            return
        raise PermissionError(f'it {"writes" if writes else "opens"} {pathlib.Path(at).name}, which the row does not name')

    def heard(event, given):
        if event == 'open' and isinstance(given[0], (str, bytes)) and os.fsdecode(given[0]).lower() != os.devnull:
            mode, flags = given[1] or '', given[2] or 0
            ask(os.fsdecode(given[0]), bool(set(mode) & set('wax+')) if mode else bool(flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT)))
        elif event == '_winapi.CopyFile2':              # shutil.copy2, and by it copytree and move
            ask(os.fsdecode(given[0]), False)
            ask(os.fsdecode(given[1]), True)
        elif event in ('tempfile.mkstemp', 'tempfile.mkdtemp'):      # here, for on Windows it tries other names for ever where it is refused
            ask(os.fsdecode(given[0]), True)
        elif event == '_winapi.CreateJunction':
            ask(os.fsdecode(given[1]), True)
        elif event == 'sqlite3.connect' and given[0] != ':memory:':
            ask(os.fsdecode(given[0]), True)
        elif event == 'os.mkdir' and any(g.startswith(real(os.fsdecode(given[0])) + os.sep) for g in gives):
            pass                                        # a folder for what it gives
        elif event in ('os.rename', 'os.link', 'os.symlink', 'os.remove', 'os.truncate', 'os.mkdir', 'os.rmdir', 'os.utime', 'os.chmod',
                       'os.chown', 'os.setxattr', 'os.removexattr'):
            for p in given[:2 if event in ('os.rename', 'os.link', 'os.symlink') else 1]:
                if isinstance(p, (str, bytes)):
                    ask(os.fsdecode(p), True)
        elif event in ('subprocess.Popen', 'socket.connect', *(f'os.{n}' for n in ('system', 'startfile', 'exec', 'spawn', 'posix_spawn'))):
            raise PermissionError(f'it starts a program or opens a line ({event}), and a row does neither')
        elif event == 'import' and given[0].split('.')[0] == 'bench':
            raise PermissionError('it imports the bench, which changes every day: the program must carry what it needs')
    sys.addaudithook(heard)
    import runpy
    runpy.run_path(str(program), run_name='__main__')


def turn(folder, room, other):
    """Lay each merge into another folder, turned about as in a mirror: the same light, and another animal."""
    import tifffile
    for m in recipe(folder)['merge']:
        with other.open(f'{m["name"]}.tiff') as f:
            tifffile.imwrite(f, tifffile.imread(room / f'{m["name"]}.tiff')[:, ::-1], photometric='rgb')


def unmoved(folder, work, other):
    """Which pictures of the rows came out the same from turned merges: those were not made from the shots."""
    r = recipe(folder)
    given = {n for q in r.get('row', []) for n in q['gives']}
    return [p['file'] for p in r['picture'] if p['file'] in given and alike(pixels(within(work, p['file'])), pixels(within(other, p['file'])))[0]]


def end(folder, room, give):
    """Compare every merge and picture with what was kept, and give the pictures their place. (whether all is the same, [in words])."""
    import numpy as np
    r, same, said = recipe(folder), True, []
    for m in r['merge']:
        a = pixels(room / f'{m["name"]}.tiff')
        if fingerprint(a) == m['pixels']:
            said.append(f'the merge {m["name"]}: every pixel is the same')
        else:
            _, how = alike(a[STEP // 2::STEP, STEP // 2::STEP], np.load(folder / f'proof-{m["name"]}.npy'))
            same = False
            said.append(f'the merge {m["name"]} IS ANOTHER. Of one pixel in {STEP * STEP}: {how}')
        del a
    for p in r['picture']:
        ok, how = alike(pixels(within(room, p['file'])), pixels(within(folder, p['chosen'])))
        same &= ok
        said.append(f'the picture {p["file"]}{"" if ok else " IS ANOTHER"}: {how}')
        give.copy(within(room, p['file']), pathlib.Path(p['file']).name)
    return same, said


def imports(text):
    """The packages that a program names, by the first word of each."""
    out = set()
    for n in ast.walk(ast.parse(text)):
        out |= {a.name.split('.')[0] for a in n.names} if isinstance(n, ast.Import) else set()
        out |= {(n.module or '').split('.')[0]} if isinstance(n, ast.ImportFrom) and not n.level else set()
    return out


def record(folder, give, same, said, because, moved, programs, **more):
    r = recipe(folder)
    what = {'recipe': r['name'], 'seal': sha(folder / 'seal.json'), 'same': same, 'said': said, 'strehl': programs, 'because': because,
            'changed': moved, 'python': versions([n for n in r.get('python', {}) if n not in ('python', 'system')]), 'other_versions': others(r)} | more
    give.write('made.json', json.dumps(what, indent=1, ensure_ascii=False) + '\n')
    return what


def given(give, out, r):
    """Lay the pictures into the new folder that a person named, and their record last: without it nothing is whole."""
    to = Own(out, judge=outside, listed=False)
    for name in [pathlib.Path(p['file']).name for p in r['picture']] + ['made.json']:
        to.copy(give.at(name), name)


def main(words):
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for name in ('kept', 'strehl', 'out', 'shots', 'because', 'row', 'at', 'only', 'room', 'give', 'work', 'of'):
        ask.add_argument(f'--{name}', help=argparse.SUPPRESS)
    a, folder = ask.parse_args(words), pathlib.Path(truly(__file__)).parent
    for at in (a.out, a.at):                            # before anything else, whatever is asked
        if at:
            outside(at)
    if a.row:
        if a.shots:
            GUARD.append(Guard(a.shots, row=True))
        return _row(folder, a.row, pathlib.Path(a.at))
    r, shots = recipe(folder), pathlib.Path(a.shots or folder.parents[1])
    if a.shots or not a.only and _shots_in(shots):      # from here to the end of this process nothing here changes the stack
        GUARD.append(Guard(shots))
    if a.only:                                          # the toolbox asks for one step at a time, for each takes its turn; it has looked at all
        # `room` holds the merges and what the rows gave; `work` is a new folder that this step makes and clears; the rest goes into `give`.
        rooms()
        if a.work:
            place(a.work)
        room, (kind, _, name) = Own(a.room or 'none', new=False), a.only.partition(':')
        if kind in ('merge', 'row'):
            q = next(q for q in r[kind] if q['name'] == name)
            return merge(folder, q, shots, strehl_of(q, a.kept, a.strehl), room, a.work or 'none') if kind == 'merge' else row(folder, q, room, a.work or 'none', shots)
        give = Own(a.give or 'none', new=False)
        if kind == 'turn':
            return turn(folder, room.top, give)
        return give.write(f'{kind}.json', json.dumps(end(folder, room.top, give) if kind == 'end' else unmoved(folder, place(a.of), room.top)))
    moved = changed(folder) + shots_changed(folder, shots)
    if a.strehl:
        moved += [f'the Strehl of the merge {m["name"]} is another' for m in r['merge'] if sha(pathlib.Path(a.strehl)) != m['strehl']]
    if a.kept and not a.out:
        for m in r['merge']:
            try:
                strehl_of(m, a.kept)
            except Refused as why:
                moved.append(str(why))
    print('\n'.join(moved or ['nothing here was changed, and the shots are the same']))
    if not a.out:
        return bool(moved)
    if moved and not a.because:
        bound(moved)
        raise Refused('that is not what was kept. To see what it gives all the same: --because WORDS')
    bound(moved)
    out = pathlib.Path(a.out)
    for m in r['merge']:
        judged(m)
    programs = {m['name']: strehl_of(m, a.kept, a.strehl) for m in r['merge']}
    if os.path.lexists(out):
        raise Refused('the folder of --out is there already: name a new one')
    temp = temporary()
    with own(temp / new_name()) as top:
        room, give = top.sub('room'), top.sub('give')
        for m in r['merge']:
            merge(folder, m, shots, programs[m['name']], room, temp / new_name())
        for q in r.get('row', []):
            row(folder, q, room, temp / new_name(), shots)
        same, said = end(folder, room.top, give)
        if not same and not a.because:
            raise Refused(ANOTHER.format('. '.join(said + others(r))))
        what = record(folder, give, same, said, a.because, moved, {n: sha(p) for n, p in programs.items()})
        given(give, out, r)
    print('\n'.join(said + [f'another version: {v}' for v in what['other_versions']]))
    print('THE KEPT PICTURE' if same and not moved else 'NOT THE KEPT PICTURE' if not same else 'the kept picture, by a changed recipe')
    return not same


GUARD = []                                              # that of this process, where it runs by itself

if __name__ == '__main__':
    try:
        code = int(bool(main(sys.argv[1:])))
        for one in GUARD:
            one.end()
        sys.exit(code)
    except Refused as why:
        sys.exit(f'REFUSED: {why}')

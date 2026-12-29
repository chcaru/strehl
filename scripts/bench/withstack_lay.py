"""THE ONE FILE THAT CHANGES ANYTHING IN A STACK: it lays one proven recipe there, and takes away what a laying left that was ended by force.

These are all its calls that make, name, delete or date anything, each once. The test `test_v_the_head` holds this list against the source.

    line 177  root.mkdir     the folder recipe/, where there is none
    line 181  part.mkdir     a new folder in it, under a name made up here
    line 116  open 'xb'      a new file in that new folder; it fails where the name is there, whatever it is
    line 193  os.rename      what-this-is.txt out of that folder into recipe/, with the first recipe; Windows refuses a name that is there
    line 194  os.rename      that folder gets its own name; Windows refuses a name that is there
    line 132  at.unlink      ONE file, in a .part- folder or that first text, and only with the very bytes that a laying wrote
    line 154  os.rmdir       one folder, and Windows refuses one that holds anything
    line 227  os.utime       the stack's own folder gets the time that it had

Nothing here ever deletes a recipe that has its own name. Nothing that is there is opened for writing. Nothing is linked.

    python -I -S withstack_lay.py STACK STAGE NAME BEFORE.json KEPT       lay it
    python -I -S withstack_lay.py STACK                                   take away what a laying left

`withstack.py` starts it, in a process of its own and while it holds the turn of the PC, and nobody else does. It believes nobody: it asks
everything again. It loads `closed.py`, `withstack_make.py` and `withstack_look.py` beside it, of which it takes questions alone. It is no
lock: a script that writes with open(), or calls `lay` with a changed list of stacks, is not stopped.
"""
import sys
if __name__ == '__main__' and not sys.flags.isolated:   # before the first import: else one from this folder would do
    sys.exit('REFUSED: this file is started by keep_recipe, with -I. Else a file that lies beside it could take the place of one of Python')
import hashlib
import io
import json
import os
import pathlib
import re
import time
import uuid

try:
    from . import closed, withstack_look as look, withstack_make as make
except ImportError:                                 # run as a script: these three by their place, and the folder is searched for nothing
    import importlib.util

    def _beside(name):
        of = importlib.util.spec_from_file_location(name, os.path.join(os.path.dirname(os.path.abspath(__file__)), f'{name}.py'))
        sys.modules[name] = module = importlib.util.module_from_spec(of)
        of.loader.exec_module(module)
        return module
    closed, make, look = _beside('closed'), _beside('withstack_make'), _beside('withstack_look')

NAME, MARK, Refused = look.NAME, look.MARK, look.Refused
JOURNAL = make.JOURNAL                              # what one laying writes, in its own folder: {'files': {plain name: SHA-256}, 'sum': of that}
KEBAB, PART = r'[a-z0-9]+(?:-[a-z0-9]+)*', r'\.part-[0-9a-f]{12}'
SAYS = b"""This folder is part of the stack. Each folder in it holds one kept picture and all that it was made from, but the
shots beside it and the Strehl that merged them. Strehl's toolbox writes here, by keep_recipe and by nothing else.
To make a picture again: run_recipe of the toolbox, or `python make.py` in its folder, which says what it needs.
"""
# THE DOOR. The stacks that may be written, each by the fingerprint of its shots: their names and every byte. No argument, no variable and
# no file opens it. These three a program drew. The first real one is opened by a line here, after a review, for that one stack: its
# fingerprint, 'captured', where the review of that line stands, and how many shots of how many bytes.
DOOR = {
    'd7c080c68c75e04a957b7db6b1ef3b39e15aebdd117b976eb6df20294eb88650': ('drawn', 'the made stack', 64, 167299072),
    'f9e6994085fa319e462dfaeffb1ed80785e612a4e441fdd8b82d099ce4abf4c3': ('drawn', 'the made stack of single shots', 16, 41824768),
    '7cebdb9c2dec31c062551fb53a75f33cdf712bc196f835ab8741854d0b5ebe0b': ('drawn', 'the made stack under the second light', 64, 167299072)}


# ---- may it be written ----

def straight(at):
    """Whether a path leads to itself, over no link."""
    return os.path.normcase(make.truly(at)) == os.path.normcase(os.path.abspath(at))


def place(stack, name=None):
    """(the stack, the folder of its recipes, or that of a new one). Asks for the way alone, and no shot."""
    real = pathlib.Path(os.path.abspath(stack))
    if any(os.path.islink(p) or os.path.isjunction(p) for p in (real, *real.parents)):
        raise Refused('the way to this stack goes over a link. Name the folder where it truly lies')
    real = pathlib.Path(make.truly(real))
    if not real.is_dir() or not make.raws(real):
        raise Refused('there are no shots here: a recipe goes with the shots that it is made of')
    if any(real.is_relative_to(make.truly(area)) or closed._by_another_road(real, area) for area in closed.areas()):
        raise Refused('this stack lies in a folder that is the desktop\'s own')
    root = real / NAME
    if os.path.lexists(root):
        if not straight(root) or not root.is_dir():
            raise Refused(f'{NAME} in this stack is no folder of its own but leads elsewhere. Nothing is written through it')
        if not (root / MARK).is_file() and [n for n in os.listdir(root) if not re.fullmatch(PART, n)]:
            raise Refused(f'{NAME} in this stack was not made by keep_recipe: it lacks {MARK}. Nothing is written into it')
    if name is None:
        return real, root
    if not isinstance(name, str) or not re.fullmatch(KEBAB, name) or len(name) > 60 or re.fullmatch(r'con|prn|aux|nul|com\d|lpt\d', name):
        raise Refused(f'{name!r} is no name for a recipe: small letters, figures and single hyphens, at most 60. It names one folder, no path')
    if os.path.lexists(root / name):
        raise Refused(f'{name} is there already. Nothing is written over: take another name')
    return real, root / name


def door(real, digests=None):
    """Which kind of stack this is, 'drawn' or 'captured', if it is one that may be written. `digests`: gives {shot: SHA-256}; else they
    are read here, and only where the number of shots and their bytes are those of a stack behind the door."""
    shots, kind = make.raws(real), None
    if (len(shots), sum(p.stat().st_size for p in shots)) in {v[2:] for v in DOOR.values()}:
        of = digests() if digests else {p.name: make.sha(p) for p in shots}
        kind = DOOR.get(hashlib.sha256(''.join(p.name + of[p.name] for p in shots).encode()).hexdigest(), (None,))[0]
    if not kind:
        raise Refused('keep_recipe writes only into the stacks that made_stack() draws. The door to a real capture is a line in the source, '
                      'for one stack, after a review. Nothing was written')
    if kind != 'captured' and closed.CAPTURES in (part.casefold() for part in real.parts):
        raise Refused('this stack lies among the captures of the rig, and the door is shut there. Nothing was written')
    return kind


# ---- one file, one folder, the time ----

def _new(to, source, wrote):
    """Write one new file into the folder of this laying. `wrote` gets the fingerprint of what came down, also where that fails."""
    if not re.fullmatch(PART, to.parent.name) or not straight(to.parent):
        raise Refused('the new folder in the stack leads elsewhere now. Nothing more is written')
    with open(to, 'xb', buffering=0) as f:
        seen = hashlib.sha256()
        try:
            while block := source.read(1 << 20):
                while block:
                    n = f.write(block)
                    seen.update(block[:n])
                    block = block[n:]
            os.fsync(f.fileno())                        # the power may go
        finally:
            wrote[to.name] = seen.hexdigest()


def _take(at, digest):
    """Delete one file if it is what a laying wrote, byte for byte. Whether nothing is left under that name."""
    if os.path.lexists(at) and straight(at) and at.is_file() and make.sha(at) == digest:
        at.unlink()
    return not os.path.lexists(at)


def _back(root, part, files, first, made):
    """Take away what one laying wrote, {plain name: SHA-256}, from its own folder `part`; its text in recipe/ where it was the `first` and
    nothing else lies there; and recipe/ itself where it `made` that. Names of what stays, for it is not what was written. The list goes
    last, and stays where anything stays."""
    left = []
    if part and os.path.lexists(part):
        if not re.fullmatch(PART, part.name) or not straight(part):
            return ['all that is in it, for it leads elsewhere']
        left = [n for n in files if n != JOURNAL and not _take(part / n, files[n])] + [n for n in os.listdir(part) if n not in files]
        if not left and (JOURNAL not in files or _take(part / JOURNAL, files[JOURNAL])):
            _empty(part)
    if first and root.is_dir() and set(os.listdir(root)) <= {MARK}:
        if _take(root / MARK, hashlib.sha256(SAYS).hexdigest()) and made:
            _empty(root)
    return left


def _empty(folder):
    os.rmdir(folder)


# ---- laying, and taking back ----

def lay(stack, stage, name, before, kept):
    """Copy a proven folder into the stack under a made-up name, look whether every byte is right and all else as it was, and only then
    give it its own. In words what is to be said of it, or ''."""
    if os.name != 'nt':
        raise Refused('a recipe is laid on Windows alone: elsewhere a file that is given its name may take the place of one that is there')
    real, at = place(stack, name)
    now, was, root = look.snapshot(real), real.stat(), real / NAME
    look.finished(real, door(real, lambda: look.digests(now)))
    files = {p.name: make.sha(p) for p in sorted(pathlib.Path(stage).iterdir()) if make.plain(p.name) and p.is_file()}
    if wrong := look.differs(before, now) or make.changed(stage) or [n for n in os.listdir(stage) if n not in files or n in (JOURNAL, MARK)]:
        raise Refused(f'the stack or the recipe is not what it was when this began: {look.told(wrong)}. Nothing was laid down')
    for m in make.recipe(pathlib.Path(stage))['merge']:                       # a recipe whose Strehl is not kept is never laid down
        make.strehl_of(m, kept)
    look.room(real, look.size_of(stage))
    part, first, wrote = root / f'.part-{uuid.uuid4().hex[:12]}', not (root / MARK).is_file(), {}
    made = mine = False
    try:
        if not root.exists():
            root.mkdir()
            made = True
            _time(real, was)                            # at once: nothing that follows moves it, for all of it happens below recipe/
        mine = not os.path.lexists(part)
        part.mkdir()
        files |= {MARK: hashlib.sha256(SAYS).hexdigest()} if first else {}
        _new(part / JOURNAL, io.BytesIO(_list(files)), wrote)
        for n in files:
            with io.BytesIO(SAYS) if n == MARK else open(pathlib.Path(stage, n), 'rb') as source:
                _new(part / n, source, wrote)
        if wrong := [n for n in files if make.sha(part / n) != files[n]]:
            raise Refused(f'the copy in the stack is not what was proven: {look.told(wrong)}')
        if moved := look.differs(now, look.snapshot(real), part.name):
            raise Refused(f'something else in the stack changed while this was written: {look.told(moved)}')
        place(real, name)
        if first:
            _patiently(lambda: os.rename(part / MARK, root / MARK))
        _patiently(lambda: os.rename(part, at))         # the last step: from here on it is a kept recipe, and nothing deletes it
    except BaseException as why:
        gone, left = not os.path.lexists(part), _back(root, part if mine else None, wrote, first, made)
        _settle(real, was, look.differs(now, look.snapshot(real, False), part.name))
        if isinstance(why, Refused):
            more = f', but not {look.told(left)} in {NAME}/{part.name}' if left else ''
            raise Refused(f'{why}. The recipe was taken away again{more}') from None
        if isinstance(why, OSError) and gone and wrote.keys() >= files.keys() and (there := look.laid(part, at, wrote)):
            raise Refused(there) from None
        raise
    moved = look.differs(now, look.snapshot(real), name)                        # that reads every shot, for minutes: so the names once more, quickly
    moved = _settle(real, was, sorted({*moved, *look.differs(now, look.snapshot(real, False), name)}))
    return ('the recipe lies there, whole. But something else in the stack changed at the last moment: '
            f'{look.told(moved)}. Look at it') if moved else ''


def _patiently(step):
    """The same rename again while Windows refuses it because somebody reads in there just now: 5, access denied, or 32, a file in use. One try can
    take seconds: so the last is one that BEGINS two seconds after the first, or later. Between them it only waits. Every other error counts at once."""
    end = time.monotonic() + 2
    while True:
        last = time.monotonic() >= end
        try:
            return step()
        except OSError as why:
            if getattr(why, 'winerror', None) not in (5, 32) or last:
                raise
        time.sleep(.02)


def _time(real, was):
    """The desktop takes the stack that changed last for the capture that runs, so a recipe must not make it the newest."""
    if os.path.samestat(os.stat(real), was):            # by its number: another folder may have come to its name
        os.utime(real, ns=(was.st_atime_ns, was.st_mtime_ns))


def _settle(real, was, moved):
    """Give the stack its old time back, unless something else there `moved`: then its new time tells of a true change, and stays. What moved."""
    moved = [n for n in moved if n != '.']
    if not moved:
        _time(real, was)
    return moved


def _list(files):
    return json.dumps({'files': files, 'sum': make.sha(files)}, indent=0).encode()


def _believed(part):
    """{plain name: SHA-256} of what the laying of this folder wrote, by the list that lies in it, or None: it speaks of its own folder alone,
    names no path and no shot, and whatever is not whole and exactly of the form of `_list` is not believed."""
    file = part / JOURNAL
    try:
        raw = file.read_bytes() if straight(file) and file.stat().st_size < 1e6 else b''
        files = json.loads(raw)['files']
        mine = all(make.plain(n) and not n.lower().endswith(closed.SHOTS) and re.fullmatch('[0-9a-f]{64}', d) for n, d in files.items())
        if raw == _list(files) and mine and JOURNAL not in files:
            return files | {JOURNAL: hashlib.sha256(raw).hexdigest()}
    except (OSError, ValueError, KeyError, TypeError, AttributeError, RecursionError):
        pass
    return None


def left_by_force(root):
    """The folders that a laying began and never named. A laying that runs just now has one too: ask only while you hold the turn."""
    return [root / n for n in sorted(os.listdir(root)) if re.fullmatch(PART, n)] if root.is_dir() else []


def take_back(stack):
    """Take away what layings left that were ended by force. In words what was done, or ''. What cannot be believed stays, and is named."""
    real, root = place(stack)
    said, was, before = [], real.stat(), look.snapshot(real, False)
    if not (parts := left_by_force(root)):
        return (f'{NAME}/ in this stack is empty: a laying ended in its first instant, and the stack\'s folder may have the time of that'
                if root.is_dir() and not os.listdir(root) else '')
    try:
        door(real)
    except Refused as why:
        raise Refused(f'{look.told([p.name for p in parts])} in {NAME}/ was left by a laying that was ended by force. Nothing was deleted, for '
                      f'the shots are not those of a stack behind the door: {why}') from None
    for part in parts:
        files = _believed(part)
        left = _back(root, part, files, MARK in files, True) if files else []
        if files is None:
            what = 'Its list is not there, was cut off or is spoilt, so nothing of it was deleted. It stays, and hinders nothing. Look at it'
        elif left:
            what = (f'What it wrote was taken away, but not {look.told(left)}: that is not what it wrote, or was cut off in the writing. '
                    'It stays, and hinders nothing. Look at it')
        else:
            what = 'What it wrote was taken away'
        said.append(f'{part.name} in {NAME}/ was left by a laying that was ended by force. {what}')
    _settle(real, was, [n for n in look.differs(before, look.snapshot(real, False)) if not n.startswith(f'{NAME}/')])
    return '\n'.join(said)


if __name__ == '__main__':
    try:                                                # from here on this process changes the stack by the lines of the head, and by no other
        guard = make.Guard(sys.argv[1], make.listed(__file__, __doc__))
        if len(sys.argv) == 2:
            print(take_back(sys.argv[1]))
        else:
            stack, stage, name, before, kept = sys.argv[1:]
            print(lay(pathlib.Path(stack), pathlib.Path(stage), name, json.loads(pathlib.Path(before).read_text('utf-8')), kept))
        guard.end()
    except (Refused, make.Refused) as why:
        sys.exit(f'REFUSED: {why}')

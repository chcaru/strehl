"""What `keep_recipe` and `run_recipe` ask of a stack before anything is written, and how they compare it afterwards. This file only reads.

What writes into a stack is `withstack_lay.py`, and it alone. It asks these questions too, in its own process.
"""
import json
import os
import pathlib
import shutil
import sys
import time

try:
    from . import withstack_make as make
except ImportError:                                 # beside the laying, which has loaded it by its place
    make = sys.modules['withstack_make']

NAME, MARK = 'recipe', 'what-this-is.txt'
# So much stays free on the stack's disk, in GB. The disk of the captures takes some 30 to 50 GB in one night: the rig stops a capture
# where room is short, and a picture that is kept must never be what stops it. It is the floor that this PC's keeper set for that disk.
FLOOR_GB = 12
QUIET_H = 24                                        # a run without an end that changed within so many hours may be running still
SETTLED_MIN = 10                                    # and a finished one is left alone for so many minutes after its last file came


class Refused(Exception):
    """A plain reason, and what to do."""


def _json(file):
    """What a file says, or None where it is not there or was cut short."""
    try:
        said = json.loads(file.read_text('utf-8'))
    except (OSError, ValueError):
        return None
    return said if isinstance(said, dict) else None


def finished(real, kind):
    """Refuse a capture that is not whole, and any while a capture runs."""
    said, end = (_json(real / n) if (real / n).exists() else 'none' for n in ('manifest.json', 'result.json'))
    if kind == 'captured' or said != 'none':
        if said == 'none' or said is None:
            raise Refused('this capture has no manifest.json that can be read, so nobody can tell what it is')
        if said.get('capture_kind') != 'plan':
            raise Refused(f'this capture is no stack but a {said["capture_kind"]}: the desktop deletes such a folder whole, and a recipe with it'
                          if said.get('capture_kind') else 'the manifest of this capture does not say that it is a stack. Older ones do not; '
                          'they take no recipe yet')
        if end == 'none' or end is None:
            raise Refused('this capture has no end: result.json is not there or cannot be read. It is still being taken, or was broken off')
    if any(p.name.endswith(('.partial', '.part', '.tmp')) for p in real.iterdir()):
        raise Refused('a file is just arriving in this stack. Wait until it is whole')
    if kind == 'captured' and time.time() - max(p.stat().st_mtime for p in real.iterdir() if p.is_file()) < SETTLED_MIN * 60:
        raise Refused(f'something came into this stack within the last {SETTLED_MIN} minutes. Leave it alone until it is quiet')
    for other in real.parent.iterdir():
        if other != real and (other / 'manifest.json').is_file() and not (other / 'result.json').is_file():
            last = max((p.stat().st_mtime for n in ('manifest.json', 'events.jsonl', 'transfer-receipts.jsonl') if (p := other / n).is_file()), default=0)
            if time.time() - last < QUIET_H * 3600:
                raise Refused(f'a capture beside this one has no end, and changed within {QUIET_H} hours: it may be running. Nothing is written '
                              'beside a running capture. Wait for its end')


def room(real, size):
    """Refuse where the stack's disk would fall under its floor. `size`: bytes to be written."""
    left = (shutil.disk_usage(real).free - size) / 1e9
    if left < FLOOR_GB:
        raise Refused(f'the disk of this stack would have {left:.1f} GB free after it, and {FLOOR_GB} stay free for captures. Nothing was written')


def size_of(folder):
    return sum(p.stat().st_size for p in pathlib.Path(folder).iterdir() if p.is_file())


def snapshot(real, whole=True):
    """All that is in a stack: {name: [size, time, SHA-256 or None]} of each file, [time] of each folder, '.' being the stack's own."""
    out = {'.': [real.stat().st_mtime_ns]}
    for at, folders, files in os.walk(real):
        for n in folders:
            p = pathlib.Path(at, n)
            out[p.relative_to(real).as_posix() + '/'] = [p.lstat().st_mtime_ns]
        folders[:] = [n for n in folders if not os.path.isjunction(os.path.join(at, n))]       # what lies behind a link is not in the stack
        for n in files:
            p = pathlib.Path(at, n)
            s = p.stat()
            out[p.relative_to(real).as_posix()] = [s.st_size, s.st_mtime_ns, make.sha(p) if whole else None]
    return out


def digests(snap):
    return {k: v[2] for k, v in snap.items() if '/' not in k and len(v) == 3}


def differs(was, now, new=None):
    """Names of what is another in the stack than it was; with `new`, beside that one new folder of recipe/ and what comes with the first."""
    own = (f'{NAME}/', f'{NAME}/{MARK}') if new and f'{NAME}/{MARK}' not in was else (f'{NAME}/',) if new else ()
    mine = lambda k: k in own or new and k.startswith(f'{NAME}/{new}/')
    same = lambda a, b: a is not None and b is not None and a[:2] == b[:2] and (None in (a[-1], b[-1]) or a[-1] == b[-1])
    return sorted(k for k in was.keys() | now.keys() if not mine(k) and not same(was.get(k), now.get(k)))


def laid(part, at, wrote):
    """In words that a recipe lies under its name, or '': Windows can call the last step refused though it was done. It only looks."""
    if os.path.lexists(part) or not at.is_dir():
        return ''
    try:
        files = {n: d for n, d in wrote.items() if n != MARK}               # that text lies beside it
        wrong = sorted({*files} ^ {*os.listdir(at)}) or [n for n in files if make.sha(at / n) != files[n]]
        what = f'but not all in it is what was written: {told(wrong)}. Look at it' if wrong else f'whole: each of its {len(files)} files was read again'
    except OSError as why:
        what = f'but it could not be read just now: {why}. Look at it'
    return f'Windows called the last step refused, and it was done all the same. The recipe {at.name} is laid, {what}'


def told(what):
    return ', '.join(what[:4]) + (f' and {len(what) - 4} more' if len(what) > 4 else '')

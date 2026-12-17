"""Lane rig (after night 7): refuse to start a test desktop or a CLI render whose writable locations are not scratch.

A test desktop writes its engine cache, the restoration store (`optical-cutoffs.json`, `optical-restore-choices.json`)
and its warp maps under `%LOCALAPPDATA%\\strehl\\warpmaps` (`strehl_cli::default_cache_root`, read from the process's
own LOCALAPPDATA: the desktop removes every inherited STREHL_* and sets STREHL_CACHE_DIR to that root itself, so
STREHL_CACHE_DIR cannot redirect it). Its default Capture settings and library are found the same way
(`%LOCALAPPDATA%\\Strehl\\capture.json`, `%LOCALAPPDATA%\\Strehl\\projects.json`). A CLI render writes the same
cache under STREHL_CACHE_DIR when it is set. On night 7 a test desktop launched without a scratch LOCALAPPDATA wrote
its render of a product Start into the owner's store.

`check(label, path)` returns the resolved path, or raises Refused when the path is missing, empty, not an existing
folder or file (as asked), or lies inside the owner's areas: the real LOCALAPPDATA's `Strehl`, `strehl` (one
folder on Windows) and `StrehlCaptureReceiver` folders, the owner's capture folder `D:\\StrehlCaptures`, and every
folder the owner's library lists. Every scratch location must also lie under C:\\strehl-scratch.
"""
import json
import os
import pathlib

SCRATCH_ROOT = pathlib.Path('C:/strehl-scratch')
REAL_LOCAL = pathlib.Path(os.environ.get('STREHL_OWNER_LOCALAPPDATA') or os.environ['LOCALAPPDATA'])


class Refused(SystemExit):
    pass


def _norm(p):
    return os.path.normcase(os.path.realpath(str(p)))


def owner_areas():
    areas = [REAL_LOCAL / 'Strehl', REAL_LOCAL / 'strehl', REAL_LOCAL / 'StrehlCaptureReceiver',
             pathlib.Path('D:/StrehlCaptures')]
    lib = REAL_LOCAL / 'Strehl' / 'projects.json'
    try:
        j = json.loads(lib.read_text(encoding='utf-8'))
        for s in _strings(j):
            if (len(s) > 3 and (s[1:3] in (':\\', ':/')) and not s.lower().endswith(('.json', '.tiff', '.tif', '.png',
                                                                                         '.jpg', '.avif'))):
                areas.append(pathlib.Path(s))
    except (OSError, ValueError):
        pass
    return areas


def _strings(v):
    if isinstance(v, dict):
        for x in v.values():
            yield from _strings(x)
    elif isinstance(v, list):
        for x in v:
            yield from _strings(x)
    elif isinstance(v, str):
        yield v


def _inside(child, parent):
    c, p = _norm(child), _norm(parent)
    return c == p or c.startswith(p.rstrip('\\/') + os.sep)


def check(label, path, kind='dir'):
    if path is None or str(path).strip() == '':
        raise Refused('REFUSED: no %s given: a test desktop or render must be given one' % label)
    p = pathlib.Path(path)
    if kind == 'dir' and not p.is_dir():
        raise Refused('REFUSED: the %s %s is not an existing folder' % (label, p))
    if kind == 'file' and not p.is_file():
        raise Refused('REFUSED: the %s %s is not an existing file' % (label, p))
    if not _inside(p, SCRATCH_ROOT):
        raise Refused('REFUSED: the %s %s is not under %s' % (label, p, SCRATCH_ROOT))
    for a in owner_areas():
        if _inside(p, a) or (kind == 'dir' and _inside(a, p)):
            raise Refused('REFUSED: the %s %s overlaps the owner\'s %s' % (label, p, a))
    return pathlib.Path(os.path.realpath(str(p)))


def scratch_local(local):
    """A scratch LOCALAPPDATA for a test desktop: checked, with its cache folder made and seeded with a copy of the
    owner's restoration store and choices (read only from the owner's), so its renders restore as installed. Returns
    (local, cache)."""
    local = check('scratch LOCALAPPDATA', local)
    cache = local / 'strehl' / 'warpmaps'
    cache.mkdir(parents=True, exist_ok=True)
    check('scratch cache', cache)
    for name in ('optical-cutoffs.json', 'optical-restore-choices.json'):
        src = REAL_LOCAL / 'strehl' / 'warpmaps' / name
        dst = cache / name
        if src.is_file() and not dst.exists():
            dst.write_bytes(src.read_bytes())
    return local, cache


def check_exe(path):
    """Night 9: a test desktop's binary: an existing `Strehl.exe` under C:\\strehl-scratch, outside the owner's areas
    and outside the installed folder (`%LOCALAPPDATA%\\Programs\\Strehl`). Refused when missing."""
    if path is None or str(path).strip() == '':
        raise Refused('REFUSED: no --exe given: a test desktop runs from a scratch copy of a package')
    p = check('desktop binary', path, kind='file')
    installed = REAL_LOCAL / 'Programs' / 'Strehl'
    if _inside(p, installed) or p.name.lower() != 'strehl.exe':
        raise Refused('REFUSED: the desktop binary %s is the installed one or not Strehl.exe' % p)
    return p

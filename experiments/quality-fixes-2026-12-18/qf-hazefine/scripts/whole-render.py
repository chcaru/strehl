"""ONE whole render of the black jewel beetle: the best master's recipe with the haze rule from size 1. ONLY ON THE ROOT'S WRITTEN WORD.
    python -B whole-render.py <strehl program> [--check]
Refuses under 38 GB of commit room, looked at before the ticket is taken. The shared driver does the rest: ticket, lock, 27 GB of free memory, stop under 10 GB or after 15 minutes, the capture read only,
a private copy of the placement map, a fresh cache. It keeps the look made beside the master (`--keep-picture`). BENCH_HOME holds stacks.json, which is never committed. --check looks at the room only."""
import os
import pathlib
import sys
import psutil
HERE = pathlib.Path(__file__).resolve()
os.environ.setdefault('BENCH_HOME', 'G:/strehl-work/qf-hazefine/home')
os.environ.setdefault('BENCH_LANE', 'qf-hazefine')
sys.path.insert(0, str(HERE.parents[4] / 'scripts'))
from bench import render      # noqa: E402


def commit_room():
    import ctypes
    import ctypes.wintypes as w

    class Status(ctypes.Structure):
        _fields_ = [('length', w.DWORD), ('load', w.DWORD)] + [(n, ctypes.c_ulonglong) for n in ('phys', 'phys_free', 'commit', 'commit_free', 'virtual', 'virtual_free', 'extended')]
    s = Status(length=ctypes.sizeof(Status))
    assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(s))
    return s.commit_free / 2 ** 30


room = commit_room()
print('commit room %.1f GB, free memory %.1f GB' % (room, psutil.virtual_memory().available / 2 ** 30))
if '--check' in sys.argv:
    sys.exit(0 if room >= 38 else 1)
if room < 38:
    sys.exit('under 38 GB of commit room: not started')
print(render.fold('black-jewel-beetle', recipe=HERE.parents[1] / 'black-jewel-beetle-size-1.recipe.toml', program=sys.argv[1], keep_picture=True))

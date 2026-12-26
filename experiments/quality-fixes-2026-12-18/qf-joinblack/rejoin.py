"""The planes of the green scarab's kept window joined again, one at a time, under the coordinator's written limits (qf-joinblack.md, "The window").
    python -B rejoin.py <program> <off|long|colour> <GB of commit a plane may take> <all|first..last|a,b,c> [decode threads, 4 unless said]
A piece of work holds the card's lock at most 12 minutes; before each plane the quiet flag, 10 GB of available memory and 15 GB of commit room are looked at. The engine joins the plane that first takes a borrowed short exposure before the plane asked for, as a fold meets them. What is there already is not made again.
A plane that passes its limit is stopped. It may run once more, alone, under 9 GB; each such run is written down. One that passes 9 GB ends the job, and so does the sixth plane that would need a second run.
Planes 0 to 122 of round 2 were joined with a limit of 8 GB, 12 GB of room and ten second runs; from 123 on the limit is 8.5 GB with 15 GB of room (the coordinator's words).
`colour` is round 2's form; `long-again` writes beside `long`, to compare the bytes."""
import ctypes
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[3] / 'scripts'))
from bench import render                                                         # noqa: E402

KEPT = pathlib.Path('G:/strehl-work/tb3-window')
WINDOW = pathlib.Path('G:/strehl-work/qf-pitfit/judge/store/scarab')
OUT = pathlib.Path('G:/strehl-work/qf-joinblack/rejoined')
FLAG = pathlib.Path('C:/strehl-scratch/impl/locks/quiet.flag')
PIECE, FREE, ROOM = 12 * 60, 10, 15
LIMIT, MORE, MORE_ROOM, SECONDS = 8.5, 9, 15, 5
THREADS = sys.argv[5] if len(sys.argv) > 5 else '4'


class Memory(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('load', ctypes.c_ulong)] + [(n, ctypes.c_ulonglong) for n in ('all', 'free', 'limit', 'room', 'a', 'b', 'c')]


def memory():
    m = Memory(size=ctypes.sizeof(Memory))
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.free / 2 ** 30, m.room / 2 ** 30


def one(program, arm, q, limit):
    """Plane `q`, by a program of its own; what that took at its peak."""
    stack = json.loads((KEPT / 'stacks.json').read_text('utf-8'))['green-scarab'][0]
    head = json.loads((WINDOW / 'window.json').read_text('utf-8'))
    x, y, w, h = [2 * v for v in head['rect']]
    place = '%d,%d,%d,%d,1' % (y, 2 * head['grid'][0] - x - w, h, w)              # upright
    quiet = ('CACHE_DIR', 'WARPMAP', 'WORKERS')
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env |= {k: v for k, v in head['switches'].items() if not any(q in k for q in quiet)}
    env |= {'STREHL_CACHE_DIR': 'G:/strehl-work/qf-joinblack/cache-scarab', 'STREHL_DECODE_THREADS': THREADS, 'STREHL_READ_AHEAD_MB': '2048'}
    if arm != 'off':
        env['STREHL_HIGHLIGHT_EDGE'] = arm.split('-')[0]
    out = OUT / arm
    said = OUT / ('%s-%03d.log' % (arm, q))
    out.mkdir(parents=True, exist_ok=True)
    command = [program, 'shots', stack, '--at', place, '--map', str(KEPT / 'store/545d2b8bb83cb411c08b82e2/map.txt'), '--planes', str(q),
               '--joined', '--for-window', '--colour-from', str(KEPT / 'store/last-fill.log'), '--out', str(out / 'now')]
    with open(said, 'w') as log:
        run = subprocess.Popen(command, env=env, stdout=log, stderr=log, creationflags=0x4000)
        commit = real = 0
        while run.poll() is None:
            c, r = peak(run)
            commit, real = max(commit, c), max(real, r)
            if commit > limit:
                run.kill()
                run.wait()
                return None, commit
            time.sleep(.1)
    assert run.returncode == 0, said.read_text('utf-8', 'replace').replace(stack, '<scarab>')[-800:]
    os.replace(out / 'now' / ('joined-%d.f32' % q), out / ('joined-%d.f32' % q))
    return commit, real


class Counters(ctypes.Structure):
    _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('peak_real', 'real', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]


def peak(run):
    c = Counters(size=ctypes.sizeof(Counters))
    ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(int(run._handle)), ctypes.byref(c), c.size)
    return c.peak_commit / 2 ** 30, c.peak_real / 2 ** 30


if __name__ == '__main__':
    program, arm, limit, which = sys.argv[1], sys.argv[2], float(sys.argv[3]), sys.argv[4]
    asked = range(182) if which == 'all' else range(int(which.split('..')[0]), int(which.split('..')[1]) + 1) if '..' in which else map(int, which.split(','))
    todo = [q for q in asked if not (OUT / arm / ('joined-%d.f32' % q)).exists()]
    assert limit <= LIMIT, 'over 8.5 GB only by the rule of the second run'
    told = OUT / ('%s.txt' % arm)
    first = {}                                                                    # planes stopped once and not yet joined: what they had then
    for line in told.read_text().splitlines() if told.exists() else ():
        if ' stopped at commit ' in line and float(line.split()[4]) >= limit:
            first[int(line.split()[0])] = float(line.split()[4])
    seconds = len(first)
    first = {q: p for q, p in first.items() if q in todo}

    def write(line):
        with open(told, 'a') as f:
            f.write(line + '\n')
        print(line, flush=True)

    while todo:
        q = todo[0]
        need = MORE_ROOM if q in first else ROOM
        while FLAG.exists() or memory()[0] < FREE or memory()[1] < need:
            time.sleep(10)
        with render.held('rejoin-%s' % arm, need):
            start = time.monotonic()
            while todo and time.monotonic() - start < PIECE - 60 and not FLAG.exists():
                q = todo[0]
                again = q in first
                free, room = memory()
                if free < FREE or room < (MORE_ROOM if again else ROOM):
                    break                                                         # the lock goes back while it waits
                commit, real = one(program, arm, q, MORE if again else limit)
                if commit is None:
                    write('%d stopped at commit %.2f GB; before it %.1f GB free, %.1f GB of room%s' % (q, real, free, room, ', the second run' if again else ''))
                    if again:
                        sys.exit('STOPPED: plane %d passed %g GB on its second run; nothing after it was begun' % (q, MORE))
                    seconds += 1
                    if seconds > SECONDS:
                        sys.exit('STOPPED: plane %d would be the %dth to need a second run; nothing after it was begun' % (q, seconds))
                    first[q] = real
                    break
                todo.pop(0)
                sha = hashlib.sha256((OUT / arm / ('joined-%d.f32' % q)).read_bytes()).hexdigest()
                write('%d commit %.2f GB real %.2f GB sha256 %s; before it %.1f GB free, %.1f GB of room%s' % (
                    q, commit, real, sha, free, room, '; SECOND RUN, the first passed %.2f GB' % first[q] if again else ''))

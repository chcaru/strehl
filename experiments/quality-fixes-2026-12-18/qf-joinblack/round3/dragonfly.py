"""The planes of the dragonfly's kept window joined again with `colour`, one at a time, under the coordinator's written limits, packed into a window as they come.
    python -B dragonfly.py off <program> <plane> ...      joined with the switch unset: must be the kept window's own bytes, by their hashes
    python -B dragonfly.py join <program>                 all planes with `colour`; goes on where it stopped
    python -B dragonfly.py make                           writes the window's list
Two decode threads. A plane is stopped at 8.5 GB of commit and may run once more alone under 9 GB; past 9 GB, or at the sixth plane past 8.5 GB, the chain ends. Before every plane 15 GB of commit room and 10 GB of available memory, else it waits, without the card's lock.
The colours are laid by the exact shifts that the log of a whole render of the same placing and switches names."""
import hashlib
import json
import os
import pathlib
import subprocess
import sys
import time

import numpy as np

HERE = pathlib.Path(__file__).resolve()
sys.argv, args = [sys.argv[0], 'x', 'x', '0', 'x'], sys.argv[1:]
sys.path.insert(0, str(HERE.parents[1]))
from rejoin import FLAG, FREE, MORE, PIECE, ROOM, memory, peak, render            # noqa: E402

KEPT = pathlib.Path('G:/strehl-work/tb3-window')
WINDOW = KEPT / 'store3/dragonfly'
LOG = 'G:/strehl-work/qf-glintring/out/unset-dfly/render.log'
MADE = pathlib.Path('G:/strehl-work/qf-joinblack/judge/store/dragonfly-colour')
TOLD = pathlib.Path('G:/strehl-work/qf-joinblack/rejoined/dragonfly.txt')
LIST = MADE / 'blocks.jsonl'
LIMIT = 8.5
head = json.loads((WINDOW / 'window.json').read_bytes())
_, _, W, H = head['rect']
N = W * H
sha = lambda b: hashlib.sha256(b).hexdigest()


def pack(v):
    """As the engine packs a plane (window.rs `pack`)."""
    whole = np.clip(np.trunc(v), 0, 65535).astype('<u2')
    odd = np.flatnonzero(whole.astype('<f4').view('<u4') != v.view('<u4')).astype('<u4')
    if len(odd) * 4 > N:
        return N + 1, v.astype('<f4').tobytes()
    return len(odd), whole.tobytes() + odd.tobytes() + v[odd].astype('<f4').tobytes()


def one(program, q, limit, *more):
    stack = json.loads((KEPT / 'stacks.json').read_text('utf-8'))['dragonfly'][0]
    x, y, w, h = [2 * v for v in head['rect']]
    place = '%d,%d,%d,%d,1' % (y, 2 * head['grid'][0] - x - w, h, w)              # upright
    quiet = ('CACHE_DIR', 'WARPMAP', 'WORKERS', 'REPORT')
    env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
    env |= {k: v for k, v in head['switches'].items() if not any(s in k for s in quiet)}
    env |= {'STREHL_CACHE_DIR': 'G:/strehl-work/qf-joinblack/cache-dragonfly', 'STREHL_DECODE_THREADS': '2', 'STREHL_READ_AHEAD_MB': '2048'} | dict(m.split('=', 1) for m in more)
    now, said = MADE.parents[2] / 'rejoined/dfly-now', TOLD.with_name('dragonfly-%03d.log' % q)
    command = [program, 'shots', stack, '--at', place, '--map', str(WINDOW / 'map.txt'), '--planes', str(q), '--joined', '--for-window', '--colour-from', LOG, '--out', str(now)]
    with open(said, 'w') as log:
        run = subprocess.Popen(command, env=env, stdout=log, stderr=log, creationflags=0x4000)
        commit = real = 0
        while run.poll() is None:
            c, r = peak(run)
            commit, real = max(commit, c), max(real, r)
            if commit > limit:
                run.kill()                                                        # this program only
                run.wait()
                return None, commit, None
            time.sleep(.1)
    text = said.read_text('utf-8', 'replace').replace(stack, '<dragonfly>').replace(stack.replace('\\', '/'), '<dragonfly>')
    said.write_text(text, 'utf-8')
    assert run.returncode == 0, text[-1500:]
    f = now / ('joined-%d.f32' % q)
    v = np.fromfile(f, '<f4').reshape(13, N)
    f.unlink()
    return commit, real, v


def write(line):
    with open(TOLD, 'a') as f:
        f.write(line + '\n')
    print(line, flush=True)


def wait():
    while FLAG.exists() or memory()[0] < FREE or memory()[1] < ROOM:
        time.sleep(10)


def join(program):
    MADE.mkdir(parents=True, exist_ok=True)
    done = {b['plane'] for b in map(json.loads, LIST.read_text().splitlines())} if LIST.exists() else set()
    old = TOLD.read_text().splitlines() if TOLD.exists() else []
    first = {int(t.split()[0]): float(t.split()[4]) for t in old if ' stopped at commit ' in t}
    todo, seconds = [f['plane'] for f in head['frames'] if f['plane'] not in done], len(first)
    while todo:
        wait()
        with render.held('dragonfly-join', ROOM), open(MADE / 'planes.bin', 'ab') as out, open(LIST, 'a') as listed:
            start = time.monotonic()
            while todo and time.monotonic() - start < PIECE - 60 and not FLAG.exists():
                q, (free, room) = todo[0], memory()
                if free < FREE or room < ROOM:
                    break                                                         # the lock goes back while it waits
                again = q in first
                commit, real, v = one(program, q, MORE if again else LIMIT, 'STREHL_HIGHLIGHT_EDGE=colour')
                if commit is None:
                    write('%d stopped at commit %.2f GB; before it %.1f GB free, %.1f GB of room%s' % (q, real, free, room, ', the second run' if again else ''))
                    if again:
                        sys.exit('STOPPED: plane %d passed %g GB on its second run; nothing after it was begun' % (q, MORE))
                    seconds += 1
                    if seconds > 5:
                        sys.exit('STOPPED: plane %d is the %dth past %g GB; nothing after it was begun' % (q, seconds, LIMIT))
                    first[q] = real
                    continue
                blocks = []
                for block in v:
                    n, b = pack(block)
                    blocks.append([out.tell(), n, sha(b)])
                    out.write(b)
                out.flush()
                listed.write(json.dumps({'plane': q, 'blocks': blocks}) + '\n')
                listed.flush()
                todo.pop(0)
                write('%d commit %.2f GB real %.2f GB; before it %.1f GB free, %.1f GB of room%s' % (q, commit, real, free, room, '; SECOND RUN, the first passed %.2f GB' % first[q] if again else ''))


def make():
    new = {b['plane']: b['blocks'] for b in map(json.loads, LIST.read_text().splitlines())}
    frames = [f | {'blocks': new[f['plane']]} for f in head['frames']]
    same = [[a[2] == b[2] for a, b in zip(f['blocks'], new[f['plane']])] for f in head['frames']]
    print(len(frames), 'planes;', sum(map(all, same)), 'unchanged;', sum(s[12] for s in same), 'with the same variance')
    out = head | {'frames': frames, 'switches': head['switches'] | {'STREHL_HIGHLIGHT_EDGE': 'colour'}}
    out['key'] = sha((head['key'] + ' planes joined again, STREHL_HIGHLIGHT_EDGE=colour').encode())
    (MADE / 'whole.f32').write_bytes((WINDOW / 'whole.f32').read_bytes())
    text = json.dumps(out).encode()
    (MADE / 'window.json').write_bytes(text)
    (MADE / 'window.sha256').write_text(sha(text))
    print('made', (MADE / 'planes.bin').stat().st_size / 1e9, 'GB')


if args[0] == 'off':
    wait()
    with render.held('dragonfly-off', ROOM):
        for q in map(int, args[2:]):
            free, room = memory()
            assert free >= FREE and room >= ROOM, 'too little memory'
            commit, real, v = one(args[1], q, LIMIT)
            own = next(f for f in head['frames'] if f['plane'] == q)['blocks']
            write('off: plane %d %s, commit %.2f GB real %.2f GB; before it %.1f GB free, %.1f GB of room' % (q, 'STOPPED' if v is None else '%d of 13 blocks the kept window\'s own' % sum((n, sha(b)) == (o[1], o[2]) for (n, b), o in zip(map(pack, v), own)), commit or 0, real, free, room))
else:
    join(args[1]) if args[0] == 'join' else make()

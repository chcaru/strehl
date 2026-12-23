"""Runs one or more heavy commands under the render lock, below normal priority, with a memory watchdog.

    python locked.py <tag> <GB needed to start> <command> [arguments ...]
    python locked.py <tag> <GB needed to start> @<batch file>       one command a line, all in one hold

A ticket `<UTC time>-qf-darkskin.txt` waits in locks/queue until it is the oldest and there is no gpu.lock and no quiet.flag.
The command runs with every STREHL_ variable of the caller removed, a scratch LOCALAPPDATA and a scratch cache, and is stopped
(its own process tree only) when less than 10 GB of memory is available. From ../qf-sternocera's render.py.
"""
import os
import pathlib
import shlex
import subprocess
import sys
import time

import psutil

S = pathlib.Path('C:/strehl-scratch/impl/qf-darkskin')
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
MEM = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def note(line):
    with open(S / 'ledger.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))
    print(time.strftime('%H:%M:%S'), line, flush=True)


def acquire(tag, need):
    ticket = QUEUE / ('%s-qf-darkskin-%d.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), os.getpid()))
    ticket.write_text('qf-darkskin %s\n' % tag)
    try:
        while True:
            names = sorted(t.name for t in QUEUE.iterdir())
            if names and names[0] == ticket.name and not QUIET.exists() and not LOCK.exists():
                try:
                    LOCK.mkdir()
                    break
                except FileExistsError:
                    pass
            time.sleep(5)
        (LOCK / 'owner.txt').write_text('qf-darkskin %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        t0 = time.time()
        while free_gb() < need or QUIET.exists():
            if time.time() - t0 > 900:
                raise SystemExit('gave the lock back: %.1f GB available, %.0f needed' % (free_gb(), need))
            time.sleep(10)
    except BaseException:
        release(ticket)
        raise
    return ticket


def release(ticket):
    if LOCK.exists() and (LOCK / 'owner.txt').exists() and (LOCK / 'owner.txt').read_text().startswith('qf-darkskin'):
        (LOCK / 'owner.txt').unlink()
        LOCK.rmdir()
    ticket.unlink(missing_ok=True)


def run(cmd, log):
    cmd = list(cmd)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    (S / 'local').mkdir(exist_ok=True)
    (S / 'cache').mkdir(exist_ok=True)
    while '=' in cmd[0]:                # NAME=value before the program, as in a shell
        k, v = cmd.pop(0).split('=', 1)
        env[k] = v
    env.update(MEM, LOCALAPPDATA=str(S / 'local'), STREHL_CACHE_DIR=str(S / 'cache'), PYTHONDONTWRITEBYTECODE='1')
    with open(log, 'a', encoding='utf-8') as f:
        f.write('\ncmd: %s\n' % ' '.join(cmd))
        f.flush()
        p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
        ps, low, stopped = psutil.Process(p.pid), free_gb(), ''
        while p.poll() is None:
            g = free_gb()
            low = min(low, g)
            if g < 10:
                stopped = 'STOPPED: %.1f GB available' % g
                for q in ([ps] + ps.children(recursive=True))[::-1]:
                    try:
                        q.kill()
                    except psutil.Error:
                        pass
                break
            time.sleep(.5)
        p.wait()
    return p.returncode, stopped, low


def main():
    tag, need, rest = sys.argv[1], float(sys.argv[2]), sys.argv[3:]
    if rest[0].startswith('@'):
        cmds = [shlex.split(x) for x in open(rest[0][1:], encoding='utf-8') if x.strip() and not x.startswith('#')]
    else:
        cmds = [rest]
    (S / 'log').mkdir(parents=True, exist_ok=True)
    t = acquire(tag, need)
    try:
        for c in cmds:
            t0 = time.time()
            rc, stopped, low = run(c, S / 'log' / (tag + '.log'))
            note('%s exit %d %s %.0f s lowest-available-gb %.1f | %s' % (tag, rc, stopped, time.time() - t0, low, ' '.join(c)[:200]))
            if rc or stopped:
                sys.exit(1)
    finally:
        release(t)


if __name__ == '__main__':
    main()

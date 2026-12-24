"""Each promise of scripts/bench/render.py against an input that breaks it. Uses its own lock folder and no engine.

    python -B driver-check.py <scratch folder>
"""
import json
import os
import pathlib
import shutil
import signal
import subprocess
import sys
import time

import psutil

DRIVER = pathlib.Path(__file__).resolve().parents[3] / 'scripts/bench/render.py'
S = pathlib.Path(sys.argv[1]).resolve() / 'driver-check'
shutil.rmtree(S, ignore_errors=True)
(S / 'locks/queue').mkdir(parents=True)
(S / 'home').mkdir()
LOCK, QUEUE, MEMORY = S / 'locks/gpu.lock', S / 'locks/queue', S / 'memory.txt'
MEMORY.write_text('20')
ENV = os.environ | {'BENCH_HOME': str(S / 'home'), 'BENCH_LANE': 'check', 'BENCH_LOCKS': str(S / 'locks'),
                    'BENCH_MEMORY_TEST': str(MEMORY)}
SLEEP = [sys.executable, '-c', 'import time; time.sleep(%s)']
failed = []


def say(what, good, seen=''):
    print('%s  %s  %s' % ('PASS' if good else 'FAIL', what, seen), flush=True)
    if not good:
        failed.append(what)


def start(name, seconds, need=1):
    return subprocess.Popen([sys.executable, '-B', str(DRIVER), 'run', name, str(need), '--', SLEEP[0], SLEEP[1],
                             SLEEP[2] % seconds], env=ENV, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)


def until(true, seconds=20):
    end = time.time() + seconds
    while time.time() < end:
        if true():
            return True
        time.sleep(.1)
    return False


def free():
    return not LOCK.exists() and not list(QUEUE.iterdir())


def owner():
    try:
        return (LOCK / 'owner.txt').read_text()
    except OSError:
        return ''


def refused(*words):
    r = subprocess.run([sys.executable, '-B', str(DRIVER), *map(str, words)], env=ENV, capture_output=True, text=True)
    return r.returncode != 0 and 'REFUSED' in r.stderr, r.stderr.strip().splitlines()[-1][:150] if r.stderr else ''


# Places
stack = S / 'capture'
stack.mkdir()
(stack / 'frame-1.ARW').write_bytes(b'x')
(S / 'home/stacks.json').write_text(json.dumps({'stacks': {'one': {'path': str(stack)}}, 'closed': [str(S / 'shut')]}))
(S / 'shut').mkdir()
(S / 'shut/frame-1.ARW').write_bytes(b'x')
program = ['--program', sys.executable]
say('an output inside a capture folder is refused', *refused('fold', 'one', *program, '--out', stack / 'deep/er'))
say('an output in the owner\'s library is refused',
    *refused('fold', 'one', *program, '--out', pathlib.Path.home() / 'Pictures/Strehl/x'))
say('a closed place is refused', *refused('fold', S / 'shut', *program))
say('an unknown stack is refused', *refused('fold', 'nobody', *program))

# A render ended by hand, and by force
for how in ('Ctrl+Break', 'by force'):
    p = start('stop', 60)
    until(lambda: 'check stop' in owner())
    until(lambda: len(psutil.Process(p.pid).children()) >= 2)
    children = [c for c in psutil.Process(p.pid).children() if '_watch' not in c.cmdline()]
    if how == 'by force':
        p.kill()
    else:
        p.send_signal(signal.CTRL_BREAK_EVENT)
    p.wait()
    say('stopped %s: lock and ticket given back, its program ended' % how,
        until(free) and until(lambda: not any(c.is_running() for c in children)), '%d program(s)' % len(children))

# Memory
p = start('memory', 60)
until(lambda: owner())
time.sleep(1)
MEMORY.write_text('9.5')
text = p.communicate(timeout=30)[0]
say('memory under the line stops the job in order', p.returncode == 1 and free() and 'stopped: 9.5 GB' in text,
    text.strip().splitlines()[-1])
p = start('need', 1, need=15)
time.sleep(6)
waited = not LOCK.exists()
MEMORY.write_text('20')
say('a job waits for its memory', waited and p.wait(timeout=30) == 0 and free())

# Two at once, a dead ticket, the quiet flag
(QUEUE / '20000101T000000Z-gone-999999999.txt').write_text('gone')
runs, seen = [start('a', 3), start('b', 3)], []
while any(r.poll() is None for r in runs):
    if (now := owner()[:9]) and now not in seen:
        seen.append(now)
    time.sleep(.05)
say('two calls at once take turns, past a ticket whose program is gone',
    sorted(seen) == ['check a p', 'check b p'] and all(r.returncode == 0 for r in runs), seen)
(QUEUE / '20000101T000000Z-gone-999999999.txt').unlink()
(S / 'locks/quiet.flag').write_text('')
p = start('quiet', 1)
time.sleep(5)
still = free()
(S / 'locks/quiet.flag').unlink()
say('under the quiet flag nothing starts, and no ticket waits', still and p.wait(timeout=30) == 0 and free())

shutil.rmtree(S, ignore_errors=True)
sys.exit(bool(failed))

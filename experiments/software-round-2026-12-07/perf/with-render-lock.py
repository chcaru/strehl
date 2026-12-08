"""Run one command while holding render.lock (the root's rule of 2026-12-07 19:20).

  python with-render-lock.py <log> -- <command ...>

Waits (polling every 45 s) while host-quiet.lock or render.lock is held, takes render.lock
atomically with the lane and time, runs the command with stdout and stderr to <log>, deletes
the lock, and exits with the command's exit code.
"""
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
QUIET, RENDER = LOCKS / 'host-quiet.lock', LOCKS / 'render.lock'

log, rest = sys.argv[1], sys.argv[sys.argv.index('--') + 1:]
while True:
    if QUIET.exists():
        print('waiting: host-quiet.lock held by', QUIET.read_text(errors='replace').strip(), flush=True)
        time.sleep(45)
        continue
    try:
        fd = os.open(str(RENDER), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        print('waiting: render.lock held by', RENDER.read_text(errors='replace').strip(), flush=True)
        time.sleep(45)
        continue
    os.write(fd, ('perf %s\n' % time.strftime('%Y-%m-%d %H:%M:%S')).encode())
    os.close(fd)
    break
print('render.lock taken', time.strftime('%H:%M:%S'), flush=True)
try:
    with open(log, 'w', encoding='utf-8') as f:
        code = subprocess.run(rest, stdout=f, stderr=subprocess.STDOUT).returncode
finally:
    RENDER.unlink(missing_ok=True)
    print('render.lock released', time.strftime('%H:%M:%S'), flush=True)
print('exit', code, flush=True)
sys.exit(code)

"""Run one command while holding render.lock (placement lane), as render.py takes it.

  python lockrun.py <tag> <command> [args...]

Waits while host-quiet.lock or render.lock exists; creates render.lock with O_EXCL; releases it when the
command ends, however it ends; exits with the command's code.
"""
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
tag, cmd = sys.argv[1], sys.argv[2:]
while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(30)
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'placement {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
    os.close(fd)
    if QUIET.exists():
        RENDER_LOCK.unlink(missing_ok=True)
        continue
    break
try:
    rc = subprocess.call(cmd)
finally:
    RENDER_LOCK.unlink(missing_ok=True)
print('lockrun', tag, 'exit', rc, flush=True)
sys.exit(rc)

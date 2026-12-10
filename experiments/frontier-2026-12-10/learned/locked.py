"""Run GPU commands of this lane one at a time while holding the shared render lock, exactly as an engine
render does (the card is shared: on 2026-12-10 at 04:04 unlocked GPU jobs of this lane ran beside another
lane's render, the card filled to 30 of 32.6 GB, and that render died with "Parent device is lost").

  python locked.py <label> -- <command> [args...] [-- <command> ...]

Waits while C:/strehl-scratch/sw/locks/host-quiet.lock or render.lock exists (polling every 30 s), creates
render.lock exclusively, runs the commands in order (stopping at the first failure), deletes the lock.
"""
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER = LOCKS / 'render.lock'
QUIET = LOCKS / 'host-quiet.lock'

label = sys.argv[1]
cmds, cur = [], []
for a in sys.argv[3:]:
    if a == '--':
        cmds.append(cur)
        cur = []
    else:
        cur.append(a)
cmds.append(cur)
t0 = time.time()
while True:
    if QUIET.exists() or RENDER.exists():
        time.sleep(30)
        continue
    try:
        fd = os.open(str(RENDER), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        time.sleep(30)
        continue
    os.write(fd, ('frontier-learned %s %s\n' % (label, time.strftime('%Y-%m-%d %H:%M:%S'))).encode())
    os.close(fd)
    if QUIET.exists():
        RENDER.unlink(missing_ok=True)
        time.sleep(30)
        continue
    break
print('lock taken after %.0f s' % (time.time() - t0), flush=True)
rc = 0
try:
    for c in cmds:
        t1 = time.time()
        rc = subprocess.run(c).returncode
        print('%s -> exit %d in %.0f s' % (' '.join(c[:3]), rc, time.time() - t1), flush=True)
        if rc:
            break
finally:
    RENDER.unlink(missing_ok=True)
    print('lock released', flush=True)
sys.exit(rc)

"""Lane p2-hits: several render.py arms (then their developed exports) under one hold of the lanes' GPU lock.

    python -I batch.py <arms file>

Each line of the arms file: `<arm> <cli exe> <capture> [KEY=VALUE ...]`. Waits while quiet.flag exists, then
takes C:/strehl-scratch/impl/locks/gpu.lock (mkdir, owner.txt = p2-hits, polled every 30 s) and removes it when
the batch ends, also on failure. Stops before the next arm if quiet.flag appears. The exports are made after,
by develop.py (no GPU). The lock is taken only with 35 GB of memory free.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUIET = LOCKS / 'gpu.lock', LOCKS / 'quiet.flag'
HERE = pathlib.Path(__file__).resolve().parent
arms = [line.split() for line in pathlib.Path(sys.argv[1]).read_text().splitlines()
        if line.strip() and not line.startswith('#')]


def free_gb():
    """Free physical memory, GB (PowerShell's reading of the OS counter)."""
    out = subprocess.run(['powershell', '-NoProfile', '-c',
                          '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],
                         capture_output=True, text=True).stdout.strip()
    return int(out) / 2 ** 20 if out.isdigit() else 0.0


while True:
    # Neither take the lock while the machine is held quiet nor hold it idle waiting for memory.
    while QUIET.exists() or free_gb() < 30.0:
        time.sleep(60)
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        time.sleep(30)
try:
    (LOCK / 'owner.txt').write_text('p2-hits batch %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    env = dict(os.environ, P2_LOCK_HELD='1')
    for a in arms:
        if QUIET.exists():
            print('quiet.flag appeared: stopping before %s' % a[0], flush=True)
            break
        rc = subprocess.run([sys.executable, '-I', str(HERE / 'render.py'), *a], env=env).returncode
        print('%s exit %d %s' % (a[0], rc, time.strftime('%H:%M:%S')), flush=True)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
print('done', flush=True)

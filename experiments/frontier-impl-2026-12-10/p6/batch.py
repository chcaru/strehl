"""Run several render.py arms under one hold of the lanes' GPU lock (mkdir, owner.txt = p6, polled every 30 s).

    python -I batch.py <arms file>

Each line of the arms file: `<arm> <cli exe> <capture> [KEY=VALUE ...]`. The lock is removed when the batch ends,
also on failure.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCK = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock')
HERE = pathlib.Path(__file__).resolve().parent
arms = [line.split() for line in pathlib.Path(sys.argv[1]).read_text().splitlines() if line.strip() and not line.startswith('#')]
while True:
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        time.sleep(30)
try:
    (LOCK / 'owner.txt').write_text('p6 batch %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    env = dict(os.environ, P6_LOCK_HELD='1')
    for a in arms:
        rc = subprocess.run([sys.executable, '-I', str(HERE / 'render.py'), *a], env=env).returncode
        print('%s exit %d' % (a[0], rc), flush=True)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
print('done', flush=True)

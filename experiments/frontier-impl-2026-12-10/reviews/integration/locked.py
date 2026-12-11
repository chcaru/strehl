"""Run one command under the GPU lock (queue ticket rr-integ); write its output to a log; exit with its code.

    python -I locked.py <log> <cwd> <command...>
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
log, cwd, cmd = sys.argv[1], sys.argv[2], sys.argv[3:]
ticket = QUEUE / ('%s-rr-integ.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('rr-integ tests\n')
try:
    while True:
        now = time.time()
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
finally:
    ticket.unlink(missing_ok=True)
try:
    (LOCK / 'owner.txt').write_text('rr-integ tests %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    with open(log, 'w', encoding='utf-8', errors='replace') as f:
        rc = subprocess.run(cmd, cwd=cwd, stdout=f, stderr=subprocess.STDOUT).returncode
        f.write('\nexit %d\n' % rc)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
print('exit', rc)
sys.exit(rc)

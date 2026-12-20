"""Candidate 22: the device test phases under the GPU lock, in queue order (a ticket; older tickets go first).

    python -I devlock22.py [--under-flag] <phase> ...   (phases of checks22.sh: gpu-device gpu-faults cli-device)

--under-flag: the root's word of 2026-12-20 (the device tests may run under its quiet flag while the lock is free);
then the queue and the flag are not waited for, only the lock.
"""
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
BASH = r'C:\PROGRA~1\Git\bin\bash.exe'
SCRIPT = '/c/strehl-scratch/impl/integration/c22/scripts/checks22.sh'

UNDER = '--under-flag' in sys.argv
PHASES = [a for a in sys.argv[1:] if a != '--under-flag']
QUEUE.mkdir(parents=True, exist_ok=True)
name = '%s-integration-c22-device.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
ticket = QUEUE / name
ticket.write_text('integration c22 device tests\n')
try:
    while True:
        older = [t for t in QUEUE.glob('*.txt') if t.name < name]
        if UNDER or (not older and not QUIET.exists()):
            try:
                LOCK.mkdir()
                (LOCK / 'owner.txt').write_text('integration c22 device tests %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
                break
            except FileExistsError:
                pass
        time.sleep(15)
finally:
    ticket.unlink(missing_ok=True)
print('lock taken %s' % time.strftime('%H:%M:%S'), flush=True)
try:
    env = dict(os.environ, C22_UNDER_FLAG='1') if UNDER else None
    rc = subprocess.run([BASH, SCRIPT, '/c/strehl-scratch/impl/wt/integration', 'device', *PHASES], env=env).returncode
finally:
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
    print('lock released %s' % time.strftime('%H:%M:%S'), flush=True)
sys.exit(rc)

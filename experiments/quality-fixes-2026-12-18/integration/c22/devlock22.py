"""Candidate 22: the device test phases under the GPU lock, in queue order (a ticket; older tickets go first).

    python -I devlock22.py <phase> ...      (phases of checks22.sh, for example gpu-device gpu-faults cli-device)
"""
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path(r'C:\strehl-scratch\impl\locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
BASH = r'C:\PROGRA~1\Git\bin\bash.exe'
SCRIPT = '/c/strehl-scratch/impl/integration/c22/scripts/checks22.sh'

QUEUE.mkdir(parents=True, exist_ok=True)
name = '%s-integration-c22-device.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime())
ticket = QUEUE / name
ticket.write_text('integration c22 device tests\n')
try:
    while True:
        older = [t for t in QUEUE.glob('*.txt') if t.name < name]
        if not older and not QUIET.exists():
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
    rc = subprocess.run([BASH, SCRIPT, '/c/strehl-scratch/impl/wt/integration', 'checks', *sys.argv[1:]]).returncode
finally:
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
    print('lock released %s' % time.strftime('%H:%M:%S'), flush=True)
sys.exit(rc)

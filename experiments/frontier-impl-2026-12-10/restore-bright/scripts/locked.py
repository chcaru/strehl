"""Lane restore-bright: run one command under the GPU lock (ticket in the queue, as render.py).

  python -I locked.py <label> <command> [args...]
"""
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
label = sys.argv[1]
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-restore-bright.txt')
ticket.write_text('restore-bright %s\n' % label)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


held = False
rc = -1
try:
    while True:
        if not older_waiting():
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('restore-bright %s %s\n' % (label, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    rc = subprocess.call(sys.argv[2:])
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
print('locked', label, 'exit', rc)
sys.exit(rc)

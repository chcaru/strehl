"""Lane restore-gear: run one command under the shared GPU lock, at below-normal priority.

  python locked.py <tag> <log file> <command> [args ...]

Takes C:/strehl-scratch/impl/locks/gpu.lock as render.py does (a queue ticket, oldest first; waits while
quiet.flag exists), writes owner.txt with the lane's name, runs the command with its output to the log, and
releases the lock. Exits with the command's exit code.
"""
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'

tag, logfile, cmd = sys.argv[1], sys.argv[2], sys.argv[3:]
held = False
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-rg.txt')
ticket.write_text('restore-gear %s\n' % tag)
rc = -1


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


try:
    while True:
        if not older_waiting() and not QUIET.exists():
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('restore-gear %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(logfile, 'w', encoding='utf-8', errors='replace') as log:
        log.write('start %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        log.flush()
        p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        rc = p.wait()
        log.write('\nexit %d\n' % rc)
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
print(tag, 'exit', rc, flush=True)
sys.exit(rc)

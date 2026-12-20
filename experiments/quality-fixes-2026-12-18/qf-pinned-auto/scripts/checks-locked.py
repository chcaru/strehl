"""qf-pinned-auto: run scripts/tests.sh <out dir> holding the GPU lock (strehl-gpu's tests use the device), under
the same queue as the renders. Tests are not a render: they wait for wow = 0 and 12 GB available, not for the owner
to be away (the rules sheet). The test binaries are built before, without the lock (tests-nolock-build.sh).

    python -I checks-locked.py <out dir>
"""
import subprocess
import sys
import time

sys.path.insert(0, r'C:\strehl-scratch\impl\qf-pinned-auto\scripts')
import run  # noqa: E402


def acquire():
    run.QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = run.QUEUE / ('%s-qf-pinned-auto.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('qf-pinned-auto checks\n')
    waited = 0
    while True:
        names = sorted(t.name for t in run.QUEUE.iterdir())
        _, w = run.idle()
        if (names and names[0] == ticket.name and not run.QUIET.exists() and not run.LOCK.exists() and w == 0
                and run.free_gb() >= 12.0):
            try:
                run.LOCK.mkdir()
                break
            except FileExistsError:
                pass
        if waited % 600 == 0:
            run.note('checks waiting: oldest %s lock %s quiet %s wow %d' % (
                names[0] if names else None, run.LOCK.exists(), run.QUIET.exists(), w))
        time.sleep(20)
        waited += 20
    (run.LOCK / 'owner.txt').write_text('qf-pinned-auto checks %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    return ticket


out = sys.argv[1]
ticket = acquire()
rc = 1
try:
    run.note('checks start (%s)' % out)
    rc = subprocess.run([r'C:\Program Files\Git\usr\bin\bash.exe',
                         '/c/strehl-scratch/impl/qf-pinned-auto/scripts/tests.sh', out]).returncode
    run.note('checks exit %d' % rc)
finally:
    run.release(ticket)
sys.exit(rc)

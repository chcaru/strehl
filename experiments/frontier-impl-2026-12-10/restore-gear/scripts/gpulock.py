"""Lane restore-gear: take or release the shared GPU lock around work this script does not start itself (a test
desktop's render).

  python gpulock.py take <tag>     queue a ticket, wait (oldest first; while quiet.flag exists) and hold the lock
  python gpulock.py release <tag>  release the lock if its owner.txt names this lane and tag

As render.py: C:/strehl-scratch/impl/locks/gpu.lock (a directory) with owner.txt naming the lane.
"""
import pathlib
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'

op, tag = sys.argv[1], sys.argv[2]
owner = 'restore-gear %s' % tag
if op == 'take':
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-rg.txt')
    ticket.write_text(owner + '\n')
    try:
        while True:
            now = time.time()
            older = False
            for t in QUEUE.iterdir():
                try:
                    if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                        older = True
                except FileNotFoundError:
                    pass
            if not older and not QUIET.exists():
                try:
                    LOCK.mkdir()
                    break
                except FileExistsError:
                    pass
            time.sleep(15)
        (LOCK / 'owner.txt').write_text('%s %s\n' % (owner, time.strftime('%Y-%m-%d %H:%M:%S')))
        print('held', owner, flush=True)
    finally:
        ticket.unlink(missing_ok=True)
elif op == 'release':
    o = LOCK / 'owner.txt'
    if o.exists() and o.read_text().startswith(owner + ' '):
        o.unlink()
        LOCK.rmdir()
        print('released', owner)
    else:
        print('not ours; left', o.read_text() if o.exists() else '(no lock)')
        sys.exit(1)

"""Runs one command under the GPU lock (README contract 8, with c8b's queue ticket) and releases it, also on failure.

    python -I gpu_run.py <label> <command...>
"""
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
queue = LOCKS / 'queue'
queue.mkdir(parents=True, exist_ok=True)
ticket = queue / ('%s-camera-safe.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('camera-safe %s\n' % sys.argv[1])
try:
    while True:
        now = time.time()
        older = [t for t in queue.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if not older:
            try:
                (LOCKS / 'gpu.lock').mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
finally:
    ticket.unlink(missing_ok=True)
start = time.time()
print('GPU lock taken %s' % time.strftime('%H:%M:%S'), flush=True)
try:
    (LOCKS / 'gpu.lock' / 'owner.txt').write_text('camera-safe %s %s\n' % (sys.argv[1], time.strftime('%Y-%m-%d %H:%M:%S')))
    code = subprocess.run(sys.argv[2:]).returncode
finally:
    shutil.rmtree(LOCKS / 'gpu.lock', ignore_errors=True)
    print('GPU lock released after %.0f s' % (time.time() - start), flush=True)
sys.exit(code)

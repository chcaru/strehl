"""Offscreen renders of the Capture step for the integration review (adapted from integration/shots.py).

    python -I shots.py <strehl-ui.exe> <out dir> <name>=<fixture>@<WxH> ...

LOCALAPPDATA and --capture-settings in C:/strehl-scratch/impl/rr-integ/ui-scratch. GPU lock via the queue
(ticket rr-integ) for the batch.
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
SCRATCH = pathlib.Path('C:/strehl-scratch/impl/rr-integ/ui-scratch')
REPO = pathlib.Path('C:/strehl-scratch/impl/wt/rr-integ')

exe, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
outdir.mkdir(parents=True, exist_ok=True)
SCRATCH.mkdir(parents=True, exist_ok=True)
(SCRATCH / 'local').mkdir(exist_ok=True)
env = dict(os.environ)
env['LOCALAPPDATA'] = str(SCRATCH / 'local')

ticket = QUEUE / ('%s-rr-integ.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('rr-integ shots\n')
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
rcs = []
try:
    (LOCK / 'owner.txt').write_text('rr-integ shots %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    for spec in sys.argv[3:]:
        name, rest = spec.split('=', 1)
        fixture, size = rest.split('@')
        settings = SCRATCH / ('capture-%s.json' % name)
        cmd = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, 'screenshot',
               '--capture', '--route', 'capture', '--capture-fixture', fixture,
               '--capture-settings', str(settings), '--size', size, '--png', str(outdir / ('%s.png' % name))]
        rc = subprocess.run(cmd, env=env).returncode
        rcs.append(rc)
        print(name, fixture, size, 'exit', rc, flush=True)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
sys.exit(max(rcs) if rcs else 1)

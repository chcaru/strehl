"""Offscreen renders of the Capture step with every lane's additions present (holds of lane c8b).

    python -I shots.py <strehl-ui.exe> <out dir> <name>=<fixture>@<WxH> ...

Holds the GPU lock (queue protocol of briefs/c8b.md) for the whole batch only (a few seconds a render).
LOCALAPPDATA and --capture-settings point into C:/strehl-scratch/impl/c8b/ui-scratch, so nothing is
written under the owner's %LOCALAPPDATA%/Strehl.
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
SCRATCH = pathlib.Path('C:/strehl-scratch/impl/c8b/ui-scratch')
REPO = pathlib.Path('C:/strehl-scratch/impl/wt/c8b')

exe, outdir = sys.argv[1], pathlib.Path(sys.argv[2])
outdir.mkdir(parents=True, exist_ok=True)
SCRATCH.mkdir(parents=True, exist_ok=True)
(SCRATCH / 'local').mkdir(exist_ok=True)
env = dict(os.environ)
env['LOCALAPPDATA'] = str(SCRATCH / 'local')

ticket = QUEUE / ('%s-c8b.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('c8b shots\n')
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
    (LOCK / 'owner.txt').write_text('c8b shots %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    for spec in sys.argv[3:]:
        name, rest = spec.split('=', 1)
        fixture, size, *route = rest.split('@')
        route = route[0] if route else 'capture'
        settings = SCRATCH / ('capture-%s.json' % name)
        cmd = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, 'screenshot',
               '--capture', '--route', route, '--capture-fixture', fixture,
               '--capture-settings', str(settings), '--size', size, '--png', str(outdir / ('%s.png' % name))]
        rc = subprocess.run(cmd, env=env).returncode
        rcs.append(rc)
        print(name, fixture, size, 'exit', rc, flush=True)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
sys.exit(max(rcs) if rcs else 1)

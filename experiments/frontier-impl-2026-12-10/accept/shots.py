"""Offscreen renders of the live Capture step (the demo host, no fixture) from the after build, under the GPU lock.

    python -I shots.py <out dir> <name>@<WxH>[@route] ...

Each is `strehl-control.py screenshot --capture --route capture --capture-settings <desk/settings/capture.json>`
with the caller's environment (LOCALAPPDATA as the caller set it). The lock is taken through the queue once for the
batch (a few seconds a render) and released at the end, also on failure.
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
REPO = pathlib.Path('C:/strehl-scratch/impl/wt/accept')
EXE = os.environ.get('ACCEPT_EXE', 'C:/strehl-scratch/impl/accept/bin/after/strehl-ui.exe')
SETTINGS = os.environ.get('ACCEPT_SETTINGS', 'C:/strehl-scratch/impl/accept/desk/settings/capture.json')

outdir = pathlib.Path(sys.argv[1])
outdir.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / ('%s-accept.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('accept shots\n')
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
        time.sleep(5)
finally:
    ticket.unlink(missing_ok=True)
rcs = []
try:
    (LOCK / 'owner.txt').write_text('accept shots %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
    # A step run once the lock is held (to start a demo flight just before its screenshots).
    if os.environ.get('ACCEPT_BEFORE_CMD'):
        r = subprocess.run(os.environ['ACCEPT_BEFORE_CMD'], shell=True, capture_output=True, text=True)
        print('before-cmd exit', r.returncode, r.stdout[-1500:], r.stderr[-500:], flush=True)
        time.sleep(float(os.environ.get('ACCEPT_BEFORE_WAIT_S', '0')))
    for spec in sys.argv[2:]:
        if spec.startswith('ACCEPT_EXE='):
            EXE = spec.split('=', 1)[1]
            continue
        name, size, *route = spec.split('@')
        route = route[0] if route else 'capture'
        png = outdir / ('%s.png' % name)
        if png.exists():
            png.unlink()
        cmd = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', EXE, 'screenshot',
               '--capture', '--route', route, '--capture-settings', SETTINGS, '--size', size, '--png', str(png),
               '--catalog', str(outdir / ('%s.projects.json' % name))]
        r = subprocess.run(cmd, capture_output=True, text=True)
        rcs.append(r.returncode)
        print(name, size, route, 'exit', r.returncode, r.stdout[-300:].strip(), r.stderr[-300:].strip(), flush=True)
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
sys.exit(max(rcs) if rcs else 1)

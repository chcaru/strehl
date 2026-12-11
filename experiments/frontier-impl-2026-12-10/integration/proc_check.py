"""Process-level check: an instance started with --capture-settings writes nothing under LOCALAPPDATA/Strehl.

    python -I proc_check.py <strehl-ui.exe> <dir>

<dir> holds local/ (LOCALAPPDATA for the instance, empty), settings/capture.json, out/, catalog/.
Launches headless with --capture and --capture-settings, waits 15 s so the capture client thread runs (its
holds agent starts at once), reads one snapshot, shuts it down, then lists local/ and settings/.
"""
import os
import pathlib
import subprocess
import sys
import time

exe, base = sys.argv[1], pathlib.Path(sys.argv[2])
repo = pathlib.Path('C:/strehl-scratch/impl/wt/integration')
ctl = [sys.executable, '-I', str(repo / 'scripts' / 'strehl-control.py'), '--exe', exe,
       '--session-file', str(base / 'out' / 'session.json')]
env = dict(os.environ)
env['LOCALAPPDATA'] = str(base / 'local')
r = subprocess.run(ctl + ['launch', '--capture', '--capture-settings', str(base / 'settings' / 'capture.json'),
                          '--output-dir', str(base / 'out'), '--catalog', str(base / 'catalog' / 'c.projects.json')],
                   env=env, capture_output=True, text=True)
print('launch exit', r.returncode, r.stdout[:300], r.stderr[:300])
time.sleep(15)
r = subprocess.run(ctl + ['snapshot'], env=env, capture_output=True, text=True)
print('snapshot exit', r.returncode, len(r.stdout))
r = subprocess.run(ctl + ['shutdown'], env=env, capture_output=True, text=True)
print('shutdown exit', r.returncode, r.stdout[:200], r.stderr[:200])
time.sleep(3)
for sub in ('local', 'settings'):
    files = sorted(str(p.relative_to(base / sub)) for p in (base / sub).rglob('*'))
    print(sub, files)

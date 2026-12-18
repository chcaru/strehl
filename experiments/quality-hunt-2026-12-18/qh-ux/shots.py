"""qh-ux: offscreen screenshots of the c19 package against fixtures or a scratch catalog.

python -I shots.py TAG [screenshot args...]   e.g.  shots.py plan --route capture --capture-fixture plan

Takes the GPU lock (mkdir), runs one screenshot with a scratch LOCALAPPDATA and scratch capture settings,
strips STREHL_* from the environment, releases the lock. Refuses while quiet.flag exists.
"""
import os
import pathlib
import subprocess
import sys
import time

EXE = r'C:\strehl-scratch\impl\integration\c19\package\Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\qh-ux\scripts\strehl-control.py'
S = pathlib.Path(r'C:\strehl-scratch\impl\qh-ux')
LOCK = pathlib.Path(r'C:\strehl-scratch\impl\locks\gpu.lock')
QUIET = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')

tag = sys.argv[1]
rest = sys.argv[2:]
if QUIET.exists():
    print('quiet.flag present')
    sys.exit(99)
local = S / 'local'
(local / 'Strehl').mkdir(parents=True, exist_ok=True)
settings = S / 'settings' / 'capture.json'
settings.parent.mkdir(exist_ok=True)
shots = S / 'shots'
shots.mkdir(exist_ok=True)
png = shots / (tag + '.png')
if png.exists():
    png.unlink()
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env['LOCALAPPDATA'] = str(local)
for k, v in [a.split('=', 1) for a in os.environ.get('QHUX_ENV', '').split(';') if '=' in a]:
    env[k] = v
deadline = time.time() + 20 * 60
while True:
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        if time.time() > deadline:
            print('gpu lock busy')
            sys.exit(98)
        time.sleep(30)
try:
    (LOCK / 'owner.txt').write_text('qh-ux screenshot ' + tag)
    args = [sys.executable, '-I', CTL, '--exe', EXE, '--timeout', '120', 'screenshot', '--png', str(png),
            '--capture-settings', str(settings)]
    if '--catalog' not in rest:
        args += ['--catalog', str(shots / (tag + '.projects.json'))]
    if '--size' not in rest:
        args += ['--size', '1440x1600']
    r = subprocess.run(args + rest, capture_output=True, text=True, env=env)
    print(tag, 'exit', r.returncode, r.stdout[-400:], r.stderr[-600:])
finally:
    for f in LOCK.iterdir():
        f.unlink()
    LOCK.rmdir()

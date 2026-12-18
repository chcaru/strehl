"""qh-ux pass 2: an offscreen screenshot of the scratch library (c19 package, all scratch).

python -I shots2.py TAG [screenshot args...]      e.g. shots2.py ggs-stack --open-run lib\\runs\\ggs --route stack

Copies lib/state/Strehl/projects.json to a fresh catalog beside the presets for every shot, strips
STREHL_*, sets LOCALAPPDATA to scratch, writes its own dead-port --capture-settings, takes the GPU lock.
QHUX_ENV='K=V;K=V' adds variables. Refuses while quiet.flag exists.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

EXE = r'C:\strehl-scratch\impl\integration\c19\package\Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\qh-ux\scripts\strehl-control.py'
S = pathlib.Path(r'C:\strehl-scratch\impl\qh-ux')
LOCK = pathlib.Path(r'C:\strehl-scratch\impl\locks\gpu.lock')
QUIET = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')

tag, rest = sys.argv[1], sys.argv[2:]
if QUIET.exists():
    print('quiet.flag present')
    sys.exit(99)
local = S / 'local'
(local / 'Strehl').mkdir(parents=True, exist_ok=True)
settings = S / 'settings' / 'capture.json'
settings.parent.mkdir(exist_ok=True)
if not settings.exists():
    settings.write_text(json.dumps({'controller': 'http://127.0.0.1:59917', 'pairing_key': '0' * 48,
                                    'lan': '10.0.0.0/24',
                                    'receiver_config': str(S / 'settings' / 'receiver.json')}))
shots = S / 'shots'
shots.mkdir(exist_ok=True)
png = shots / (tag + '.png')
if png.exists():
    png.unlink()
state = S / 'lib' / 'state' / 'Strehl'
catalog = state / ('shot-%s-%d.json' % (tag, int(time.time())))
shutil.copyfile(state / 'projects.json', catalog)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env['LOCALAPPDATA'] = str(local)
for k, v in [a.split('=', 1) for a in os.environ.get('QHUX_ENV', '').split(';') if '=' in a]:
    env[k] = v
deadline = time.time() + 30 * 60
while True:
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        if time.time() > deadline:
            print('gpu lock busy')
            sys.exit(98)
        time.sleep(20)
try:
    (LOCK / 'owner.txt').write_text('qh-ux screenshot ' + tag)
    args = [sys.executable, '-I', CTL, '--exe', EXE, '--timeout', '180', 'screenshot', '--png', str(png),
            '--capture-settings', str(settings), '--catalog', str(catalog),
            '--output-dir', str(S / 'lib' / 'out')]
    if '--size' not in rest:
        args += ['--size', '1680x1050']
    r = subprocess.run(args + rest, capture_output=True, text=True, env=env)
    print(tag, 'exit', r.returncode, r.stdout[-300:], r.stderr[-400:])
finally:
    for f in LOCK.iterdir():
        f.unlink()
    LOCK.rmdir()

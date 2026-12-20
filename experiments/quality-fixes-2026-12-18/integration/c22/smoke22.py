"""Candidate 22: the smoke checks on scratch settings. Five Capture fixtures drawn offscreen by candidate 21's desktop
(a scratch copy of c21b's Strehl.exe) and candidate 22's (a scratch copy of the c22 package's), compared pixel by
pixel. Each draw: scripts/strehl-control.py `screenshot`, a scratch LOCALAPPDATA, a scratch catalog, a dead-end
Capture settings file written here, no STREHL_* inherited. Never the installed desktop or the owner's settings.

    python -I smoke22.py OUT.json
"""
import json
import os
import pathlib
import subprocess
import sys

from PIL import Image, ImageChops

S = pathlib.Path(r'C:\strehl-scratch\impl\integration\c22\smoke')
CTL = r'C:\strehl-scratch\impl\wt\integration\scripts\strehl-control.py'
EXE = {'c21': r'C:\strehl-scratch\impl\integration\c22\desk\c21\Strehl.exe',
       'c22': r'C:\strehl-scratch\impl\integration\c22\desk\c22\Strehl.exe'}
FIXTURES = ('plan', 'flight', 'glance', 'plan+calibrating-progress', 'plan+survey')

res = {}
for arm, exe in EXE.items():
    d = S / arm
    for sub in ('local', 'out'):
        (d / sub).mkdir(parents=True, exist_ok=True)
    cap = d / 'capture.json'
    cap.write_text(json.dumps({'controller': 'http://127.0.0.1:9', 'pairing_key': '0' * 48, 'lan': '127.0.0.0/8',
                               'receiver_config': str(d / 'receiver.json')}), encoding='utf-8')
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(d / 'local')
    env['XDG_STATE_HOME'] = str(d / 'local')
    for fx in FIXTURES:
        name = 'fx-' + fx.replace('+', '_')
        png = d / (name + '.png')
        r = subprocess.run([sys.executable, '-I', CTL, '--exe', exe, '--timeout', '120', 'screenshot', '--catalog',
                            str(d / ('cat-%s.json' % name)), '--capture-settings', str(cap), '--capture', '--route',
                            'capture', '--capture-fixture', fx, '--output-dir', str(d / 'out'), '--size', '1600x1100',
                            '--png', str(png)], capture_output=True, text=True, env=env, timeout=400)
        (d / (name + '.log')).write_text(r.stdout + r.stderr, encoding='utf-8')
        res.setdefault(fx, {})[arm] = dict(exit=r.returncode, png=str(png), exists=png.exists())
for fx in FIXTURES:
    a, b = res[fx]['c21'], res[fx]['c22']
    if a['exists'] and b['exists']:
        ia, ib = Image.open(a['png']).convert('RGBA'), Image.open(b['png']).convert('RGBA')
        res[fx]['equal'] = ia.size == ib.size and ImageChops.difference(ia, ib).getbbox() is None
    else:
        res[fx]['equal'] = None
pathlib.Path(sys.argv[1]).write_text(json.dumps(res, indent=1), encoding='utf-8')
print(json.dumps({fx: (res[fx]['c21']['exit'], res[fx]['c22']['exit'], res[fx]['equal']) for fx in FIXTURES}))

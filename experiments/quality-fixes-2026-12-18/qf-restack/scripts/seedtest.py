"""qf-restack: does today's desktop seed a ground key when it opens a photograph whose recipe has no backdrop?
A scratch test instance (candidate 20's package, headless, a scratch catalog and LOCALAPPDATA, no capture
settings) opens a COPY of an owner's run folder; the snapshot's recipe and the instance's log say.

    python -I seedtest.py <tag> <copied run dir> <scratch catalog>
"""
import json
import os
import pathlib
import subprocess
import sys
import time

EXE = r'C:\strehl-scratch\impl\integration\c20\package\Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\qf-restack\scripts\strehl-control.py'
S = pathlib.Path(r'C:\strehl-scratch\impl\qf-restack\seedtest')
tag, run, catalog = sys.argv[1], pathlib.Path(sys.argv[2]), sys.argv[3]
sess = S / ('%s-ready.json' % tag)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env['LOCALAPPDATA'] = str(S / 'local')


def ctl(*a, timeout=60):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', EXE, '--session-file', str(sess), '--timeout', '120',
                        *a], capture_output=True, text=True, env=env, timeout=timeout + 60)
    return r.returncode, r.stdout, r.stderr


rc, out, err = ctl('launch', '--open-run', str(run), '--output-dir', str(S / 'out'), '--grant', str(S), '--catalog', catalog)
print('launch', rc, out.strip()[:300], err.strip()[:300], flush=True)
if rc != 0:
    sys.exit(1)
recipe = None
for i in range(90):
    time.sleep(2)
    rc, out, err = ctl('snapshot')
    try:
        d = json.loads(out)['data']['result']
    except Exception:
        continue
    dev = d.get('development')
    if d.get('photo_ready') and dev is not None:
        recipe = dev
        break
keys = sorted(d.keys()) if isinstance(d, dict) else None
print('photo', d.get('photo'), 'ready', d.get('photo_ready'), 'status', d.get('status'), 'error', d.get('error'), flush=True)
if recipe is not None:
    print('backdrop', json.dumps(recipe.get('backdrop')), 'ground_key_seeded', recipe.get('ground_key_seeded'))
(S / ('%s-snapshot.json' % tag)).write_text(json.dumps(d, indent=1)[:2000000])
rc, out, err = ctl('shutdown')
print('shutdown', rc, out.strip()[:300], err.strip()[:200], flush=True)

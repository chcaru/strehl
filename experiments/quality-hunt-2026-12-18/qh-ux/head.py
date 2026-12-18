"""qh-ux pass 2: a headless c19 desktop on the scratch library; run a list of requests, print replies.

python -I head.py OUTJSON [REQUEST.json ...]   (each request file: a command dict; "$REV" is replaced
by the latest revision). Launch, snapshot, requests, snapshot, shutdown; all scratch, STREHL_* stripped.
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
out_path = pathlib.Path(sys.argv[1])
state = S / 'lib' / 'state' / 'Strehl'
stamp = int(time.time())
catalog = state / ('head-%d.json' % stamp)
shutil.copyfile(state / 'projects.json', catalog)
desk = S / 'desk'
desk.mkdir(exist_ok=True)
session = desk / ('h-%d.json' % stamp)
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env['LOCALAPPDATA'] = str(S / 'local')


def ctl(*args):
    r = subprocess.run([sys.executable, '-I', CTL, '--exe', EXE, '--session-file', str(session), '--timeout',
                        '120', *args], capture_output=True, text=True, env=env)
    try:
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return r.returncode, {'raw': r.stdout[-800:], 'err': r.stderr[-800:]}


record = {}
rc, rep = ctl('launch', '--catalog', str(catalog), '--output-dir', str(S / 'lib' / 'out'),
              '--capture-settings', str(S / 'settings' / 'capture.json'))
record['launch'] = [rc, rep]
time.sleep(8)
rc, snap = ctl('snapshot')
record['snapshot0'] = snap
for i, path in enumerate(sys.argv[2:]):
    rc, snap = ctl('snapshot')
    rev = snap.get('data', {}).get('revision')
    req = json.loads(pathlib.Path(path).read_text().replace('"$REV"', str(rev)))
    wait = float(req.pop('_wait', 5))
    p = desk / 'req.json'
    p.write_text(json.dumps(req), encoding='utf-8')
    rc, rep = ctl('call', '--request', str(p))
    record['call%d' % i] = [path, rc, rep]
    time.sleep(wait)
    rc, mid = ctl('snapshot')
    record['after%d' % i] = (mid.get('data', {}).get('result', {}) or {}).get('diagnostics')
rc, snap = ctl('snapshot')
record['snapshot1'] = snap
rc, rep = ctl('shutdown')
record['shutdown'] = [rc, rep]
out_path.write_text(json.dumps(record, indent=1), encoding='utf-8')
print('launch', record['launch'][0], 'shutdown', rc, json.dumps(rep)[:200])

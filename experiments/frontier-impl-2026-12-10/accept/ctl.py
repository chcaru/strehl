"""Thin wrapper over scripts/strehl-control.py for the accept lane's desktop exercise.

    python -I ctl.py <session file> launch|snapshot|shutdown [extra helper args...]
    python -I ctl.py <session file> cmd '<command JSON>'          # one mutation at a fresh snapshot's revision
    python -I ctl.py <session file> capture '<host command JSON>' # capture_command at fresh revisions
    python -I ctl.py <session file> get <dotted.path>              # a value from a fresh snapshot's result

The executable is the after build's strehl-ui.exe; the environment is the caller's (set LOCALAPPDATA before calling
to redirect it). Request files are written beside the session file. Prints the reply JSON (or the value).
"""
import json
import os
import pathlib
import secrets
import subprocess
import sys

REPO = pathlib.Path('C:/strehl-scratch/impl/wt/accept')
EXE = 'C:/strehl-scratch/impl/accept/bin/after/strehl-ui.exe'
session, op = sys.argv[1], sys.argv[2]
base = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', os.environ.get('ACCEPT_EXE', EXE),
        '--timeout', '60', '--session-file', session]


def run(args, check=True):
    r = subprocess.run(base + args, capture_output=True, text=True)
    if check and r.returncode != 0:
        print('exit', r.returncode, r.stdout[-2000:], r.stderr[-2000:])
        sys.exit(r.returncode)
    return r


def snapshot():
    return json.loads(run(['snapshot']).stdout)


def call(req):
    path = pathlib.Path(session).with_name('request-%s.json' % secrets.token_hex(4))
    path.write_text(json.dumps(req), encoding='utf-8')
    r = run(['call', '--request', str(path)], check=False)
    path.unlink()
    print(r.stdout[-6000:])
    if r.returncode:
        print('exit', r.returncode, r.stderr[-2000:])
    sys.exit(r.returncode)


if op in ('launch', 'shutdown'):
    r = run([op] + sys.argv[3:], check=False)
    print('exit', r.returncode, r.stdout[-3000:], r.stderr[-3000:])
    sys.exit(r.returncode)
if op == 'snapshot':
    print(json.dumps(snapshot()['data']['result'], indent=1))
elif op == 'get':
    v = snapshot()['data']['result']
    for k in [k for k in sys.argv[3].split('.') if k]:
        v = v[int(k)] if isinstance(v, list) else v.get(k) if isinstance(v, dict) else None
    print(json.dumps(v, indent=1))
elif op == 'cmd':
    s = snapshot()
    call({'expected_revision': s['data']['revision'], 'command': json.loads(sys.argv[3])})
elif op == 'capture':
    s = snapshot()
    host = s['data']['result']['capture']
    st = host.get('host') or host.get('state') or {}
    req = {'id': secrets.token_hex(8), 'camera_revision': st.get('camera_revision'),
           'plan_revision': st.get('plan_revision'), 'sequence_id': st.get('sequence_id'),
           'command': json.loads(sys.argv[3])}
    call({'expected_revision': s['data']['revision'],
          'command': {'operation': 'capture_command', 'request': req}})

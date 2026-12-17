"""Lane rig, session 2: the session's desktop through scripts/strehl-control.py (never the owner's window).

    python desk.py snap [KEYPATH ...]   snapshot; print capture keys (dotted paths under data.capture)
    python desk.py op OPERATION [JSON]  one AgentRequest {"expected_revision": <fresh>, "command": {"operation": ..., ...}}
    python desk.py cmd JSON             one capture_command with a fresh request (id, revisions from a fresh snapshot)
    python desk.py helper ARGS...       pass through to strehl-control.py (hold, hold-measure, plan-view, cancel-...)
"""
import json
import pathlib
import subprocess
import sys
import uuid

REPO = pathlib.Path(__file__).resolve().parents[3]
S = pathlib.Path(__import__('os').environ.get('STREHL_RIG_SCR', 'C:/strehl-scratch/impl/rig-day2/s'))
# Night 9: the test desktop's binary (a scratch copy) from DESK_EXE; never the installed one
EXE = pathlib.Path(__import__('os').environ.get('DESK_EXE') or 'DESK_EXE-not-set')
SESSION = __import__('os').environ.get('DESK_SESSION') or str(S / 'desk/ready.json')   # night 4: a second desktop
CTL = [sys.executable, str(REPO / 'scripts/strehl-control.py'), '--exe', str(EXE), '--session-file', SESSION,
       '--timeout', '120']


def run(args, stdin=None):
    p = subprocess.run(CTL + args, capture_output=True, text=True, input=stdin, cwd=str(REPO))
    out = p.stdout.strip()
    try:
        j = json.loads(out.splitlines()[-1]) if out else None
    except ValueError:
        j = None
    return p.returncode, j, out, p.stderr.strip()


def snapshot():
    rc, j, out, err = run(['snapshot'])
    if rc != 0 or not j:
        raise RuntimeError('snapshot failed %s %s' % (rc, (err or out)[-800:]))
    return j


def get(d, path):
    for k in path.split('.'):
        if isinstance(d, dict):
            d = d.get(k)
        elif isinstance(d, list) and k.isdigit():
            d = d[int(k)]
        else:
            return None
    return d


def revision(j):
    for p in ('data.revision', 'data.result.revision', 'revision'):
        v = get(j, p)
        if isinstance(v, int):
            return v
    raise RuntimeError('no revision in snapshot')


def capture(j):
    for p in ('data.result.capture', 'data.capture', 'capture'):
        v = get(j, p)
        if isinstance(v, dict):
            return v
    return {}


def op(operation, **fields):
    j = snapshot()
    req = {'expected_revision': revision(j), 'command': {'operation': operation, **fields}}
    rc, r, out, err = run(['call', '--request', '-'], stdin=json.dumps(req))
    return rc, r if r is not None else out, err


def cmd(command):
    j = snapshot()
    c = capture(j)
    st = c.get('state') or c.get('controller') or {}
    rev = {k: st.get(k) for k in ('camera_revision', 'plan_revision', 'sequence_id')}
    if None in rev.values():
        # fall back to the host's own state for the revisions
        sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
        import nl
        hs = nl.rigx.state()
        rev = {k: hs[k] for k in ('camera_revision', 'plan_revision', 'sequence_id')}
    request = {'id': str(uuid.uuid4()), **rev, 'command': command}
    req = {'expected_revision': revision(j), 'command': {'operation': 'capture_command', 'request': request}}
    rc, r, out, err = run(['call', '--request', '-'], stdin=json.dumps(req))
    return rc, r if r is not None else out, err


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == 'snap':
        j = snapshot()
        c = capture(j)
        if len(a) == 1:
            print(json.dumps(sorted(c.keys())))
        for p in a[1:]:
            print(p, '=', json.dumps(get(c, p))[:4000])
    elif a[0] == 'op':
        rc, r, err = op(a[1], **(json.loads(a[2]) if len(a) > 2 else {}))
        print('exit', rc, json.dumps(r)[:3000] if not isinstance(r, str) else r[-3000:], err[-1500:])
    elif a[0] == 'cmd':
        rc, r, err = cmd(json.loads(a[1]))
        print('exit', rc, json.dumps(r)[:3000] if not isinstance(r, str) else r[-3000:], err[-1500:])
    elif a[0] == 'helper':
        rc, j, out, err = run(a[1:])
        print('exit', rc, out[-4000:], err[-1500:])
    else:
        raise SystemExit(__doc__)

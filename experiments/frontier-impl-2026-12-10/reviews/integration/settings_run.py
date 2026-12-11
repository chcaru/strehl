"""Settings-path check for the integration review (question 6).

    python -I settings_run.py <strehl-ui.exe> <strehl-capture-headless.exe> <scratch dir>

A desktop instance started with --capture-settings in scratch, LOCALAPPDATA left as it is, the engine cache
(STREHL_CACHE_DIR) in scratch. A host simulator (--demo) on 127.0.0.1:47931. Lists names, sizes and
modification times under %LOCALAPPDATA%\\Strehl (never contents): before, after a control wait of the same
length with no instance of ours running, and after the exercise. Prints what changed in each window.
"""
import json
import os
import pathlib
import secrets
import subprocess
import sys
import time

ui, host_exe, base = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
REPO = pathlib.Path('C:/strehl-scratch/impl/wt/rr-integ')
LA = pathlib.Path(os.environ['LOCALAPPDATA']) / 'Strehl'
for d in ('journal', 'ram', 'state', 'host', 'settings', 'receiver', 'out', 'catalog', 'cache'):
    (base / d).mkdir(parents=True, exist_ok=True)
key = secrets.token_hex(24)
host_cfg = {
    'bind': '127.0.0.1:47931', 'pairing_key': key, 'bridge': str(base / 'host' / 'no-bridge'),
    'journal_directory': str(base / 'journal'),
    'transfer': {'receiver': 'http://127.0.0.1:9', 'key': secrets.token_hex(24), 'lan': '10.0.0.0/24',
                 'ram_directory': str(base / 'ram'), 'state_directory': str(base / 'state')},
}
(base / 'host' / 'host.json').write_text(json.dumps(host_cfg))
settings = base / 'settings' / 'capture.json'
settings.write_text(json.dumps({'controller': 'http://127.0.0.1:47931', 'pairing_key': key, 'lan': '10.0.0.0/24',
                                'receiver_config': str(base / 'receiver' / 'receiver.json')}))
log = open(base / 'run.log', 'w', encoding='utf-8')


def say(*a):
    print(*a, file=log, flush=True)


def listing():
    rows = {}
    for p in LA.rglob('*'):
        try:
            st = p.stat()
        except OSError:
            continue
        rows[str(p.relative_to(LA))] = (st.st_size, st.st_mtime_ns)
    return rows


def diff(a, b):
    out = []
    for k in sorted(set(a) | set(b)):
        if a.get(k) != b.get(k):
            out.append('%s: %s -> %s' % (k, a.get(k), b.get(k)))
    return out


ctl = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', ui,
       '--session-file', str(base / 'out' / 'session-pointer.json')]
env = dict(os.environ)
env['STREHL_CACHE_DIR'] = str(base / 'cache')


def run(args, request=None):
    if request is not None:
        path = base / 'request.json'
        path.write_text(json.dumps(request), encoding='utf-8')
        args = args + ['--request', str(path)]
    r = subprocess.run(ctl + args, env=env, capture_output=True, text=True, timeout=120)
    say('$', ' '.join(args[:2]), 'exit', r.returncode, (r.stdout or '')[:600].replace('\n', ' '),
        (r.stderr or '')[:300].replace('\n', ' '))
    try:
        return r.returncode, json.loads(r.stdout.splitlines()[0]) if r.stdout else None
    except (ValueError, IndexError):
        return r.returncode, None


def snapshot():
    rc, v = run(['snapshot'])
    return v


def capture(v):
    return (v or {}).get('data', {}).get('result', {}).get('capture', {})


t0 = listing()
window = 150
say('control wait', window, 's, no instance of ours running')
time.sleep(window)
t1 = listing()
say('changed during the control wait (the owner\'s processes):', diff(t0, t1))

host = subprocess.Popen([host_exe, '--config', str(base / 'host' / 'host.json'), '--demo'],
                        stdout=open(base / 'host.log', 'w'), stderr=subprocess.STDOUT)
start = time.time()
try:
    time.sleep(3)
    rc, v = run(['launch', '--capture', '--capture-settings', str(settings), '--output-dir', str(base / 'out'),
                 '--catalog', str(base / 'catalog' / 'c.projects.json')])
    time.sleep(5)

    def call(command):
        v = snapshot()
        rev = (v or {}).get('data', {}).get('revision')
        return run(['call'], {'expected_revision': rev, 'command': command})

    def host_command(cmd):
        v = snapshot()
        st = capture(v).get('state') or {}
        req = {'id': 'rr-integ-' + secrets.token_hex(6), 'camera_revision': st.get('camera_revision', 0),
               'plan_revision': st.get('plan_revision', 0), 'sequence_id': st.get('sequence_id', 0),
               'command': cmd}
        return call({'operation': 'capture_command', 'request': req})

    call({'operation': 'open_capture'})
    time.sleep(4)
    v = snapshot()
    say('capture keys', sorted(capture(v).keys()))
    say('capture.state keys', sorted((capture(v).get('state') or {}).keys())[:80])
    host_command({'op': 'connect'})
    time.sleep(6)
    host_command({'op': 'mark', 'start': True})
    time.sleep(2)
    host_command({'op': 'focus', 'position': 37400})
    time.sleep(2)
    host_command({'op': 'mark', 'start': False})
    time.sleep(2)
    call({'operation': 'check_lamp'})
    time.sleep(10)
    call({'operation': 'measure_stillness'})
    time.sleep(2)
    call({'operation': 'start_capture', 'guide_frames': False})
    time.sleep(25)
    v = snapshot()
    c = capture(v)
    say('host phase', (c.get('state') or {}).get('phase'), 'connected', (c.get('state') or {}).get('connected'))
    say('tools', json.dumps(c.get('tools'))[:1500])
    run(['shutdown'])
    time.sleep(5)
finally:
    host.terminate()
    try:
        host.wait(10)
    except subprocess.TimeoutExpired:
        host.kill()
elapsed = time.time() - start
t2 = listing()
say('exercise took %.0f s' % elapsed)
say('changed during the exercise:', diff(t1, t2))
say('scratch settings folder now holds:',
    sorted(str(p.relative_to(base / 'settings')) for p in (base / 'settings').rglob('*')))
log.close()
print(open(base / 'run.log', encoding='utf-8').read())

"""Settings-path check, second form: a stand-in host whose light is on, so the desktop writes its lens memory
(the light's switch-on time) as soon as it sees the state.

    python -I settings_run2.py <strehl-ui.exe> <scratch dir>

Arm "control": LOCALAPPDATA redirected to <scratch>/control-la, capture.json in its Strehl folder, no
--capture-settings: the lens memory must appear in <scratch>/control-la/Strehl (the check can fail).
Arm "main": the real LOCALAPPDATA, --capture-settings <scratch>/main/settings/capture.json: the lens memory
must appear there and nothing under %LOCALAPPDATA%\\Strehl may change (names, sizes, mtimes; a control wait
of the same length first). Contents are never read.
"""
import json
import os
import pathlib
import secrets
import subprocess
import sys
import time

ui, base = sys.argv[1], pathlib.Path(sys.argv[2])
REPO = pathlib.Path('C:/strehl-scratch/impl/wt/rr-integ')
HERE = pathlib.Path(__file__).resolve().parent
REAL_LA = pathlib.Path(os.environ['LOCALAPPDATA'])
key = secrets.token_hex(24)
port = 47932
log = open(base / 'run2.log', 'w', encoding='utf-8')


def say(*a):
    print(*a, file=log, flush=True)


def listing(root):
    rows = {}
    for p in root.rglob('*'):
        try:
            st = p.stat()
        except OSError:
            continue
        rows[str(p.relative_to(root))] = (st.st_size, st.st_mtime_ns)
    return rows


def diff(a, b):
    return ['%s: %s -> %s' % (k, a.get(k), b.get(k)) for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]


def settings_file(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'controller': 'http://127.0.0.1:%d' % port, 'pairing_key': key,
                                'lan': '10.0.0.0/24',
                                'receiver_config': str(path.parent / 'receiver' / 'receiver.json')}))


def exercise(arm, la, settings):
    out = base / arm / 'out'
    for d in (out, base / arm / 'catalog', base / arm / 'cache'):
        d.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ)
    env['LOCALAPPDATA'] = str(la)
    env['STREHL_CACHE_DIR'] = str(base / arm / 'cache')
    ctl = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', ui,
           '--session-file', str(out / 'pointer.json')]

    def run(args, request=None):
        if request is not None:
            path = base / arm / 'request.json'
            path.write_text(json.dumps(request), encoding='utf-8')
            args = args + ['--request', str(path)]
        r = subprocess.run(ctl + args, env=env, capture_output=True, text=True, timeout=120)
        say(arm, '$', args[0], 'exit', r.returncode, (r.stdout or '')[:200].replace('\n', ' '))
        try:
            return json.loads(r.stdout.splitlines()[0])
        except (ValueError, IndexError):
            return None

    launch = ['launch', '--capture', '--output-dir', str(out), '--catalog', str(base / arm / 'catalog' / 'c.json')]
    if settings is not None:
        launch += ['--capture-settings', str(settings)]
    run(launch)
    time.sleep(3)
    v = run(['snapshot'])
    run(['call'], {'expected_revision': v['data']['revision'], 'command': {'operation': 'open_capture'}})
    time.sleep(12)
    v = run(['snapshot'])
    c = v['data']['result']['capture']
    say(arm, 'online', c.get('online'), 'light seen on for',
        (c.get('tools') or {}).get('calibration', {}).get('light_on_seconds'))
    v = run(['snapshot'])
    run(['call'], {'expected_revision': v['data']['revision'], 'command': {'operation': 'check_lamp'}})
    time.sleep(8)
    run(['shutdown'])
    time.sleep(4)


host = subprocess.Popen([sys.executable, '-I', str(HERE / 'fake_host.py'), str(port), key])
try:
    time.sleep(2)
    # Control: the default settings path, in a redirected LOCALAPPDATA.
    la = base / 'control-la'
    settings_file(la / 'Strehl' / 'capture.json')
    before = listing(la / 'Strehl')
    exercise('control', la, None)
    say('control: written under the redirected LOCALAPPDATA\\Strehl:', diff(before, listing(la / 'Strehl')))

    # Main: the owner's LOCALAPPDATA, the option.
    settings = base / 'main' / 'settings' / 'capture.json'
    settings_file(settings)
    real = REAL_LA / 'Strehl'
    t0 = listing(real)
    wait = 45
    time.sleep(wait)
    t1 = listing(real)
    say('main: changed under %LOCALAPPDATA%\\Strehl during a', wait, 's control wait:', diff(t0, t1))
    s0 = listing(settings.parent)
    started = time.time()
    exercise('main', REAL_LA, settings)
    say('main: exercise took %.0f s' % (time.time() - started))
    t2 = listing(real)
    say('main: changed under %LOCALAPPDATA%\\Strehl during the exercise:', diff(t1, t2))
    say('main: written beside --capture-settings:', diff(s0, listing(settings.parent)))
finally:
    host.terminate()
    host.wait(10)
log.close()
print(open(base / 'run2.log', encoding='utf-8').read())

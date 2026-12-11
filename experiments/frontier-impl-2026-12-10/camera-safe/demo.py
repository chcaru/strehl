"""Camera-safe on the demo host (debug build) against simulated plugs (plug_fixture.py). No camera, no rig.

    python -I demo.py <case> <host exe> <work folder>

Cases:
  kill       managed power on, a stack running with a 6 s simulated capture (the RAW's download), the host
             killed by its id 2.5 s into a capture: the watchdog helper must switch the camera's plug and the
             light's off. Prints the delay from the kill to each switch request.
  fault      managed power on, a stack running; the camera planted silent mid-capture (the wedge file): the host
             must switch the camera's plug off and say so; a connect then switches it on and connects.
  unmanaged  the same fault with managed power off: no switch request; the fault's words as today; Reconnect
             fails with the by-hand words; the host killed: still no switch request.
  noplug     no plug configured: the fault and Reconnect as above, and no request reaches the fixture at all.
  restart    managed power on, the helper slowed to 10 min (STREHL_HOLD_WATCHDOG_EVERY_MS): the host killed and
             started again: its start-up sweep switches the plugs off and its state says so.
  d2         rig day 2, case d2: managed power on, the camera idle and connected; the host killed and the camera
             left wedged by it (planted); the watchdog cuts the plug (which resets the simulated camera); the host
             started again as systemd would; one Connect must bring the camera back, with no second restart.
  handcut    rig day 2, d2 without managed power: the camera stops answering while idle (status read fails); the
             camera's plug is then cut at the plug, not by the host; the host must let go of the faulted camera,
             and one Connect must bring it back, with no restart.

Every process started here is stopped by its id at the end (the fixture through its standard input), and
watchdog helpers started for this work folder are found by their command line and stopped by id.
"""
import json
import pathlib
import secrets
import socket
import subprocess
import sys
import time
import urllib.request

case, host_exe, work = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
work.mkdir(parents=True, exist_ok=True)
state_dir = work / 'state'
state_dir.mkdir(exist_ok=True)
fixture_log = work / 'plugs.jsonl'
wedge = work / 'wedge'
for p in (fixture_log, wedge, work / 'port', pathlib.Path(str(wedge) + '.off')):
    if p.exists():
        p.unlink()
here = pathlib.Path(__file__).parent
fixture = subprocess.Popen([sys.executable, '-I', str(here / 'plug_fixture.py'), str(work / 'port'),
                            str(fixture_log), str(wedge)], stdin=subprocess.PIPE)
while not (work / 'port').exists() or not (work / 'port').read_text():
    time.sleep(0.05)
plug_port = int((work / 'port').read_text())
print('fixture pid %d on 127.0.0.1:%d' % (fixture.pid, plug_port), flush=True)

s = socket.socket()
s.bind(('127.0.0.1', 0))
port = s.getsockname()[1]
s.close()
key = secrets.token_hex(24)
config = {
    'bind': '127.0.0.1:%d' % port, 'pairing_key': key, 'bridge': str(work / 'no-bridge.exe'),
    'journal_directory': str(work / 'journal'),
    'transfer': {'receiver': '127.0.0.1:9', 'key': 'x', 'lan': '10.42.17.0/24',
                 'ram_directory': str(work / 'ram'), 'state_directory': str(state_dir)},
}
if case != 'noplug':
    config['power'] = {'light': {'id': 'shellyplugusg4-00000000000a', 'ip': '10.42.17.23'},
                       'camera': {'id': 'shellyplugusg4-00000000000b', 'ip': '10.42.17.22'},
                       'warmup_seconds': 0}
(work / 'headless.json').write_text(json.dumps(config))
env = dict(__import__('os').environ, STREHL_TEST_PLUG_PROXY='http://127.0.0.1:%d' % plug_port,
           STREHL_TEST_CAMERA_WEDGE=str(wedge), STREHL_TEST_CAPTURE_MS='6000' if case == 'kill' else '1500')
if case == 'restart':
    env['STREHL_HOLD_WATCHDOG_EVERY_MS'] = '600000'
hosts = []


def start_host():
    log = open(work / ('host-%d.log' % len(hosts)), 'w')
    proc = subprocess.Popen([host_exe, '--config', str(work / 'headless.json'), '--demo'], stdout=log,
                            stderr=subprocess.STDOUT, env=env)
    hosts.append((proc, log))
    print('host pid %d' % proc.pid, flush=True)
    return proc


def call(path, body=None):
    req = urllib.request.Request('http://127.0.0.1:%d%s' % (port, path),
                                 data=None if body is None else json.dumps(body).encode(),
                                 headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        return {'error': e.code, 'body': e.read().decode(errors='replace')}


def state():
    return call('/api/state')


def command(op, **fields):
    st = state()
    body = {'id': secrets.token_hex(4), 'camera_revision': st['camera_revision'],
            'plan_revision': st['plan_revision'], 'sequence_id': st['sequence_id'],
            'command': dict(op=op, **fields)}
    r = call('/api/command', body)
    print('  %s -> %s' % (op, ('%s %s' % (r['error'], r['body'][:300])) if 'error' in r else 'ok'), flush=True)
    return r


def until(what, pred, limit=60):
    end = time.time() + limit
    while time.time() < end:
        try:
            st = state()
            if pred(st):
                return st
        except Exception:
            pass
        time.sleep(0.1)
    print('  TIMEOUT waiting for', what, flush=True)
    return None


def plug_log():
    if not fixture_log.exists():
        return []
    return [json.loads(line) for line in fixture_log.read_text().splitlines() if line.strip()]


def sets(after=0.0):
    return [(e['t'], e['plug'], e['body'].get('on')) for e in plug_log()
            if e.get('method') == 'Switch.Set' and e['t'] >= after]


def show(st, label):
    f = st.get('failure') or {}
    print('%s: phase %s, connected %s, not_answering %s' % (label, st['phase'], st['connected'],
                                                             f.get('not_answering')), flush=True)
    print('  failure: %s' % f.get('message'), flush=True)
    print('  message: %s' % st['message'], flush=True)


def stack(manage):
    until('host up', lambda st: 'camera_revision' in st)
    command('connect')
    until('ready', lambda st: st['phase'] == 'ready' and not st['busy'])
    if manage:
        command('power_plan', enabled=True)
        until('managed', lambda st: (st.get('power') or {}).get('manage_stack') and not st['busy'])
        records = sorted(p.name for p in (state_dir / 'holds').glob('*.json'))
        print('records with managed power on:', records, flush=True)
    for op, kw in [('focus', {'target': 60500}), ('mark', {'start': True}), ('focus', {'target': 60540}),
                   ('mark', {'start': False})]:
        command(op, **kw)
        until(op, lambda st: not st['busy'])
    command('start')
    return until('capturing', lambda st: st['phase'] == 'capturing')


def helpers():
    """Watchdog helpers started for this work folder: (pid, command line)."""
    ps = ('Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*--hold-watchdog*" -and '
          '$_.CommandLine -like "*%s*" } | ForEach-Object { "$($_.ProcessId)`t$($_.CommandLine)" }'
          % str(work).replace('/', '\\'))
    out = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout
    found = [line.split('\t', 1) for line in out.splitlines() if line.strip()]
    # Not this query's own PowerShell.
    return [(pid, cmd) for pid, cmd in found if 'strehl-capture-headless' in cmd.split('--hold-watchdog')[0]]


try:
    host = start_host()
    if case == 'kill':
        stack(True)
        until('a capture under way', lambda st: st['completed'] >= 1, 60)
        time.sleep(2.5)
        print('helpers before the kill:', helpers(), flush=True)
        t_kill = time.time()
        host.kill()
        host.wait()
        print('host killed by its id %d, 2.5 s into a 6 s capture' % host.pid, flush=True)
        end = time.time() + 60
        while time.time() < end and len(sets(t_kill)) < 2:
            time.sleep(0.1)
        for t, plug, on in sets(t_kill):
            print('  Switch.Set %s on=%s at +%.2f s after the kill' % (plug, on, t - t_kill), flush=True)
        time.sleep(1)
        print('records left:', sorted(p.name for p in (state_dir / 'holds').glob('*.json')), flush=True)
    elif case in ('fault', 'unmanaged', 'noplug'):
        stack(case == 'fault')
        until('a capture under way', lambda st: st['completed'] >= 1, 60)
        t_plant = time.time()
        wedge.write_text('planted')
        print('camera planted silent (wedge file) during a capture', flush=True)
        st = until('the fault', lambda st: st['phase'] in ('fault', 'disconnected') and not st['busy'], 60)
        show(st, 'after the fault')
        print('switch requests since the plant:', [(p, on) for _, p, on in sets(t_plant)], flush=True)
        print('wedge file still there:', wedge.exists(), flush=True)
        if case == 'fault':
            # The exposure is uncertain after a failed capture: Reconnect (with the acknowledgement) is the
            # connect request, as the phone page and the desktop offer it.
            command('recover', acknowledge_uncertain=True)
            st = until('ready again', lambda st: st['phase'] == 'ready' and not st['busy'], 60)
            show(st, 'after Reconnect')
            print('switch requests since the plant:', [(p, on) for _, p, on in sets(t_plant)], flush=True)
        else:
            command('recover', acknowledge_uncertain=True)
            st = until('reconnect done', lambda st: not st['busy'] and st['phase'] in
                       ('fault', 'disconnected', 'ready'), 60)
            show(st, 'after Reconnect')
            t_kill = time.time()
            host.kill()
            host.wait()
            print('host killed by its id %d' % host.pid, flush=True)
            time.sleep(12)
            print('switch requests since the plant (12 s after the kill):',
                  [(p, on) for _, p, on in sets(t_plant)], flush=True)
            methods = sorted({e.get('method') for e in plug_log() if 'method' in e})
            print('every plug request the fixture saw, by method:', methods, len(plug_log()), flush=True)
    elif case == 'd2':
        until('host up', lambda st: 'camera_revision' in st)
        command('connect')
        until('ready', lambda st: st['phase'] == 'ready' and not st['busy'])
        command('power_plan', enabled=True)
        until('managed', lambda st: (st.get('power') or {}).get('manage_stack') and not st['busy'])
        wedge.write_text('wedged by the host death')
        t_kill = time.time()
        host.kill()
        host.wait()
        print('camera idle; host killed by its id %d; camera planted wedged' % host.pid, flush=True)
        end = time.time() + 30
        while time.time() < end and not any(p == 'camera' for _, p, on in sets(t_kill)):
            time.sleep(0.1)
        for t, plug, on in sets(t_kill):
            print('  Switch.Set %s on=%s at +%.2f s after the kill' % (plug, on, t - t_kill), flush=True)
        print('wedge cleared by the cut:', not wedge.exists(), flush=True)
        time.sleep(5 - min(5, time.time() - t_kill))
        host = start_host()
        st = until('host up', lambda st: 'camera_revision' in st)
        show(st, 'after the restart (as systemd would, 5 s)')
        until('a plug reading', lambda st: (st.get('power') or {}).get('camera', {}).get('on') is not None)
        t_connect = time.time()
        command('connect')
        st = until('connected', lambda st: st['phase'] in ('ready', 'fault', 'disconnected') and not st['busy']
                   and st['camera_revision'] > 2, 60)
        show(st, 'after one Connect')
        print('switch requests since the Connect:', [(p, on) for _, p, on in sets(t_connect)], flush=True)
        print('host restarts after the kill: 1 (the systemd one)', flush=True)
    elif case == 'handcut':
        until('host up', lambda st: 'camera_revision' in st)
        command('connect')
        until('ready', lambda st: st['phase'] == 'ready' and not st['busy'])
        wedge.write_text('planted')
        st = until('the idle fault', lambda st: st['phase'] == 'fault' and not st['busy'], 30)
        show(st, 'after the camera stopped answering (idle)')
        r = command('connect')
        st = state()
        print('  Connect while the faulted camera is held: %s' % ('refused' if 'error' in r else 'accepted'),
              flush=True)
        t_cut = time.time()
        urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:%d/cut-camera' % plug_port, data=b'{}',
                                                      method='POST'), timeout=5)
        print('camera plug cut by hand (at the fixture)', flush=True)
        st = until('let go', lambda st: not st['connected'], 30)
        print('  host let go %.1f s after the cut' % (time.time() - t_cut), flush=True)
        show(st, 'after the hand cut')
        until('a plug reading', lambda st: (st.get('power') or {}).get('camera', {}).get('on') is not None)
        t_connect = time.time()
        command('connect')
        st = until('connected', lambda st: st['phase'] in ('ready', 'fault', 'disconnected') and not st['busy']
                   and st['connected'], 60)
        show(st, 'after one Connect')
        print('switch requests since the Connect:', [(p, on) for _, p, on in sets(t_connect)], flush=True)
        print('host restarts: 0', flush=True)
    elif case == 'restart':
        until('host up', lambda st: 'camera_revision' in st)
        command('connect')
        until('ready', lambda st: st['phase'] == 'ready' and not st['busy'])
        command('power_plan', enabled=True)
        until('managed', lambda st: (st.get('power') or {}).get('manage_stack') and not st['busy'])
        print('helpers:', helpers(), flush=True)
        host.kill()
        host.wait()
        t_kill = time.time()
        print('host killed by its id %d' % host.pid, flush=True)
        time.sleep(3)
        print('switch requests 3 s after the kill (helper slowed):', sets(t_kill), flush=True)
        t_start = time.time()
        host = start_host()
        st = until('host up', lambda st: 'camera_revision' in st)
        for t, plug, on in sets(t_start):
            print('  Switch.Set %s on=%s at +%.2f s after the restart' % (plug, on, t - t_start), flush=True)
        show(st, 'after the restart')
        print('records left:', sorted(p.name for p in (state_dir / 'holds').glob('*.json')), flush=True)
finally:
    for proc, log in hosts:
        if proc.poll() is None:
            proc.kill()
            proc.wait()
            print('host stopped by its id %d' % proc.pid, flush=True)
        log.close()
    time.sleep(1)
    for pid, cmd in helpers():
        subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
        print('watchdog helper stopped by its id %s' % pid, flush=True)
    fixture.stdin.close()
    fixture.wait(10)
    print('fixture stopped (pid %d, exit %s)' % (fixture.pid, fixture.returncode), flush=True)

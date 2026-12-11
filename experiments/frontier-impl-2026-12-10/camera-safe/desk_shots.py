"""Item 4 in the real desktop: offscreen renders of Capture against the demo host (debug build, simulated plugs),
in the states the camera-safe words appear in.

    python -I desk_shots.py <host exe> <strehl-ui exe> <repo> <work folder> <png folder>

States: `power_cut` (managed power on, the camera silent during a capture: the host cut its power) and `by_hand`
(no plug configured, the same fault, then Reconnect fails). For each: the fixture and the host are started, driven
to the state, the Capture step is rendered offscreen with a scratch LOCALAPPDATA and --capture-settings (nothing
under the owner's folders), the host's state is saved beside the PNG, and every process is stopped by its id.
The GPU lock (README contract 8, with c8b's queue ticket) is held only around the renders.
"""
import json
import os
import pathlib
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request

host_exe, ui_exe, repo, work, pngs = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3]), \
    pathlib.Path(sys.argv[4]), pathlib.Path(sys.argv[5])
pngs.mkdir(parents=True, exist_ok=True)
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
here = pathlib.Path(__file__).parent


class Host:
    def __init__(self, folder, plugs):
        self.folder = folder
        folder.mkdir(parents=True, exist_ok=True)
        (folder / 'state').mkdir(exist_ok=True)
        for p in ('port', 'plugs.jsonl', 'wedge'):
            (folder / p).unlink(missing_ok=True)
        self.fixture = subprocess.Popen([sys.executable, '-I', str(here / 'plug_fixture.py'), str(folder / 'port'),
                                         str(folder / 'plugs.jsonl'), str(folder / 'wedge')], stdin=subprocess.PIPE)
        while not (folder / 'port').exists() or not (folder / 'port').read_text():
            time.sleep(0.05)
        s = socket.socket()
        s.bind(('127.0.0.1', 0))
        self.port = s.getsockname()[1]
        s.close()
        self.key = secrets.token_hex(24)
        config = {'bind': '127.0.0.1:%d' % self.port, 'pairing_key': self.key, 'bridge': str(folder / 'none.exe'),
                  'journal_directory': str(folder / 'journal'),
                  'transfer': {'receiver': '127.0.0.1:9', 'key': 'x', 'lan': '10.42.17.0/24',
                               'ram_directory': str(folder / 'ram'), 'state_directory': str(folder / 'state')}}
        if plugs:
            config['power'] = {'light': {'id': 'shellyplugusg4-00000000000a', 'ip': '10.42.17.23'},
                               'camera': {'id': 'shellyplugusg4-00000000000b', 'ip': '10.42.17.22'},
                               'warmup_seconds': 0}
        (folder / 'headless.json').write_text(json.dumps(config))
        env = dict(os.environ, STREHL_TEST_PLUG_PROXY='http://127.0.0.1:%s' % (folder / 'port').read_text(),
                   STREHL_TEST_CAMERA_WEDGE=str(folder / 'wedge'), STREHL_TEST_CAPTURE_MS='1500')
        self.log = open(folder / 'host.log', 'w')
        self.proc = subprocess.Popen([host_exe, '--config', str(folder / 'headless.json'), '--demo'],
                                     stdout=self.log, stderr=subprocess.STDOUT, env=env)
        print('fixture pid %d, host pid %d' % (self.fixture.pid, self.proc.pid), flush=True)

    def call(self, path, body=None):
        req = urllib.request.Request('http://127.0.0.1:%d%s' % (self.port, path),
                                     data=None if body is None else json.dumps(body).encode(),
                                     headers={'Authorization': 'Bearer ' + self.key,
                                              'Content-Type': 'application/json'})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read())
        except urllib.error.HTTPError as e:
            return {'error': e.code, 'body': e.read().decode(errors='replace')}

    def command(self, op, **fields):
        st = self.call('/api/state')
        r = self.call('/api/command', {'id': secrets.token_hex(4), 'camera_revision': st['camera_revision'],
                                       'plan_revision': st['plan_revision'], 'sequence_id': st['sequence_id'],
                                       'command': dict(op=op, **fields)})
        print('  %s -> %s' % (op, 'ok' if 'error' not in r else r['body'][:200]), flush=True)

    def until(self, what, pred, limit=60):
        end = time.time() + limit
        while time.time() < end:
            try:
                st = self.call('/api/state')
                if pred(st):
                    return st
            except Exception:
                pass
            time.sleep(0.1)
        raise RuntimeError('timeout: ' + what)

    def stop(self):
        if self.proc.poll() is None:
            self.proc.kill()
            self.proc.wait()
            print('host stopped by its id %d' % self.proc.pid, flush=True)
        self.log.close()
        self.fixture.stdin.close()
        self.fixture.wait(10)
        print('fixture stopped (pid %d)' % self.fixture.pid, flush=True)


def to_state(host, managed):
    host.until('up', lambda st: 'camera_revision' in st)
    host.command('connect')
    host.until('ready', lambda st: st['phase'] == 'ready' and not st['busy'])
    if managed:
        host.command('power_plan', enabled=True)
        host.until('managed', lambda st: st['power']['manage_stack'] and not st['busy'])
    for op, kw in [('focus', {'target': 60500}), ('mark', {'start': True}), ('focus', {'target': 60520}),
                   ('mark', {'start': False})]:
        host.command(op, **kw)
        host.until(op, lambda st: not st['busy'])
    host.command('start')
    host.until('a capture', lambda st: st['completed'] >= 1)
    (host.folder / 'wedge').write_text('planted')
    st = host.until('fault', lambda st: st['phase'] in ('fault', 'disconnected') and not st['busy'])
    if not managed:
        host.command('recover', acknowledge_uncertain=True)
        st = host.until('reconnect failed', lambda st: (st.get('failure') or {}).get('not_answering')
                        and not st['busy'])
    return st


def gpu_lock():
    queue = LOCKS / 'queue'
    queue.mkdir(parents=True, exist_ok=True)
    ticket = queue / ('%s-camera-safe.txt' % time.strftime('%Y%m%d%H%M%S'))
    ticket.write_text('camera-safe desk shots\n')
    try:
        while True:
            now = time.time()
            older = [t for t in queue.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                     and t.name < ticket.name]
            if not older:
                try:
                    (LOCKS / 'gpu.lock').mkdir()
                    break
                except FileExistsError:
                    pass
            time.sleep(30)
    finally:
        ticket.unlink(missing_ok=True)
    (LOCKS / 'gpu.lock' / 'owner.txt').write_text('camera-safe %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))


hosts, rcs = [], []
local = work / 'local'
local.mkdir(parents=True, exist_ok=True)
try:
    ready = []
    for name, managed, plugs in [('power_cut', True, True), ('by_hand', False, False)]:
        h = Host(work / name, plugs)
        hosts.append(h)
        st = to_state(h, managed)
        (pngs / ('%s-state.json' % name)).write_text(json.dumps(
            {k: st.get(k) for k in ('phase', 'connected', 'failure', 'message')}, indent=1))
        print(name, 'failure:', (st.get('failure') or {}).get('message'), flush=True)
        settings = work / name / 'capture.json'
        settings.write_text(json.dumps({'controller': 'http://127.0.0.1:%d' % h.port, 'pairing_key': h.key,
                                        'lan': '10.42.17.0/24',
                                        'receiver_config': str(work / name / 'receiver.json')}))
        ready.append((name, settings))
    env = dict(os.environ, LOCALAPPDATA=str(local))
    for k in [k for k in env if k.startswith('STREHL_')]:
        del env[k]
    gpu_lock()
    try:
        for name, settings in ready:
            for route, size in [('capture', '1440x940')]:
                png = pngs / ('%s-%s.png' % (name, route))
                cmd = [sys.executable, '-I', str(repo / 'scripts' / 'strehl-control.py'), '--exe', ui_exe,
                       'screenshot', '--capture', '--route', route, '--capture-settings', str(settings),
                       '--size', size, '--png', str(png)]
                rc = subprocess.run(cmd, env=env).returncode
                rcs.append(rc)
                print(name, route, 'exit', rc, flush=True)
    finally:
        shutil.rmtree(LOCKS / 'gpu.lock', ignore_errors=True)
        print('GPU lock released', flush=True)
finally:
    for h in hosts:
        h.stop()
    # Watchdog helpers started for these hosts (a record whose plugs no longer answer keeps them going).
    ps = ('Get-CimInstance Win32_Process | Where-Object { $_.CommandLine -like "*--hold-watchdog*" -and '
          '$_.CommandLine -like "*%s*" } | ForEach-Object { "$($_.ProcessId)`t$($_.CommandLine)" }'
          % str(work).replace('/', '\\'))
    out = subprocess.run(['powershell', '-NoProfile', '-Command', ps], capture_output=True, text=True).stdout
    for line in out.splitlines():
        pid, _, cmd = line.partition('\t')
        if 'strehl-capture-headless' in cmd.split('--hold-watchdog')[0]:
            subprocess.run(['taskkill', '/PID', pid, '/F'], capture_output=True)
            print('watchdog helper stopped by its id %s' % pid, flush=True)
sys.exit(max(rcs) if rcs else 1)

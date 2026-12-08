"""Fixes lane, item 1: the desktop's camera chip against the host's simulator, offscreen.

  python ui-exercise.py <strehl-ui.exe> <strehl-capture-headless.exe> <scratch folder>

Starts the host's simulator (`--demo`: never opens a camera) on 127.0.0.1 with scratch folders and a
fresh pairing key, and the desktop with LOCALAPPDATA pointed at the scratch folder and every STREHL_*
removed (the owner's settings, catalog and receiver are never read or written). Without a power plug
the simulator's camera age counts from its connection, a lower bound: the warm-up must be offered,
not imposed. Steps:
  1. a headless desktop session opens Capture, connects the simulated camera and waits for it; its snapshot's
     host warmth is recorded;
  2. an offscreen screenshot of Capture (offered);
  3. the session sends `warm_up_wait {wait: true}` (what the chip's click sends) and records the
     host's warmth;
  4. a second screenshot (asked); 5. `wait: false` and the warmth again.
Writes warmth.json and the two PNGs in the scratch folder. Prints no key. Stops only the
processes it started.
"""
import json
import os
import pathlib
import secrets
import socket
import subprocess
import sys
import time
import uuid

ROOT = pathlib.Path(__file__).resolve().parents[3]
ui, host_exe, scratch = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
scratch.mkdir(parents=True, exist_ok=True)
state = scratch / 'state'
app = state / 'Strehl'
app.mkdir(parents=True, exist_ok=True)
with socket.socket() as s:
    s.bind(('127.0.0.1', 0))
    port = s.getsockname()[1]
key = secrets.token_hex(24)
lan = '10.0.0.0/24'
host_cfg = scratch / 'host.json'
host_cfg.write_text(json.dumps({
    'bind': '127.0.0.1:%d' % port, 'pairing_key': key, 'bridge': str(scratch / 'no-bridge.exe'),
    'journal_directory': str(scratch / 'host-journal'),
    'transfer': {'receiver': 'http://127.0.0.1:9', 'key': '', 'lan': lan,
                 'ram_directory': str(scratch / 'ram'), 'state_directory': str(scratch / 'host-state')}}))
settings = app / 'capture.json'
settings.write_text(json.dumps({'controller': 'http://127.0.0.1:%d' % port, 'pairing_key': key, 'lan': lan,
                                'receiver_config': str(state / 'StrehlCaptureReceiver' / 'receiver.json')}))
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['LOCALAPPDATA'] = str(state)
host = subprocess.Popen([host_exe, '--config', str(host_cfg), '--demo'], env=env,
                        stdout=open(scratch / 'host.log', 'w'), stderr=subprocess.STDOUT)
session = scratch / 'ready.json'
ctl = [sys.executable, str(ROOT / 'scripts/strehl-control.py'), '--exe', ui, '--timeout', '90']


def run(args, stdin=None, with_session=True):
    cmd = ctl + (['--session-file', str(session)] if with_session else []) + args
    r = subprocess.run(cmd, input=stdin, capture_output=True, text=True, env=env)
    if r.returncode != 0:
        raise RuntimeError('control %s failed: %s' % (args[0], (r.stdout + r.stderr)[-800:]))
    return json.loads(r.stdout) if r.stdout.strip() else None


def snap():
    d = run(['snapshot'])['data']
    r = d['result']
    r['revision'] = d['revision']
    return r


def call(command):
    req = json.dumps({'expected_revision': snap()['revision'], 'command': command})
    return run(['call', '--request', '-'], stdin=req)


def capture_command(command):
    st = snap()['capture']['state']
    req = {'id': str(uuid.uuid4()), 'camera_revision': st['camera_revision'], 'plan_revision': st['plan_revision'],
           'sequence_id': st['sequence_id'], 'command': command}
    return call({'operation': 'capture_command', 'request': req})


def until(pred, timeout, what):
    end_at = time.time() + timeout
    while time.time() < end_at:
        d = snap()
        if pred(d):
            return d
        time.sleep(1.0)
    (scratch / 'last-snapshot.json').write_text(json.dumps(d.get('capture'), indent=1))
    raise RuntimeError('timed out waiting for ' + what)


def warmth(d):
    st = d['capture']['state']
    return {k: st.get(k) for k in ('camera_warmth', 'capabilities')} | {'program_warm_up_wait_s': (st.get('program') or {}).get('warm_up_wait_s')}


def shot(name):
    png = scratch / (name + '.png')
    r = subprocess.run(ctl + ['screenshot', '--route', 'capture', '--capture-settings', str(settings), '--catalog',
                              str(scratch / ('shot-%s.projects.json' % name)), '--output-dir', str(scratch / 'out'),
                              '--png', str(png), '--size', '1680x1050'],
                       capture_output=True, text=True, env=env)
    return {'png': str(png), 'exit': r.returncode, 'exists': png.exists(), 'tail': (r.stdout + r.stderr)[-300:]}


record = {'port': port}
try:
    run(['launch', '--capture', '--capture-settings', str(settings), '--output-dir', str(scratch / 'out'),
         '--catalog', str(scratch / 'session.projects.json')])
    try:
        call({'operation': 'open_capture'})
        until(lambda d: (d['capture'].get('state') or {}).get('capabilities'), 60, 'the host')
        capture_command({'op': 'connect'})
        d = until(lambda d: (d['capture'].get('state') or {}).get('camera_warmth'), 120, 'the camera warmth')
        record['offered'] = warmth(d)
        record['shot_offered'] = shot('chip-offered')
        capture_command({'op': 'warm_up_wait', 'wait': True})
        d = until(lambda d: (d['capture']['state'].get('camera_warmth') or {}).get('wait_requested'), 30, 'the ask')
        record['asked'] = warmth(d)
        record['shot_asked'] = shot('chip-asked')
        capture_command({'op': 'warm_up_wait', 'wait': False})
        d = until(lambda d: not (d['capture']['state'].get('camera_warmth') or {}).get('wait_requested'), 30, 'withdrawn')
        record['withdrawn'] = warmth(d)
    finally:
        try:
            run(['shutdown'])
        except Exception as e:  # noqa: BLE001
            record['shutdown_error'] = str(e)
finally:
    host.terminate()
    host.wait(timeout=20)
(scratch / 'warmth.json').write_text(json.dumps(record, indent=1) + '\n')
print(json.dumps(record, indent=1)[:4000])

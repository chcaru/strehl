"""qf-lightwarn, powerwords: the host's standing messages in the real desktop, through scripts/strehl-control.py.

    python -I pw-shots.py <desktop exe> <work dir> <png dir>

Under the lock (run-lw.py's acquire). LOCALAPPDATA, catalog, capture settings, receiver settings are in <work>;
no host, plug, camera or Pi is reached: the "host" is this script's own server on 127.0.0.1.
1. Fixtures (`--capture-fixture`), offscreen: in flight, ended, beside a light warning, waiting for the PC, a fault on
   the plan, glance.
2. A headless desktop against the stand-in host, whose state this script changes: nothing standing, the camera's plug,
   the light's plug, a wait for the PC, a fault with every new field, cleared; then a host that sends none of the new
   fields; then a host that answers late once, and one that stops answering and comes back. After each change `capture.plan_view.standing`, the rig's notices and the host's own words are compared.
3. The offscreen screenshot against that same stand-in host (its words over the wire), in flight and faulted.
Writes <work>/pw-shots.json.
"""
import http.server
import importlib.util
import json
import os
import pathlib
import subprocess
import sys
import threading
import time

HERE = pathlib.Path(__file__).parent
spec = importlib.util.spec_from_file_location('R', HERE / 'run-lw.py')
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)
CTL = HERE.resolve().parents[2] / 'scripts' / 'strehl-control.py'

CAMERA = ('The camera may still be on: its plug did not answer the switch-off; trying again every 15 s (Camera plug did '
          'not answer: 6 tries over 23 s: Could not verify the configured Camera Shelly on the LAN: operation timed out)')
LIGHT = CAMERA.replace('The camera may', 'The studio light may').replace('Camera', 'Light')
PC = ('Waiting for PC receiver: it did not say how much space is free (operation timed out). No new exposure until it '
      'answers. Keep the Pi powered; pending RAWs stay in RAM.')
REASON = ('The PC receiver has not answered for 180 s: its free space is not known, so no new exposure. RAWs not yet '
          'saved stay in Pi RAM. Restore the receiver and use Reconnect camera')
FAULT = REASON + ('. The camera stays on for 10 minutes so that you can reconnect; then Strehl switches it off. 7 RAWs '
                  'that are not on the PC yet are kept on the Pi: do not switch the Pi off.')


def base(new):
    """The state of a host in a capture; `new`: with the fields of 2026-12-21."""
    s = {'camera_revision': 4, 'plan_revision': 3, 'sequence_id': 2, 'phase': 'capturing', 'connected': True,
         'busy': False, 'editable': False, 'message': 'Plane 61 of 96', 'demo': False, 'camera_model': 'ILCE-7CR',
         'usb_speed_mbps': 5000, 'position': 37520, 'start_set': True, 'end_set': True, 'planned': 96,
         'plan': {'start': 37100, 'end': 37764, 'step': 7, 'settle_ms': 500, 'approach': 128, 'capture_timeout_s': 120},
         'shots_per_plane': 4, 'completed': 61, 'total': 96, 'pending_control': 0, 'error_correction': True,
         'timer': {'label': '5:42', 'elapsed': 341.6, 'remaining': 198.0, 'finished': False, 'paused': False},
         'preview': {'available': False, 'fresh': False},
         'storage': {'mode': 'host-pc', 'state': 'saved', 'message': 'RAW verified and saved on PC',
                     'free_bytes': 371000000000, 'captured_frames': 244, 'saved_frames': 242, 'pending_frames': 2},
         'power': {'light': {'on': True, 'watts': 41.0}, 'camera': {'on': True, 'watts': 2.1}, 'available': False,
                   'manage_stack': True, 'can_manage': False, 'warmup_seconds': 5}}
    if new:
        s['power'].update(error=None, camera_off_in_s=None)
        s['storage']['held_raws'] = 2
        s['failure'] = None
    return s


def fault(new):
    s = base(new)
    s.update(phase='fault', message=REASON)
    s['failure'] = {'message': FAULT if new else REASON, 'exposure_uncertain': False, 'can_reconnect': True}
    if new:
        s['failure']['reason'] = REASON
        s['power']['camera_off_in_s'] = 540
        s['storage']['held_raws'] = 7
    return s


def change(new=True, **kw):
    s = base(new)
    for k, v in kw.items():
        s[k] = {**s[k], **v} if isinstance(v, dict) else v
    return s


STATE = {'now': base(True), 'mute': 0.0}


class Host(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        if time.time() < STATE['mute']:  # no answer: the desktop gives up after 3 s
            time.sleep(3.5)
            self.close_connection = True
            return
        ok = self.path == '/api/state'
        body = json.dumps(STATE['now'] if ok else {'error': 'not in this stand-in'}).encode()
        self.send_response(200 if ok else 404)
        self.send_header('Content-Type', 'application/json')
        self.send_header('Content-Length', str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main():
    ui, work, png = (pathlib.Path(a).resolve() for a in sys.argv[1:4])
    R.refuse_owner_area(work, png)
    work.mkdir(parents=True)
    png.mkdir(parents=True, exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['LOCALAPPDATA'] = str(work / 'local')
    (work / 'local').mkdir()
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Host)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    settings = work / 'settings' / 'capture.json'
    settings.parent.mkdir()
    settings.write_text(json.dumps({'controller': 'http://127.0.0.1:%d' % server.server_port, 'pairing_key': '0' * 48,
                                    'lan': '10.0.0.0/24', 'receiver_config': str(work / 'settings' / 'receiver.json')}))
    (work / 'settings' / 'receiver.runs.json').write_text('{}')
    out = {'ui_sha256': R.sha(ui), 'shots': {}, 'steps': []}

    def ctl(*args, session=None, timeout=120):
        cmd = [sys.executable, '-I', str(CTL), '--exe', str(ui)]
        if session:
            cmd += ['--session-file', str(session)]
        r = subprocess.run(cmd + ['--timeout', str(timeout), *args], capture_output=True, text=True, env=env,
                           timeout=timeout + 120)
        return r.returncode, r.stdout, r.stderr

    def shot(name, *args, route='capture', size='1680x1050'):
        rc, o, e = ctl('screenshot', '--route', route, '--capture-settings', str(settings), '--size', size, '--png',
                       str(png / name), '--catalog', str(work / (name + '.projects.json')), *args)
        out['shots'][name] = [rc, e.strip()[-300:]]
        print(name, rc, flush=True)

    ticket = R.acquire('pw-shots')
    try:
        for fixture in ('flight', 'flight+power', 'flight+power-light', 'flight+power-done', 'flight+pc-wait',
                        'plan+power', 'plan+fault', 'glance+power', 'glance+pc-wait', 'glance+fault',
                        'flight+silent', 'glance+silent', 'flight+light', 'flight+light-done', 'glance+light'):
            shot('pw-%s.png' % fixture.replace('+', '-'), '--capture-fixture', fixture)
        session = work / 'session' / 'ready.json'
        session.parent.mkdir()
        rc, o, e = ctl('launch', '--capture', '--capture-settings', str(settings), '--catalog',
                       str(work / 'live.projects.json'), '--output-dir', str(work / 'results'), session=session)
        out['launch'] = [rc, e.strip()[-300:]]
        steps = [('nothing stands', base(True), []),
                 ('camera plug', change(power={'error': CAMERA}), [CAMERA]),
                 ('cleared', base(True), []),
                 ('light plug', change(power={'error': LIGHT}), [LIGHT]),
                 ('camera and light plug', change(power={'error': CAMERA + '. ' + LIGHT}), [CAMERA + '. ' + LIGHT]),
                 ('waiting for the PC', change(storage={'state': 'waiting_for_pc', 'message': PC}), [PC]),
                 ('ended, camera plug', change(phase='complete', completed=96, power={'error': CAMERA}), [CAMERA]),
                 ('fault, every new field', fault(True), [FAULT + ' The camera goes off at ']),
                 ('cleared again', base(True), []),
                 ('older host: nothing', base(False), []),
                 ('older host: camera plug', change(False, power={'error': CAMERA}), [CAMERA]),
                 ('older host: fault', fault(False), [REASON]),
                 ('older host: cleared', base(False), []),
                 ('one late reply', 5, []),
                 ('silent for 16 s', 16, ['No answer since ']),
                 ('answers again', base(True), [])]
        for name, state, want in steps if rc == 0 else []:
            if isinstance(state, int):
                STATE['mute'] = time.time() + state
                time.sleep(max(4, state - 3))
            else:
                STATE['now'] = state
                time.sleep(8 if name == 'answers again' else 4)
            r2, o2, e2 = ctl('snapshot', session=session)
            snap = json.loads(o2).get('data', {}).get('result', {}) if r2 == 0 else {}
            cap = snap.get('capture') or {}
            got = [s['text'] for s in (cap.get('plan_view') or {}).get('standing', ['?'])]
            told = [n['text'][:60] for n in snap.get('notices') or [] if not n['resolved']]
            good = len(got) == len(want) and all(g.startswith(w) for g, w in zip(got, want)) \
                and cap.get('host_state_error') is None and cap.get('online') is not (name in ('silent for 16 s', 'one late reply'))
            out['steps'].append({'step': name, 'ok': good, 'standing': got, 'told_in_top_bar': told,
                                 'host_state_error': cap.get('host_state_error')})
            print(name, good, flush=True)
        out['shutdown'] = ctl('shutdown', session=session)[0]
        STATE['now'] = change(power={'error': CAMERA})
        shot('pw-wire-power.png')
        STATE['now'] = change(False, storage={'state': 'waiting_for_pc', 'message': PC})
        shot('pw-wire-older-host-pc-wait.png')
        STATE['now'] = fault(True)
        shot('pw-wire-fault.png')
    finally:
        R.release(ticket)
        (work / 'pw-shots.json').write_text(json.dumps(out, indent=1), encoding='utf-8')
    print('steps ok', sum(s['ok'] for s in out['steps']), 'of', len(out['steps']))


if __name__ == '__main__':
    main()

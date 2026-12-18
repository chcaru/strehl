"""Candidate 19, step 1: the cross cells neither lane could run alone (cap-words with no-drop), on a real headless
test desktop against the real `strehl-capture-headless --demo` on a scratch port. Built from lane no-drop's driver
(`no-drop/drive.py`) and lane cap-words' live script (`cap-words/live-cap.py`): Heating is the hold fixture (a state
file, never an appliance); each test desktop is a scratch build started only through `rig-night/launch.py`
(scratch settings, library, LOCALAPPDATA; `scratchguard.py` checks). The desktop reaches the host through a small
proxy that logs each command it forwards and can hold back lens moves. No receiver runs: the receiver registry is a
scratch file naming the host's own run folder. Nothing reaches the real host, the receiver or the rig.

    python -I cross19.py BINS EXE ROOT CELL OUT.json [on|off]

CELL:
- `a`, cap words while requests wait: a host hold (`on: host`, settle 45 s, cap 1 minute) kept after a 3-plane stack
  the driver runs on the host; then a 1,500-plane plan; the desktop is launched and calibrates as soon as it takes
  the request (the pass's hold request goes first, its first move waits behind it). Read every second for 75 s: the
  host's row, the desktop's cap line and hold lines, the lens's moves, the pass's stage, the requests waiting.
- `b`, at the cap during a capture: a host hold (settle 0, cap 1 minute), a 1,500-plane plan, `start_capture` through
  the desktop, the run folder registered. Read until the desktop's hold line names the plane (or 40 s after the
  host's row reads `ended: cap`). Then the proxy holds each lens move back 3 s (C19_DELAY), two lens moves are sent through the
  desktop (the second waits behind the first), and Stop at once (`capture_command` `stop`): the requests waiting,
  the order the proxy saw, and when the host left `capturing`.
- `c`, clean close with a kept hold, reopen, calibrate: a desktop hold (`on: desktop`, settle 30 s, cap 1 minute,
  the host's wait 41 s); a first desktop takes a 3-plane stack (its hold kept); its words are read; a 1,500-plane
  plan is marked and read again; it is shut down cleanly; a second desktop is launched at once and calibrates as
  soon as it can: when the host's row reads held, the desktop the host asked, and the second desktop's cap line.
- `d` (step 2), a release still waiting when a calibration pass ends: a host hold (settle 5 s, cap 5 minutes); the
  desktop calibrates at once; once the pass holds the hold standing, the proxy holds lens moves back (C19_DELAY,
  1.5 s); with a move in flight, Release standing and a Mark start through the desktop (both wait), then
  `stop_calibration`. The release must reach the host and the row read released; the mark must not be sent.
C19_RECEIVER=run runs a scratch receiver (step 2; see below).
The last argument `off` sets STREHL_CAP_WORDS, STREHL_REQUEST_QUEUE and STREHL_HOLD_LEAVING off for the desktops.
"""
import http.server
import importlib.util
import json
import os
import pathlib
import shutil
import socketserver
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

bins, exe, root, cell, outp = sys.argv[1:6]
switch = sys.argv[6] if len(sys.argv) > 6 else 'on'
HERE = pathlib.Path(__file__).resolve().parent
EXPS = HERE.parents[1]
REPO = HERE.parents[3]
RIG = EXPS / 'rig-night'
sys.path.insert(0, str(RIG))
import scratchguard as G  # noqa: E402

spec = importlib.util.spec_from_file_location('e2e', str(EXPS / 'c8a' / 'e2e-holds.py'))
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)


class Proxy:
    """Forwards every request to the host; logs each POST's command op; holds lens moves back while `delay` > 0."""

    def __init__(self, target):
        self.target, self.posts, self.delay, self.lock = target, [], 0.0, threading.Lock()
        outer = self

        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def fwd(self, method):
                n = int(self.headers.get('Content-Length') or 0)
                body = self.rfile.read(n) if n else None
                if method == 'POST':
                    try:
                        op = (json.loads(body or b'{}').get('command') or {}).get('op')
                    except ValueError:
                        op = None
                    with outer.lock:
                        outer.posts.append((round(time.time(), 3), self.path, op))
                    if op == 'focus' and outer.delay:
                        time.sleep(outer.delay)
                req = urllib.request.Request(outer.target + self.path, data=body, method=method)
                for k in ('Authorization', 'Content-Type'):
                    if self.headers.get(k):
                        req.add_header(k, self.headers[k])
                try:
                    r = urllib.request.urlopen(req, timeout=60)
                    code, data, ctype = r.status, r.read(), r.headers.get('Content-Type')
                except urllib.error.HTTPError as e:
                    code, data, ctype = e.code, e.read(), e.headers.get('Content-Type')
                except Exception:  # noqa: BLE001
                    code, data, ctype = 502, b'', None
                self.send_response(code)
                if ctype:
                    self.send_header('Content-Type', ctype)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)

            def do_GET(self):
                self.fwd('GET')

            def do_POST(self):
                self.fwd('POST')

        class S(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True

        self.server = S(('127.0.0.1', 0), H)
        self.port = self.server.server_address[1]
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def url(self):
        return f'http://127.0.0.1:{self.port}'


base = pathlib.Path(root) / cell
if base.exists():
    shutil.rmtree(base)
(base / 'settings').mkdir(parents=True)
(base / 'local').mkdir()
(base / 'reg').mkdir()
G.check('candidate 19 scratch', base)
st = str(base / 'fixture')
if cell == 'c':
    fx = e2e.fixture_entry(bins, 'Heating', st)
    with open(base / 'settings' / 'holds.json', 'w') as f:
        json.dump({'holds': [dict(name='Heating', hold=fx['hold'], release=fx['release'], check=fx['check'],
                                  timeout_s=10)]}, f)
    host_hold = dict(name='Heating', route='command', on='desktop', on_fail='stop', settle_s=30, timeout_s=13,
                     max_minutes=1)
else:
    host_hold = e2e.fixture_entry(bins, 'Heating', st)
    host_hold.update(settle_s={'a': 45, 'd': 5}.get(cell, 0), max_minutes=5 if cell == 'd' else 1,
                     on_fail='continue')
h = e2e.Host(bins, str(base / 'host'), [host_hold], 'helper')
h.start()
proxy = Proxy(h.url())
# C19_RECEIVER: `refuse` (the default; a receiver configured on a port nothing listens on) or `run` (step 2: a
# scratch receiver of this run's own, the test build's `--capture-receiver` with this run's scratch LOCALAPPDATA and
# library folder, stopped at the end, as the owner's PC always has one). Cell b always uses `refuse`: it names the
# host's own run folder in the registry file, which a running receiver would rewrite.
receiver_mode = 'refuse' if cell == 'b' else os.environ.get('C19_RECEIVER', 'refuse')
receiver_proc = None
receiver = base / 'reg' / 'receiver.json'
receiver.write_text(json.dumps({"bind": f"127.0.0.1:{e2e.free_port()}", "lan": "10.0.0.0/24",
                                "key": "x" * (64 if receiver_mode == 'run' else 32),
                                "folder": str(base / 'reg' / 'runs'), "compress_raw": True}))
if receiver_mode == 'run':
    (base / 'reg' / 'runs').mkdir()
else:
    (base / 'reg' / 'receiver.runs.json').write_text('{}')
with open(base / 'settings' / 'capture.json', 'w') as f:
    json.dump({'controller': proxy.url(), 'pairing_key': h.key, 'lan': '10.0.0.0/24',
               'receiver_config': str(receiver)}, f)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['STREHL_RIG_SCR'] = str(base)
if switch == 'off':
    env.update(STREHL_CAP_WORDS='off', STREHL_REQUEST_QUEUE='off', STREHL_HOLD_LEAVING='off')
if receiver_mode == 'run':
    renv = dict(env)
    renv['LOCALAPPDATA'] = str(G.check('receiver LOCALAPPDATA', base / 'local'))
    G.check('receiver folder', base / 'reg')
    receiver_proc = subprocess.Popen([exe, '--capture-receiver', '--config', str(receiver), '--capture-settings',
                                      str(base / 'settings' / 'capture.json')], env=renv,
                                     stdout=open(base / 'reg' / 'receiver.log', 'ab'), stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL)


def ctl_for(name):
    session = base / 'desk' / (name + '.json')
    cmd = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file',
           str(session), '--timeout', '60']

    def ctl(*args, stdin=None):
        p = subprocess.run(cmd + list(args), capture_output=True, text=True, input=stdin, env=env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, (p.stdout + p.stderr)[-300:]
    return ctl


def call(ctl, command):
    code, snap = ctl('snapshot')
    rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
    return ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev, 'command': command}))


def capture(ctl):
    code, snap = ctl('snapshot')
    try:
        d = snap['data']
        return (d.get('result') or d).get('capture') or {}
    except (KeyError, TypeError, AttributeError):
        return {}


def words(ctl):
    code, v = ctl('plan-view')
    pv = ((v.get('data') or {}).get('plan_view') or {}) if isinstance(v, dict) else {}
    holds = pv.get('holds') or {}
    return {'caps': holds.get('caps'), 'held': holds.get('held'), 'standing': holds.get('standing'),
            'alerts': holds.get('alerts')}


def look(ctl):
    c = capture(ctl)
    p = ((c.get('tools') or {}).get('calibration') or {}).get('pass') or {}
    return dict(stage=p.get('stage'), error=p.get('error'), command_error=c.get('command_error'),
                queued=c.get('queued_requests'), pending=c.get('pending'), notice=c.get('notice'),
                tool_error=((c.get('tools') or {}).get('calibration') or {}).get('error'))


def launch(name):
    t0 = time.time()
    lr = subprocess.run([sys.executable, str(RIG / 'launch.py'), name, '--scratch-local', str(base / 'local'),
                         '--exe', exe], capture_output=True, text=True, env=env)
    end = time.time() + 30
    while time.time() < end:
        c = capture(ctl_for(name))
        if (c.get('state') or {}).get('connected'):
            break
        time.sleep(0.3)
    return (lr.stdout + lr.stderr).strip()[-200:], round(time.time() - t0, 2)


def row():
    r = next((x for x in (h.state().get('holds') or {}).get('active') or [] if x.get('name') == 'Heating'), None)
    return {k: (r or {}).get(k) for k in ('state', 'ended', 'standing', 'failure', 'until_unix_ms')}


def requests_of_host():
    return [dict(action=q.get('action'), desktop=(q.get('desktop') or '')[:8])
            for q in (h.state().get('holds') or {}).get('desktop_requests') or []]


def calibrate_at_once(ctl, t0):
    tries = 0
    while True:
        tries += 1
        code, out = call(ctl, {'operation': 'calibrate'})
        if code == 0 or time.time() - t0 > 30:
            return [code, tries, round(time.time() - t0, 2), str(out)[-160:]]
        time.sleep(0.2)


def mark_plan(planes):
    s = h.state()
    here = s['position']
    h.command({'op': 'mark', 'start': True})
    h.command({'op': 'focus', 'target': here + planes - 1})
    h.until('moved', lambda s: s['position'] == here + planes - 1 and s['phase'] in ('ready', 'complete') and not s['busy'], 180)
    h.command({'op': 'mark', 'start': False})


def host_stack(planes):
    mark_plan(planes)
    before = h.state()['sequence_id']
    h.command({'op': 'start'})
    h.until('done', lambda s: s['sequence_id'] > before and s['phase'] in ('ready', 'complete') and not s['busy'], 180)


def watch(ctl, seconds, t0, stop_when=None):
    seen, last, moves, pos0 = [], None, 0, h.state().get('position')
    while time.time() - t0 < seconds:
        s = h.state()
        if s.get('position') != pos0:
            moves += 1
            pos0 = s.get('position')
        cur = dict(row=row(), words=words(ctl), look=look(ctl), phase=s.get('phase'), requests=requests_of_host())
        key = json.dumps(cur, sort_keys=True)
        if key != last:
            seen.append(dict(s=round(time.time() - t0, 1), moves=moves, **cur))
            last = key
        if stop_when and stop_when(cur):
            break
        time.sleep(1.0)
    return seen, moves


r = dict(cell=cell, switch=switch, exe=exe)
r['host_load_before'] = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True,
                                       text=True).stdout.strip()
names = []
try:
    h.command({'op': 'connect'})
    h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    if cell == 'a':
        host_stack(3)
        r['row_after_stack'] = row()
        mark_plan(1500)
        r['row_before_launch'] = row()
        names.append('a')
        ctl = ctl_for('a')
        r['launch'], r['launch_s'] = launch('a')
        t0 = time.time()
        r['calibrate'] = calibrate_at_once(ctl, t0)
        r['seen'], r['moves'] = watch(ctl, 75, t0)
    elif cell == 'b':
        mark_plan(1500)
        names.append('b')
        ctl = ctl_for('b')
        r['launch'], r['launch_s'] = launch('b')
        time.sleep(2)
        r['words_before'] = words(ctl)
        before = h.state()['sequence_id']
        t0 = time.time()
        r['start'] = call(ctl, {'operation': 'start_capture', 'guide_frames': False, 'subject': 'candidate 19 cap'})
        h.until('running', lambda s: s['sequence_id'] > before, 60)
        run = None
        end = time.time() + 30
        while run is None and time.time() < end:
            rs = [str(p.parent) for p in (base / 'host' / 'journals').rglob('events.jsonl')]
            run = sorted(rs)[-1] if rs else None
            time.sleep(0.2)
        (base / 'reg' / 'receiver.runs.json').write_text(json.dumps({'run': run}))
        r['run'] = run
        capped = {}

        def at_plane(cur):
            if cur['row'].get('ended') == 'cap' and 'at' not in capped:
                capped['at'] = time.time()
            held = cur['words'].get('held') or []
            named = any('planes from' in x for x in held if isinstance(x, str))
            return named or ('at' in capped and time.time() - capped['at'] > 40)
        r['seen'], _ = watch(ctl, 240, t0, at_plane)
        r['capped_after_s'] = round(capped['at'] - t0, 1) if 'at' in capped else None
        hs = h.state()
        r['phase_before_stop'] = hs.get('phase')
        proxy.delay = float(os.environ.get('C19_DELAY') or 3.0)
        tq = time.time()
        moves = []
        for delta in (5, 10):
            hs = h.state()
            req = {'id': 'c19-move-%d' % int(time.time() * 1e6), 'camera_revision': hs['camera_revision'],
                   'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'],
                   'command': {'op': 'focus', 'target': int(hs['position']) + delta}}
            moves.append(call(ctl, {'operation': 'capture_command', 'request': req}))
        r['moves_sent'] = [[m[0], str(m[1])[-120:]] for m in moves]
        r['waiting_before_stop'] = look(ctl)
        r['words_while_waiting'] = words(ctl)
        hs = h.state()
        req = {'id': 'c19-stop-%d' % int(time.time() * 1e6), 'camera_revision': hs['camera_revision'],
               'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'], 'command': {'op': 'stop'}}
        ts = time.time()
        stop = call(ctl, {'operation': 'capture_command', 'request': req})
        r['stop'] = [stop[0], str(stop[1])[-160:]]
        end = time.time() + 30
        while time.time() < end and h.state().get('phase') == 'capturing':
            time.sleep(0.2)
        r['left_capturing_after_stop_s'] = round(time.time() - ts, 2)
        r['phase_after_stop'] = h.state().get('phase')
        time.sleep(4)
        proxy.delay = 0
        r['after_stop'] = look(ctl)
        r['words_after_stop'] = words(ctl)
        r['posts_from_queue_test'] = [p for p in proxy.posts if p[0] >= tq - 0.5]
        marks = []
        if run:
            for line in pathlib.Path(run, 'events.jsonl').read_text(errors='replace').splitlines():
                if '"hold_marked"' in line:
                    try:
                        marks.append(json.loads(line).get('data'))
                    except ValueError:
                        pass
        r['journal_marks'] = marks
    elif cell == 'c':
        names.append('c-first')
        ctl1 = ctl_for('c-first')
        r['first_launch'], r['first_launch_s'] = launch('c-first')
        mark_plan(3)
        time.sleep(3)  # the desktop reads the marks on its next state read
        before = h.state()['sequence_id']
        r['first_start'] = call(ctl1, {'operation': 'start_capture', 'guide_frames': False, 'subject': 'c19 kept'})
        r['first_start'] = [r['first_start'][0], str(r['first_start'][1])[-600:]]
        r['first_after_start'] = dict(look=look(ctl1), words=words(ctl1), phase=h.state().get('phase'), message=h.state().get('message'))
        h.until('done', lambda s: s['sequence_id'] > before and s['phase'] in ('ready', 'complete') and not s['busy'], 180)
        time.sleep(2)
        r['row_after_stack'] = row()
        mark_plan(1500)
        time.sleep(3)
        r['words_before_close'] = words(ctl1)
        r['row_before_close'] = row()
        tc = time.time()
        r['first_shutdown'] = ctl1('shutdown')[0]
        r['shutdown_s'] = round(time.time() - tc, 2)
        r['row_after_close'] = row()
        names.append('c')
        ctl = ctl_for('c')
        r['launch'], r['launch_s'] = launch('c')
        t0 = time.time()
        r['reopened_after_close_s'] = round(t0 - tc, 2)
        r['calibrate'] = calibrate_at_once(ctl, t0)
        held = {}

        def held_then(cur):
            if cur['row'].get('state') == 'held' and 'at' not in held:
                held['at'] = time.time()
            return 'at' in held and time.time() - held['at'] > 8
        r['seen'], r['moves'] = watch(ctl, 60, t0, held_then)
        r['held_after_calibrate_s'] = round(held['at'] - t0, 2) if 'at' in held else None
        r['fixture_log'] = e2e.read(st + '.log').splitlines()[-6:]
    elif cell == 'd':
        # Step 2 (no-drop's second review, finding A): a release pressed during a calibration pass and still
        # waiting when the pass ends goes out, and the hold is released; a mark waiting with it is not sent.
        names.append('d')
        ctl = ctl_for('d')
        r['launch'], r['launch_s'] = launch('d')
        t0 = time.time()
        r['calibrate'] = calibrate_at_once(ctl, t0)
        end = time.time() + 40
        while time.time() < end and not (row().get('state') == 'held' and row().get('standing')):
            time.sleep(0.25)
        r['row_standing'] = row()
        r['standing_after_s'] = round(time.time() - t0, 2)
        r['words_standing'] = words(ctl)
        delay = float(os.environ.get('C19_DELAY') or 1.5)
        proxy.delay = delay
        td = time.time()
        end = time.time() + 20
        while time.time() < end and not any(p[2] == 'focus' and p[0] >= td for p in proxy.posts):
            time.sleep(0.02)
        tf = next((p[0] for p in proxy.posts if p[2] == 'focus' and p[0] >= td), None)
        r['move_in_flight_at_s'] = round(tf - t0, 2) if tf else None
        time.sleep(0.1)
        r['release'] = call(ctl, {'operation': 'capture_hold', 'button': {'action': 'release_standing'}})
        hs = h.state()
        req = {'id': 'c19-mark-%d' % int(time.time() * 1e6), 'camera_revision': hs['camera_revision'],
               'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'],
               'command': {'op': 'mark', 'start': True}}
        r['mark'] = call(ctl, {'operation': 'capture_command', 'request': req})
        r['waiting_before_stop'] = look(ctl)
        ts = time.time()
        r['stop_calibration'] = call(ctl, {'operation': 'stop_calibration'})
        r['release'] = [r['release'][0], str(r['release'][1])[-200:]]
        r['mark'] = [r['mark'][0], str(r['mark'][1])[-200:]]
        r['stop_calibration'] = [r['stop_calibration'][0], str(r['stop_calibration'][1])[-200:]]
        released = None
        end = time.time() + 20
        while time.time() < end:
            if row().get('state') == 'released':
                released = round(time.time() - ts, 2)
                break
            time.sleep(0.1)
        r['released_after_stop_s'] = released
        time.sleep(2)
        proxy.delay = 0
        r['row_after'] = row()
        r['after_stop'] = look(ctl)
        r['words_after'] = words(ctl)
        r['posts_after_delay'] = [p for p in proxy.posts if p[0] >= td]
        r['fixture_log'] = e2e.read(st + '.log').splitlines()[-6:]
except Exception as e:  # noqa: BLE001
    import traceback
    r['error'] = traceback.format_exc()[-1500:]
finally:
    proxy.delay = 0
    for n in names:
        c = ctl_for(n)
        try:
            call(c, {'operation': 'stop_calibration'})
        except Exception:  # noqa: BLE001
            pass
        c('shutdown')
    try:
        if h.state().get('phase') == 'capturing':
            h.command({'op': 'stop'})
    except Exception:  # noqa: BLE001
        pass
    time.sleep(2)
    for p in e2e.helper_parents(str(base / 'settings' / 'holds')):
        subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)
    h.kill()
    if receiver_proc is not None:
        receiver_proc.kill()
        receiver_proc.wait()
r['receiver'] = receiver_mode
for n in names:
    log = base / 'desk' / (n + '.json.log')
    r['log_' + n] = [x for x in (log.read_text(errors='replace').splitlines() if log.exists() else [])
                     if 'hold' in x or 'capture request' in x or 'leaving' in x][:80]
r['request_logs'] = {str(p.relative_to(base)): p.stat().st_size for p in (base / 'local').rglob('capture-requests*')}
r['local_files'] = sorted(str(p.relative_to(base / 'local')) for p in (base / 'local').rglob('*') if p.is_file())[:80]
with open(outp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(r, indent=1) + '\n')
print(json.dumps({k: r.get(k) for k in ('cell', 'switch', 'launch_s', 'calibrate', 'moves', 'capped_after_s',
                                         'left_capturing_after_stop_s', 'phase_after_stop', 'held_after_calibrate_s',
                                         'reopened_after_close_s', 'released_after_stop_s', 'request_logs', 'error')}))

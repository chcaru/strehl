"""Lane no-drop: is a control request lost when it meets one still pending, and does a capture's hold survive it?

Adapted from the review's fourth-pass driver (closeup-cal-review/fourth-pass/hold-drive.py): the real
`strehl-capture-headless --demo` on a scratch port, one desktop hold, Heating, run by the test desktop through the hold
fixture (a state file, never an appliance), the host's wait as the rig's (`timeout_s` 13: 41 s). The test desktop is a
scratch copy of a build, started only through `rig-night/launch.py` (scratch settings, library, LOCALAPPDATA;
`scratchguard.py` checks). Nothing is sent to the real host, the receiver or the rig.

    python -I drive.py BINS EXE ROOT NAME REGISTRY SCENARIO WATCH OUT.json [on|off]

SCENARIO:
- `early`: `calibrate` as soon as the desktop takes it (retried until accepted), as the review's "at once".
- a number N: `calibrate` N seconds after the launch began.
- `start`: the plan marked on the host, then the desktop's `start_capture`, and straight after it a lens move
  through the desktop (a request still pending when the host asks the desktop for the capture's hold).
The last argument sets `STREHL_REQUEST_QUEUE` for the test desktop (`off`), or `STREHL_HOLD_LEAVING` (`leaveoff`),
or leaves both unset (`on`, the default). `handover` and `killed`: a first desktop connects and is shut down
(`handover`) or killed by its pid (`killed`); the next launches and calibrates at once.
The host's Heating row, its desktop requests, the lens position and the pass's stage are read for WATCH seconds. The
desktop's own log lines (`capture request ...`) are copied into the result. Timings indicative only.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

bins, exe, root, name, regdir, scenario, watch, outp = sys.argv[1:9]
switch = sys.argv[9] if len(sys.argv) > 9 else 'on'
watch = float(watch)
HERE = pathlib.Path(__file__).resolve().parent
EXPS = HERE.parent
REPO = HERE.parents[2]
RIG = EXPS / 'rig-night'
sys.path.insert(0, str(RIG))
import scratchguard as G  # noqa: E402

spec = importlib.util.spec_from_file_location('e2e', str(EXPS / 'c8a' / 'e2e-holds.py'))
e2e = importlib.util.module_from_spec(spec)
spec.loader.exec_module(e2e)

base = pathlib.Path(root) / name
if base.exists():
    shutil.rmtree(base)
(base / 'settings').mkdir(parents=True)
(base / 'local').mkdir()
G.check('lane scratch', base)
G.check('registry', regdir)
st = str(base / 'fixture')
fx = e2e.fixture_entry(bins, 'Heating', st)
with open(base / 'settings' / 'holds.json', 'w') as f:
    json.dump({'holds': [dict(name='Heating', hold=fx['hold'], release=fx['release'], check=fx['check'],
                              timeout_s=10)]}, f)
host_holds = [dict(name='Heating', route='command', on='desktop', on_fail='stop', settle_s=90, timeout_s=13)]
h = e2e.Host(bins, str(base / 'host'), host_holds, 'helper')
h.start()
# DRIVE_RECEIVER: `refuse` (the default: a receiver configured on a port nothing listens on), `run` (a scratch
# receiver of this run's own, started from the test build with this run's scratch LOCALAPPDATA and stopped at the
# end), or `none` (no receiver configuration file at all).
receiver_mode = os.environ.get('DRIVE_RECEIVER', 'refuse')
receiver_proc = None
if receiver_mode == 'refuse':
    receiver = pathlib.Path(regdir) / 'receiver.json'
    receiver.write_text(json.dumps({"bind": f"127.0.0.1:{e2e.free_port()}", "lan": "10.0.0.0/24", "key": "x" * 32,
                                    "folder": str(pathlib.Path(regdir) / 'runs'), "compress_raw": True}))
elif receiver_mode == 'run':
    (base / 'receiver' / 'runs').mkdir(parents=True)
    receiver = base / 'receiver' / 'receiver.json'
    receiver.write_text(json.dumps({"bind": f"127.0.0.1:{e2e.free_port()}", "lan": "10.0.0.0/24", "key": "x" * 64,
                                    "folder": str(base / 'receiver' / 'runs'), "compress_raw": True}))
else:
    receiver = base / 'no-receiver' / 'receiver.json'
with open(base / 'settings' / 'capture.json', 'w') as f:
    json.dump({'controller': h.url(), 'pairing_key': h.key, 'lan': '10.0.0.0/24',
               'receiver_config': str(receiver)}, f)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['STREHL_RIG_SCR'] = str(base)
if switch == 'off':
    env['STREHL_REQUEST_QUEUE'] = 'off'
if switch == 'leaveoff':
    env['STREHL_HOLD_LEAVING'] = 'off'
if receiver_mode == 'run':
    renv = dict(env)
    renv['LOCALAPPDATA'] = str(base / 'local')
    G.check('receiver folder', base / 'receiver')
    receiver_proc = subprocess.Popen([exe, '--capture-receiver', '--config', str(receiver), '--capture-settings',
                                      str(base / 'settings' / 'capture.json')], env=renv,
                                     stdout=open(base / 'receiver' / 'receiver.log', 'ab'), stderr=subprocess.STDOUT,
                                     stdin=subprocess.DEVNULL)
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file',
       str(session), '--timeout', '60']


def ctl(*args, stdin=None):
    p = subprocess.run(CTL + list(args), capture_output=True, text=True, input=stdin, env=env)
    try:
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return p.returncode, (p.stdout + p.stderr)[-300:]


def call(command):
    code, snap = ctl('snapshot')
    rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
    return ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev, 'command': command}))


def capture_of():
    code, snap = ctl('snapshot')
    try:
        d = snap['data']
        return (d.get('result') or d).get('capture') or d.get('capture')
    except (KeyError, TypeError):
        return None


def pass_of():
    c = capture_of()
    try:
        p = c['tools']['calibration']['pass']
        return p.get('stage'), p.get('error'), c.get('command_error'), (c.get('state') or {}).get('position')
    except (KeyError, TypeError):
        return None, None, None, None


def move(hs, delta):
    req = {'id': 'drive-%d' % int(time.time() * 1000), 'camera_revision': hs['camera_revision'],
           'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'],
           'command': {'op': 'focus', 'target': int(hs['position']) + delta}}
    return call({'operation': 'capture_command', 'request': req})


r = dict(name=name, exe=exe, scenario=scenario, switch=switch, registry=regdir, receiver=receiver_mode)
load = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                       r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True).stdout.strip()
r['host_load_before'] = load
try:
    h.command({'op': 'connect'})
    h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    if scenario == 'start':
        # The plan: 40 planes from where the lens stands (marks set on the host, as the owner's earlier staging).
        s = h.state()
        here = s['position']
        h.command({'op': 'mark', 'start': True})
        h.command({'op': 'focus', 'target': here + 39})
        h.until('moved', lambda s: s['position'] == here + 39 and s['phase'] == 'ready' and not s['busy'])
        h.command({'op': 'mark', 'start': False})
    if scenario in ('handover', 'killed'):
        # Rig day 10's A3a: a desktop that ran this hold closes and the next starts at once (the rig: about
        # 10 s); its pass asks for the hold while the host still counts the first desktop as connected.
        first = name + '-first'
        lr = subprocess.run([sys.executable, str(RIG / 'launch.py'), first, '--scratch-local', str(base / 'local'),
                             '--exe', exe], capture_output=True, text=True, env=env)
        r['first_launch'] = (lr.stdout + lr.stderr).strip()[-200:]
        end = time.time() + 30
        while time.time() < end and not any(x.get('desktop_connected') for x in h.state()['holds']['entries']):
            time.sleep(0.1)
        time.sleep(3)
        if scenario == 'killed':
            # Killed, not closed (as a crash or a power cut): our own test desktop, by the pid it published.
            pid = json.loads((base / 'desk' / (first + '.json')).read_text(encoding='utf-8'))['pid']
            p = subprocess.run(['taskkill', '/PID', str(pid), '/F'], capture_output=True, text=True)
            r['first_killed'] = [p.returncode, pid]
        else:
            p = subprocess.run([sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe,
                                '--session-file', str(base / 'desk' / (first + '.json')), '--timeout', '60',
                                'shutdown'], capture_output=True, text=True, env=env)
            r['first_shutdown'] = [p.returncode, p.stdout.strip()[-160:]]
        r['first_closed_at'] = time.time()
        time.sleep(2)
    t0 = time.time()
    lr = subprocess.run([sys.executable, str(RIG / 'launch.py'), name, '--scratch-local', str(base / 'local'),
                         '--exe', exe], capture_output=True, text=True, env=env)
    r['launch'] = (lr.stdout + lr.stderr).strip()[-200:]
    r['published_s'] = round(time.time() - t0, 2)
    end = time.time() + 30
    while time.time() < end and not any(x.get('desktop_connected') for x in h.state()['holds']['entries']):
        time.sleep(0.1)
    r['desktop_called_s'] = round(time.time() - t0, 2)
    if scenario == 'start':
        time.sleep(2)
        r['start'] = call({'operation': 'start_capture', 'guide_frames': False, 'subject': 'no-drop test'})
        r['move'] = move(h.state(), -30)
    elif scenario == 'stopq':
        # A request waiting, then Stop: `calibrate` (its hold request goes, its first move waits behind it), and
        # `stop_calibration` at once. The waiting move must not reach the host after the Stop.
        code, out = call({'operation': 'calibrate'})
        stop = call({'operation': 'stop_calibration'})
        r['calibrate'] = [code, 1, str(out)[-120:]]
        r['fired'] = {'stop_calibration': [stop[0], str(stop[1])[-120:]]}
    elif scenario == 'plan2':
        # Another controller's change while a request waits: `calibrate` (its hold request goes first), a Mark
        # start through the desktop at once (made at the host's revisions of then, it waits behind the hold
        # request), and this driver, as another controller, changes the plan straight on the host.
        code, out = call({'operation': 'calibrate'})
        hs = h.state()
        req = {'id': 'drive-mark-%d' % int(time.time() * 1e6), 'camera_revision': hs['camera_revision'],
               'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'],
               'command': {'op': 'mark', 'start': True}}
        mark = call({'operation': 'capture_command', 'request': req})
        h.command({'op': 'settings', 'step': 9, 'settle_ms': 500, 'approach': 128, 'capture_timeout_s': 120})
        r['calibrate'] = [code, 1, str(out)[-120:]]
        r['fired'] = {'mark': [mark[0], str(mark[1])[-120:]], 'made_at_plan_revision': hs['plan_revision']}
    elif scenario in ('early', 'handover', 'killed'):
        tries = 0
        while True:
            tries += 1
            code, out = call({'operation': 'calibrate'})
            if code == 0 or time.time() - t0 > 30:
                break
            time.sleep(0.2)
        r['calibrate'] = [code, tries, str(out)[-200:]]
    else:
        delay = t0 + float(scenario) - time.time()
        if delay > 0:
            time.sleep(delay)
        code, out = call({'operation': 'calibrate'})
        r['calibrate'] = [code, 1, str(out)[-200:]]
    tc = time.time()
    r['asked_at_s'] = round(tc - t0, 2)
    if 'first_closed_at' in r:
        r['asked_after_first_closed_s'] = round(tc - r.pop('first_closed_at'), 2)
    rows, last, positions, stages, next_stage = [], None, [], [], 0
    pos0 = h.state().get('position')
    phases = []
    while time.time() - tc < watch:
        s = h.state()
        holds = s.get('holds') or {}
        row = next((x for x in holds.get('active') or [] if x.get('name') == 'Heating'), None)
        reqs = tuple('%s>%s' % (q.get('action'), (q.get('desktop') or '')[:8]) for q in holds.get('desktop_requests') or [])
        cur = (row and row.get('state'), row and row.get('failure'), reqs, e2e.read(st))
        if cur != last:
            rows.append(dict(s=round(time.time() - tc, 2), row=cur[0], failure=cur[1], requests=cur[2],
                             fixture=cur[3]))
            last = cur
        ph = (s.get('phase'), (s.get('message') or '')[:80])
        if not phases or phases[-1][1:] != ph:
            phases.append((round(time.time() - tc, 2), *ph))
        p = s.get('position')
        if p != (positions[-1][1] if positions else pos0):
            positions.append((round(time.time() - tc, 2), p))
        if time.time() >= next_stage:
            stages.append((round(time.time() - tc, 2), *pass_of()))
            next_stage = time.time() + 3
        time.sleep(0.25)
    r['rows'] = rows
    r['phases'] = phases[:30]
    r['first_move_s'] = positions[0][0] if positions else None
    r['moves'] = len(positions)
    r['stages'] = stages
    r['fixture_log'] = [line for line in e2e.read(st + '.log').splitlines()][-4:]
    rowstates = [x['row'] for x in rows]
    failures = [x['failure'] for x in rows if x['failure']]
    held_at = next((x['s'] for x in rows if x['row'] == 'held'), None)
    capturing_at = next((p[0] for p in phases if p[1] == 'capturing'), None)
    r['verdict'] = dict(held='held' in rowstates, held_at=held_at, failed=failures[:1], no_row=not any(rowstates),
                        pass_error=next((x[2] for x in stages if x[2]), None),
                        command_error=next((x[3] for x in stages if x[3]), None), moves=len(positions),
                        capturing_at=capturing_at)
finally:
    try:
        if scenario == 'start':
            h.command({'op': 'stop'})
        else:
            call({'operation': 'stop_calibration'})
    except Exception:
        pass
    ctl('shutdown')
    time.sleep(2)
    for p in e2e.helper_parents(str(base / 'settings' / 'holds')):
        subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)
    h.kill()
    if receiver_proc is not None:
        receiver_proc.kill()
        receiver_proc.wait()
log = pathlib.Path(str(session) + '.log')
r['desktop_log'] = [line for line in (log.read_text(errors='replace').splitlines() if log.exists() else [])
                    if 'capture request' in line or 'hold request' in line][:80]
with open(outp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(r, indent=1) + '\n')
print(json.dumps(dict(name=name, scenario=scenario, switch=switch, published_s=r.get('published_s'),
                      asked_at_s=r.get('asked_at_s'), verdict=r.get('verdict'),
                      first_move_s=r.get('first_move_s'))), flush=True)

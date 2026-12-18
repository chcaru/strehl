"""Review of lane no-drop (adapted from closeup-cal-review/fourth-pass/hold-drive.py): is a calibration's hold request (or a focus move) lost when the pass
starts while a desktop build reads a slow stored-runs registry at start-up?

The real `strehl-capture-headless --demo` on a scratch port with one desktop hold, Heating, run by the test desktop
through the hold fixture (`examples/hold-fixture`: a state file, never an appliance). The test desktop is a scratch
copy of a candidate package, started only through `rig-night/launch.py` (scratch settings with `holds.json` beside
them, library, LOCALAPPDATA; `scratchguard.py` checks); its receiver configuration names the slow registry
(`../third-pass/slowreg.py`). `calibrate` is sent through the control interface at OFFSET seconds after the launch
began (`early`: retried until accepted). The host's Heating row, its desktop requests, the lens position and the
pass's stage are read for WATCH seconds. Timings indicative.

    python -I hold-drive.py BINS EXE ROOT NAME REGISTRY OFFSET WATCH OUT.json
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

bins, exe, root, name, regdir, offset, watch, outp = sys.argv[1:9]
watch = float(watch)
HERE = pathlib.Path(__file__).resolve().parent
EXPS = HERE.parents[0]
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
G.check('review scratch', base)
G.check('registry', regdir)
st = str(base / 'fixture')
fx = e2e.fixture_entry(bins, 'Heating', st)
with open(base / 'settings' / 'holds.json', 'w') as f:
    json.dump({'holds': [dict(name='Heating', hold=fx['hold'], release=fx['release'], check=fx['check'],
                              timeout_s=10)]}, f)
# The host's entry: run by the desktop; 13 s gives the rig's 41 s wait (timeout_s x 2 + 15).
host_holds = [] if 'nohold' in name else [dict(name='Heating', route='command', on='desktop', on_fail='stop',
                                                       settle_s=90, timeout_s=13)]
h = e2e.Host(bins, str(base / 'host'), host_holds, 'helper')
h.start()
receiver = pathlib.Path(regdir) / 'receiver.json'
receiver.write_text(json.dumps({"bind": f"127.0.0.1:{e2e.free_port()}", "lan": "10.0.0.0/24", "key": "x" * 32,
                                "folder": str(pathlib.Path(regdir) / 'runs'), "compress_raw": True}))
with open(base / 'settings' / 'capture.json', 'w') as f:
    json.dump({'controller': h.url(), 'pairing_key': h.key, 'lan': '10.0.0.0/24',
               'receiver_config': str(receiver)}, f)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['STREHL_RIG_SCR'] = str(base)
if 'qoff' in name:
    env['STREHL_REQUEST_QUEUE'] = 'off'
if 'leaveoff' in name:
    env['STREHL_HOLD_LEAVING'] = 'off'
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file',
       str(session), '--timeout', '60']


def ctl(*args, stdin=None):
    p = subprocess.run(CTL + list(args), capture_output=True, text=True, input=stdin, env=env)
    try:
        return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
    except (ValueError, IndexError):
        return p.returncode, (p.stdout + p.stderr)[-300:]


def calibrate():
    code, snap = ctl('snapshot')
    rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
    return ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev,
                                                         'command': {'operation': 'calibrate'}}))


def pass_of():
    code, snap = ctl('snapshot')
    try:
        d = snap['data']
        c = (d.get('result') or d).get('capture') or d.get('capture')
        p = c['tools']['calibration']['pass']
        return p.get('stage'), p.get('error'), c.get('command_error'), (c.get('state') or {}).get('position')
    except (KeyError, TypeError):
        return None, None, None, None


r = dict(name=name, exe=exe, offset=offset, registry=regdir)
load = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                       r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True).stdout.strip()
r['host_load_before'] = load
try:
    h.command({'op': 'connect'})
    h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    if 'two' in name:
        # D: a first desktop on the same settings calls the host, then closes (control shutdown); the pass is
        # made on a second desktop started right after it.
        (base / 'local-a').mkdir(exist_ok=True)
        la = subprocess.run([sys.executable, str(RIG / 'launch.py'), name + '-a', '--scratch-local',
                             str(base / 'local-a'), '--exe', exe], capture_output=True, text=True, env=env)
        end = time.time() + 30
        while time.time() < end and not any(x.get('desktop_connected') for x in h.state()['holds']['entries']):
            time.sleep(0.1)
        time.sleep(3)
        ctl_a = [x if x != str(session) else str(base / 'desk' / (name + '-a.json')) for x in CTL]
        sa = subprocess.run(ctl_a + ['shutdown'], capture_output=True, text=True, env=env)
        r['first_desktop'] = dict(launch=(la.stdout + la.stderr).strip()[-120:], shutdown=sa.returncode,
                                  closed_at=round(time.time(), 2))
    t0 = time.time()
    lr = subprocess.run([sys.executable, str(RIG / 'launch.py'), name, '--scratch-local', str(base / 'local'),
                         '--exe', exe], capture_output=True, text=True, env=env)
    r['launch'] = (lr.stdout + lr.stderr).strip()[-200:]
    r['published_s'] = round(time.time() - t0, 2)
    # Wait for the desktop to call the host for its holds (as the rig's desktops had).
    end = time.time() + 30
    while time.time() < end and not any(x.get('desktop_connected') for x in h.state()['holds']['entries']):
        time.sleep(0.1)
    r['desktop_called_s'] = round(time.time() - t0, 2)
    move = offset.endswith('+move')
    offset = offset.replace('+move', '')
    if move:
        # A lens move through the desktop just before the pass (as the rig's A2 and A3a had one after the
        # desktop connected): a control request the client thread must post.
        hs = h.state()
        req = {'id': 'review-%d' % int(time.time() * 1000), 'camera_revision': hs['camera_revision'],
               'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'],
               'command': {'op': 'focus', 'target': int(hs['position']) - 700}}
        code, snap = ctl('snapshot')
        rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
        r['move'] = ctl('call', '--request', '-', stdin=json.dumps(
            {'expected_revision': rev, 'command': {'operation': 'capture_command', 'request': req}}))
    if offset == 'early':
        tries = 0
        while True:
            tries += 1
            code, out = calibrate()
            if code == 0 or time.time() - t0 > 30:
                break
            time.sleep(0.2)
        r['calibrate'] = [code, tries, str(out)[-200:]]
    else:
        delay = t0 + float(offset) - time.time()
        if delay > 0:
            time.sleep(delay)
        code, out = calibrate()
        r['calibrate'] = [code, 1, str(out)[-200:]]
    tc = time.time()
    r['calibrate_at_s'] = round(tc - t0, 2)
    rows, last, positions, stages, next_stage = [], None, [], [], 0
    pos0 = h.state().get('position')
    while time.time() - tc < watch:
        s = h.state()
        holds = s.get('holds') or {}
        row = next((x for x in holds.get('active') or [] if x.get('name') == 'Heating'), None)
        reqs = tuple(q.get('action') for q in holds.get('desktop_requests') or [])
        cur = (row and row.get('state'), row and row.get('failure'), reqs, e2e.read(st))
        if cur != last:
            rows.append(dict(s=round(time.time() - tc, 2), row=cur[0], failure=cur[1], requests=cur[2],
                             fixture=cur[3]))
            last = cur
        p = s.get('position')
        if p != (positions[-1][1] if positions else pos0):
            positions.append((round(time.time() - tc, 2), p))
        if time.time() >= next_stage:
            stages.append((round(time.time() - tc, 2), *pass_of(), s.get('phase'), s.get('message')))
            next_stage = time.time() + 3
        if 'probe' in name and 'host_state_5s' not in r and time.time() - tc > 5:
            r['host_state_5s'] = s
        time.sleep(0.25)
    r['rows'] = rows
    r['first_move_s'] = positions[0][0] if positions else None
    r['moves'] = len(positions)
    r['stages'] = stages
    r['fixture_log'] = [line for line in e2e.read(st + '.log').splitlines()][-4:]
    rowstates = [x['row'] for x in rows]
    failures = [x['failure'] for x in rows if x['failure']]
    r['verdict'] = dict(held='held' in rowstates, failed=failures[:1], no_row=not any(rowstates),
                        pass_error=next((x[2] for x in stages if x[2]), None), moves=len(positions))
finally:
    try:
        ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': None,
                                                        'command': {'operation': 'stop_calibration'}}))
    except Exception:
        pass
    ctl('shutdown')
    time.sleep(2)
    for p in e2e.helper_parents(str(base / 'settings' / 'holds')):
        subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)
    h.kill()
logf = pathlib.Path(str(session) + '.log')
r['desktop_log'] = [x for x in (logf.read_text(encoding='utf-8', errors='replace').splitlines() if logf.exists() else []) if 'capture request' in x][:60]
with open(outp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(r, indent=1) + '\n')
print(json.dumps(dict(name=name, offset=offset, published_s=r.get('published_s'),
                      calibrate_at_s=r.get('calibrate_at_s'), verdict=r.get('verdict'),
                      first_move_s=r.get('first_move_s'))), flush=True)

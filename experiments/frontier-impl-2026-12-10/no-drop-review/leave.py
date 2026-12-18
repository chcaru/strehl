"""Review of lane no-drop, second pass: the leaving message (`STREHL_HOLD_LEAVING`) on the real headless demo host
with one desktop hold, Heating, run through the hold fixture (a state file, never an appliance). Every test desktop
starts through `rig-night/launch.py` (scratch settings with `holds.json` beside them, library, LOCALAPPDATA). The
host helpers are lane c8a's (`c8a/e2e-holds.py`), read only. Timings indicative.

    python -I leave.py BINS EXE ROOT NAME SCENARIO on|off OUT.json

SCENARIO:
  kept      a stack keeps its hold; desktop A closes cleanly (control shutdown, timed); the row watched 20 s; desktop B
            opens and the next stack starts: adopted or not, alerts, settle.
  failback  as kept, but the fixture refuses the release, so the close's give-back fails: when the lost-desktop
            alert comes after the close.
  twodesk   desktops A and B both open; A closes; B calibrates 3 s later: who is asked, held or failed.
  capture   a long stack runs with its hold held by A; A closes during it: the row, the stack's end, alerts.
  unreach   A closes while the host is suspended (NtSuspendProcess on the host process this script started), so the
            leaving post cannot be answered: how long the close takes; the host resumed after.
"""
import ctypes
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

bins, exe, root, name, scenario, switch, outp = sys.argv[1:8]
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
G.check('review scratch', base)
st = str(base / 'fixture')
fx = e2e.fixture_entry(bins, 'Heating', st)
with open(base / 'settings' / 'holds.json', 'w') as f:
    json.dump({'holds': [dict(name='Heating', hold=fx['hold'], release=fx['release'], check=fx['check'],
                              timeout_s=10)]}, f)
h = e2e.Host(bins, str(base / 'host'), [dict(name='Heating', route='command', on='desktop', on_fail='stop',
                                              settle_s=20, timeout_s=13)], 'helper')
h.start()
(base / 'receiver').mkdir()
(base / 'receiver' / 'receiver.runs.json').write_text('{}')
(base / 'receiver' / 'receiver.json').write_text(json.dumps({"bind": f"127.0.0.1:{e2e.free_port()}",
                                                             "lan": "10.0.0.0/24", "key": "x" * 32,
                                                             "folder": str(base / 'receiver'),
                                                             "compress_raw": True}))
with open(base / 'settings' / 'capture.json', 'w') as f:
    json.dump({'controller': h.url(), 'pairing_key': h.key, 'lan': '10.0.0.0/24',
               'receiver_config': str(base / 'receiver' / 'receiver.json')}, f)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['STREHL_RIG_SCR'] = str(base)
if switch == 'off':
    env['STREHL_HOLD_LEAVING'] = 'off'


class Desk:
    def __init__(self, tag):
        self.tag = tag
        self.session = base / 'desk' / f'{name}-{tag}.json'
        (base / f'local-{tag}').mkdir(exist_ok=True)
        t = time.time()
        r = subprocess.run([sys.executable, str(RIG / 'launch.py'), f'{name}-{tag}', '--scratch-local',
                            str(base / f'local-{tag}'), '--exe', exe], capture_output=True, text=True, env=env)
        self.launch = (r.stdout + r.stderr).strip()[-160:]
        self.launched_s = round(time.time() - t, 2)
        try:
            self.pid = json.loads(open(self.session).read()).get('pid')
        except (OSError, ValueError):
            self.pid = None

    def ctl(self, *args, stdin=None):
        p = subprocess.run([sys.executable, '-I', str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe,
                            '--session-file', str(self.session), '--timeout', '60'] + list(args),
                           capture_output=True, text=True, input=stdin, env=env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, (p.stdout + p.stderr)[-300:]

    def alive(self):
        if not self.pid:
            return False
        out = subprocess.run(['tasklist', '/FI', f'PID eq {self.pid}', '/NH'], capture_output=True,
                             text=True).stdout
        return str(self.pid) in out

    def close(self):
        """Control shutdown; seconds until the process has gone."""
        t = time.time()
        code, _ = self.ctl('shutdown')
        while self.alive() and time.time() - t < 30:
            time.sleep(0.05)
        return code, round(time.time() - t, 2), self.alive()

    def log(self, what='capture request'):
        p = pathlib.Path(str(self.session) + '.log')
        return [x for x in (p.read_text(encoding='utf-8', errors='replace').splitlines() if p.exists() else [])
                if what in x or 'hold close' in x]

    def calibrate(self):
        code, snap = self.ctl('snapshot')
        rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
        return self.ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev,
                                                                  'command': {'operation': 'calibrate'}}))


def connected(timeout=30):
    end = time.time() + timeout
    while time.time() < end:
        if any(x.get('desktop_connected') for x in h.state()['holds']['entries']):
            return True
        time.sleep(0.1)
    return False


def watch(seconds):
    t0, seen, last = time.time(), [], None
    while time.time() - t0 < seconds:
        s = h.state()
        hs = s.get('holds') or {}
        row = next((x for x in hs.get('active') or [] if x.get('name') == 'Heating'), None) or {}
        cur = (row.get('state'), row.get('failure'), row.get('ended'), len(hs.get('alerts') or []),
               tuple(q.get('desktop', '')[:8] for q in hs.get('desktop_requests') or []), e2e.read(st), s['phase'])
        if cur != last:
            seen.append(dict(s=round(time.time() - t0, 2), state=cur[0], failure=cur[1], ended=cur[2],
                             alerts=cur[3], requests_to=cur[4], fixture=cur[5], phase=cur[6]))
            last = cur
        time.sleep(0.2)
    return seen


def plan_and_start(planes):
    s = h.until('ready', lambda s: s['phase'] in ('ready', 'complete') and not s['busy'])
    here = s['position']
    h.command({'op': 'mark', 'start': True})
    h.command({'op': 'focus', 'target': here + planes - 1})
    h.until('moved', lambda s: s['position'] == here + planes - 1 and not s['busy'])
    h.command({'op': 'mark', 'start': False})
    h.command({'op': 'start'})


def alerts():
    return [a.get('message') for a in (h.state()['holds'].get('alerts') or [])]


def suspend(pid, on):
    k = ctypes.windll.kernel32
    hp = k.OpenProcess(0x0800, False, pid)  # PROCESS_SUSPEND_RESUME
    fn = ctypes.windll.ntdll.NtSuspendProcess if on else ctypes.windll.ntdll.NtResumeProcess
    fn(hp)
    k.CloseHandle(hp)


r = dict(name=name, scenario=scenario, switch=switch, exe=exe)
desks = []
try:
    h.command({'op': 'connect'})
    h.until('ready', lambda s: s['phase'] == 'ready' and not s['busy'] and s['connected'], 60)
    a = Desk('a')
    desks.append(a)
    r['a_connected'] = connected()
    if scenario in ('kept', 'failback', 'capture', 'unreach'):
        planes = 300 if scenario == 'capture' else 3
        if scenario == 'capture':
            plan_and_start(planes)
            h.until('capturing', lambda s: s['phase'] in ('capturing', 'scanning') and s['completed'] >= 2, 120)
        else:
            before = h.state()['sequence_id']
            plan_and_start(planes)
            h.until('the end', lambda s: s['sequence_id'] > before and s['phase'] in ('complete', 'stopped',
                                                                                     'fault') and not s['busy'], 200)
        r['before_close'] = dict(row=watch(1), fixture=e2e.read(st), alerts=alerts())
        if scenario == 'failback':
            with open(st + '.fail-release', 'w') as f:
                f.write('always')
        if scenario == 'unreach':
            suspend(h.proc.pid, True)
        r['close'] = a.close()
        if scenario == 'unreach':
            suspend(h.proc.pid, False)
        r['a_log'] = a.log()[-12:]
        r['after_close'] = watch(60 if scenario in ('failback', 'capture') else 20)
        r['alerts_after_close'] = alerts()
        if scenario in ('kept', 'unreach'):
            b = Desk('b')
            desks.append(b)
            r['b_connected'] = connected()
            time.sleep(2)
            before = h.state()['sequence_id']
            h.command({'op': 'start'})
            r['next_stack'] = watch(30)
            runs = []
            for root_, _, files in os.walk(str(base / 'host' / 'journals')):
                if 'events.jsonl' in files:
                    runs.append(root_)
            runs.sort(key=lambda d: os.path.getmtime(os.path.join(d, 'events.jsonl')))
            ev = [json.loads(x) for x in open(os.path.join(runs[-1], 'events.jsonl'), encoding='utf-8') if x.strip()]
            applied = [x['data'] for x in ev if x['event'] == 'hold_applied']
            r['next_hold_applied'] = applied[:1]
            r['next_marks'] = [x['data'] for x in ev if x['event'] == 'hold_marked']
            r['alerts_at_next'] = alerts()
    if scenario == 'stopq':
        # Item 5: the host suspended, a pass started (its stand in flight, its first move waiting), the pass
        # stopped, the host resumed: does anything of the pass's reach the host after the Stop?
        pos0 = h.state()['position']
        suspend(h.proc.pid, True)
        r['calibrate'] = a.calibrate()
        time.sleep(2)
        code, snap = a.ctl('snapshot')
        try:
            r['queued_before_stop'] = ((snap.get('data') or {}).get('capture') or {}).get('queued_requests')
        except AttributeError:
            r['queued_before_stop'] = None
        rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
        r['stop'] = a.ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev,
                                                                    'command': {'operation': 'stop_calibration'}}))
        time.sleep(1)
        suspend(h.proc.pid, False)
        t0 = time.time()
        moves = []
        while time.time() - t0 < 12:
            p = h.state()['position']
            if p != pos0 and (not moves or moves[-1][1] != p):
                moves.append((round(time.time() - t0, 2), p))
            time.sleep(0.2)
        r['moves_after_resume'] = moves
        r['a_log'] = a.log()[-14:]
    if scenario == 'stoprel':
        # Third look, item 1: the host suspended, a pass started (its stand in flight, its first move waiting),
        # the owner's Release standing asked for through the control interface, the pass stopped, the host
        # resumed: the release must reach the host, the move must not.
        pos0 = h.state()['position']
        hs = h.state()
        rel = {'id': 'review-rel-%d' % int(time.time() * 1000), 'camera_revision': hs['camera_revision'],
               'plan_revision': hs['plan_revision'], 'sequence_id': hs['sequence_id'],
               'command': {'op': 'hold_release_standing'}}
        suspend(h.proc.pid, True)
        r['calibrate'] = a.calibrate()
        time.sleep(1)
        code, snap = a.ctl('snapshot')
        rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
        r['release'] = a.ctl('call', '--request', '-', stdin=json.dumps(
            {'expected_revision': rev, 'command': {'operation': 'capture_command', 'request': rel}}))
        time.sleep(1)
        code, snap = a.ctl('snapshot')
        rev = (snap.get('data') or {}).get('revision') if isinstance(snap, dict) else None
        r['stop'] = a.ctl('call', '--request', '-', stdin=json.dumps({'expected_revision': rev,
                                                                    'command': {'operation': 'stop_calibration'}}))
        time.sleep(1)
        suspend(h.proc.pid, False)
        t0 = time.time()
        moves, rows = [], []
        while time.time() - t0 < 15:
            s = h.state()
            p = s['position']
            if p != pos0 and (not moves or moves[-1][1] != p):
                moves.append((round(time.time() - t0, 2), p))
            row = next((x for x in (s['holds'].get('active') or []) if x.get('name') == 'Heating'), None) or {}
            cur = (row.get('state'), row.get('ended'), e2e.read(st))
            if not rows or rows[-1][1:] != cur:
                rows.append((round(time.time() - t0, 2),) + cur)
            time.sleep(0.2)
        r['moves_after_resume'] = moves
        r['rows_after_resume'] = rows
        r['a_log'] = a.log()[-16:]
    if scenario == 'twodesk':
        b = Desk('b')
        desks.append(b)
        time.sleep(4)
        r['close'] = a.close()
        r['a_log'] = a.log()[-8:]
        time.sleep(3)
        r['calibrate'] = b.calibrate()
        r['after'] = watch(50)
        r['b_log'] = [x for x in b.log() if 'hold request' in x or 'runs its holds' in x][:6]
finally:
    for d in desks:
        if d.alive():
            d.close()
    for p in e2e.helper_parents(str(base / 'settings' / 'holds')):
        subprocess.run(['taskkill', '/PID', str(p['pid']), '/F'], capture_output=True)
    try:
        suspend(h.proc.pid, False)
    except Exception:
        pass
    h.kill()
    if os.path.exists(st + '.fail-release'):
        os.remove(st + '.fail-release')
with open(outp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(r, indent=1, default=str) + '\n')
print(json.dumps({k: r.get(k) for k in ('name', 'close', 'alerts_after_close', 'next_hold_applied',
                                         'alerts_at_next')}, default=str)[:900], flush=True)

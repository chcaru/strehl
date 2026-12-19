"""Reviewer qf-review-survey: drive a scratch test desktop (this review's own build) against the lane's
loopback stand-in host (qfhost.py). Every path is under SCRATCH (checked). Capture settings, receiver
config and registry are written here; scratch LOCALAPPDATA, library and output; no STREHL_* inherited.

    python -I rdrive.py EXE NAME MODE OUT.json [PNG]

MODE: price | price126 (a lens memory of 126 units at the plan's middle) | pass (calibrate and log the
pass every 2 s until failed or done) | shot126 (offscreen screenshot with the memory of 126).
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

SCRATCH = pathlib.Path(r'C:\strehl-scratch\impl\qf-review-survey')
REPO = pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-survey')
HOST = REPO / 'experiments' / 'quality-fixes-2026-12-18' / 'qf-survey' / 'qfhost.py'
PAIR = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11\calibration\A5-survey-stack-1797590217326-115392')
exe, name, mode, outp = sys.argv[1:5]
png = sys.argv[5] if len(sys.argv) > 5 else None


def inside(p):
    p = pathlib.Path(os.path.realpath(p))
    root = pathlib.Path(os.path.realpath(SCRATCH))
    if p != root and root not in p.parents:
        sys.exit('REFUSED: %s is not under %s' % (p, root))
    return p


inside(exe)
base = inside(SCRATCH / 'ui' / name)
if base.exists():
    shutil.rmtree(base)
for sub in ('settings', 'local', 'receiver', 'runs', 'desk', 'out'):
    (base / sub).mkdir(parents=True)


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


hport, rport = free_port(), free_port()
hkey, rkey = secrets.token_hex(24), secrets.token_hex(24)
receiver_json = base / 'receiver' / 'receiver.json'
registry = base / 'receiver' / 'receiver.runs.json'
receiver_json.write_text(json.dumps({"bind": f"127.0.0.1:{rport}", "lan": "10.0.0.0/24", "key": rkey,
                                     "folder": str(base / 'runs'), "compress_raw": True}))
registry.write_text('{}')
settings = base / 'settings' / 'capture.json'
settings.write_text(json.dumps({"controller": f"http://127.0.0.1:{hport}", "pairing_key": hkey,
                                "lan": "10.0.0.0/24", "receiver_config": str(receiver_json)}))
if mode in ('price126', 'shot126'):
    # The plan's middle (56,169 to 62,109) is 59,139: bin 60,000 (rounded to 2,000 units).
    (base / 'settings' / 'capture-lens-memory.json').write_text(json.dumps(
        {"entries": [{"bin": 60000, "width": 126.0, "offset": None, "unix": 1797590000}]}))
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['LOCALAPPDATA'] = str(inside(base / 'local'))
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file', str(session),
       '--timeout', '120']
res = dict(name=name, mode=mode, env={k: os.environ.get(k) for k in ('FAKE_CURVE', 'FAKE_RAW_S', 'FAKE_STALL_AT',
                                                                      'FAKE_SILENT_AT')})

host = subprocess.Popen([sys.executable, '-I', str(HOST), str(hport), hkey, str(rport), rkey,
                         str(base / 'host-requests.jsonl'), str(base / 'runs'), str(registry), str(PAIR)],
                        stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL, env=env)
assert host.stdout.readline().startswith('ready')
res['host_pid'] = host.pid
try:
    if mode == 'shot126':
        time.sleep(1)
        p = subprocess.run([sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--timeout',
                            '200', 'screenshot', '--capture', '--route', 'capture', '--capture-settings',
                            str(settings), '--catalog', str(base / 'desk' / 'shot-projects.json'), '--output-dir',
                            str(base / 'out'), '--size', '1600x1100', '--png', str(inside(png))],
                           capture_output=True, text=True, env=env)
        res['screenshot'] = [p.returncode, (p.stdout + p.stderr).strip()[-600:]]
    else:
        r = subprocess.run(CTL + ['launch', '--capture', '--capture-settings', str(settings), '--output-dir',
                                  str(base / 'out'), '--catalog', str(base / 'desk' / ('projects-%s.json' % name))],
                           capture_output=True, text=True, env=env)
        res['launch'] = [r.returncode, (r.stdout + r.stderr).strip()[-400:]]
        try:
            res['desktop_pid'] = json.loads(r.stdout.strip().splitlines()[-1]).get('pid')
        except (ValueError, IndexError, AttributeError):
            res['desktop_pid'] = None

        def ctl(args, stdin=None):
            p = subprocess.run(CTL + args, capture_output=True, text=True, input=stdin, env=env)
            try:
                return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
            except (ValueError, IndexError):
                return p.returncode, {'raw': (p.stdout + p.stderr)[-800:]}

        def cap(j):
            d = j.get('data') or {}
            return (d.get('result') or d).get('capture') or {}

        def pv_cal():
            rc, pv = ctl(['plan-view'])
            d = (pv.get('data') or {}).get('result') or pv.get('data') or {}
            w = d.get('plan_view') or d
            return (w.get('calibration') if isinstance(w, dict) else None) or {}

        end = time.time() + 60
        while time.time() < end:
            rc, j = ctl(['snapshot'])
            if (cap(j).get('state') or {}).get('connected'):
                break
            time.sleep(2)
        time.sleep(8)
        res['idle_calibration'] = pv_cal()
        if mode == 'pass':
            rc, j = ctl(['snapshot'])
            rev = (j.get('data') or {}).get('revision')
            rc, r = ctl(['call', '--request', '-'], json.dumps({"expected_revision": rev,
                                                                "command": {"operation": "calibrate"}}))
            res['calibrate_call'] = [rc, r]
            log = []
            end = time.time() + 60 * float(os.environ.get('QF_MINUTES') or 8)
            while time.time() < end:
                time.sleep(2)
                rc, j = ctl(['snapshot'])
                c = cap(j)
                cal = (c.get('tools') or {}).get('calibration') or {}
                p = cal.get('pass') or {}
                calw = pv_cal()
                log.append({"t": round(time.time(), 1), "stage": p.get('stage'), "error": p.get('error'),
                            "doing": calw.get('doing'), "tool_stage": cal.get('stage'),
                            "survey_plan": p.get('survey_plan'), "survey_progress": p.get('survey_progress'),
                            "sweep_curve_width": p.get('sweep_curve_width'),
                            "host": {k: (c.get('state') or {}).get(k) for k in ('phase', 'completed', 'total',
                                                                               'sequence_id')}})
                if p.get('stage') in ('failed', 'done'):
                    break
            res['log'] = log
        rc, j = ctl(['shutdown'])
        res['shutdown'] = [rc, j]
finally:
    host.kill()
    host.wait()
reqs = [json.loads(x) for x in open(base / 'host-requests.jsonl', encoding='utf-8')] \
    if (base / 'host-requests.jsonl').exists() else []
res['host_ops'] = [x for x in reqs if x.get('op') not in ('state', 'focus')]
pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
print(json.dumps({k: v for k, v in res.items() if k not in ('log', 'host_ops')})[:2000])

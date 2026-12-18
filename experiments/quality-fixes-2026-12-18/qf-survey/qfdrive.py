"""Lane qf-survey: drive a scratch test desktop (this lane's build) against the loopback stand-in (`qfhost.py`)
through the control helper. Every location is under SCRATCH (checked); the desktop runs with a scratch
LOCALAPPDATA, a scratch library, Capture settings this script writes, and no STREHL_* variable inherited. Never
the owner's desktop, settings, receiver, host, camera, plugs or holds; never the installed Strehl.

    python -I qfdrive.py EXE NAME MODE OUT.json [PNG]

MODE: `price` (the idle Calibrate step's words, then an offscreen screenshot of Capture), `pass` (calibrate, then
snapshots every 3 s until the pass fails or is done, or QF_MINUTES), `fixture` (an offscreen screenshot of the
`plan+calibrating-progress` fixture; no host).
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

SCRATCH = pathlib.Path(r'C:\strehl-scratch\impl\qf-survey')
PAIR = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night11\calibration\A5-survey-stack-1797590217326-115392')
exe, name, mode, outp = sys.argv[1:5]
png = sys.argv[5] if len(sys.argv) > 5 else None
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[2]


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
if os.environ.get('QF_REMEMBER'):
    # A remembered sharp depth in the lens memory's bin of the stand-in plan's middle (59,139: bin 60,000).
    (base / 'settings' / 'capture-lens-memory.json').write_text(json.dumps(
        {"entries": [{"bin": 60000, "width": float(os.environ['QF_REMEMBER']), "offset": None,
                      "unix": 1797590000}]}))
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['LOCALAPPDATA'] = str(inside(base / 'local'))
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file', str(session),
       '--timeout', '120']
res = dict(name=name, mode=mode, env={k: os.environ.get(k) for k in ('FAKE_CURVE', 'FAKE_RAW_S', 'FAKE_STALL_AT',
                                                                      'FAKE_SILENT_AT')})


def shot(extra):
    inside(pathlib.Path(png).parent)
    p = subprocess.run([sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--timeout',
                        '200', 'screenshot', '--capture', '--route', 'capture', '--capture-settings', str(settings),
                        '--catalog', str(base / 'desk' / 'shot-projects.json'), '--output-dir', str(base / 'out'),
                        '--size', '1600x1100', '--png', png] + extra, capture_output=True, text=True, env=env)
    return [p.returncode, (p.stdout + p.stderr).strip()[-600:]]


if mode == 'fixture':
    res['screenshot'] = shot(['--capture-fixture', 'plan+calibrating-progress'])
    pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
    print(json.dumps(res)[:800])
    sys.exit(0)

host = subprocess.Popen([sys.executable, '-I', str(HERE / 'qfhost.py'), str(hport), hkey, str(rport), rkey,
                         str(base / 'host-requests.jsonl'), str(base / 'runs'), str(registry), str(PAIR)],
                        stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL, env=env)
assert host.stdout.readline().startswith('ready')
try:
    r = subprocess.run(CTL + ['launch', '--capture', '--capture-settings', str(settings), '--output-dir',
                              str(base / 'out'), '--catalog', str(base / 'desk' / ('projects-%s.json' % name))],
                       capture_output=True, text=True, env=env)
    res['launch'] = [r.returncode, (r.stdout + r.stderr).strip()[-400:]]

    def ctl(args, stdin=None):
        p = subprocess.run(CTL + args, capture_output=True, text=True, input=stdin, env=env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, {'raw': (p.stdout + p.stderr)[-800:]}

    def cap(j):
        d = j.get('data') or {}
        return (d.get('result') or d).get('capture') or {}

    end = time.time() + 60
    while time.time() < end:
        rc, j = ctl(['snapshot'])
        c = cap(j)
        if (c.get('state') or {}).get('connected'):
            break
        time.sleep(2)
    time.sleep(8)
    rc, pv = ctl(['plan-view'])
    res['plan_view_idle'] = ((pv.get('data') or {}).get('result') or pv.get('data') or pv)
    if mode == 'pass':
        rc, j = ctl(['snapshot'])
        rev = (j.get('data') or {}).get('revision')
        rc, r = ctl(['call', '--request', '-'], json.dumps({"expected_revision": rev,
                                                            "command": {"operation": "calibrate"}}))
        res['calibrate_call'] = [rc, r]
        log = []
        end = time.time() + 60 * float(os.environ.get('QF_MINUTES') or 8)
        while time.time() < end:
            time.sleep(float(os.environ.get("QF_POLL_S") or 3))
            rc, j = ctl(['snapshot'])
            c = cap(j)
            cal = (c.get('tools') or {}).get('calibration') or {}
            p = cal.get('pass') or {}
            rc2, pv = ctl(['plan-view'])
            words = (((pv.get('data') or {}).get('result') or pv.get('data') or {}).get('plan_view') or
                     ((pv.get('data') or {}).get('result') or pv.get('data') or {}))
            calw = (words.get('calibration') if isinstance(words, dict) else None) or {}
            log.append({"t": round(time.time(), 1), "stage": p.get('stage'), "error": p.get('error'),
                        "doing": calw.get('doing'), "tool_stage": cal.get('stage'),
                        "gives_up_seconds": cal.get('gives_up_seconds'),
                        "survey_plan": p.get('survey_plan'), "survey_progress": p.get('survey_progress'),
                        "sweep_curve_width": p.get('sweep_curve_width'), "seeded": p.get('seeded'),
                        "host": {k: (c.get('state') or {}).get(k) for k in ('connected', 'busy', 'phase',
                                                                           'completed', 'sequence_id')},
                        "online": c.get('online'), "host_error": c.get('host_error'),
                        "raw_state": c.get('state') if not (c.get('state') or {}).get('connected') else None,
                        "capture_keys": None if (c.get('state') or {}).get('connected') else
                        {k: v for k, v in c.items() if k != 'state' and not isinstance(v, (list, dict))}})
            if p.get('stage') in ('failed', 'done'):
                break
        res['log'] = log
    ctl(['shutdown'])
    if png and mode == 'price':
        res['screenshot'] = shot([])
finally:
    host.kill()
    host.wait()
reqs = [json.loads(x) for x in open(base / 'host-requests.jsonl', encoding='utf-8')] \
    if (base / 'host-requests.jsonl').exists() else []
res['host_ops'] = [x for x in reqs if x.get('op') not in ('state', 'focus')]
res['focus_requests'] = sum(1 for x in reqs if x.get('op') == 'focus')
res['state_reads'] = sum(1 for x in reqs if x.get('op') == 'state')
pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
print(json.dumps({k: v for k, v in res.items() if k not in ('log', 'plan_view_idle', 'host_ops')})[:1500])

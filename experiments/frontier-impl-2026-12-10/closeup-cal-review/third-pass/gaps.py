"""Review of lane closeup-cal, third pass: the gaps between a scratch test desktop's state reads of the stand-in
host while its capture client reads a given receiver registry (`slowreg.py`). Started only through
`rig-night/launch.py` (scratch settings, library, LOCALAPPDATA; `scratchguard.py` checks). Timings are indicative.

    python -I gaps.py EXE ROOT NAME REGISTRY_FOLDER on|off SECONDS OUT.json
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

exe, root, name, regdir, switch, seconds, outp = sys.argv[1:8]
HERE = pathlib.Path(__file__).resolve().parent
REVIEW = HERE.parent
REPO = HERE.parents[3]
RIG = HERE.parents[1] / 'rig-night'
sys.path.insert(0, str(RIG))
import scratchguard as G  # noqa: E402


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


base = pathlib.Path(root) / name
if base.exists():
    shutil.rmtree(base)
for sub in ('settings', 'local'):
    (base / sub).mkdir(parents=True)
G.check('review scratch', base)
G.check('registry', regdir)
hport, rport = free_port(), free_port()
hkey, rkey = secrets.token_hex(24), secrets.token_hex(24)
receiver_json = pathlib.Path(regdir) / 'receiver.json'
receiver_json.write_text(json.dumps({"bind": f"127.0.0.1:{rport}", "lan": "10.0.0.0/24", "key": rkey,
                                     "folder": str(pathlib.Path(regdir) / 'runs'), "compress_raw": True}))
settings = base / 'settings' / 'capture.json'
settings.write_text(json.dumps({"controller": f"http://127.0.0.1:{hport}", "pairing_key": hkey,
                                "lan": "10.0.0.0/24", "receiver_config": str(receiver_json)}))
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['STREHL_RIG_SCR'] = str(base)
if switch == 'off':
    env['STREHL_PLAN_BYTES'] = 'off'
    env['STREHL_SWEEP_EXTEND'] = 'off'
log = base / 'host-requests.jsonl'
host = subprocess.Popen([sys.executable, '-I', str(REVIEW / 'fakehost.py'), 'strip', str(hport), hkey, str(rport),
                         rkey, str(log)], stdout=subprocess.PIPE, text=True, stdin=subprocess.DEVNULL)
assert host.stdout.readline().startswith('ready')
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file', str(session),
       '--timeout', '120']
res = dict(name=name, switch=switch, registry=regdir)
try:
    t0 = time.time()
    r = subprocess.run([sys.executable, str(RIG / 'launch.py'), name, '--scratch-local', str(base / 'local'),
                        '--exe', exe], capture_output=True, text=True, env=env)
    res['launch'] = (r.stdout + r.stderr).strip()[-300:]
    time.sleep(float(seconds))
    p = subprocess.run(CTL + ['plan-view'], capture_output=True, text=True, env=env)
    try:
        pv = json.loads(p.stdout.strip().splitlines()[-1])
        res['strip'] = pv['data']['plan_view']['preflight']['summary']
    except (ValueError, KeyError, IndexError):
        res['strip'] = None
    subprocess.run(CTL + ['shutdown'], capture_output=True, text=True, env=env)
finally:
    host.kill()
    host.wait()
reads = [json.loads(x)['t'] for x in open(log, encoding='utf-8') if '"state"' in x]
gaps = sorted(((round(b - a, 3), round(a - reads[0], 1)) for a, b in zip(reads, reads[1:])), reverse=True)
res.update(state_reads=len(reads), first_read_after_launch_s=round(reads[0] - t0, 1) if reads else None,
           longest_gaps_s=gaps[:6])
with open(outp, 'w', encoding='utf-8', newline='\n') as f:
    f.write(json.dumps(res, indent=1) + '\n')
print(json.dumps({k: v for k, v in res.items() if k != 'launch'}))

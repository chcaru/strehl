"""Candidate 19 (a copy of closeup-cal-review/drive.py, made by mkdrive19.py: paths one folder deeper;
switch `c19off` sets STREHL_CAP_WORDS, STREHL_REQUEST_QUEUE and STREHL_HOLD_LEAVING off).

Review of lane closeup-cal: drive a scratch test desktop (this review's build) against the loopback stand-in
host (`fakehost.py`) through the guarded launcher and the control helper. Never the owner's desktop, settings,
receiver, host, camera, plugs or holds: every location is under ROOT and checked by `scratchguard.py`.

    python -I drive.py EXE ROOT NAME SCENARIO on|off OUT.json [PNG]

Pass scenarios (night9, cut, pastend): `calibrate` once, then snapshots every 3 s until the pass leaves the
sweep (or 6 minutes); the pass's record and the readout's words are written to OUT.json. Strip scenario: the
plan view's words, then (with PNG) an offscreen screenshot of Capture on the same scratch settings.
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

exe, root, name, scenario, switch, outp = sys.argv[1:7]
png = sys.argv[7] if len(sys.argv) > 7 else None
HERE = pathlib.Path(__file__).resolve().parent
REPO = HERE.parents[3]
RIG = HERE.parents[1] / 'rig-night'
REVIEW = HERE.parents[1] / 'closeup-cal-review'
sys.path.insert(0, str(RIG))
import scratchguard as G  # noqa: E402

TILE_RUN = pathlib.Path(r'C:\strehl-scratch\impl\rig\caps\night9\stack-1797504313105-91147')


def free_port():
    s = socket.socket()
    s.bind(('127.0.0.1', 0))
    p = s.getsockname()[1]
    s.close()
    return p


base = pathlib.Path(root) / name
if base.exists():
    shutil.rmtree(base)
for sub in ('settings', 'local', 'receiver', 'runs'):
    (base / sub).mkdir(parents=True)
G.check('review scratch', base)
hport, rport = free_port(), free_port()
hkey, rkey = secrets.token_hex(24), secrets.token_hex(24)
registry = {}
if scenario == 'strip':
    # The night 9 tile's records only (no RAW), copied read only, as the newest registered run.
    run = base / 'runs' / TILE_RUN.name
    run.mkdir()
    for f in ('manifest.json', 'transfer-receipts.jsonl', 'events.jsonl', 'result.json'):
        shutil.copyfile(TILE_RUN / f, run / f)
    registry[TILE_RUN.name] = {"folder": str(run), "compress_raw": True}
# Lane closeup-cal (after rig day 10): a registry of scratch copies of run records (metadata only), given by
# the driver, in place of the one above.
if os.environ.get('DRIVE_REGISTRY'):
    registry = json.load(open(os.environ['DRIVE_REGISTRY'], encoding='utf-8'))
    for v in registry.values():
        G.check('scratch run copy', v['folder'] if isinstance(v, dict) else v)
receiver_json = base / 'receiver' / 'receiver.json'
receiver_json.write_text(json.dumps({"bind": f"127.0.0.1:{rport}", "lan": "10.0.0.0/24", "key": rkey,
                                     "folder": str(base / 'runs'), "compress_raw": True}))
(base / 'receiver' / 'receiver.runs.json').write_text(json.dumps(registry))
settings = base / 'settings' / 'capture.json'
settings.write_text(json.dumps({"controller": f"http://127.0.0.1:{hport}", "pairing_key": hkey,
                                "lan": "10.0.0.0/24", "receiver_config": str(receiver_json)}))
G.check('scratch settings', settings, kind='file')
G.check('scratch receiver config', receiver_json, kind='file')

env = dict(os.environ)
for k in list(env):
    if k.upper().startswith('STREHL_'):
        del env[k]
env['STREHL_RIG_SCR'] = str(base)
if switch == 'c19off':
    env.update(STREHL_CAP_WORDS='off', STREHL_REQUEST_QUEUE='off', STREHL_HOLD_LEAVING='off')
if switch == 'off':
    env['STREHL_SWEEP_EXTEND'] = 'off'
    env['STREHL_PLAN_BYTES'] = 'off'
host = subprocess.Popen([sys.executable, '-I', str(REVIEW / 'fakehost.py'), scenario, str(hport), hkey, str(rport),
                         rkey, str(base / 'host-requests.jsonl')], stdout=subprocess.PIPE, text=True,
                        stdin=subprocess.DEVNULL)
assert host.stdout.readline().startswith('ready')
session = base / 'desk' / (name + '.json')
CTL = [sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--session-file', str(session),
       '--timeout', '120']
res = dict(name=name, scenario=scenario, switch=switch)
try:
    r = subprocess.run([sys.executable, str(RIG / 'launch.py'), name, '--scratch-local', str(base / 'local'),
                        '--exe', exe], capture_output=True, text=True, env=env)
    res['launch'] = (r.stdout + r.stderr).strip()[-600:]

    def ctl(args, stdin=None):
        p = subprocess.run(CTL + args, capture_output=True, text=True, input=stdin, env=env)
        try:
            return p.returncode, json.loads(p.stdout.strip().splitlines()[-1])
        except (ValueError, IndexError):
            return p.returncode, {'raw': (p.stdout + p.stderr)[-800:]}

    def cap(j):
        d = j.get('data') or {}
        return (d.get('result') or d).get('capture') or {}

    def snap():
        rc, j = ctl(['snapshot'])
        return j, cap(j)

    end = time.time() + 60
    while time.time() < end:
        j, c = snap()
        st = c.get('state') or {}
        if st.get('connected') and (c.get('receiver') or {}).get('ok') is not None:
            break
        time.sleep(2)
    res['connected'] = (c.get('state') or {}).get('connected')
    res['capture_keys'] = sorted(c.keys())
    res['capture_status'] = {k: c.get(k) for k in c if 'error' in k or k in ('online', 'configured', 'phase')}
    # Lane closeup-cal: a marked plan's figures after the stored runs are read (DRIVE_WAIT seconds).
    time.sleep(float(os.environ.get('DRIVE_WAIT') or 0))
    if scenario not in ('strip', 'accept', 'owner', 'blockb', 'idle'):
        rev = (j.get('data') or {}).get('revision')
        rc, r = ctl(['call', '--request', '-'], json.dumps({"expected_revision": rev,
                                                            "command": {"operation": "calibrate"}}))
        res['calibrate_call'] = [rc, r]
        end = time.time() + 360
        stages = []
        while time.time() < end:
            time.sleep(3)
            j, c = snap()
            p = ((c.get('tools') or {}).get('calibration') or {}).get('pass') or {}
            stages.append(p.get('stage'))
            if p.get('stage') not in ('aperture', 'sweep', None):
                break
        res['stages'] = stages
        res['pass'] = p
    rc, pv = ctl(['plan-view'])
    res['plan_view'] = pv
    j, c = snap()
    res['stored_raws'] = c.get('stored_raws')
    res['size_samples'] = c.get('size_samples')
    res['host_figures'] = {k: (c.get('state') or {}).get(k) for k in
                           ('storage_frame_bytes', 'storage_required_bytes', 'planned')}
    ctl(['shutdown'])
    if png:
        G.check('screenshot folder', pathlib.Path(png).parent)
        senv = dict(env)
        senv['LOCALAPPDATA'] = str(G.check('scratch LOCALAPPDATA', base / 'local'))
        p = subprocess.run([sys.executable, str(REPO / 'scripts' / 'strehl-control.py'), '--exe', exe, '--timeout',
                            '200', 'screenshot', '--capture', '--route', 'capture', '--capture-settings',
                            str(settings), '--catalog', str(base / 'desk' / 'shot-projects.json'), '--output-dir',
                            str(base / 'out'), '--size', '1600x1000', '--png', png], capture_output=True,
                           text=True, env=senv)
        res['screenshot'] = [p.returncode, (p.stdout + p.stderr).strip()[-600:]]
finally:
    host.kill()
    host.wait()
res['host_requests'] = [json.loads(x) for x in open(base / 'host-requests.jsonl', encoding='utf-8')] \
    if (base / 'host-requests.jsonl').exists() else []
# Lane closeup-cal (question 1): the gaps between the desktop's state reads (its client thread's service).
reads = [x['t'] for x in res['host_requests'] if x.get('op') == 'state']
gaps = sorted(((b - a, a) for a, b in zip(reads, reads[1:])), reverse=True)[:5]
res['state_reads'] = {"count": len(reads), "first": reads[0] if reads else None,
                      "longest_gaps_s": [(round(g, 3), round(t - reads[0], 1)) for g, t in gaps]}
res['host_requests'] = [x for x in res['host_requests'] if x.get('op') != 'state']
pathlib.Path(outp).write_text(json.dumps(res, indent=1) + '\n', encoding='utf-8', newline='\n')
print(json.dumps({k: v for k, v in res.items() if k not in ('host_requests', 'plan_view', 'pass')})[:1500])
print('focus requests', sum(1 for x in res['host_requests'] if x.get('op') == 'focus'),
      'other ops', sorted({x.get('op') for x in res['host_requests'] if x.get('op') != 'focus'}))

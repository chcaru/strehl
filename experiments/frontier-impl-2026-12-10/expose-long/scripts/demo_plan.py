"""Lane expose-long: the rule's choice past the full exposure, run on the demo host.

Starts the real `strehl-capture-headless --demo` (simulated camera, no RAW, no rig) with a scratch config, sends
what the desktop sends for the plan the rule chose in the unit test (four shots, step 36 over 279 units, a highlight
group on every plane), starts it, waits for the end, and counts from the journal's events
the base and highlight groups a plane, against the rule's plane count (9) and its every-plane rung. The simulated
camera offers only 0.6 s, 1/5 s and 1/10 s, so the base is 0.6 s and the rung 1/10 s: the plan's shape (planes,
a rung group on every plane), not its shutters, is what this run checks.

  python demo_plan.py <target/debug> <scratch folder> <out.json>
"""
import json, os, secrets, socket, subprocess, sys, time, urllib.error, urllib.request

bins, folder, outp = sys.argv[1], sys.argv[2], sys.argv[3]


def free_port():
    s = socket.socket(); s.bind(('127.0.0.1', 0)); p = s.getsockname()[1]; s.close(); return p


os.makedirs(folder, exist_ok=True)
port, key = free_port(), secrets.token_hex(24)
cfg = dict(bind=f'127.0.0.1:{port}', pairing_key=key, bridge='', journal_directory=os.path.join(folder, 'journals'),
           transfer=dict(receiver='http://127.0.0.1:9', key='unused', lan='10.0.0.0/24',
                         ram_directory=os.path.join(folder, 'ram'), state_directory=os.path.join(folder, 'state')))
with open(os.path.join(folder, 'headless.json'), 'w') as f:
    json.dump(cfg, f)
log = open(os.path.join(folder, 'host.log'), 'ab')
proc = subprocess.Popen([os.path.join(bins, 'strehl-capture-headless.exe'), '--config',
                         os.path.join(folder, 'headless.json'), '--demo'], stdout=log, stderr=log,
                        stdin=subprocess.DEVNULL)
URL = f'http://127.0.0.1:{port}'


def state():
    r = urllib.request.Request(URL + '/api/state', headers={'Authorization': 'Bearer ' + key})
    return json.load(urllib.request.urlopen(r, timeout=3))


def command(op):
    s = state()
    body = dict(id=secrets.token_hex(8), camera_revision=s['camera_revision'], plan_revision=s['plan_revision'],
                sequence_id=s['sequence_id'], command=op)
    r = urllib.request.Request(URL + '/api/command', data=json.dumps(body).encode(), method='POST',
                               headers={'Authorization': 'Bearer ' + key, 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(r, timeout=30))
    except urllib.error.HTTPError as e:
        raise RuntimeError(f'{op}: {e.read().decode()}')


def until(what, pred, timeout=60):
    end = time.time() + timeout
    s = None
    while time.time() < end:
        s = state()
        if pred(s):
            return s
        time.sleep(0.1)
    raise RuntimeError(f'timeout: {what}: {s and s.get("phase")} {s and s.get("message")}')


SHUTTER_3_2 = (6 << 16) | 10  # the demo's longest (0.6 s), standing for 3.2 s
RUNG_1_3 = (1 << 16) | 10  # the demo's shortest (1/10 s), standing for 1/3 s
res = {}
try:
    end = time.time() + 20
    while True:
        try:
            state(); break
        except Exception:
            if time.time() > end:
                raise
            time.sleep(0.1)
    ready = lambda s: s['phase'] == 'ready' and not s['busy']
    command({'op': 'connect'})
    s = until('ready', ready)
    command({'op': 'pixel_shift', 'shots': 4}); until('shots', ready)
    command({'op': 'exposure', 'iso': 100, 'shutter': SHUTTER_3_2}); until('exposure', ready)
    command({'op': 'settings', 'step': 36, 'settle_ms': 500, 'approach': 128, 'capture_timeout_s': 120})
    until('settings', ready)
    command({'op': 'highlight', 'highlight': {'shutter': RUNG_1_3, 'every': 1, 'first_plane': 1,
                                              'last_plane': 4294967295, 'shots': 4}})
    s = until('highlight', ready)
    here = s['position']
    command({'op': 'mark', 'start': True})
    command({'op': 'focus', 'target': here + 279})
    until('moved', lambda s: s['position'] == here + 279 and ready(s))
    command({'op': 'mark', 'start': False})
    s = until('marked', ready)
    res['plan_before_start'] = s.get('plan')
    seq = s['sequence_id']
    t0 = time.time()
    command({'op': 'start'})

    def finished():
        for root, _, files in os.walk(os.path.join(folder, 'journals')):
            if 'events.jsonl' in files and '"event":"finished"' in open(os.path.join(root, 'events.jsonl')).read():
                return True
        return False

    end = time.time() + 900
    while not finished():
        if time.time() > end:
            raise RuntimeError('the run did not finish')
        time.sleep(0.5)
    res['wall_s'] = round(time.time() - t0, 1)
    res['end_message'] = state().get('message')
finally:
    proc.kill(); proc.wait()

runs = []
for root, _, files in os.walk(os.path.join(folder, 'journals')):
    if 'events.jsonl' in files:
        runs.append(root)
res['runs'] = runs
for run in runs:
    tiers, planes = {}, {}
    for ln in open(os.path.join(run, 'events.jsonl')):
        e = json.loads(ln)
        # The simulated camera downloads nothing, so its groups are read from
        # the exposures it set, one a group, by the plane's ordinal.
        if e.get('event') != 'exposure_intent':
            continue
        d = e['data']
        sh = d.get('shutter')
        tiers[str(sh)] = tiers.get(str(sh), 0) + 1
        planes.setdefault(str(d.get('ordinal')), []).append(sh)
    res.setdefault('groups', {})[run] = dict(by_tier=tiers, by_target=planes)
    mpath = os.path.join(run, 'manifest.json')
    if os.path.exists(mpath):
        m = json.load(open(mpath))
        res['groups'][run]['manifest_plan'] = m.get('plan')
        res['groups'][run]['focus_positions'] = m.get('focus_positions')
open(outp, 'w').write(json.dumps(res, indent=1) + '\n')
print(json.dumps({k: v for k, v in res.items() if k != 'groups'}, indent=1))
for run, g in res.get('groups', {}).items():
    print(run, 'groups by shutter', g['by_tier'], len(g['by_target']), 'planes')

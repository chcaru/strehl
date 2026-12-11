"""Review of lane p4a, question 8: the lane's desktop (debug build) headless, with the lane's release engine,
LOCALAPPDATA and capture settings redirected into scratch; render the product stack under the GPU queue/lock.

  python ui.py launch | snapshot | render | shutdown
"""
import json
import os
import pathlib
import subprocess
import sys
import time

R = pathlib.Path('C:/strehl-scratch/impl/p4a-review')
UI = R / 'ui'
EXE = R / 'bin-ui' / 'Strehl.exe'
ENGINE = R / 'bin-head' / 'strehl.exe'
CAP = pathlib.Path('C:/strehl-scratch/frontier/caps/stack-1796903300319-8919')
SESSION = UI / 'session' / 'ready.json'
CTL = ['python', 'C:/strehl-scratch/impl/wt/p4a/scripts/strehl-control.py', '--exe', str(EXE), '--session-file', str(SESSION)]
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_')}
env['LOCALAPPDATA'] = str(UI / 'localappdata')


def ctl(*a, timeout=60):
    p = subprocess.run(CTL + ['--timeout', str(min(timeout, 300))] + list(a), capture_output=True, text=True, env=env)
    return p.returncode, p.stdout, p.stderr


def snapshot():
    rc, out, err = ctl('snapshot')
    if rc != 0:
        raise SystemExit('snapshot failed %d %s %s' % (rc, out[-500:], err[-500:]))
    return json.loads(out)


def call(command):
    s = snapshot()
    req = UI / 'request.json'
    req.write_text(json.dumps({'expected_revision': s['data']['revision'], 'command': command}), encoding='utf-8')
    return ctl('call', '--request', str(req))


what = sys.argv[1]
if what == 'launch':
    cmd = [str(EXE), '--headless', '--agent-session-out', str(SESSION), '--source', str(CAP),
           '--output-dir', str(UI / 'results'), '--catalog', str(SESSION.with_suffix('.projects.json')),
           '--capture-settings', str(UI / 'capture.json'), '--engine', str(ENGINE)]
    log = open(str(SESSION) + '.log', 'ab')
    p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT, env=env,
                         creationflags=0x08000000)
    for _ in range(600):
        if SESSION.exists():
            break
        if p.poll() is not None:
            raise SystemExit('exited %s' % p.returncode)
        time.sleep(0.5)
    print('launched pid', p.pid, flush=True)
elif what == 'snapshot':
    s = snapshot()
    text = json.dumps(s['data']['result'])
    print(text[:int(sys.argv[2]) if len(sys.argv) > 2 else 3000])
elif what == 'render':
    ticket = LOCKS / 'queue' / ('%s-p4a-review.txt' % time.strftime('%Y%m%d%H%M%S'))
    ticket.write_text('p4a-review desktop\n')
    while True:
        older = [q.name for q in (LOCKS / 'queue').iterdir() if q.name < ticket.name and
                 time.time() - time.mktime(time.strptime(q.name[:14], '%Y%m%d%H%M%S')) < 1200]
        if not older:
            try:
                (LOCKS / 'gpu.lock').mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
    try:
        (LOCKS / 'gpu.lock' / 'owner.txt').write_text('p4a-review desktop %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
        ticket.unlink(missing_ok=True)
        rc, out, err = call({'operation': 'start_stack'})
        print('start_stack', rc, out[:600], err[:300], flush=True)
        t0 = time.time()
        started = False
        while time.time() - t0 < 3600:
            time.sleep(15)
            r = snapshot()['data']['result']
            acts = r.get('activities') or {}
            running = acts.get('running') if isinstance(acts, dict) else None
            busy = bool(running) or 'stack' in json.dumps(r.get('job') or {}).lower()
            started = started or busy
            print('%.0f s busy %s' % (time.time() - t0, busy), flush=True)
            if started and not running:
                break
    finally:
        ticket.unlink(missing_ok=True)
        (LOCKS / 'gpu.lock' / 'owner.txt').unlink(missing_ok=True)
        (LOCKS / 'gpu.lock').rmdir()
elif what == 'shutdown':
    print(ctl('shutdown'))

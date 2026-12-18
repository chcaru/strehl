"""qh-ux: one small render through a headless c19 desktop, all scratch, to read what the owner is told.

python -I render.py SOURCE_CAPTURE   (read only; e.g. D:\\StrehlCaptures\\stack-1795649995211-14989)

Waits (up to 45 min) for: no quiet.flag, 33 GB available, idle >= 300 s, no Wow; takes the GPU lock;
launches a headless desktop (scratch LOCALAPPDATA, catalog, output, capture settings; STREHL_* stripped
except the brief's render limits), imports SOURCE, sends start_stack, polls snapshots, cancels under
10 GB available, then records notices, activities, diagnostics.checks and the status into
out/render-record.json, shuts the desktop down and releases the lock.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

EXE = r'C:\strehl-scratch\impl\integration\c19\package\Strehl.exe'
CTL = r'C:\strehl-scratch\impl\wt\qh-ux\scripts\strehl-control.py'
S = pathlib.Path(r'C:\strehl-scratch\impl\qh-ux')
LOCK = pathlib.Path(r'C:\strehl-scratch\impl\locks\gpu.lock')
QUIET = pathlib.Path(r'C:\strehl-scratch\impl\locks\quiet.flag')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
src = sys.argv[1]
desk = S / 'rdesk'
out = S / 'rout'
desk.mkdir(exist_ok=True)
out.mkdir(exist_ok=True)
local = S / 'local'
session = desk / ('r-%d.json' % int(time.time()))
env = {k: v for k, v in os.environ.items() if not k.startswith('STREHL_')}
env.update(LOCALAPPDATA=str(local), STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='1024',
           STREHL_PYRAMID_WORKERS='2')
log = open(S / 'render.log', 'a', encoding='utf-8')


def say(*a):
    print(time.strftime('%H:%M:%S'), *a, file=log, flush=True)


def avail_gb():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        "(Get-Counter '\\Memory\\Available MBytes').CounterSamples.CookedValue"],
                       capture_output=True, text=True)
    return float(r.stdout.strip() or 0) / 1024


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                       capture_output=True, text=True)
    f = dict(p.split('=') for p in r.stdout.split() if '=' in p)
    return float(f.get('idle_s', '0').replace(',', '')), int(f.get('wow', '1'))


def ctl(*args, request=None):
    a = [sys.executable, '-I', CTL, '--exe', EXE, '--session-file', str(session), '--timeout', '120']
    if request is not None:
        p = desk / 'req.json'
        p.write_text(json.dumps(request), encoding='utf-8')
        args = ('call', '--request', str(p))
    r = subprocess.run(a + list(args), capture_output=True, text=True, env=env)
    try:
        return r.returncode, json.loads(r.stdout.strip().splitlines()[-1])
    except Exception:
        return r.returncode, {'raw': r.stdout[-500:], 'err': r.stderr[-500:]}


deadline = time.time() + 45 * 60
while True:
    if QUIET.exists():
        say('quiet.flag present; waiting')
    else:
        g = avail_gb()
        i, w = idle()
        if g >= 33 and i >= 300 and w == 0:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                say('gpu lock held')
        else:
            say('waiting: avail %.1f GB idle %.0f s wow %d' % (g, i, w))
    if time.time() > deadline:
        say('gave up waiting')
        sys.exit(98)
    time.sleep(60)
try:
    (LOCK / 'owner.txt').write_text('qh-ux render ' + src)
    rc, rep = ctl('launch', '--source', src, '--output-dir', str(out),
                  '--catalog', str(desk / ('cat-%d.json' % int(time.time()))),
                  '--capture-settings', str(S / 'settings' / 'capture.json'))
    say('launch', rc, json.dumps(rep)[:300])
    pid = rep.get('data', {}).get('pid') if isinstance(rep, dict) else None
    say('pid', pid)
    # Wait for the import, then start.
    started = False
    for _ in range(120):
        rc, snap = ctl('snapshot')
        res = snap.get('data', {}).get('result', {}) if isinstance(snap, dict) else {}
        if res.get('source_count'):
            rc, r = ctl(request={'expected_revision': snap['data']['revision'],
                                 'command': {'operation': 'start_stack'}})
            say('start_stack', rc, json.dumps(r)[:300])
            started = rc == 0
            break
        time.sleep(5)
    t0 = time.time()
    snap = {}
    while started and time.time() - t0 < 40 * 60:
        time.sleep(10)
        rc, snap = ctl('snapshot')
        res = snap.get('data', {}).get('result', {})
        cur = (res.get('activities') or {}).get('current') or []
        g = avail_gb()
        if g < 10:
            say('under 10 GB: cancel')
            ctl(request={'expected_revision': snap['data']['revision'], 'command': {'operation': 'cancel_stack'}})
            break
        if not cur and time.time() - t0 > 30:
            break
    res = snap.get('data', {}).get('result', {}) if isinstance(snap, dict) else {}
    keep = {k: res.get(k) for k in ('status', 'error', 'notices', 'activities', 'diagnostics', 'route')}
    (out / 'render-record.json').write_text(json.dumps(keep, indent=1), encoding='utf-8')
    say('recorded; status', str(res.get('status'))[:200], 'seconds', round(time.time() - t0))
    rc, r = ctl('shutdown')
    say('shutdown', rc, json.dumps(r)[:200])
finally:
    for f in LOCK.iterdir():
        f.unlink()
    LOCK.rmdir()
    say('lock released')

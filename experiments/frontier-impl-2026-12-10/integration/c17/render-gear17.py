"""Candidate 17, check A: the witness master with the packaged strehl-cli.exe (a copy of c16/render-gear16.py).

  python -I render-gear17.py <tag> <exe> <capture> [KEY=VALUE ...]

Changes from render-gear16.py: scratch C:/strehl-scratch/impl/integration/c17chk; it starts only with 33 GB
available and the owner away (idle.ps1: idle_s >= 300, wow=0); and a watchdog of its own stops the render (its own
child, by its pid) if available memory falls under 10 GB. As before: every STREHL_* / RAYON_* of the caller removed,
the desktop's environment for a four-shot capture with every RenderSettings field at its default, then the
KEY=VALUE arms; a fresh private STREHL_CACHE_DIR per render, deleted after; the GPU lock and its queue; waits while
quiet.flag exists; below-normal priority; the capture folder's listing compared before and after; the master hashed
and deleted.
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import threading
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'
SCR = pathlib.Path('C:/strehl-scratch/impl/integration/c17chk')
START_GB, FLOOR_GB = 33.0, 10.0

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = [tuple(kv.split('=', 1)) for kv in sys.argv[4:]]

out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()


def listing(d):
    rows = []
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat()
        rows.append((str(p.relative_to(d)), st.st_size, st.st_mtime_ns))
    return rows


def avail_gb():
    return psutil.virtual_memory().available / 1e9


def idle():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                          capture_output=True, text=True).stdout.strip()
    m = re.search(r'idle_s=([\d,]+) wow=(\d+)', line)
    return line, bool(m) and int(m.group(1).replace(',', '')) >= 300 and m.group(2) == '0'


while True:
    line, away = idle()
    if not QUIET.exists() and away and avail_gb() >= START_GB:
        break
    print('waiting: quiet %s, %s, available %.1f GB' % (QUIET.exists(), line, avail_gb()), flush=True)
    time.sleep(60)

env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for k, v in envs:
    env[k] = v
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]

before = listing(capture)
held = False
ticket = None
rc = -1
low = {'min_gb': 1e9, 'stopped': False}
try:
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-integrate.txt')
    ticket.write_text('integrate %s\n' % tag)

    def older_waiting():
        now = time.time()
        for t in QUEUE.iterdir():
            try:
                if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                    return True
            except FileNotFoundError:
                pass
        return False

    while True:
        if not older_waiting() and not QUIET.exists():
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('integrate %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s available %.1f GB idle %s\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), exe, time.strftime('%Y-%m-%d %H:%M:%S'), avail_gb(),
            idle()[0]))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()

        def watchdog():
            while p.poll() is None:
                gb = avail_gb()
                low['min_gb'] = min(low['min_gb'], gb)
                if gb < FLOOR_GB:
                    low['stopped'] = True
                    p.kill()
                    return
                time.sleep(0.5)

        w = threading.Thread(target=watchdog, daemon=True)
        w.start()
        t0 = time.time()
        rc = p.wait()
        w.join(timeout=5)
        log.write('\nexit %d wall %.1f s; least available %.1f GB; watchdog stopped it: %s\n' % (
            rc, time.time() - t0, low['min_gb'], low['stopped']))
finally:
    if ticket is not None:
        ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


after = listing(capture)
same = before == after
digest = sha(master) if master.exists() and not low['stopped'] else None
print(tag, 'exit', rc, 'master', digest, 'capture-unchanged', same, 'least-available-GB', round(low['min_gb'], 1),
      'watchdog-stopped', low['stopped'], flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ncapture-unchanged %s\nleast-available-GB %.1f\nwatchdog-stopped %s\n' % (
    digest, rc, same, low['min_gb'], low['stopped']))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s exit %d master %s capture-unchanged %s env %s\n' % (
        tag, rc, digest, same, ' '.join('%s=%s' % kv for kv in envs)))
(out / 'result.tiff').unlink(missing_ok=True)
master.unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(rc)

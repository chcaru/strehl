"""Lane step-pair: one strehl render under the desktop's default render settings, isolated.

    python -I render.py <tag> <exe> <capture> [KEY=VALUE ...]

Copied from the rig lane's n7render.py (night 7, which renders were made with), with these changes:
- outputs in C:/strehl-scratch/impl/step-pair/render/<tag>/; the GPU lock's owner.txt and queue ticket say step-pair;
- the fresh private STREHL_CACHE_DIR per render starts EMPTY: no copy of the owner's restoration store or choices
  (night 7 seeded both). The warp map, group journal, highlight plans, cutoff store and choices land there, never in
  the capture and never in the owner's cache. STREHL_WARPMAP is not set: in `stack` it names an existing sidecar to
  load (merge_cmd.rs, WARPMAP_ENV), so the fresh cache is what isolates the map;
- the master is kept; result.tiff (the engine's own sRGB picture) is deleted after hashing, to save disk;
- memory, by the root's amended rule for this lane (2026-12-16, 05:58): start only with 28 GB available or more
  (psutil's available memory); GPU fold only; a watchdog polls every 2 s and stops this render by its process id if
  available memory falls under 10 GB (recorded STOPPED, not retried); the render's peak private bytes (psutil
  peak_pagefile) and the lowest available memory seen are recorded (rule 53). The escalation rule (a larger arm only
  if the last render left 12 GB at its worst) and the owner-back rule are batch.py's.
Every STREHL_* / RAYON_* of the caller is removed; then the desktop's environment for a four-shot capture with every
setting at its default (as n7render.py); then the KEY=VALUE arms.

Before taking the GPU lock: waits while quiet.flag exists, while Wow.exe runs, while an older queue ticket waits, and
while available memory is under 28 GB, polling every 30 s. Below-normal priority. The capture folder's listing (names,
sizes, modification times) is compared before and after. Appends a line to render/renders.txt.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/step-pair/render')
MIN_FREE = 28.0
KILL_UNDER = 10.0

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = [tuple(kv.split('=', 1)) for kv in sys.argv[4:]]
assert all(k != 'STREHL_GPU_FOLD' for k, _ in envs), 'GPU fold only'

out = SCR / tag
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


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def wow_running():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True, text=True)
    return 'Wow.exe' in r.stdout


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
rc = -1
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-step-pair.txt')
ticket.write_text('step-pair %s\n' % tag)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


lowest = None
peak_private = 0
stopped = False
start_avail = 0.0
try:
    while True:
        if not older_waiting() and not QUIET.exists() and not wow_running():
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                held = False
            if held:
                fg = free_gb()
                if fg >= MIN_FREE:
                    break
                print('%s available %.1f GB under %.0f; waiting' % (tag, fg, MIN_FREE), flush=True)
                LOCK.rmdir()
                held = False
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('step-pair %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    start_avail = free_gb()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s available_gb: %.1f\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), exe, time.strftime('%Y-%m-%d %H:%M:%S'), start_avail))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        try:
            ps = psutil.Process(p.pid)
        except psutil.Error:
            ps = None
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            try:
                if ps is not None:
                    mi = ps.memory_info()
                    peak_private = max(peak_private, getattr(mi, 'peak_pagefile', 0), getattr(mi, 'private', 0))
            except psutil.Error:
                pass
            if fg < KILL_UNDER:
                stopped = True
                p.kill()
                log.write('\nSTOPPED by the watchdog: available %.1f GB under %.0f\n' % (fg, KILL_UNDER))
                break
            time.sleep(2)
        p.wait()
        rc = p.returncode
        log.write('\nexit %d\n' % rc)
finally:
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
digest = sha(master) if master.exists() and not stopped else None
for name in ('optical-cutoffs.json', 'optical-restore-choices.json'):
    if (cache / name).exists():
        shutil.copyfile(cache / name, out / ('after-' + name))
mem = 'start-available-gb %.1f lowest-available-gb %s peak-private-gb %.1f%s' % (
    start_avail, None if lowest is None else round(lowest, 1), peak_private / 2 ** 30, ' STOPPED' if stopped else '')
print(tag, 'exit', rc, 'master', digest, 'capture-unchanged', same, mem, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ncapture-unchanged %s\n%s\n' % (digest, rc, same, mem))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s %s exit %d master %s capture-unchanged %s %s env %s exe %s capture %s\n' % (
        time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, digest, same, mem, ' '.join('%s=%s' % kv for kv in envs),
        pathlib.Path(exe).name, capture))
(out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(3 if stopped else rc)

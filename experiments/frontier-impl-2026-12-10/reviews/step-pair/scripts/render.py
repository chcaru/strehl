"""Review step-pair: one strehl render, isolated (lane step-pair's render.py with the review's stricter rules).

    python -I render.py <tag> <exe> <arm dir> [KEY=VALUE ...]

Same environment as the lane's render.py (the desktop's for a four-shot capture, every setting at its default; an
EMPTY private STREHL_CACHE_DIR per render; STREHL_WARPMAP not set; GPU fold only). Changes, by the root's rules for
this review (2026-12-16):
- refuses to start (exit 4, nothing run) if the arm holds more than 128 RAWs, if quiet.flag exists, if Wow runs,
  if the idle probe reads idle_s under 300 (the owner at the PC), or if available memory is under 33 GB;
- the GPU lock is taken with mkdir and released in all cases; a watchdog polls every 2 s and stops this render by
  its own process id if available memory falls under 10 GB (exit 3, recorded STOPPED, not retried);
- the arm folder's listing is compared before and after; outputs in C:/strehl-scratch/impl/review-step-pair/render.
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-step-pair/render')
MIN_FREE = 33.0
KILL_UNDER = 10.0

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = [tuple(kv.split('=', 1)) for kv in sys.argv[4:]]
assert all(k != 'STREHL_GPU_FOLD' for k, _ in envs), 'GPU fold only'


def free_gb():
    return psutil.virtual_memory().available / 2 ** 30


def idle_s():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                        r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True, text=True)
    m = re.search(r'idle_s=([\d,]+)', r.stdout)
    w = re.search(r'wow=(\d+)', r.stdout)
    return (int(m.group(1).replace(',', '')) if m else 0), (int(w.group(1)) if w else 1)


def refuse(why):
    print(tag, 'REFUSED', why, flush=True)
    SCR.mkdir(parents=True, exist_ok=True)
    with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s REFUSED %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), tag, why))
    sys.exit(4)


raws = len(list(pathlib.Path(capture).glob('*.straw')))
if raws > 128:
    refuse('arm has %d RAWs, over 128' % raws)
if QUIET.exists():
    refuse('quiet.flag exists')
idle, wow = idle_s()
if idle < 300 or wow:
    refuse('owner at the PC (idle_s %d, wow %d)' % (idle, wow))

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
lowest = None
peak_private = 0
stopped = False
start_avail = 0.0
try:
    waited = 0
    while not held:
        try:
            LOCK.mkdir()
            held = True
        except FileExistsError:
            if waited > 90 * 60:
                refuse('gpu.lock held by another lane for 90 min')
            time.sleep(30)
            waited += 30
    if QUIET.exists():
        refuse('quiet.flag exists (after the lock)')
    idle, wow = idle_s()
    if idle < 300 or wow:
        refuse('owner at the PC after the lock (idle_s %d, wow %d)' % (idle, wow))
    start_avail = free_gb()
    if start_avail < MIN_FREE:
        refuse('available %.1f GB under %.0f' % (start_avail, MIN_FREE))
    (LOCK / 'owner.txt').write_text('review-step-pair %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s available_gb: %.1f idle_s: %d raws: %d\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), exe, time.strftime('%Y-%m-%d %H:%M:%S'), start_avail,
            idle, raws))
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
print(tag, 'exit', rc, 'master', digest, 'arm-unchanged', same, mem, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\narm-unchanged %s\n%s\n' % (digest, rc, same, mem))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s %s exit %d master %s arm-unchanged %s %s env %s raws %d idle_s %d\n' % (
        time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, digest, same, mem, ' '.join('%s=%s' % kv for kv in envs),
        raws, idle))
(out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(3 if stopped else rc)

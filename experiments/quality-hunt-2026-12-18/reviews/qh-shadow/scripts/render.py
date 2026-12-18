"""Review of qh-shadow: the lane's driver, scratch moved to C:/strehl-scratch/impl/qh-review-shadow/, warp maps copied out of the cache.

Lane qh-shadow (qh-compute's render.py with tonight's limits): one isolated strehl render under the root's rules (lane c4-pair's render.py, adapted).

    python -I render.py <tag> <exe> <capture or arm dir> [KEY=VALUE ...]

Environment: the desktop's for a four-shot capture as candidate 19's jobs.rs (same switches) `render_command` builds it, every setting
at its default (TIFF compression, which leaves pixels unchanged, not set), every STREHL_* / RAYON_* of the caller
removed, then:
- STREHL_CACHE_DIR: an empty private cache in the render's own scratch folder (alignment map, group journal, cutoff
  store and choices land there; never the capture, never the owner's cache). STREHL_WARPMAP is NOT set: in `stack`
  it names an existing sidecar to LOAD (lane c4-pair's finding), so the private cache isolates the solve instead;
- LOCALAPPDATA: a scratch folder of this lane (nothing may reach the owner's Strehl folders);
- the root's memory switches always: STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=1024, STREHL_PYRAMID_WORKERS=2;
- STORE_IN=<file> / CHOICES_IN=<file> seed the private cache with optical-cutoffs.json / optical-restore-choices.json
  (the owner's store as backed up by the rig lane, read only); every other KEY=VALUE is passed to strehl.
- A single-shot capture gets no STREHL_PIXEL_SHIFT / ASSEMBLY / RESTORE_GLINTS (as jobs.rs: four-shot only).
Rules (the root's brief of 2026-12-17): refuses (exit 4, nothing run) if quiet.flag exists, if the idle probe reads
idle_s under 300 or wow not 0, or if available memory at the start is under 33 GB. GPU fold only (auto). One render at
a time under gpu.lock (mkdir; owner.txt names this lane). A watchdog polls every 2 s and kills this render by its own
pid if available memory falls under 10 GB (exit 3, STOPPED), or if the owner is back (idle_s under 60) while
available is under 15 GB (exit 5, outputs deleted, rerun later). Records the available memory at the start, the
lowest during, and the peak private bytes of strehl-cli. The input folder's listing (names, sizes, write times) is
compared before and after. Wall time is noted as a rough fact only.
Outputs in C:/strehl-scratch/impl/qh-shadow/render/<tag>/. Tonight's limits (root's brief to qh-shadow): start at 27 GB
available with the lock and idle_s >= 300, wow=0; stop under 5 GB or if the owner returns; READ_AHEAD_MB=2048 for the
close-up. ARG=<x> appends an argument to the strehl command line. The render's result.tiff is deleted after (the
linear master is what is measured).
"""
import hashlib
import json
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
SCR = pathlib.Path('C:/strehl-scratch/impl/qh-review-shadow/render')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qh-review-shadow/local')
KILL_UNDER = 5.0  # tonight's rule (root, 2026-12-18 05:00)
MIN_FREE = 27.0  # tonight's rule
MEMSW = [('STREHL_DECODE_THREADS', '4'), ('STREHL_READ_AHEAD_MB', '1024'), ('STREHL_PYRAMID_WORKERS', '2')]

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs, store_in, choices_in = list(MEMSW), None, None
extra_args = []
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'ARG':  # an extra strehl argument, e.g. ARG=--pyramid-exponent ARG=1e-6
        extra_args.append(v)
    elif k == 'READ_AHEAD_MB':  # the close-up needs 2048 tonight
        envs = [(a, v if a == 'STREHL_READ_AHEAD_MB' else b) for a, b in envs]
    elif k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'CHOICES_IN':
        choices_in = pathlib.Path(v)
    else:
        envs.append((k, v))
assert all(k not in ('STREHL_GPU_FOLD', 'STREHL_CACHE_DIR', 'LOCALAPPDATA', 'STREHL_WARPMAP') for k, _ in envs)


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
manifest = json.loads((pathlib.Path(capture) / 'manifest.json').read_text(encoding='utf-8'))
four_shot = (manifest.get('pixel_shift_shots') or 1) >= 4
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
if store_in is not None:
    shutil.copyfile(store_in, cache / 'optical-cutoffs.json')
if choices_in is not None:
    shutil.copyfile(choices_in, cache / 'optical-restore-choices.json')
LOCAL.mkdir(parents=True, exist_ok=True)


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
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
})
if four_shot:
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
for k, v in envs:
    env[k] = v
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)] + extra_args

before = listing(capture)
held = False
rc = -1
lowest = None
peak_private = 0
stopped = False
owner_stop = False
last_idle = 0.0
start_avail = 0.0
t0 = time.time()
try:
    waited = 0
    QUEUE = LOCKS / 'queue'
    ticket = QUEUE / ('%s-qh-review-shadow.txt' % time.strftime('%Y%m%d%H%M%S'))
    ticket.write_text('qh-review-shadow %s\n' % tag)
    try:
        while not held:
            os.utime(ticket)
            now = time.time()
            older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                     and t.name < ticket.name]
            try:
                if older or free_gb() < MIN_FREE or QUIET.exists():
                    raise FileExistsError  # wait: an older ticket, memory, or the quiet flag
                LOCK.mkdir()
                held = True
            except FileExistsError:
                if waited > 240 * 60:
                    refuse('gpu.lock, an older ticket or memory under %.0f GB for 240 min' % MIN_FREE)
                time.sleep(15)
                waited += 15
    finally:
        ticket.unlink(missing_ok=True)
    (LOCK / 'owner.txt').write_text('qh-review-shadow %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    if QUIET.exists():
        refuse('quiet.flag exists (after the lock)')
    idle, wow = idle_s()
    if idle < 300 or wow:
        refuse('owner at the PC after the lock (idle_s %d, wow %d)' % (idle, wow))
    start_avail = free_gb()
    tries = 0
    while start_avail < MIN_FREE:
        # memory dipped between the check and the lock: give the lock back and wait, up to 60 minutes
        if held:  # only ever release a lock this process took
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
            held = False
        tries += 1
        if tries > 240:
            refuse('available %.1f GB under %.0f (%d RAWs) after the lock, 60 min' % (start_avail, MIN_FREE, raws))
        time.sleep(15)
        if free_gb() >= MIN_FREE and not QUIET.exists():
            try:
                LOCK.mkdir()
                held = True
                (LOCK / 'owner.txt').write_text('qh-review-shadow %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
                start_avail = free_gb()
            except FileExistsError:
                pass
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('args: %s\n' % ' '.join(extra_args))
        log.write('capture: %s env: %s store_in: %s choices_in: %s exe: %s start: %s available_gb: %.1f idle_s: %d '
                  'raws: %d four_shot: %s\n' % (capture, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in,
                                                exe, time.strftime('%Y-%m-%d %H:%M:%S'), start_avail, idle, raws,
                                                four_shot))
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
            if time.time() - last_idle > 10:  # tonight: stop if the owner returns at all
                last_idle = time.time()
                ii, ww = idle_s()
                if ii < 60:
                    stopped = owner_stop = True
                    p.kill()
                    log.write('\nSTOPPED: owner back (idle_s %d) with %.1f GB available\n' % (ii, fg))
                    break
            time.sleep(2)
        p.wait()
        rc = p.returncode
        log.write('\nexit %d\n' % rc)
finally:
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
wall = time.time() - t0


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
mem = 'start-available-gb %.1f lowest-available-gb %s peak-private-gb %.1f wall-s %.0f%s' % (
    start_avail, None if lowest is None else round(lowest, 1), peak_private / 2 ** 30, wall,
    ' STOPPED' if stopped else '')
print(tag, 'exit', rc, 'master', digest, 'input-unchanged', same, mem, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ninput-unchanged %s\n%s\n' % (digest, rc, same, mem))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s %s exit %d master %s input-unchanged %s %s env %s store_in %s raws %d idle_s %d capture %s\n' % (
        time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, digest, same, mem, ' '.join('%s=%s' % kv for kv in envs),
        store_in, raws, idle, capture))
for wm in cache.glob('*.warpmap.txt'):
    shutil.copyfile(wm, out / wm.name)
shutil.rmtree(cache, ignore_errors=True)
(out / 'result.tiff').unlink(missing_ok=True)
if owner_stop:
    master.unlink(missing_ok=True)
    (out / 'result.tiff').unlink(missing_ok=True)
sys.exit(5 if owner_stop else 3 if stopped else rc)

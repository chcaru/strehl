"""Lane c4-pair: one isolated strehl render (the review of step-pair's render.py with this lane's rules).

    python -I render.py <tag> <exe> <capture or arm dir> [KEY=VALUE ...]

Environment: the desktop's for a four-shot capture, every setting at its default (the rig lane's d8render.py and the
step-pair renders), every STREHL_* / RAYON_* of the caller removed, then:
- STREHL_CACHE_DIR: an empty private cache in the render's own scratch folder (warp map, group journal, cutoff store
  and choices land there; never the capture, never the owner's cache);
- LOCALAPPDATA: a scratch folder of this lane (nothing may reach the owner's Strehl folders);
- STREHL_WARPMAP is NOT set: in `stack` it names an existing sidecar to LOAD (merge_cmd.rs, alignment_for_observed),
  so a fresh path would fail; the private cache isolates the solve instead (recorded in c4-pair.md);
- arm words: STORE_IN=<file> / CHOICES_IN=<file> seed the cache with optical-cutoffs.json /
  optical-restore-choices.json (the rig lane seeded the owner's store copy); MEMSW=1 adds STREHL_DECODE_THREADS=4,
  STREHL_READ_AHEAD_MB=1024, STREHL_PYRAMID_WORKERS=2; every other KEY=VALUE is passed to strehl.
Rules (the root's brief of 2026-12-16): refuses (exit 4, nothing run) if quiet.flag exists, if the idle probe reads
idle_s under 300 or wow not 0, or if available memory at the start is under 33 GB (arms of 128 RAWs or fewer) or 35
GB (more; 33 GB with the memory switches on, by the root's ruling, unless the first full render's lowest
available fell under 12 GB); GPU fold only; one render at a time under gpu.lock (mkdir; owner.txt names this lane); a watchdog polls
every 2 s and kills this render by its own pid if available memory falls under 10 GB (exit 3, STOPPED), or if the owner is back (idle_s under 60) while available is under 15 GB (exit 5,
outputs deleted, rerun later). Records the
available memory at the start, the lowest during, and the peak private bytes (psutil peak_pagefile) of strehl-cli.
The input folder's listing (names, sizes, write times) is compared before and after. No timings are recorded.
Outputs in C:/strehl-scratch/impl/c4-pair/render/<tag>/: master.tiff (kept), result.tiff (kept), log.txt, depth map,
sha256.txt, store/choices after.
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
SCR = pathlib.Path('C:/strehl-scratch/impl/c4-pair/render')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/c4-pair/local')
KILL_UNDER = 10.0
MEMSW = [('STREHL_DECODE_THREADS', '4'), ('STREHL_READ_AHEAD_MB', '1024'), ('STREHL_PYRAMID_WORKERS', '2')]

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs, store_in, choices_in = [], None, None
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'CHOICES_IN':
        choices_in = pathlib.Path(v)
    elif k == 'MEMSW':
        if v == '1':
            envs += MEMSW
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
# The root's ruling of 2026-12-16 (evening): with the three memory switches on, a full render may start at 33 GB;
# if the first such render's lowest available fell under 12 GB (render/fullfloor.txt reads 35), back to 35 GB.
FULLFLOOR = SCR / 'fullfloor.txt'
memsw_on = all(kv in envs for kv in MEMSW)
if raws <= 128:
    min_free = 33.0
elif memsw_on:
    min_free = float(FULLFLOOR.read_text().split()[0]) if FULLFLOOR.exists() else 33.0
else:
    min_free = 35.0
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
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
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
owner_stop = False
last_idle = 0.0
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
    (LOCK / 'owner.txt').write_text('c4-pair %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    if QUIET.exists():
        refuse('quiet.flag exists (after the lock)')
    idle, wow = idle_s()
    if idle < 300 or wow:
        refuse('owner at the PC after the lock (idle_s %d, wow %d)' % (idle, wow))
    start_avail = free_gb()
    if start_avail < min_free:
        refuse('available %.1f GB under %.0f (%d RAWs)' % (start_avail, min_free, raws))
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s store_in: %s choices_in: %s exe: %s start: %s available_gb: %.1f idle_s: %d '
                  'raws: %d\n' % (capture, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in, exe,
                                  time.strftime('%Y-%m-%d %H:%M:%S'), start_avail, idle, raws))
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
            # the root's owner-back rule: the owner at the PC (idle_s under 60) while available is under 15 GB
            if fg < 15.0 and time.time() - last_idle > 10:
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
print(tag, 'exit', rc, 'master', digest, 'input-unchanged', same, mem, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ninput-unchanged %s\n%s\n' % (digest, rc, same, mem))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s %s exit %d master %s input-unchanged %s %s env %s store_in %s raws %d idle_s %d capture %s\n' % (
        time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, digest, same, mem, ' '.join('%s=%s' % kv for kv in envs),
        store_in, raws, idle, capture))
shutil.rmtree(cache, ignore_errors=True)
if raws > 128 and memsw_on and not stopped and not FULLFLOOR.exists() and lowest is not None:
    FULLFLOOR.write_text('%s first full render %s lowest %.1f GB peak private %.1f GB\n' % (
        '33' if lowest >= 12.0 else '35', tag, lowest, peak_private / 2 ** 30))
if owner_stop:
    master.unlink(missing_ok=True)
    (out / 'result.tiff').unlink(missing_ok=True)
sys.exit(5 if owner_stop else 3 if stopped else rc)

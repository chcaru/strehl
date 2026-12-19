"""Review qf-review-veil-surface (the qf-veil-surface driver, paths changed; waits for any integration ticket): one isolated strehl render under the round's render rule (adapted from the qh-shadow review's driver).

    python -I render.py <tag> <exe> <capture dir> [KEY=VALUE ...]

Environment: the desktop's for a four-shot capture as candidate 19's jobs.rs builds it (the review's list), every
STREHL_* / RAYON_* of the caller removed, then:
- STREHL_CACHE_DIR: an empty private cache in the render's own scratch folder (journals, cutoff store and choices land
  there; never the capture, never the owner's cache);
- WARPMAP=<file>: STREHL_WARPMAP names an existing sidecar to LOAD (the alignment is then not solved again);
  SAVEMAP=1 copies the solved map out of the private cache afterwards (saved-*.warpmap.txt beside the master);
- LOCALAPPDATA: a scratch folder of this lane;
- the round's memory switches: STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=2048, STREHL_PYRAMID_WORKERS=2;
- GPU_FOLD=off for the CPU fold (default auto); any other KEY=VALUE is passed to strehl; ARG=<x> appends an argument.
Rules (the round's README): refuses (exit 4, nothing run) if quiet.flag exists, if the idle probe reads idle_s under
300 or wow not 0. Takes a ticket in locks/queue, waits until it is the oldest and 27 GB are available (the root's line for this review; the README says 33), then the
gpu.lock (mkdir, owner.txt names this lane). A watchdog polls every 2 s and kills this render by its own pid if
available memory falls under 10 GB (exit 3, STOPPED) or if the owner is back (idle_s under 60) while under 15 GB.
The input folder's listing (names, sizes, write times) is compared before and after. Outputs in
C:/strehl-scratch/impl/qf-review-veil-surface/render/<tag>/. The result.tiff is deleted unless KEEP_RESULT=1 (the linear master is
what is measured). No timing is recorded (the root times renders).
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

LANE = 'qf-review-veil-surface'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-veil-surface/render')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qf-review-veil-surface/local')
KILL_UNDER = 10.0
MIN_FREE = 27.0  # the root's start line for this reviewer (message of 20:01; the PC idles at about 32 GB)
MEMSW = [('STREHL_DECODE_THREADS', '4'), ('STREHL_READ_AHEAD_MB', '2048'), ('STREHL_PYRAMID_WORKERS', '2')]

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs, extra_args = list(MEMSW), []
warpmap, savemap, keep_result, gpu = None, False, False, 'auto'
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'ARG':
        extra_args.append(v)
    elif k == 'WARPMAP':
        warpmap = v
    elif k == 'SAVEMAP':
        savemap = v == '1'
    elif k == 'KEEP_RESULT':
        keep_result = v == '1'
    elif k == 'GPU_FOLD':
        gpu = v
    elif k == 'MINFREE':  # a stricter start for the CPU fold, which holds about 24 GB on the close-up
        MIN_FREE = float(v)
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


def note(line):
    SCR.mkdir(parents=True, exist_ok=True)
    with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
        f.write('%s %s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), tag, line))


def refuse(why):
    print(tag, 'REFUSED', why, flush=True)
    note('REFUSED ' + why)
    sys.exit(4)


raws = len(list(pathlib.Path(capture).glob('*.straw'))) + len(list(pathlib.Path(capture).glob('*.ARW')))
manifest_path = pathlib.Path(capture) / 'manifest.json'
four_shot = False
if manifest_path.exists():
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    four_shot = (manifest.get('pixel_shift_shots') or 1) >= 4
if QUIET.exists():
    refuse('quiet.flag exists')

out = SCR / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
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
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': gpu, 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache), 'LOCALAPPDATA': str(LOCAL),
})
if four_shot:
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
if warpmap:
    env['STREHL_WARPMAP'] = warpmap
for k, v in envs:
    env[k] = v
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)] + extra_args

before = listing(capture)
held = False
rc = -1
lowest = None
stopped = False
QUEUE = LOCKS / 'queue'
QUEUE.mkdir(parents=True, exist_ok=True)
STRICT = MIN_FREE > 33.0
ticket = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE))
try:
    if not STRICT:
        ticket.write_text('%s %s\n' % (LANE, tag))
    waited = 0
    while not held:
        if STRICT and free_gb() < MIN_FREE:
            # A stricter floor than the round's: wait WITHOUT a ticket, so the other lanes' renders are not held
            # up; take a fresh ticket (the back of the queue) once the memory is there.
            ticket.unlink(missing_ok=True)
            if waited > 900 * 60:
                refuse('no %.0f GB window in 900 min' % MIN_FREE)
            time.sleep(60)
            waited += 60
            continue
        if not ticket.exists():
            ticket = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE))
            ticket.write_text('%s %s\n' % (LANE, tag))
        os.utime(ticket)
        now = time.time()
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and (('integration' in t.name) or (now - t.stat().st_mtime < 1200
                 and t.name < ticket.name))]
        idle, wow = idle_s()
        try:
            if older or free_gb() < MIN_FREE or QUIET.exists() or idle < 300 or wow:
                raise FileExistsError
            LOCK.mkdir()
            held = True
        except FileExistsError:
            if waited > 900 * 60:
                refuse('no render window in 900 min')
            time.sleep(30 if STRICT else 60)
            waited += 30 if STRICT else 60
    (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    idle, wow = idle_s()
    start_avail = free_gb()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('args: %s\n' % ' '.join(extra_args))
        log.write('capture: %s env: %s warpmap: %s gpu: %s exe: %s start: %s available_gb: %.1f idle_s: %d raws: %d '
                  'four_shot: %s\n' % (capture, ' '.join('%s=%s' % kv for kv in envs), warpmap, gpu, exe,
                                       time.strftime('%Y-%m-%d %H:%M:%S'), start_avail, idle, raws, four_shot))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        last_idle = 0.0
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            if fg < KILL_UNDER:
                stopped = True
                p.kill()
                log.write('\nSTOPPED by the watchdog: available %.1f GB under %.0f\n' % (fg, KILL_UNDER))
                break
            if time.time() - last_idle > 10:
                last_idle = time.time()
                ii, _ = idle_s()
                if ii < 60 and fg < 15:
                    stopped = True
                    p.kill()
                    log.write('\nSTOPPED: owner back (idle_s %d) with %.1f GB available\n' % (ii, fg))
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
if savemap:
    for m in sorted(cache.rglob('*.warpmap.txt')):
        shutil.copyfile(m, out / ('saved-' + m.name))
if not keep_result:
    (out / 'result.tiff').unlink(missing_ok=True)
line = 'exit %d master %s input-unchanged %s start-available-gb %.1f lowest-available-gb %s%s gpu %s env %s warpmap %s' % (
    rc, digest, same, start_avail, None if lowest is None else round(lowest, 1), ' STOPPED' if stopped else '', gpu,
    ' '.join('%s=%s' % kv for kv in envs), warpmap)
print(tag, line, flush=True)
note(line)
sys.exit(3 if stopped else (0 if rc == 0 else 1))

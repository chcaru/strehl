"""Review qf-cutoff: one isolated strehl render under the round's render rule (the lane's driver, adapted).

    python -I render.py <tag> <exe> <capture dir> [KEY=VALUE ...]

Adapted from the qh-shadow review's driver (experiments/quality-hunt-2026-12-18/reviews/qh-shadow/scripts/render.py).
The desktop's environment for a four-shot capture (as candidate 19's jobs.rs builds it), every STREHL_* / RAYON_* of
the caller removed, then:
- STREHL_CACHE_DIR: an empty private cache in the render's own scratch folder (alignment map, journals, the cutoff
  store and choices land there; never the capture, never the owner's cache);
- LOCALAPPDATA: a scratch folder of this lane;
- the round's memory switches: STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=2048, STREHL_PYRAMID_WORKERS=2.
Keys: STORE_IN=<file> seeds the private cache's optical-cutoffs.json (a read-only copy); MAP_FROM=<render tag or cache path> copies
that render's cache into this one first (the alignment map and journals; its cutoff store and choices are left out),
so arms of one capture share one solve; FOLD=cpu sets STREHL_GPU_FOLD=off (else the GPU fold); every other KEY=VALUE
is passed to strehl as an environment variable.
Rules (the round's README): a ticket <UTC time>-qf-review-cutoff.txt in locks/queue; it waits while an older ticket, the
lock, the quiet flag, the owner at the PC (idle_s under 300 or wow not 0) or under 33 GB available stands in the way,
then takes gpu.lock (owner.txt names this lane); both removed at the end, also on failure; exit 4 after 360 min. A watchdog stops this render (its own pid) under 10 GB
available, or if the owner comes back (idle_s under 60) while under 15 GB; available memory every 2 s goes to
memory.tsv. The input listing (names, sizes, write
times) is compared before and after. No timing is recorded beyond a rough wall time.
Outputs in C:/strehl-scratch/impl/qf-review-cutoff/render/<tag>/ (log.txt, master.tiff; result.tiff deleted after).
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

LANE = 'qf-review-cutoff'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUIET = LOCKS / 'quiet.flag'
QUEUE = LOCKS / 'queue'
SCR = pathlib.Path('C:/strehl-scratch/impl/qf-review-cutoff/render')
LOCAL = pathlib.Path('C:/strehl-scratch/impl/qf-review-cutoff/local')
KILL_UNDER = 10.0
MIN_FREE = 33.0
MEMSW = [('STREHL_DECODE_THREADS', '4'), ('STREHL_READ_AHEAD_MB', '2048'), ('STREHL_PYRAMID_WORKERS', '2')]
SKIP_FROM_MAP = ('optical-cutoffs.json', 'optical-restore-choices.json')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs, store_in, map_from, fold = list(MEMSW), None, None, 'auto'
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'MAP_FROM':
        map_from = pathlib.Path(v) if (':' in v or '/' in v) else SCR / v / 'cache'
    elif k == 'FOLD':
        assert v in ('cpu', 'gpu'), v
        fold = 'off' if v == 'cpu' else 'auto'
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
        f.write('%s %s\n' % (time.strftime('%Y-%m-%d %H:%M:%S'), line))


def refuse(why):
    print(tag, 'REFUSED', why, flush=True)
    note('%s REFUSED %s' % (tag, why))
    sys.exit(4)


manifest = json.loads((pathlib.Path(capture) / 'manifest.json').read_text(encoding='utf-8'))
four_shot = (manifest.get('pixel_shift_shots') or 1) >= 4
idle = 0

out = SCR / tag
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = out / 'cache'
if map_from is not None:
    shutil.copytree(map_from, cache, ignore=lambda d, names: [n for n in names if n in SKIP_FROM_MAP
                                                               or n.endswith('.tmp')])
else:
    cache.mkdir()
if store_in is not None:
    shutil.copyfile(store_in, cache / 'optical-cutoffs.json')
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
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': fold, 'STREHL_TEMPORAL_ENERGY': 'off',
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
       '--linear-master', str(master)]

before = listing(capture)
held = False
rc = -1
lowest = None
stopped = False
start_avail = 0.0
t0 = time.time()
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / ('%s-%s.txt' % (time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()), LANE))
ticket.write_text('%s %s\n' % (LANE, tag))
try:
    waited = 0
    try:
        while not held:
            os.utime(ticket)
            now = time.time()
            older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                     and t.name < ticket.name]
            idle, wow = idle_s()
            if older or LOCK.exists() or free_gb() < MIN_FREE or QUIET.exists() or idle < 300 or wow:
                if waited > 360 * 60:
                    refuse('waited 360 min (older ticket, lock, memory, quiet flag or owner)')
                time.sleep(20)
                waited += 20
                continue
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                time.sleep(20)
                waited += 20
    finally:
        ticket.unlink(missing_ok=True)
    (LOCK / 'owner.txt').write_text('%s %s %s\n' % (LANE, tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    start_avail = free_gb()
    if start_avail < MIN_FREE:
        refuse('available %.1f GB under %.0f after the lock' % (start_avail, MIN_FREE))
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s fold: %s store_in: %s map_from: %s exe: %s start: %s available_gb: %.1f '
                  'idle_s: %d four_shot: %s\n' % (capture, ' '.join('%s=%s' % kv for kv in envs), fold, store_in,
                                                  map_from, exe, time.strftime('%Y-%m-%d %H:%M:%S'), start_avail,
                                                  idle, four_shot))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        last_idle = 0.0
        trace = open(out / 'memory.tsv', 'w', encoding='utf-8')
        while p.poll() is None:
            fg = free_gb()
            lowest = fg if lowest is None else min(lowest, fg)
            trace.write('%.0f\t%.2f\n' % (time.time() - t0, fg))
            trace.flush()
            if fg < KILL_UNDER:
                stopped = True
                p.kill()
                log.write('\nSTOPPED by the watchdog: available %.1f GB under %.0f\n' % (fg, KILL_UNDER))
                break
            if time.time() - last_idle > 10 and fg < 15.0:
                last_idle = time.time()
                ii, _ = idle_s()
                if ii < 60:
                    stopped = True
                    p.kill()
                    log.write('\nSTOPPED: owner back (idle_s %d) with %.1f GB available\n' % (ii, fg))
                    break
            time.sleep(2)
        p.wait()
        trace.close()
        rc = p.returncode
        log.write('\nexit %d\n' % rc)
finally:
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
    ticket.unlink(missing_ok=True)
wall = time.time() - t0


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


after = listing(capture)
same = before == after
digest = sha(master) if master.exists() and not stopped and rc == 0 else None
for name in SKIP_FROM_MAP:
    if (cache / name).exists():
        shutil.copyfile(cache / name, out / ('after-' + name))
(out / 'result.tiff').unlink(missing_ok=True)
line = '%s exit %d master %s input-unchanged %s start-available-gb %.1f lowest-available-gb %s rough-wall-s %.0f%s env %s ' \
       'fold %s store_in %s map_from %s exe %s' % (
           tag, rc, digest, same, start_avail, None if lowest is None else round(lowest, 1), wall,
           ' STOPPED' if stopped else '', ' '.join('%s=%s' % kv for kv in envs), fold, store_in, map_from, exe)
print(line, flush=True)
note(line)
sys.exit(0 if rc == 0 and same and not stopped else 1)

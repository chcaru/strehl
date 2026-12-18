"""Lane qh-capture (copied from lane qh-atlas render2.py; root and ticket name changed): one strehl render the way the desktop of candidate 19 asks for it
(crates/strehl-ui/src/jobs.rs render_command_with + configure_render_environment, every RenderSettings field at
its default), under the coordinator's conditions for the night of 2026-12-18.

  python -I render2.py <tag> <capture> [KEY=VALUE ...] [ARG=<engine arg> ...] [CACHE_FROM=<tag>] [KEEP_CACHE=1]

Environment: every STREHL_* / RAYON_* of the caller removed; the desktop's environment for a four-shot capture;
lean limits STREHL_DECODE_THREADS=3, STREHL_READ_AHEAD_MB=512, STREHL_PYRAMID_WORKERS=1; STREHL_FOLD_TRACE=1;
a private STREHL_CACHE_DIR in the output folder (CACHE_FROM copies another arm's cache: same warp map file, never
shared). KEY=VALUE words override the environment (the switch-flip arms).

Gate: queue on the GPU lock (mkdir; retry every 30 s; no quiet.flag); once held, require idle_s >= 300, wow = 0
and >= 27 GB available, else release and wait. Watchdog during the render: stop (own pid) under 5 GB available
and retry once after 10 minutes; stop at once if idle_s < 60 (owner back) and wait for idle again. Records wall
time, peak working set and peak private bytes. Releases the lock at the end. Capture listing compared before and
after. Output in C:/strehl-scratch/impl/qh-capture/r/<tag>/.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

EXE = r'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/qh-capture/r')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'

tag, capture = sys.argv[1], sys.argv[2]
envs, extra = [], []
cache_from = None
keep_cache = False
for kv in sys.argv[3:]:
    k, v = kv.split('=', 1)
    if k == 'ARG':
        extra.append(v)
    elif k == 'KEEP_CACHE':
        keep_cache = v == '1'
    elif k == 'CACHE_FROM':
        cache_from = v
    else:
        envs.append((k, v))

out = ROOT / tag
out.mkdir(parents=True, exist_ok=True)


def fresh_cache():
    cache = out / 'cache'
    if cache.exists():
        shutil.rmtree(cache)
    if cache_from:
        shutil.copytree(ROOT / cache_from / 'cache', cache)
    else:
        cache.mkdir()
    return cache


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def avail_gb():
    return psutil.virtual_memory().available / 2**30


def idle():
    r = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', IDLE],
                       capture_output=True, text=True)
    line = r.stdout.strip().splitlines()[-1] if r.stdout.strip() else ''
    f = dict(w.split('=', 1) for w in line.split() if '=' in w)
    try:
        return float(f.get('idle_s', '0').replace(',', '')), int(f.get('wow', '1')), line
    except ValueError:
        return 0.0, 1, line


def log_line(s):
    print(time.strftime('%H:%M:%S'), tag, s, flush=True)


cache = fresh_cache()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
    'STREHL_CACHE_DIR': str(cache),
    'STREHL_DECODE_THREADS': '3', 'STREHL_READ_AHEAD_MB': '512', 'STREHL_PYRAMID_WORKERS': '1',
    'STREHL_FOLD_TRACE': '1',
})
for k, v in envs:
    if v == '-':  # KEY=- removes the variable (the desktop's own default for it)
        env.pop(k, None)
    else:
        env[k] = v
cmd = [EXE, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')] + extra

before = listing(capture)
attempts_low_mem = 0
rc = None
summary_extra = ''
while True:
    # ---- acquire: queue with a ticket (coordinator, 2026-12-18): the lock only when no older ticket waits;
    # an older ticket that has not taken a free lock within 5 minutes is passed.
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-qh-capture.txt')
    ticket.write_text('qh-capture %s\n' % tag)
    free_since = None
    held = False
    while not held:
        older = [t for t in QUEUE.iterdir() if t.name < ticket.name]
        if LOCK.exists():
            free_since = None
        elif older:
            free_since = free_since or time.time()
        if older and (free_since is None or time.time() - free_since < 300):
            time.sleep(15)
            continue
        if not QUIET.exists():
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                pass
        if held:
            idle_s, wow, line = idle()
            a = avail_gb()
            if idle_s >= 300 and wow == 0 and a >= 27.0:
                break
            log_line('lock held but not ready: %s avail %.1f GB; releasing' % (line, a))
            LOCK.rmdir()
            held = False
        time.sleep(30)
    ticket.unlink(missing_ok=True)
    (LOCK / 'owner.txt').write_text('qh-capture %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    for n in ('master.tiff', 'result.tiff', 'master.partial.tiff', 'result.partial.tiff'):
        (out / n).unlink(missing_ok=True)
    cache = fresh_cache()
    t0 = time.time()
    peak_ws = peak_priv = 0
    min_avail = 1e9
    stopped = ''
    try:
        with open(out / 'log.txt', 'a', encoding='utf-8', errors='replace') as log:
            log.write('capture: %s\nexe: %s\nargs: %s\nenv: %s\nstart: %s avail_gb %.1f idle: %s\n' % (
                capture, EXE, ' '.join(cmd[1:]),
                ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith(('STREHL_', 'RAYON_'))),
                time.strftime('%Y-%m-%d %H:%M:%S'), avail_gb(), idle()[2]))
            log.flush()
            p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
            ps = psutil.Process(p.pid)
            log.write('pid %d\n' % p.pid)
            log.flush()
            last_idle = 0
            while p.poll() is None:
                try:
                    mi = ps.memory_info()
                    peak_ws = max(peak_ws, getattr(mi, 'peak_wset', mi.rss))
                    peak_priv = max(peak_priv, getattr(mi, 'peak_pagefile', getattr(mi, 'private', 0)))
                except psutil.Error:
                    pass
                a = avail_gb()
                min_avail = min(min_avail, a)
                if a < 5.0:
                    stopped = 'stopped: available memory under 5 GB'
                    p.kill()
                    break
                if time.time() - (out / 'log.txt').stat().st_mtime > 300:
                    stopped = 'stalled: no log output for 300 s'
                    p.kill()
                    break
                if time.time() - last_idle > 20:
                    last_idle = time.time()
                    idle_s, wow, _ = idle()
                    if idle_s < 60 or wow:
                        stopped = 'stopped: owner back (idle_s %.0f wow %d)' % (idle_s, wow)
                        p.kill()
                        break
                time.sleep(2)
            rc = p.wait()
            wall = time.time() - t0
            log.write('\nexit %d wall_s %.1f peak_wset_gb %.2f peak_private_gb %.2f min_avail_gb %.1f %s\n' % (
                rc, wall, peak_ws / 2**30, peak_priv / 2**30, min_avail, stopped))
    finally:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        try:
            LOCK.rmdir()
        except OSError:
            pass
    if not stopped or stopped.startswith('stalled'):
        summary_extra = stopped
        break
    log_line(stopped)
    if 'memory' in stopped:
        attempts_low_mem += 1
        if attempts_low_mem > 1:
            summary_extra = 'gave up after a second low-memory stop'
            break
        time.sleep(600)
    else:
        time.sleep(120)

after = listing(capture)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


digests = {n: (sha(out / n) if (out / n).exists() else None) for n in ('master.tiff', 'result.tiff')}
summary = '%s %s exit %s wall_s %.1f peak_wset_gb %.2f peak_private_gb %.2f min_avail_gb %.1f master %s result %s ' \
          'capture-unchanged %s args %s env %s %s' % (
              time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, wall, peak_ws / 2**30, peak_priv / 2**30, min_avail,
              digests['master.tiff'], digests['result.tiff'], before == after, ' '.join(extra),
              ' '.join('%s=%s' % kv for kv in envs), summary_extra)
print(summary, flush=True)
with open(ROOT / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write(summary + ' capture ' + capture + '\n')
shutil.rmtree(out / 'cache', ignore_errors=True) if (envs or cache_from) and not keep_cache else None
sys.exit(0 if rc == 0 else 1)

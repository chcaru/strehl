"""Review of qh-atlas: one render of candidate 19 under the night's rules, for the read-ahead stall (qh-atlas-08).

  python -I render-rv.py <tag> <capture> [KEY=VALUE ...] [ARG=<engine arg> ...]

The desktop's environment for a four-shot capture (crates/strehl-ui/src/jobs.rs render_command_with and
configure_render_environment, settings at their defaults, as in the lane's render2.py) plus the lane's lean
limits STREHL_DECODE_THREADS=3, STREHL_READ_AHEAD_MB=512, STREHL_PYRAMID_WORKERS=1 and STREHL_FOLD_TRACE=1;
every other STREHL_* / RAYON_* removed; a private STREHL_CACHE_DIR. KEY=VALUE overrides.

Gate: a ticket in locks/queue; the GPU lock (mkdir) only when no older ticket waits, or when an older ticket has
left a free lock untaken for 5 minutes; no quiet.flag; with the lock held idle_s >= 300, wow = 0 and >= 27 GB
available, else release and wait. Watchdog: stop (own pid) under 5 GB available, if idle_s < 60 or wow, or after
300 s without a log line. Output: C:/strehl-scratch/impl/qh-review-atlas/r/<tag>/.
"""
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

EXE = r'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/qh-review-atlas/r')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'

tag, capture = sys.argv[1], sys.argv[2]
envs, extra = [], []
for kv in sys.argv[3:]:
    k, v = kv.split('=', 1)
    (extra.append(v) if k == 'ARG' else envs.append((k, v)))
out = ROOT / tag
out.mkdir(parents=True, exist_ok=True)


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


def say(s):
    print(time.strftime('%H:%M:%S'), tag, s, flush=True)


cache = out / 'cache'
shutil.rmtree(cache, ignore_errors=True)
cache.mkdir()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
    'STREHL_DECODE_THREADS': '3', 'STREHL_READ_AHEAD_MB': '512', 'STREHL_PYRAMID_WORKERS': '1',
    'STREHL_FOLD_TRACE': '1',
})
for k, v in envs:
    if v == '-':
        env.pop(k, None)
    else:
        env[k] = v
cmd = [EXE, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')] + extra

QUEUE.mkdir(parents=True, exist_ok=True)
mine = sorted(t for t in QUEUE.iterdir() if t.name.endswith('-qh-review-atlas.txt'))
ticket = mine[0] if mine else QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-qh-review-atlas.txt')
if not ticket.exists():
    ticket.write_text('qh-review-atlas %s\n' % tag)
free_since, held = None, False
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
        say('lock held but not ready: %s avail %.1f GB; releasing' % (line, a))
        LOCK.rmdir()
        held = False
    time.sleep(30)
ticket.unlink(missing_ok=True)
(LOCK / 'owner.txt').write_text('qh-review-atlas %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
t0 = time.time()
peak_priv, min_avail, stopped, rc = 0, 1e9, '', None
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
        say('started pid %d' % p.pid)
        last_idle = 0
        while p.poll() is None:
            try:
                mi = ps.memory_info()
                peak_priv = max(peak_priv, getattr(mi, 'peak_pagefile', getattr(mi, 'private', 0)))
            except psutil.Error:
                pass
            a = avail_gb()
            min_avail = min(min_avail, a)
            if a < 5.0:
                stopped = 'stopped: available memory under 5 GB'
            elif time.time() - (out / 'log.txt').stat().st_mtime > 300:
                stopped = 'stalled: no log output for 300 s'
            elif time.time() - last_idle > 20:
                last_idle = time.time()
                idle_s, wow, _ = idle()
                if idle_s < 60 or wow:
                    stopped = 'stopped: owner back (idle_s %.0f wow %d)' % (idle_s, wow)
            if stopped:
                try:
                    cpu = ps.cpu_times()
                    log.write('\nat stop: threads %d cpu user %.1f s system %.1f s\n' % (
                        ps.num_threads(), cpu.user, cpu.system))
                except psutil.Error:
                    pass
                p.kill()
                break
            time.sleep(2)
        rc = p.wait()
        log.write('\nexit %d wall_s %.1f peak_private_gb %.2f min_avail_gb %.1f %s\n' % (
            rc, time.time() - t0, peak_priv / 2**30, min_avail, stopped))
finally:
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError:
        pass
say('exit %s wall %.1f %s' % (rc, time.time() - t0, stopped))
shutil.rmtree(cache, ignore_errors=True)

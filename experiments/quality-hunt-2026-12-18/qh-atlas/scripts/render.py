"""Lane qh-atlas: one strehl render the way the desktop of candidate 19 asks for it (jobs.rs render_command_with,
every RenderSettings field at its default), into scratch.

  python -I render.py <tag> <capture> [KEY=VALUE ...] [ARG=<engine arg> ...] [CACHE_FROM=<tag>] [NO_MASTER=1]

Every STREHL_* / RAYON_* of the caller is removed; then the desktop's environment for a four-shot capture; the
round's limits (STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=1024, STREHL_PYRAMID_WORKERS=2); STREHL_FOLD_TRACE=1;
a private STREHL_CACHE_DIR in the output folder (CACHE_FROM copies another arm's cache first, so the warp map is the
same file but never shared). KEY=VALUE words override the environment.

Waits for: no quiet.flag, no Wow, idle >= 300 s, the GPU lock, >= 33 GB free. Polls free memory during the render and
stops it (its own pid) under 10 GB. Records wall time and the engine's peak working set. Compares the capture's
listing before and after. Output in C:/strehl-scratch/impl/qh-atlas/r/<tag>/.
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
QUIET = LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/qh-atlas/r')
IDLE = r'C:\strehl-scratch\impl\root\idle.ps1'

tag, capture = sys.argv[1], sys.argv[2]
envs, extra = [], []
cache_from = None
master_wanted = True
for kv in sys.argv[3:]:
    k, v = kv.split('=', 1)
    if k == 'ARG':
        extra.append(v)
    elif k == 'CACHE_FROM':
        cache_from = v
    elif k == 'NO_MASTER':
        master_wanted = v != '1'
    else:
        envs.append((k, v))

out = ROOT / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
if cache_from:
    shutil.copytree(ROOT / cache_from / 'cache', cache)
else:
    cache.mkdir()


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def free_gb():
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


env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
    'STREHL_CACHE_DIR': str(cache),
    'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '1024', 'STREHL_PYRAMID_WORKERS': '2',
    'STREHL_FOLD_TRACE': '1',
})
for k, v in envs:
    env[k] = v
cmd = [EXE, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff')]
if master_wanted:
    cmd += ['--linear-master', str(out / 'master.tiff')]
cmd += extra

before = listing(capture)
held = False
rc = -1
peak = 0
stopped = ''
try:
    while True:
        if not QUIET.exists():
            idle_s, wow, line = idle()
            if idle_s >= 300 and wow == 0:
                try:
                    LOCK.mkdir()
                    held = True
                except FileExistsError:
                    held = False
                if held:
                    if free_gb() >= 33.0:
                        break
                    print('%s free %.1f GB; waiting' % (tag, free_gb()), flush=True)
                    LOCK.rmdir()
                    held = False
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('qh-atlas %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s\nexe: %s\nargs: %s\nenv: %s\nstart: %s free_gb %.1f idle: %s\n' % (
            capture, EXE, ' '.join(cmd[1:]),
            ' '.join('%s=%s' % (k, env[k]) for k in sorted(env) if k.startswith(('STREHL_', 'RAYON_'))),
            time.strftime('%Y-%m-%d %H:%M:%S'), free_gb(), idle()[2]))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        ps = psutil.Process(p.pid)
        log.write('pid %d\n' % p.pid)
        log.flush()
        while p.poll() is None:
            try:
                mi = ps.memory_info()
                peak = max(peak, getattr(mi, 'peak_wset', mi.rss))
            except psutil.Error:
                pass
            if free_gb() < 10.0:
                stopped = 'stopped: free memory under 10 GB'
                p.kill()
                break
            time.sleep(2)
        rc = p.wait()
        wall = time.time() - t0
        log.write('\nexit %d wall_s %.1f peak_wset_gb %.2f %s\n' % (rc, wall, peak / 2**30, stopped))
finally:
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()

after = listing(capture)
same = before == after


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


digests = {n: (sha(out / n) if (out / n).exists() else None) for n in ('master.tiff', 'result.tiff')}
summary = '%s %s exit %d wall_s %.1f peak_gb %.2f master %s result %s capture-unchanged %s args %s env %s %s' % (
    time.strftime('%Y-%m-%d %H:%M:%S'), tag, rc, wall, peak / 2**30, digests['master.tiff'], digests['result.tiff'],
    same, ' '.join(extra), ' '.join('%s=%s' % kv for kv in envs), stopped)
print(summary, flush=True)
with open(ROOT / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write(summary + ' capture ' + capture + '\n')
sys.exit(rc)

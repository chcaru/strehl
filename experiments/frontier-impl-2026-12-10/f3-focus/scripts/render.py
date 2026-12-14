"""Lane f3-focus (from lane gate-windows' render.py): one strehl render under the desktop's default render
settings, through the round's GPU lock.

  python render.py <tag> <exe> <capture> [--cam] [KEEP=1] [KEY=VALUE ...]

Every STREHL_* / RAYON_* of the caller removed; then the desktop's environment for a four-shot capture
(lane gate-windows' list); a fresh private STREHL_CACHE_DIR per render (deleted after); then the KEY=VALUE
arms. Default: `--srgb --out result.tiff --linear-master master.tiff` (master hashed; deleted unless
KEEP=1). With --cam: `--demosaic --out cam.tiff` (full resolution, linear camera RGB; kept) and its hash.
Outputs in C:/strehl-scratch/impl/f3-focus/out/<tag>/: log.txt, sha256.txt.
Waits while the quiet flag exists. Lock: C:/strehl-scratch/impl/locks/gpu.lock (mkdir), owner f3-focus.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/f3-focus')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
rest = sys.argv[4:]
cam = '--cam' in rest
keep = 'KEEP=1' in rest
envs = [x for x in rest if x not in ('--cam', 'KEEP=1')]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir(parents=True)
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
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
if cam:
    target = out / 'cam.tiff'
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--demosaic', '--out', str(target)]
else:
    target = out / 'master.tiff'
    cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(target)]

sys.path.insert(0, str(SCR))
import gpulock  # noqa: E402

need = 45.0 if env.get('STREHL_GPU_FOLD') == 'off' else 35.0
need = float(os.environ.get('F3_NEED_GB', need))
held = False
rc = -1
t0 = time.time()
try:
    gpulock.acquire('render ' + tag, need)
    held = True
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s cam: %s start: %s free %.1f GB\n' % (
            capture, ' '.join(envs), exe, cam, time.strftime('%Y-%m-%d %H:%M:%S'), gpulock.free_gb()))
        log.flush()
        t0 = time.time()
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        import psutil
        peak_ws = peak_priv = 0
        least = 1e9
        stopped = False
        ps = psutil.Process(proc.pid)
        while proc.poll() is None:
            try:
                mi = ps.memory_info()
                peak_ws = max(peak_ws, getattr(mi, 'peak_wset', mi.rss))
                peak_priv = max(peak_priv, getattr(mi, 'peak_pagefile', 0), getattr(mi, 'private', 0))
            except psutil.Error:
                pass
            avail = gpulock.free_gb()
            least = min(least, avail)
            if avail < float(os.environ.get('F3_STOP_GB', '0')) and not stopped:
                proc.kill()
                stopped = True
            time.sleep(0.5)
        rc = proc.wait()
        log.write('\nwall %.1f s exit %d peak working set %.2f GB peak private %.2f GB least available %.1f GB%s\n' % (
            time.time() - t0, rc, peak_ws / 2 ** 30, peak_priv / 2 ** 30, least,
            ' STOPPED: available memory under F3_STOP_GB' if stopped else ''))
finally:
    if held:
        gpulock.release()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


digest = sha(target) if target.exists() else None
print(tag, 'exit', rc, 'sha', digest, ' '.join(envs), 'wall %.0f' % (time.time() - t0), flush=True)
mem = [l for l in open(out / 'log.txt', encoding='utf-8', errors='replace') if l.startswith('wall ')]
print(tag, mem[-1].strip() if mem else 'no memory line', flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\n' % (digest, rc))
(out / 'result.tiff').unlink(missing_ok=True)
if not cam and not keep:
    target.unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(rc)

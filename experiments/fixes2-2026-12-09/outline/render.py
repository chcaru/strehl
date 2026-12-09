"""Outline lane (fix2-outline-2026-12-09): one strehl render under the desktop's settings, holding
render.lock for that render only.

  python render.py <cli> <tag> <capture> [KEY=VALUE ...]

The e1m1 lane's render.py (experiments/fixes-2026-12-09/e1m1/render.py) with this lane's paths: every
STREHL_* / RAYON_* of the caller removed, then the desktop's render settings, a private STREHL_CACHE_DIR
per capture and tag (fresh: the solved warp map and the in-focus survey are solved again), then the
KEY=VALUE arms. Writes result.tiff (sRGB) and master.tiff (linear) to
C:/strehl-scratch/sw/fix2-outline/renders/<tag>/ with log.txt and sha256.txt (both files).
Waits while host-quiet.lock or render.lock exists; takes render.lock with O_EXCL; deletes it after.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/fix2-outline/renders')

cli, tag, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = sys.argv[4:]
out = SCRATCH / tag
out.mkdir(parents=True, exist_ok=True)
cache = SCRATCH / 'cache' / tag
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir(parents=True)
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
(out / 'highlight-report.jsonl').unlink(missing_ok=True)
result, master = out / 'result.tiff', out / 'master.tiff'
cmd = [cli, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out', str(result),
       '--linear-master', str(master)]
while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(30)
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'fix2-outline-2026-12-09 {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
    os.close(fd)
    if QUIET.exists():
        RENDER_LOCK.unlink(missing_ok=True)
        continue
    break
try:
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s cli: %s start: %s\n' % (capture, ' '.join(envs), cli,
                                                             time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                              creationflags=0x00004000).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    RENDER_LOCK.unlink(missing_ok=True)
digests = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() if p.exists() else None
           for p in (master, result)}
print(tag, 'exit', rc, digests, flush=True)
(out / 'sha256.txt').write_text(''.join(f'{v}  {k}\n' for k, v in digests.items()) + f'exit {rc}\n')
sys.exit(rc)

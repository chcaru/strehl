"""Optics lane (frontier-optics-2026-12-10): one strehl render under the desktop's settings, holding
render.lock for that render only. Copied from fixes2-2026-12-09/handover/render.py with this lane's
paths; adds STREHL_HIGHLIGHT_PLAN_JOURNAL=off and a private STREHL_WARPMAP-free cache per capture.

  python render.py <tag> <capture> [--master] [KEY=VALUE ...]

Engine C:/strehl-scratch/frontier/bin/strehl.exe (3fa3a84c3, release). Outputs in
C:/strehl-scratch/frontier/optics/render/out/<tag>/: log.txt, master.tiff (--master) or cam.tiff,
sha256.txt, highlight-report.jsonl; the restoration's measured spectra with
STREHL_OPTICAL_RESTORE_DUMP=<path> given as an arm.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/optics/render')
CLI = os.environ.get('H_CLI') or 'C:/strehl-scratch/frontier/bin/strehl.exe'

tag, capture = sys.argv[1], sys.argv[2]
envs = [x for x in sys.argv[3:] if x != '--master']
want_master = '--master' in sys.argv[3:]
out = SCRATCH / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = SCRATCH / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
    'STREHL_HIGHLIGHT_PLAN_JOURNAL': 'off',
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
(out / 'highlight-report.jsonl').unlink(missing_ok=True)
master, cam = out / 'master.tiff', out / 'cam.tiff'
cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--out', str(cam)]
if want_master:
    cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out',
           str(out / 'result.tiff'), '--linear-master', str(master)]
    cam = master
while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(30)  # the root's rule of 04:21: poll the lock every 30-60 s, so one lane's batch cannot starve the rest
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'frontier-optics-2026-12-10 {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
    os.close(fd)
    if QUIET.exists():
        RENDER_LOCK.unlink(missing_ok=True)
        continue
    break
try:
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s cli: %s start: %s\n' % (capture, ' '.join(envs), CLI, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    RENDER_LOCK.unlink(missing_ok=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


digest = sha(cam) if cam.exists() else None
result = out / 'result.tiff'
rdigest = sha(result) if want_master and result.exists() else None
print(tag, 'exit', rc, cam.name, digest, 'result.tiff', rdigest, flush=True)
(out / 'sha256.txt').write_text(f'{digest}\nresult {rdigest}\nexit {rc}\n')
sys.exit(rc)

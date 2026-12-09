"""Review lane: one strehl render under the desktop's settings, holding render.lock for that render only.

  python render.py <tag> <capture> [KEY=VALUE ...]

Adapted from the audit merge lane's merge/render.py (same environment: every STREHL_* / RAYON_* of the
caller removed, then the desktop's render settings, a private STREHL_CACHE_DIR per capture, then the
KEY=VALUE arms). The installed CLI (%LOCALAPPDATA%/Programs/Strehl/strehl-cli.exe) is run, read-only, unless REVIEW_CLI
names another build (phase 2: a build of main for switches the installed CLI predates).
Outputs in C:/strehl-scratch/sw/review/out/<tag>/: log.txt, cam.tiff (--out without --srgb: the
camera-linear measurement output; --linear-master requires --srgb, so no BT.709 master), sha256.txt
(of cam.tiff). With --master: master.tiff (full resolution, BT.709 linear) instead; note the
camera-linear --out of a four-shot stack is at quad resolution (4752 x 3168).
Waits while host-quiet.lock or render.lock exists; takes render.lock with O_EXCL; deletes it after.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/review')
CLI = os.environ.get('REVIEW_CLI') or str(pathlib.Path(os.environ['LOCALAPPDATA']) / 'Programs' / 'Strehl' / 'strehl-cli.exe')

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
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
master, cam = out / 'master.tiff', out / 'cam.tiff'
cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--out', str(cam)]
if want_master:  # full-resolution BT.709 linear master (needs --srgb; result.tiff deleted after)
    cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out',
           str(out / 'result.tiff'), '--linear-master', str(master)]
    cam = master
while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(30)
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'review {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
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
finally:
    RENDER_LOCK.unlink(missing_ok=True)
    released = time.time()
digest = hashlib.sha256(cam.read_bytes()).hexdigest() if cam.exists() else None
print(tag, 'exit', rc, cam.name, digest, flush=True)
(out / 'result.tiff').unlink(missing_ok=True)
(out / 'sha256.txt').write_text(f'{digest}\nexit {rc}\n')
time.sleep(max(0.0, 35 - (time.time() - released)))
sys.exit(rc)

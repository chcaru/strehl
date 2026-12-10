"""Colour-focus lane (frontier-colour-focus-2026-12-10; copied from fixes2-2026-12-09/handover/render.py, cache shared per capture): one strehl render under the desktop's settings, holding render.lock
for that render only.

  python render.py <tag> <capture> [--master] [KEY=VALUE ...]

The review lane's review/render.py with this lane's paths: the same environment (every STREHL_* /
RAYON_* of the caller removed, then the desktop's render settings, a private STREHL_CACHE_DIR per
capture, which is also where the solved warp map is cached, then the KEY=VALUE arms), the lane's copy
of the release CLI ($H_CLI, default C:/strehl-scratch/sw/rig2-render/bin/strehl-cli.exe = a copy of the installed desktop-39abbbac2b1bdffb CLI (source 0baee2293)).
Outputs in C:/strehl-scratch/sw/rig2-render/out/<tag>/: log.txt, master.tiff (--master: full resolution,
BT.709 linear) or cam.tiff, sha256.txt, highlight-report.jsonl.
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
SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/colour-focus/render')
CLI = os.environ.get('H_CLI') or 'C:/strehl-scratch/frontier/bin/strehl.exe'

tag, capture = sys.argv[1], sys.argv[2]
envs = [x for x in sys.argv[3:] if x not in ('--master', '--cam-full')]
want_cam_full = '--cam-full' in sys.argv[3:]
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
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_HIGHLIGHT_PLAN_JOURNAL': 'off',
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
(out / 'highlight-report.jsonl').unlink(missing_ok=True)
master, cam = out / 'master.tiff', out / 'cam.tiff'
cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--out', str(cam)]
if want_cam_full:
    # full resolution, linear, camera-native RGB (white balance, no colour matrix): the channels as the fold made them
    cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--demosaic', '--out', str(cam)]
if want_master:
    cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out',
           str(out / 'result.tiff'), '--linear-master', str(master)]
    cam = master
while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(1)      # the lock is contended by several lanes' short renders
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'frontier-colour-focus {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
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

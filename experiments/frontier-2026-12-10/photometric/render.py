"""Photometric lane: one strehl render under the desktop's settings, holding render.lock for that render.

  python render.py <tag> <capture> [--master] [--cli PATH] [KEY=VALUE ...]

Copied from fixes2-2026-12-09/handover/render.py with this lane's paths. Every STREHL_* / RAYON_* of the
caller is removed, then the desktop's render settings, a private STREHL_CACHE_DIR per capture (the solved
warp map is cached there, so arms share it), `STREHL_HIGHLIGHT_PLAN_JOURNAL=off`, then the KEY=VALUE arms.
Default CLI: the protocol's C:/strehl-scratch/frontier/bin/strehl.exe (3fa3a84c3); the diagnostic build with
`STREHL_AUDIT_GROUP_GAIN` is given with --cli.
Outputs in C:/strehl-scratch/frontier/photometric/render/out/<tag>/: log.txt, master.tiff (--master: full
resolution, linear), result.tiff, result.depth.tif, sha256.txt.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/frontier/photometric/render')
CLI = 'C:/strehl-scratch/frontier/bin/strehl.exe'

args = sys.argv[1:]
if '--cli' in args:
    i = args.index('--cli')
    CLI = args[i + 1]
    del args[i:i + 2]
tag, capture = args[0], args[1]
envs = [x for x in args[2:] if x != '--master']
want_master = '--master' in args[2:]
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
if want_master:
    cmd = [CLI, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out',
           str(out / 'result.tiff'), '--linear-master', str(master)]
    cam = master
while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(0.02)  # eight lanes share the lock and the fastest poller wins every round: match the fastest (0.02 s)
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'frontier-photometric-2026-12-10 {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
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
print(tag, 'exit', rc, cam.name, digest, 'wall %.0f s' % (time.time() - t0), flush=True)
(out / 'sha256.txt').write_text(f'{digest}\nexit {rc}\n')
sys.exit(rc)

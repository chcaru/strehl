# edges lane (fix round 2026-12-09): render a capture under the desktop's settings plus chosen
# switches, holding C:/strehl-scratch/sw/locks/render.lock for exactly one render.
# Adapted from experiments/audit-2026-12-08/merge/render.py (same environment, so masters hash
# against the audit's where the code is unchanged).
"""python render.py <tag> <capture> [KEY=VALUE ...] [--flag=VALUE ...] [--cli=<path>] [--trace]

Environment: every STREHL_* and RAYON_* of the caller removed, then the desktop's render settings
(as the audit's merge lane), a private STREHL_CACHE_DIR per capture, then KEY=VALUE arms.
Writes C:/strehl-scratch/sw/edges/out/<tag>/{log.txt, master.tiff, master.depth.tif/json,
sha256.txt}. The sRGB result is deleted.
Waits while host-quiet.lock or rig.lock... (rig.lock does not block renders) exists; takes
render.lock with O_EXCL; releases it after the render.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/edges')
CLI = str(SCRATCH / 'bin' / 'strehl-edges.exe')

tag, capture = sys.argv[1], sys.argv[2]
cli, envs, flags, green_only = CLI, [], [], False
for a in sys.argv[3:]:
    if a == '--green':
        green_only = True
    elif a.startswith('--cli='):
        cli = a[len('--cli='):]
    elif a.startswith('--'):
        k, v = a[2:].split('=', 1)
        flags += ['--' + k, v]
    else:
        envs.append(a)

out = SCRATCH / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = SCRATCH / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on',
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
master, result = out / 'master.tiff', out / 'result.tiff'
cmd = [cli, 'stack', str(pathlib.Path(capture)), '--merge', 'pyramid', '--srgb', '--out', str(result),
       '--linear-master', str(master)] + flags

while True:
    while QUIET.exists() or RENDER_LOCK.exists():
        time.sleep(30)
    try:
        fd = os.open(str(RENDER_LOCK), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'edges {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
    os.close(fd)
    if QUIET.exists():
        RENDER_LOCK.unlink(missing_ok=True)
        continue
    break
try:
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s flags: %s cli: %s start: %s\n' % (
            capture, ' '.join(envs), ' '.join(flags), cli, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        rc = p.wait()
finally:
    RENDER_LOCK.unlink(missing_ok=True)
    released = time.time()
digest = hashlib.sha256(master.read_bytes()).hexdigest() if master.exists() else None
print(tag, 'exit', rc, f'{time.time() - t0:.1f} s', 'master', digest, flush=True)
(out / 'sha256.txt').write_text(f'{digest}\nexit {rc}\n')
result.unlink(missing_ok=True)
if green_only and rc == 0:  # keep the green channel only (float32), to spare disk
    import numpy as np, tifffile
    mm = tifffile.memmap(master)
    g = np.array(mm[:, :, 1])
    del mm
    tifffile.imwrite(out / 'green.tif', g)
    master.unlink()
time.sleep(max(0.0, 35 - (time.time() - released)))
sys.exit(rc)

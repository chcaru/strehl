"""One strehl render of a capture under the desktop's render settings, for P6's arms; holds the lanes' GPU lock.

    python -I render.py <arm> <cli exe> <capture> [KEY=VALUE ...]

The environment of experiments/frontier-2026-12-10/rig/render.py (every STREHL_* / RAYON_* of the caller removed,
then the desktop's render settings), with a fresh STREHL_CACHE_DIR per arm, where `stack` keeps its solved warp
map (no capture folder is written; under `stack`, STREHL_WARPMAP names a sidecar to LOAD), then the KEY=VALUE arms. Writes C:/strehl-scratch/impl/p6/render/<arm>/: log.txt, master.tiff (full
resolution, BT.709 linear), result.tiff, sha256.txt. Takes C:/strehl-scratch/impl/locks/gpu.lock (mkdir, owner.txt
= p6) for the render, also on a CPU-fold arm, and removes it after, also on failure.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCK = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock')
ROOT = pathlib.Path('C:/strehl-scratch/impl/p6/render')

arm, cli, capture = sys.argv[1], sys.argv[2], sys.argv[3]
out = ROOT / arm
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = out / 'cache'
cache.mkdir()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    env[k] = v
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')]
held = os.environ.get('P6_LOCK_HELD') == '1'   # set by batch.py, which holds the lock for the whole batch
while not held:
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        print('gpu.lock held: %s' % (LOCK / 'owner.txt').read_text(errors='replace').strip() if (LOCK / 'owner.txt').exists() else 'gpu.lock held', flush=True)
        time.sleep(30)
try:
    (LOCK / 'owner.txt').write_text('p6 %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('arm %s cli %s capture %s env %s\n' % (arm, cli, capture, ' '.join(sys.argv[4:])))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT).wait()
        log.write('\nexit %d\n' % rc)
finally:
    if not held:
        shutil.rmtree(LOCK, ignore_errors=True)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


lines = ['exit %d' % rc]
for name in ('master.tiff', 'result.tiff'):
    p = out / name
    lines.append('%s %s' % (sha(p) if p.exists() else 'missing', name))
(out / 'sha256.txt').write_text('\n'.join(lines) + '\n')
shutil.rmtree(cache, ignore_errors=True)
print(arm, *lines, flush=True)
sys.exit(rc)

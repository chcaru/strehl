"""Lane d1: one engine render of a stack under the desktop's settings (the census's environment,
experiments/frontier-2026-12-10/census.md section 1), holding the round's GPU lock for that render only.

  python render.py <tag> <capture> <build> <arm> [--master] [KEY=VALUE ...]

<build> names C:/strehl-scratch/impl/d1/bin-<build>/strehl.exe. Outputs in
C:/strehl-scratch/impl/d1/out/<tag>/<arm>/: log.txt, result.tiff, master.tiff (--master), sha256.txt.
STREHL_CACHE_DIR is private per capture (C:/strehl-scratch/impl/d1/cache/<capture name>), so the warp map is
solved once outside the capture and the arms share it. The capture folder's file count and newest mtime are
logged before and after (read-only check).
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

ROOT = pathlib.Path('C:/strehl-scratch/impl/d1')
OUT = pathlib.Path('C:/strehl-scratch/impl/d1-review/out')
QUEUE = pathlib.Path('C:/strehl-scratch/impl/locks/queue')
LOCK = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock')

tag, capture, build, arm = sys.argv[1:5]
rest = sys.argv[5:]
want_master = '--master' in rest
envs = [x for x in rest if x != '--master']
cli = ROOT / ('bin-' + build) / 'strehl.exe'
out = OUT / tag / arm
out.mkdir(parents=True, exist_ok=True)
cache = ROOT / 'cache' / pathlib.Path(capture).name
cache.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback',
    'STREHL_TONE_GROUND': 'key', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_HIGHLIGHT_PLAN_JOURNAL': 'off', 'STREHL_CACHE_DIR': str(cache),
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
for name in ('result.tiff', 'result.depth.tif', 'master.tiff'):
    (out / name).unlink(missing_ok=True)
cmd = [str(cli), 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff')]
if want_master:
    cmd += ['--linear-master', str(out / 'master.tiff')]


def folder_state(p):
    files = list(pathlib.Path(p).iterdir())
    return len(files), max(f.stat().st_mtime for f in files)


before = folder_state(capture)
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / ('%s-d1-review.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('d1-review %s %s\n' % (tag, arm))
while True:
    now = time.time()
    older = [t for t in QUEUE.iterdir() if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60]
    if older:
        time.sleep(15)
        continue
    try:
        LOCK.mkdir()
    except FileExistsError:
        time.sleep(15)
        continue
    (LOCK / 'owner.txt').write_text('d1-review %s %s %s\n' % (tag, arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    break
try:
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s build: %s arm: %s env: %s start: %s\n' % (
            capture, build, arm, ' '.join(envs), time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                              creationflags=0x00004000).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
after = folder_state(capture)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


lines = ['exit %d' % rc, 'capture files/newest mtime before %s after %s' % (before, after)]
for name in ('result.tiff', 'master.tiff'):
    if (out / name).exists():
        lines.append('%s %s' % (sha(out / name), name))
(out / 'sha256.txt').write_text('\n'.join(lines) + '\n')
print(tag, arm, ' | '.join(lines))
sys.exit(rc)

# gather lane of fix round 2 (2026-12-09), copied from the first round's gather/render.py, itself adapted from the audit's merge/render.py: render a capture with the
# lane's CLI under the desktop's settings plus chosen switches, holding
# C:/strehl-scratch/sw/locks/render.lock for exactly one render.
"""python render.py <tag> <capture> [KEY=VALUE ...] [--flag=VALUE ...] [--keep-result] [--cli=<path>]

Environment: every STREHL_* and RAYON_* of the caller removed, then the desktop's render settings
(experiments/round-2026-12-08/plan/prof.py env_for(), GPU fold; without its TIFF deflate, which
changes no pixel, so masters can be memory-mapped and hashed against earlier lanes), a private STREHL_CACHE_DIR per
capture (warp maps and caches live there, never beside the capture), then KEY=VALUE arms.
`--flag=VALUE` items are passed to `strehl stack` as `--flag VALUE` (for example --resampler=lanczos3).
Writes C:/strehl-scratch/sw/fix2-gather/out/<tag>/{log.txt, master.tiff, master.depth.tif/json,
highlight-report.jsonl, sha256.txt}; result.tiff only with --keep-result.
Waits while host-quiet.lock exists; takes render.lock with O_EXCL; releases it after the render.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RENDER_LOCK, QUIET = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/fix2-gather')
CLI = str(SCRATCH / 'bin' / 'strehl-k1.exe')


def gaming():
    return any((p.info['name'] or '').lower() == 'wow.exe' for p in psutil.process_iter(['name'])) or \
        (LOCKS / 'owner-gaming.txt').exists() or pathlib.Path('C:/strehl-scratch/sw/owner-gaming.txt').exists()


tag, capture = sys.argv[1], sys.argv[2]
cli, envs, flags, keep_result, cache_tag = CLI, [], [], False, None
for a in sys.argv[3:]:
    if a.startswith('--cache='):
        cache_tag = a[len('--cache='):]
    elif a == '--keep-result':
        keep_result = True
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
for kv in envs:  # a resampler or alignment arm gets a cache (and so a warp map) of its own
    if kv.startswith('STREHL_ALIGN') or kv.startswith('STREHL_GATHER_KERNEL'):
        cache = SCRATCH / 'cache' / (pathlib.Path(capture).name + '@' + kv.replace('=', '-'))
if flags:
    cache = SCRATCH / 'cache' / (pathlib.Path(capture).name + '@' + '-'.join(flags).strip('-'))
if cache_tag:  # an explicit private cache (a kernel arm's planes share its masters' cache)
    cache = SCRATCH / 'cache' / (pathlib.Path(capture).name + '@' + cache_tag)
cache.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items()
       if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on',
    'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for kv in envs:
    k, v = kv.split('=', 1)
    env[k] = v
(out / 'highlight-report.jsonl').unlink(missing_ok=True)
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
    os.write(fd, f'fix2-gather {tag} {time.strftime("%Y-%m-%d %H:%M:%S")}\n'.encode())
    os.close(fd)
    if QUIET.exists():  # raced with a host-quiet holder: give way
        RENDER_LOCK.unlink(missing_ok=True)
        continue
    break
g = gaming()
try:
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s flags: %s cli: %s gaming: %s start: %s\n' % (
            capture, ' '.join(envs), ' '.join(flags), cli, g, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                             creationflags=0x00004000 if g else 0)  # BELOW_NORMAL while the owner plays
        rc = p.wait()
finally:
    RENDER_LOCK.unlink(missing_ok=True)
    released = time.time()
digest = hashlib.sha256(master.read_bytes()).hexdigest() if master.exists() else None
print(tag, 'exit', rc, f'{time.time() - t0:.1f} s', 'master', digest, flush=True)
(out / 'sha256.txt').write_text(f'{digest}\nexit {rc}\n')
if not keep_result:
    result.unlink(missing_ok=True)
# leave the lock free for a while so other lanes' pollers (30-60 s) get their turn before this
# lane's next render takes it again
time.sleep(max(0.0, 35 - (time.time() - released)))
sys.exit(rc)

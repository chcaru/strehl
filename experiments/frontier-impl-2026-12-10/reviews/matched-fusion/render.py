"""One render for the matched-fusion lane: the desktop's render command and environment at every default.

    python -I render.py <arm> <cli exe> <capture> [--keep-result] [KEY=VALUE ...]

Adapted from ../accept/render.py (the accept lane's), with this lane's paths and lock ticket. The environment is
what `strehl-ui/src/jobs.rs` sets for a `RenderSettings::default()` render with the master retained: every
STREHL_* / RAYON_* of the caller removed, then STREHL_UI_PROGRESS=1, STREHL_GPU_FOLD=auto, STREHL_TEMPORAL_ENERGY=off,
STREHL_TIFF_COMPRESS=deflate, STREHL_DEPTH_MAP=on, STREHL_HIGHLIGHT_REPORT, STREHL_ALIGN_TILES=infocus,
STREHL_HIGHLIGHT_SHIFT=fallback, STREHL_TONE_GROUND=key, STREHL_GROUND_REGION=robust and, for a four-shot capture,
STREHL_PIXEL_SHIFT=remosaic, STREHL_PIXEL_SHIFT_ASSEMBLY=refused, STREHL_RESTORE_GLINTS=carry. A fresh
STREHL_CACHE_DIR per arm (each arm solves its own warp map there, deleted after). KEY=VALUE arms last.

Writes C:/strehl-scratch/impl/review-fusion/render/<arm>/: log.txt, master.tiff, result.tiff (deleted unless
--keep-result), run.json (exit, wall, env, the capture folder's listing unchanged or not), sha256.txt.
The GPU lock is taken through the queue for every arm, CPU fold included: a ticket
<yyyymmddhhmmss>-review-fusion.txt, refreshed while waiting; no older fresh ticket and no gpu.lock.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
ROOT = pathlib.Path('C:/strehl-scratch/impl/review-fusion/render')

args = sys.argv[1:]
keep_result = '--keep-result' in args
args = [a for a in args if a != '--keep-result']
nolock = '--nolock' in args  # review: CPU-fold runs (STREHL_GPU_FOLD=off) take no GPU lock
args = [a for a in args if a != '--nolock']
arm, cli, capture = args[0], args[1], args[2]
out = ROOT / arm
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = ROOT / (arm + '.cache')
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
manifest = json.loads((pathlib.Path(capture) / 'manifest.json').read_text())
four_shot = (manifest.get('pixel_shift_shots') or 0) >= 4
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache),
})
if four_shot:
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
for kv in args[3:]:
    k, v = kv.split('=', 1)
    env[k] = v
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')]


def listing():
    rows = []
    for p in sorted(pathlib.Path(capture).rglob('*')):
        st = p.stat()
        rows.append('%s %d %d' % (p.relative_to(capture), st.st_size, st.st_mtime_ns))
    return '\n'.join(rows) + '\n'


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


ticket = QUEUE / ('%s-review-fusion.txt' % time.strftime('%Y%m%d%H%M%S'))
if not nolock:
    ticket.write_text('review-fusion %s\n' % arm)
try:
    while not nolock:
        os.utime(ticket)
        now = time.time()
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(15)
finally:
    ticket.unlink(missing_ok=True)
run = {'arm': arm, 'cli': cli, 'capture': capture, 'four_shot': four_shot, 'extra': args[3:],
       'env': {k: v for k, v in env.items() if k.startswith(('STREHL_', 'RAYON_'))}, 'cmd': cmd}
run['gpu_lock'] = not nolock
try:
    if not nolock:
        (LOCK / 'owner.txt').write_text('review-fusion %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    before = listing()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        t0 = time.time()
        run['start'] = time.strftime('%Y-%m-%d %H:%M:%S')
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        run['pid'] = proc.pid
        rc = proc.wait()
        run['wall_s'] = round(time.time() - t0, 1)
        run['exit'] = rc
    after = listing()
finally:
    if not nolock:
        shutil.rmtree(LOCK, ignore_errors=True)

run['capture_unchanged'] = before == after
shutil.rmtree(cache, ignore_errors=True)
if (out / 'master.tiff').exists():
    run['master_sha256'] = sha(out / 'master.tiff')
if not keep_result:
    (out / 'result.tiff').unlink(missing_ok=True)
(out / 'run.json').write_text(json.dumps(run, indent=1) + '\n')
print(arm, 'exit', run['exit'], 'wall', run['wall_s'], 'master', run.get('master_sha256'),
      'capture unchanged', run['capture_unchanged'], flush=True)
sys.exit(0 if run['exit'] == 0 else 1)

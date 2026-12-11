"""One strehl render of the round's off-is-identical stack under the desktop's render settings.

    python -I render.py <arm> <cli exe> <capture> [KEY=VALUE ...]

Adapted from experiments/frontier-impl-2026-12-10/p6/render.py (the same environment and command, so the hash
compares with p6's base measurement): every STREHL_* / RAYON_* of the caller removed, then the desktop's render
settings, a fresh STREHL_CACHE_DIR per arm (stack keeps its solved warp map there; no capture folder is written),
then the KEY=VALUE arms. Writes C:/strehl-scratch/impl/integration/render/<arm>/: log.txt, master.tiff,
result.tiff, sha256.txt, listing-before.txt, listing-after.txt (the capture folder's names, sizes, mtimes).
Takes the GPU lock through the queue (briefs/integrate.md) for the render, also on a CPU-fold arm.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
ROOT = pathlib.Path('C:/strehl-scratch/impl/integration/render')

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


def listing(path):
    rows = []
    for p in sorted(pathlib.Path(capture).rglob('*')):
        st = p.stat()
        rows.append('%s %d %d' % (p.relative_to(capture), st.st_size, st.st_mtime_ns))
    path.write_text('\n'.join(rows) + '\n')


ticket = QUEUE / ('%s-integrate.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('integrate %s\n' % arm)
try:
    while True:
        now = time.time()
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
finally:
    ticket.unlink(missing_ok=True)
try:
    (LOCK / 'owner.txt').write_text('integrate %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    listing(out / 'listing-before.txt')
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('arm %s cli %s capture %s env %s\n' % (arm, cli, capture, ' '.join(sys.argv[4:])))
        log.flush()
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        try:
            rc = proc.wait(timeout=float(os.environ.get('RENDER_TIMEOUT_S', '1200')))
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            rc = -9
            log.write('\nKILLED after RENDER_TIMEOUT_S\n')
        log.write('\nexit %d\n' % rc)
    listing(out / 'listing-after.txt')
finally:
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
same = (out / 'listing-before.txt').read_text() == (out / 'listing-after.txt').read_text()
lines.append('capture listing unchanged: %s' % same)
(out / 'sha256.txt').write_text('\n'.join(lines) + '\n')
shutil.rmtree(cache, ignore_errors=True)
print(arm, *lines, flush=True)
sys.exit(rc)

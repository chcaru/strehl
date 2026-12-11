"""Lane p4a: one strehl render under the desktop's settings, holding the GPU lock of the implementation round.

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

The frontier round's render.py with this lane's paths: every STREHL_* / RAYON_* of the caller removed, then the
desktop's render settings (as experiments/frontier-2026-12-10/rig/render.py), a private STREHL_CACHE_DIR per
capture under C:/strehl-scratch/impl/p4a/cache (the warp map and the group journal live there, never in the
capture), then the KEY=VALUE arms. Outputs in C:/strehl-scratch/impl/p4a/out/<tag>/: log.txt, result.tiff,
master.tiff (BT.709 linear), sha256.txt, result.four-shot-groups.json.
The lock: C:/strehl-scratch/impl/locks/gpu.lock (mkdir succeeds only when free; owner.txt names the lane),
taken through the queue folder beside it (a ticket; no older ticket waiting); removed when the render ends,
also when it fails. CPU-fold arms (STREHL_GPU_FOLD=off) take it too.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

LOCK = pathlib.Path('C:/strehl-scratch/impl/locks/gpu.lock')
SCR = pathlib.Path('C:/strehl-scratch/impl/p4a')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = sys.argv[4:]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = SCR / 'cache' / pathlib.Path(capture).name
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
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]
# The queue (the rework's contract): a ticket named by its time; the lock is
# taken only when no older ticket (under 20 minutes old) waits; the ticket
# goes once the lock is held.
QUEUE = LOCK.parent / 'queue'
QUEUE.mkdir(exist_ok=True)
ticket = QUEUE / ('%s-p4a-rework.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('p4a-rework %s\n' % tag)
try:
    while True:
        now = time.time()
        older = [t for t in QUEUE.iterdir()
                 if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                age = now - LOCK.stat().st_mtime
                if age > 45 * 60:
                    print('gpu.lock older than 45 minutes; reporting, not breaking it', flush=True)
                    sys.exit(3)
        time.sleep(30)
finally:
    ticket.unlink(missing_ok=True)
try:
    (LOCK / 'owner.txt').write_text('p4a %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s\n' % (capture, ' '.join(envs), exe, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


digest = sha(master) if master.exists() else None
print(tag, 'exit', rc, 'master', digest, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\n' % (digest, rc))
if os.environ.get('P4A_KEEP') != '1':      # disk is precious: the hash is what the record cites
    for f in ('master.tiff', 'result.tiff'):
        (out / f).unlink(missing_ok=True)
sys.exit(rc)

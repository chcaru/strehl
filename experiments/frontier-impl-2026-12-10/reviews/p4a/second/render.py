"""Review of lane p4a: one strehl render under the lane's desktop settings, with the GPU queue and lock.

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

As the lane's p4a/render.py (every STREHL_* / RAYON_* of the caller removed, the desktop's settings), but a
FRESH private STREHL_CACHE_DIR and STREHL_WARPMAP per tag (nothing journaled by another arm is reused), and the
queue: a ticket in locks/queue, the lock taken only when no older ticket (under 20 minutes) is waiting.
Outputs in C:/strehl-scratch/impl/p4a-review/out/<tag>/. P4AR_KEEP=1 keeps master.tiff.
"""
import hashlib
import os
import pathlib
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
SCR = pathlib.Path('C:/strehl-scratch/impl/p4a-review2')

tag, exe, capture = sys.argv[1], str(pathlib.Path(sys.argv[2]).resolve()), sys.argv[3]
envs = sys.argv[4:]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = SCR / 'cache' / tag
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


def stamp(name):
    try:
        return time.mktime(time.strptime(name[:14], '%Y%m%d%H%M%S'))
    except ValueError:
        return None


ticket = QUEUE / ('%s-p4a-review2.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('p4a-review %s\n' % tag)
try:
    while True:
        now = time.time()
        older = [p.name for p in QUEUE.iterdir()
                 if p.name < ticket.name and stamp(p.name) is not None and now - stamp(p.name) < 20 * 60]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
finally:
    pass
try:
    (LOCK / 'owner.txt').write_text('p4a-review %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s\n' % (capture, ' '.join(envs), exe,
                                                               time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    ticket.unlink(missing_ok=True)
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
for f in ('result.tiff',) + (() if os.environ.get('P4AR_KEEP') == '1' else ('master.tiff',)):
    (out / f).unlink(missing_ok=True)
sys.exit(rc)

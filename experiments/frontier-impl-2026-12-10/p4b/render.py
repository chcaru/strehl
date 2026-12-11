"""Lane p4b: one strehl render under the desktop's settings (lane p4a's render.py), taking the round's GPU lock
through its queue.

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

Every STREHL_* / RAYON_* of the caller removed, then the desktop's render settings as lane p4a rendered them (so a
master here is comparable with p4a's 8a3fde3a... on the 2 s product stack), a private STREHL_CACHE_DIR per capture
and tag family under C:/strehl-scratch/impl/p4b/cache (warp map and group journal there, never in the capture),
then the KEY=VALUE arms. Outputs in C:/strehl-scratch/impl/p4b/out/<tag>/: log.txt, sha256.txt,
result.four-shot-groups.json; with P4B_KEEP=1 master.tiff, with P4B_KEEP=2 result.tiff too.

The lock: a ticket C:/strehl-scratch/impl/locks/queue/<yyyymmddHHMMSS>-p4b.txt first; the lock
(C:/strehl-scratch/impl/locks/gpu.lock, owner.txt) taken only when no older ticket (under 20 minutes old) waits;
the ticket deleted once the lock is held; the lock removed when the render ends, also when it fails. CPU-fold arms
(STREHL_GPU_FOLD=off) take it too (one render at a time on the machine's fold).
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
SCR = pathlib.Path('C:/strehl-scratch/impl/p4b')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = sys.argv[4:]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = SCR / 'cache' / (pathlib.Path(capture).name + '-' + os.environ.get('P4B_CACHE', 'c'))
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

QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-p4b.txt')
ticket.write_text('p4b %s\n' % tag)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
            return True
    return False


held = False
try:
    while True:
        if not older_waiting():
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('p4b %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s\n' % (capture, ' '.join(envs), exe, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    ticket.unlink(missing_ok=True)
    if held:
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
keep = os.environ.get('P4B_KEEP', '0')
for f, level in (('master.tiff', '1'), ('result.tiff', '2')):
    if keep < level:
        (out / f).unlink(missing_ok=True)
sys.exit(rc)

"""Lane hold-picture: one strehl render under the desktop's default render settings, through the GPU queue.

  python render.py <tag> <capture copy> [KEY=VALUE ...]

The environment is the pair lane's render.py (the desktop's for a four-shot capture, every RenderSettings field at its
default; crates/strehl-ui/src/jobs.rs render_command and configure_render_environment, unchanged in that respect at
696f7c774). Every STREHL_* / RAYON_* of the caller removed; a fresh private STREHL_CACHE_DIR per render (warp map,
group journal and cutoff store land there). The input is this lane's own copy of the capture, never the capture.
Outputs in C:/strehl-scratch/impl/hold-picture/out/<tag>/: log.txt, sha256.txt, master.tiff (linear), the group
report; result.tiff deleted.

Queue: ticket C:/strehl-scratch/impl/locks/queue/<yyyymmddHHMMSS>-hold-picture.txt; the lock is taken only when no
older ticket waits (a ticket over 120 minutes old is reported and passed) and gpu.lock does not exist; ticket deleted
once the lock is held; lock removed when the render ends, also on failure. One retry if the render fails (the rig's
desktop shares the graphics card).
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
SCR = pathlib.Path('C:/strehl-scratch/impl/hold-picture')
EXE = SCR / 'bin' / 'strehl.exe'

tag, capture = sys.argv[1], sys.argv[2]
envs = sys.argv[3:]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)


def environment(cache):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust',
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
    })
    for kv in envs:
        k, v = kv.split('=', 1)
        env[k] = v
    return env


def older_waiting(ticket):
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            age = now - t.stat().st_mtime
            if t.name < ticket.name:
                if age < 120 * 60:
                    return True
                print('passing a ticket older than 120 min:', t.name, flush=True)
        except FileNotFoundError:
            pass
    return False


def one_attempt(attempt):
    cache = out / 'cache'
    if cache.exists():
        shutil.rmtree(cache)
    cache.mkdir()
    master = out / 'master.tiff'
    cmd = [str(EXE), 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(master)]
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-hold-picture.txt')
    ticket.write_text('hold-picture %s\n' % tag)
    held = False
    rc = -1
    try:
        while True:
            if not older_waiting(ticket) and not LOCK.exists():
                try:
                    LOCK.mkdir()
                    held = True
                    break
                except FileExistsError:
                    pass
            time.sleep(15)
        (LOCK / 'owner.txt').write_text('hold-picture %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        ticket.unlink(missing_ok=True)
        mode = 'w' if attempt == 0 else 'a'
        with open(out / 'log.txt', mode, encoding='utf-8', errors='replace') as log:
            log.write('attempt %d capture: %s env: %s exe: %s start: %s\n' % (
                attempt, capture, ' '.join(envs), EXE, time.strftime('%Y-%m-%d %H:%M:%S')))
            log.write('command: %s\n' % ' '.join(cmd))
            log.flush()
            p = subprocess.Popen(cmd, env=environment(cache), stdout=log, stderr=subprocess.STDOUT,
                                 creationflags=0x00004000)
            (out / 'pid.txt').write_text('%d\n' % p.pid)
            rc = p.wait()
            log.write('\nexit %d end: %s\n' % (rc, time.strftime('%Y-%m-%d %H:%M:%S')))
    finally:
        ticket.unlink(missing_ok=True)
        if held:
            (LOCK / 'owner.txt').unlink(missing_ok=True)
            LOCK.rmdir()
    return rc


rc = one_attempt(0)
if rc != 0:
    print(tag, 'attempt 0 exit', rc, '- retrying once', flush=True)
    rc = one_attempt(1)


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


master = out / 'master.tiff'
digest = sha(master) if master.exists() and rc == 0 else None
print(tag, 'exit', rc, 'master', digest, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\n' % (digest, rc))
(out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(out / 'cache', ignore_errors=True)
sys.exit(rc)

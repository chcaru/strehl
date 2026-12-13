"""Lane gate-windows (from lane pair's script): one strehl render under the desktop's default render settings, through the round's GPU queue.

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

Every STREHL_* / RAYON_* of the caller removed; then the desktop's environment for a four-shot capture with every
RenderSettings field at its default (crates/strehl-ui/src/jobs.rs render_command, configure_render_environment,
RenderSettings::default at 71a2ada52); a fresh private STREHL_CACHE_DIR per render (warp map, group journal and
cutoff store land there, never in the capture); then the KEY=VALUE arms. Outputs in
C:/strehl-scratch/impl/gate-windows/out/<tag>/: log.txt, sha256.txt, master.tiff (linear; deleted after hashing with GW_DROP_MASTER=1), result.tiff deleted.

Arm words, not passed to strehl (fifth review):
- CACHE=<name>: the cache is C:/strehl-scratch/impl/gate-windows/caches/<name>, kept after the render; the first
  render of a name is cold (the folder is made fresh), a later one with the same name warm;
- STORE_IN=<file>: copied in as the cache's optical-cutoffs.json before the render (a seeded store), only when the
  cache is new.
Waits while the quiet flag exists or Wow.exe runs.

Lock: ticket C:/strehl-scratch/impl/locks/queue/<yyyymmddHHMMSS>-gw.txt; lock taken only when no older ticket (under
20 minutes old) waits; ticket deleted once the lock is held; lock released when the render ends, also on failure.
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
SCR = pathlib.Path('C:/strehl-scratch/impl/gate-windows')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = sys.argv[4:]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
arms = {}
rest = []
for kv in envs:
    k, v = kv.split('=', 1)
    if k in ('CACHE', 'STORE_IN'):
        arms[k] = v
    else:
        rest.append(kv)
envs = rest
kept = 'CACHE' in arms
cache = SCR / 'caches' / arms['CACHE'] if kept else out / 'cache'
if not kept and cache.exists():
    shutil.rmtree(cache)
fresh = not cache.exists()
cache.mkdir(parents=True, exist_ok=True)
if fresh and 'STORE_IN' in arms:
    shutil.copyfile(arms['STORE_IN'], cache / 'optical-cutoffs.json')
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
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]

QUIET = LOCKS / 'quiet.flag'
while QUIET.exists() or 'wow.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower():
    time.sleep(30)
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-gw.txt')
ticket.write_text('gw %s\n' % tag)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


held = False
rc = -1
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
    (LOCK / 'owner.txt').write_text('gw %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s arms: %s cache: %s %s exe: %s start: %s\n' % (
            capture, ' '.join(envs), arms, cache, 'cold' if fresh else 'warm', exe,
            time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000).wait()
        log.write('\nexit %d\n' % rc)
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
print(tag, 'exit', rc, 'master', digest, 'cold' if fresh else 'warm', ' '.join(envs), arms, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\n' % (digest, rc))
(out / 'result.tiff').unlink(missing_ok=True)
if os.environ.get('GW_DROP_MASTER') == '1':
    master.unlink(missing_ok=True)
if not kept:
    shutil.rmtree(cache, ignore_errors=True)
sys.exit(rc)

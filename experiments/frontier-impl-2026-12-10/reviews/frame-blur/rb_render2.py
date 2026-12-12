"""Review of lane frame-blur, fourth pass: rb_render.py plus CACHE_FROM=<folder> (an arm word): the folder is copied
as the render's private cache before the render (a capture checker's cache, with or without its stored verdict).

Review of lane frame-blur: the lane's render.py with scratch, ticket and lock owner renamed. STREHL_WARPMAP was
tried first: `strehl stack` loads the named map and fails when it is absent (exit 1), so the isolation is the fresh
private STREHL_CACHE_DIR per render, where the stack command writes its warp map. The lane's text follows.

Lane frame-blur (copied from reviews/restore-gear/render.py; scratch, ticket and lock owner renamed): one strehl render under the desktop's default render settings (from lane gate-windows' render.py).

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

Every STREHL_* / RAYON_* of the caller is removed; then the desktop's environment for a four-shot capture with every
RenderSettings field at its default (as gate-windows/scripts/render.py); a fresh private STREHL_CACHE_DIR per render
(warp map, group journal and cutoff store land there, never in the capture and never in the owner's cache); then the
KEY=VALUE arms.

Lane additions:
- STORE_IN=<file> (an arm word, not passed to strehl): copied into the fresh cache as optical-cutoffs.json before
  the render, so the render reads exactly that store. After the render the cache's store (if any) is copied to
  <out>/store-after.json. The cache is deleted after.
- KEEP_MASTER=1 keeps master.tiff; otherwise it is deleted after hashing.
- Waits (polling once a minute) while C:/strehl-scratch/impl/locks/quiet.flag exists.
- If Wow.exe runs at start, the render is forced to the CPU fold and CPU convolution (STREHL_GPU_FOLD=off,
  STREHL_RESTORE_DEVICE=off) and takes no GPU lock; the log says so.
- Below-normal priority always.
- The capture folder's listing (names, sizes, modification times) is compared before and after.

Outputs in C:/strehl-scratch/impl/review-blur/out/<tag>/: log.txt, sha256.txt, store-after.json, listing check.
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
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-blur')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = []
store_in = None
cache_from = None
keep = False
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'CACHE_FROM':
        cache_from = pathlib.Path(v)
    elif k == 'KEEP_MASTER':
        keep = v == '1'
    else:
        envs.append((k, v))

out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
if cache_from is not None:
    shutil.copytree(cache_from, cache)
else:
    cache.mkdir()
if store_in is not None:
    shutil.copyfile(store_in, cache / 'optical-cutoffs.json')
(out / 'store-after.json').unlink(missing_ok=True)


def listing(d):
    rows = []
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat()
        rows.append((str(p.relative_to(d)), st.st_size, st.st_mtime_ns))
    return rows


def wow_running():
    r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True, text=True)
    return 'Wow.exe' in r.stdout


while QUIET.exists():
    print('quiet.flag present; waiting', flush=True)
    time.sleep(60)

wow = wow_running()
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
for k, v in envs:
    env[k] = v
if wow:
    env['STREHL_GPU_FOLD'] = 'off'
    env['STREHL_RESTORE_DEVICE'] = 'off'
cpu_only = env.get('STREHL_GPU_FOLD') == 'off' and env.get('STREHL_RESTORE_DEVICE') == 'off'
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]

before = listing(capture)
held = False
ticket = None
rc = -1
try:
    if not cpu_only:
        QUEUE.mkdir(parents=True, exist_ok=True)
        ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-review-blur.txt')
        ticket.write_text('review-blur %s\n' % tag)

        def older_waiting():
            now = time.time()
            for t in QUEUE.iterdir():
                try:
                    if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                        return True
                except FileNotFoundError:
                    pass
            return False

        while True:
            if not older_waiting() and not QUIET.exists():
                try:
                    LOCK.mkdir()
                    held = True
                    break
                except FileExistsError:
                    pass
            time.sleep(30)
        (LOCK / 'owner.txt').write_text('review-blur %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
        ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s store_in: %s wow: %s exe: %s start: %s\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), store_in, wow, exe, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        rc = p.wait()
        log.write('\nexit %d\n' % rc)
finally:
    if ticket is not None:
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


after = listing(capture)
same = before == after
digest = sha(master) if master.exists() else None
if (cache / 'optical-cutoffs.json').exists():
    shutil.copyfile(cache / 'optical-cutoffs.json', out / 'store-after.json')
print(tag, 'exit', rc, 'master', digest, 'capture-unchanged', same, 'wow', wow, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ncapture-unchanged %s\nwow %s\n' % (digest, rc, same, wow))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s exit %d master %s capture-unchanged %s wow %s env %s store_in %s\n' % (
        tag, rc, digest, same, wow, ' '.join('%s=%s' % kv for kv in envs), store_in))
(out / 'result.tiff').unlink(missing_ok=True)
if not keep:
    master.unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
sys.exit(rc)

"""Review of lane expose-long: one strehl render, the lane's render.py (expose-long/scripts/render.py) with the scratch
path, the queue ticket name and two arm words changed.

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

Every STREHL_* / RAYON_* of the caller is removed; then the desktop's environment for a four-shot capture with every
RenderSettings field at its default (as the lane's script); a fresh private STREHL_CACHE_DIR per render; then the
KEY=VALUE arms.

Arm words (not passed to strehl):
- STORE_IN=<file>: copied into the fresh cache as optical-cutoffs.json before the render.
- CHOICES_IN=<file>: copied into the fresh cache as optical-restore-choices.json before the render.
- COMPACT=1 (default): after hashing, the master's RGB is written as float16 master16.npy and master.tiff deleted
  (disk: 0.37 GB a master instead of about 1 GB). COMPACT=0 keeps master.tiff.

Waits while quiet.flag exists and while free physical memory is under 35 GB (45 for the CPU fold) before taking the
GPU lock; below-normal priority; the capture folder's listing is compared before and after.
Outputs in C:/strehl-scratch/impl/review-expose/out/<tag>/.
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
SCR = pathlib.Path('C:/strehl-scratch/impl/review-expose')
# the product's own display rendering (the --srgb result) is kept for these, for the glint question
KEEP_RESULT = ('B6-d', 'B7-d', 'B6-d2', 'D-f', 'D-fo', 'n5-A2', 'n5-B2', 'n5-B2c')

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = []
store_in = None
choices_in = None
compact = True
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    if k == 'STORE_IN':
        store_in = pathlib.Path(v)
    elif k == 'CHOICES_IN':
        choices_in = pathlib.Path(v)
    elif k == 'COMPACT':
        compact = v == '1'
    else:
        envs.append((k, v))

out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
if store_in is not None:
    shutil.copyfile(store_in, cache / 'optical-cutoffs.json')
if choices_in is not None:
    shutil.copyfile(choices_in, cache / 'optical-restore-choices.json')


def listing(d):
    rows = []
    for p in sorted(pathlib.Path(d).rglob('*')):
        st = p.stat()
        rows.append((str(p.relative_to(d)), st.st_size, st.st_mtime_ns))
    return rows


def free_gb():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'],
                       capture_output=True, text=True)
    try:
        return int(r.stdout.strip()) / 1024 / 1024
    except ValueError:
        return 0.0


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
min_free = 45.0 if env.get('STREHL_GPU_FOLD') == 'off' else 35.0
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]

before = listing(capture)
held = False
rc = -1
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-review-expose.txt')
ticket.write_text('review-expose %s\n' % tag)


def older_waiting():
    now = time.time()
    for t in QUEUE.iterdir():
        try:
            if t.name < ticket.name and now - t.stat().st_mtime < 20 * 60:
                return True
        except FileNotFoundError:
            pass
    return False


try:
    while True:
        if not older_waiting() and not QUIET.exists():
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                held = False
            if held:
                fg = free_gb()
                if fg >= min_free:
                    break
                print('%s free %.1f GB under %.0f; waiting' % (tag, fg, min_free), flush=True)
                LOCK.rmdir()
                held = False
        ticket.touch()
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('review-expose %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s store_in: %s choices_in: %s exe: %s start: %s free_gb: %.1f\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in, exe,
            time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        t0 = time.time()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        rc = p.wait()
        log.write('\nexit %d wall %.0f s\n' % (rc, time.time() - t0))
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


after = listing(capture)
same = before == after
digest = sha(master) if master.exists() else None
for name, dst in (('optical-cutoffs.json', 'store-after.json'), ('optical-restore-choices.json', 'choices-after.json')):
    if (cache / name).exists():
        shutil.copyfile(cache / name, out / dst)
print(tag, 'exit', rc, 'master', digest, 'capture-unchanged', same, flush=True)
(out / 'sha256.txt').write_text('%s\nexit %d\ncapture-unchanged %s\n' % (digest, rc, same))
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s exit %d master %s capture-unchanged %s env %s store_in %s choices_in %s\n' % (
        tag, rc, digest, same, ' '.join('%s=%s' % kv for kv in envs), store_in, choices_in))
if tag not in KEEP_RESULT:
    (out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
if compact and master.exists():
    import numpy as np
    import tifffile
    m = tifffile.imread(str(master))
    print(tag, 'master', m.shape, m.dtype, flush=True)
    np.save(out / 'master16.npy', m[..., :3].astype(np.float16))
    (out / 'master-format.txt').write_text('%s %s\n' % (m.shape, m.dtype))
    del m
    master.unlink()
sys.exit(rc)

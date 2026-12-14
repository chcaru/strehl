"""Review of lane step-thin: one strehl render as the owner's desktop renders it, then extracts.

  python render.py <tag> <exe> <capture> [KEY=VALUE ...]

The lane's render.py (experiments/frontier-impl-2026-12-10/step-thin/scripts/render.py) with the review's paths
and extracts. Every STREHL_* / RAYON_* of the caller is removed; the desktop's environment for a four-shot capture
with the owner's saved settings; a fresh private STREHL_CACHE_DIR per render holding a copy of the owner's store
(seed, SHA-256 equal to %LOCALAPPDATA%/strehl/warpmaps at the start of the review); then the KEY=VALUE arms.
Waits while quiet.flag exists, a game runs or free memory is under 35 GB, takes the GPU lock, compares the capture
folder's listing before and after.
Extracts: master.npy (the linear master, float16, whole frame), web.npy (Mitchell resize to 2546 px long edge, linear),
the depth map and its json, log; master.tiff and result.tiff deleted after hashing.
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

import numpy as np
import tifffile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from extract import resize_axis  # noqa: E402

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUIET = LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-step')
SEED = SCR / 'seed'

tag, exe, capture = sys.argv[1], sys.argv[2], sys.argv[3]
envs = [tuple(kv.split('=', 1)) for kv in sys.argv[4:]]
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
for name in ('optical-cutoffs.json', 'optical-restore-choices.json'):
    shutil.copyfile(SEED / name, cache / name)


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def free_gb():
    r = subprocess.run(['powershell', '-NoProfile', '-Command',
                        '(Get-CimInstance Win32_OperatingSystem).FreePhysicalMemory'], capture_output=True, text=True)
    try:
        return int(r.stdout.strip()) / 1024 / 1024
    except ValueError:
        return 0.0


def game():
    r = subprocess.run(['tasklist', '/FO', 'CSV', '/NH'], capture_output=True, text=True)
    return any(line.lower().startswith('"wow') for line in r.stdout.splitlines())


env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
})
for k, v in envs:
    env[k] = v
master = out / 'master.tiff'
result = out / 'result.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(result), '--linear-master', str(master)]

before = listing(capture)
held = False
rc = -1
try:
    while True:
        if not QUIET.exists() and not game():
            try:
                LOCK.mkdir()
                held = True
            except FileExistsError:
                held = False
            if held:
                fg = free_gb()
                if fg >= 35.0:
                    break
                print('%s free %.1f GB under 35; waiting' % (tag, fg), flush=True)
                LOCK.rmdir()
                held = False
        time.sleep(30)
    (LOCK / 'owner.txt').write_text('review-step %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s env: %s exe: %s start: %s free_gb: %.1f\n' % (
            capture, ' '.join('%s=%s' % kv for kv in envs), exe, time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        log.write('pid %d\n' % p.pid)
        log.flush()
        rc = p.wait()
        log.write('\nexit %d\n' % rc)
finally:
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


same = before == listing(capture)
dm = sha(master) if master.exists() else None
for name, dst in (('optical-cutoffs.json', 'store-after.json'), ('optical-restore-choices.json', 'choices-after.json')):
    if (cache / name).exists():
        shutil.copyfile(cache / name, out / dst)
shutil.rmtree(cache, ignore_errors=True)
print(tag, 'exit', rc, 'master', dm, 'capture-unchanged', same, flush=True)
with open(SCR / 'renders.txt', 'a', encoding='utf-8') as f:
    f.write('%s exit %d master %s capture-unchanged %s capture %s env %s\n' % (
        tag, rc, dm, same, capture, ' '.join('%s=%s' % kv for kv in envs)))
if rc == 0 and master.exists():
    m = tifffile.imread(str(master))[..., :3]
    H, W = m.shape[:2]
    box = os.environ.get('REVIEW_BOX')  # y0,x0,h,w: keep only the subject's box of the master (disk)
    if box:
        by, bx, bh, bw = (int(v) for v in box.split(','))
        np.save(out / 'master.npy', m[by:by + bh, bx:bx + bw].astype(np.float16))
        (out / 'box.txt').write_text(box + '\n')
    else:
        np.save(out / 'master.npy', m.astype(np.float16))
    small = resize_axis(resize_axis(m.astype(np.float32), 2546, 1), int(round(H * 2546 / W)), 0)
    np.save(out / 'web.npy', small.astype(np.float16))
    del m, small
    master.unlink()
    result.unlink(missing_ok=True)
sys.exit(rc)

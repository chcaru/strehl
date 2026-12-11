"""Lane step-gap: one strehl render of an arm folder through the GPU queue.

  python -I render.py <tag> <exe> <arm dir> [KEY=VALUE ...]

The pair lane's environment (the desktop's defaults for a four-shot capture: STREHL_GPU_FOLD=auto,
STREHL_TEMPORAL_ENERGY=off, STREHL_DEPTH_MAP=on, STREHL_ALIGN_TILES=infocus, STREHL_HIGHLIGHT_SHIFT=fallback,
STREHL_TONE_GROUND=key, STREHL_GROUND_REGION=robust, STREHL_PIXEL_SHIFT=remosaic,
STREHL_PIXEL_SHIFT_ASSEMBLY=refused, STREHL_RESTORE_GLINTS=carry), every caller STREHL_*/RAYON_* removed first, a fresh
private STREHL_CACHE_DIR per render (the warp map is cached there, align_cmd cache_root: alignment isolated per arm),
deleted afterwards. STREHL_WARPMAP is not set: it names an existing sidecar to read. KEY=VALUE arms last.
Outputs C:/strehl-scratch/impl/step-gap/out/<tag>/: log.txt, master.tiff, sha256.txt. The arm folder's listing (names,
sizes, mtimes) before and after. Queue: ticket <yyyymmddhhmmss>-step-gap.txt; waits until no older ticket and no
gpu.lock; holds gpu.lock (owner.txt names the lane) only while strehl runs.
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
SCR = pathlib.Path('C:/strehl-scratch/impl/step-gap')

tag, exe, arm = sys.argv[1], sys.argv[2], sys.argv[3]
arms = sys.argv[4:]
out = SCR / 'out' / tag
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = SCR / 'out' / (tag + '.cache')
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache),
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
})
for kv in arms:
    k, v = kv.split('=', 1)
    env[k] = v
master = out / 'master.tiff'
cmd = [exe, 'stack', arm, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(master)]


def listing(path):
    rows = []
    for p in sorted(pathlib.Path(arm).rglob('*')):
        st = p.stat()
        rows.append('%s %d %d' % (p.relative_to(arm), st.st_size, st.st_mtime_ns))
    path.write_text('\n'.join(rows) + '\n')


listing(out / 'listing-before.txt')
QUEUE.mkdir(parents=True, exist_ok=True)
time.sleep(1.1)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-step-gap.txt')
ticket.write_text('step-gap %s\n' % tag)


def older_waiting():
    return any(t.name < ticket.name and t.suffix == '.txt' for t in QUEUE.iterdir())


held = False
rc = -1
waited = time.time()
try:
    while True:
        if not older_waiting() and not LOCK.exists():
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        if time.time() - waited > 60 * 60:
            print('waited 60 min for the queue; giving up', flush=True)
            raise SystemExit(3)
        time.sleep(10)
    (LOCK / 'owner.txt').write_text('step-gap %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('arm: %s arms: %s exe: %s start: %s\n' % (arm, ' '.join(arms), exe, time.strftime('%Y-%m-%d %H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        (out / 'pid.txt').write_text('%d\n' % p.pid)
        rc = p.wait()
        log.write('\nexit %d wall %.1f s\n' % (rc, time.time() - t0))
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


listing(out / 'listing-after.txt')
same = (out / 'listing-before.txt').read_text() == (out / 'listing-after.txt').read_text()
digest = sha(master) if master.exists() else None
print(tag, 'exit', rc, 'master', digest, 'arm listing unchanged', same, flush=True)
(out / 'sha256.txt').write_text('master %s\nexit %d\narm listing unchanged %s\n' % (digest, rc, same))
(out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
with open(SCR / 'renders.txt', 'a') as f:
    f.write('%s %s exit %d arm-unchanged %s arms=[%s] exe=%s\n' % (tag, digest, rc, same, ' '.join(arms), exe))
sys.exit(rc)

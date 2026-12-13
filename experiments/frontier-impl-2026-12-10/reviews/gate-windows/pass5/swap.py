"""Fifth review of gate-windows: the executable replaced on disk while a render runs (rename the running file away,
copy another build in its place, as an in-place updater can). Takes the GPU lock through the queue; below-normal
priority; master hashed then deleted.

  python swap.py <running exe copy dir> <exe to start> <exe to put in its place> <cache name> <tag> <log>
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
SCR = pathlib.Path('C:/strehl-scratch/impl/review-gate7')
CAP = 'C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156'
d, first, second, cache, tag, logp = sys.argv[1:7]
d = pathlib.Path(d)
d.mkdir(parents=True, exist_ok=True)
exe = d / 'strehl.exe'
shutil.copy2(first, exe)
out = SCR / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(SCR / 'caches' / cache),
    'STREHL_PIXEL_SHIFT_OFFSETS': 'windows-first',
})
(SCR / 'caches' / cache).mkdir(parents=True, exist_ok=True)
m = out / 'master.tiff'
cmd = [str(exe), 'stack', CAP, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(m)]
while QUIET.exists() or 'wow.exe' in subprocess.run(['tasklist'], capture_output=True, text=True).stdout.lower():
    time.sleep(30)
QUEUE.mkdir(parents=True, exist_ok=True)
ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-review-gate7.txt')
ticket.write_text('review-gate7 %s\n' % tag)
held = False
note = ''
try:
    while True:
        older = any(t.name < ticket.name and time.time() - t.stat().st_mtime < 1200 for t in QUEUE.iterdir())
        if not older:
            try:
                LOCK.mkdir()
                held = True
                break
            except FileExistsError:
                pass
        time.sleep(15)
    (LOCK / 'owner.txt').write_text('review-gate7 %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
    ticket.unlink(missing_ok=True)
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as f:
        p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x00004000)
        time.sleep(1.5)
        try:
            os.replace(exe, d / 'old.exe')
            shutil.copy2(second, exe)
            note = 'swapped at 1.5 s'
        except OSError as e:
            note = 'swap failed: %s' % e
        rc = p.wait()
finally:
    ticket.unlink(missing_ok=True)
    if held:
        (LOCK / 'owner.txt').unlink(missing_ok=True)
        LOCK.rmdir()
sha = None
if m.exists():
    h = hashlib.sha256()
    with open(m, 'rb') as fh:
        for c in iter(lambda: fh.read(1 << 24), b''):
            h.update(c)
    sha = h.hexdigest()
    m.unlink()
(out / 'result.tiff').unlink(missing_ok=True)
with open(logp, 'a', encoding='utf-8') as lg:
    lg.write('%s | cache %s | %s | exit %s master %s\n' % (tag, cache, note, rc, sha))

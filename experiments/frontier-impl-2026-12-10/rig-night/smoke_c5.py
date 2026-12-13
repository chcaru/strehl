"""Candidate 5 install smoke: one GPU-fold render with the INSTALLED strehl-cli, the desktop's render environment
(as rig-night/seed.py and lane restore-gear's render.py), a FRESH scratch cache (never the product's default cache),
below-normal priority, the GPU lock. Samples the render process's working set and private bytes every 0.5 s.

    python smoke_c5.py TAG CAPTURE [KEY=VALUE ...]

SMOKE_EXE picks another strehl-cli (a scratch copy of a rollback's); SMOKE_OUT another output root.

Outputs in C:/strehl-scratch/impl/rig-c5/out/TAG: log.txt, mem.csv, summary.json (master hash, peaks, listing check).
The master and result are deleted after hashing; the cache is deleted after the render.
"""
import hashlib
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUIET = LOCKS / 'quiet.flag'
tag, capture = sys.argv[1], sys.argv[2]
arms = [kv.split('=', 1) for kv in sys.argv[3:]]
exe = os.environ.get('SMOKE_EXE') or os.path.join(os.environ['LOCALAPPDATA'], 'Programs', 'Strehl', 'strehl-cli.exe')
out = pathlib.Path(os.environ.get('SMOKE_OUT') or 'C:/strehl-scratch/impl/rig-c5/out') / tag
out.mkdir(parents=True, exist_ok=True)
cache = out / 'cache'
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


r = subprocess.run(['tasklist', '/FI', 'IMAGENAME eq Wow.exe', '/NH'], capture_output=True, text=True)
assert 'Wow.exe' not in r.stdout, 'Wow is running: no GPU render now'
assert not QUIET.exists() or os.environ.get('SMOKE_IGNORE_QUIET') == '1', 'quiet.flag present'   # night 4: the session's own load
env = {k: v for k, v in os.environ.items() if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_TIFF_COMPRESS': 'deflate',
})
for k, v in arms:
    env[k] = v
master = out / 'master.tiff'
cmd = [exe, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(master)]
before = listing(capture)
while True:
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        time.sleep(15)
(LOCK / 'owner.txt').write_text('rig-c5 smoke %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
peak_ws = peak_priv = 0
t0 = time.time()
try:
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log, open(out / 'mem.csv', 'w') as mem:
        log.write('arms %s exe %s start %s\n' % (arms, exe, time.strftime('%H:%M:%S')))
        log.flush()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x00004000)
        ps = psutil.Process(p.pid)
        mem.write('t_s,working_set_mb,private_mb\n')
        while p.poll() is None:
            try:
                mi = ps.memory_info()
                ws, priv = mi.rss, getattr(mi, 'private', mi.vms)
                peak_ws, peak_priv = max(peak_ws, ws), max(peak_priv, priv)
                mem.write('%.1f,%.0f,%.0f\n' % (time.time() - t0, ws / 2**20, priv / 2**20))
            except psutil.Error:
                pass
            time.sleep(0.5)
        rc = p.returncode
finally:
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    LOCK.rmdir()
wall = time.time() - t0
h = hashlib.sha256()
if master.exists():
    with open(master, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
files = sorted(p.name for p in out.iterdir() if p.name not in ('cache',))
summary = {'tag': tag, 'arms': arms, 'exit': rc, 'wall_s': round(wall, 1), 'master': h.hexdigest() if master.exists() else None,
           'peak_working_set_mb': round(peak_ws / 2**20), 'peak_private_mb': round(peak_priv / 2**20),
           'capture_unchanged': before == listing(capture), 'files': files,
           'cache_files': sorted(str(p.relative_to(cache)) for p in cache.rglob('*') if p.is_file())[:60]}
(out / 'summary.json').write_text(json.dumps(summary, indent=1))
master.unlink(missing_ok=True)
(out / 'result.tiff').unlink(missing_ok=True)
shutil.rmtree(cache, ignore_errors=True)
print(json.dumps({k: summary[k] for k in summary if k != 'cache_files'}))

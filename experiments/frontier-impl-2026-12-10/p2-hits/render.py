"""Lane p2-hits: one strehl render of a capture under the desktop's render settings.

    python -I render.py <arm> <cli exe> <capture> [KEY=VALUE ...]

The environment of lane p6's render.py (every STREHL_* / RAYON_* of the caller removed, then the desktop's render
settings), a fresh STREHL_CACHE_DIR per arm (never the product's cache; no capture folder is written), then the
KEY=VALUE arms (STREHL_FOLD_TRACE=1 is always set: it only adds log lines). Writes
C:/strehl-scratch/impl/p2-hits/render/<arm>/: log.txt, master.tiff (full resolution, BT.709 linear), result.tiff,
sha256.txt. Takes C:/strehl-scratch/impl/locks/gpu.lock (mkdir, owner.txt = p2-hits) for the render, also on a
CPU-fold arm, and removes it after, also on failure; P2_LOCK_HELD=1 means a batch holds it. Waits while
C:/strehl-scratch/impl/locks/quiet.flag exists. Records the free physical memory at the start.
"""
import ctypes
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import time

LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK, QUIET = LOCKS / 'gpu.lock', LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/p2-hits/render')


class MemStatus(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def free_gb():
    m = MemStatus()
    m.dwLength = ctypes.sizeof(MemStatus)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


arm, cli, capture = sys.argv[1], sys.argv[2], sys.argv[3]
kvs = [kv for kv in sys.argv[4:] if not kv.startswith(('NEED=', 'KEEP='))]
keep = 'KEEP=1' in sys.argv[4:]   # keep the warp maps and the depth map (P3 step 0's lock-in reads them)
cpu = any(kv == 'STREHL_GPU_FOLD=off' for kv in kvs)
need = 45.0 if cpu else 35.0
for kv in sys.argv[4:]:   # NEED=<GB>: a smaller stack's own memory floor (not passed to strehl)
    if kv.startswith('NEED='):
        need = float(kv.split('=', 1)[1])
out = ROOT / arm
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = out / 'cache'
cache.mkdir()
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
})
for kv in kvs:
    k, v = kv.split('=', 1)
    env[k] = v
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')]
held = os.environ.get('P2_LOCK_HELD') == '1'
while not held:
    while QUIET.exists():
        time.sleep(60)
    try:
        LOCK.mkdir()
        break
    except FileExistsError:
        time.sleep(30)
rc = -1
try:
    if not held:
        (LOCK / 'owner.txt').write_text('p2-hits %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    while free_gb() < need:
        print('%s: %.1f GB free, waiting for %.0f' % (arm, free_gb(), need), flush=True)
        time.sleep(60)
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('arm %s cli %s capture %s env %s start %s free %.1f GB\n' % (
            arm, cli, capture, ' '.join(kvs), time.strftime('%Y-%m-%d %H:%M:%S'), free_gb()))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT).wait()
        log.write('\nwall %.1f s exit %d\n' % (time.time() - t0, rc))
finally:
    if not held:
        shutil.rmtree(LOCK, ignore_errors=True)
lines = ['exit %d' % rc]
for name in ('master.tiff', 'result.tiff'):
    p = out / name
    lines.append('%s %s' % (sha(p) if p.exists() else 'missing', name))
(out / 'sha256.txt').write_text('\n'.join(lines) + '\n')
if keep:
    for m in cache.rglob('*.warpmap.txt'):
        shutil.copy2(m, out / m.name)
shutil.rmtree(cache, ignore_errors=True)
# Disk is short (root, 2026-12-13): keep the master (measured) and the hashes; drop the sRGB photograph and the
# desktop files once hashed. The warp maps used for tracing were copied by hand on the first base renders.
for name in ('result.tiff', 'evidence.strehl', 'live.strehl') + (() if keep else ('result.depth.tif',)):
    (out / name).unlink(missing_ok=True)
print(arm, *lines, flush=True)
sys.exit(rc)

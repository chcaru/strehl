"""Lane f4-proto: one render of a capture with the packaged candidate 7 CLI, as the desktop renders it.

  python render.py <tag> <capture folder>

The environment is the desktop's (crates/strehl-ui/src/jobs.rs, render_command and
configure_render_environment, default settings): every inherited STREHL_* and RAYON_* removed, then
GPU fold auto, temporal energy off, depth map on, in-focus alignment tiles, highlight shift fallback,
ground key, robust ground region, four-shot remosaic with refused groups rebuilt, glints carried.
A fresh private STREHL_CACHE_DIR (deleted after the render), which also isolates the alignment: the
desktop names no STREHL_WARPMAP (a named map must already exist and would replace the in-focus solve), so
the engine solves into the private cache; its warp maps are copied out before the cache is deleted,
because the crop tools place planes through the render's own map. Arguments as the desktop's:
stack --merge pyramid --srgb --out result.tiff --linear-master master.tiff.

Takes C:/strehl-scratch/impl/locks/gpu.lock (mkdir, owner.txt) and removes it afterwards, also on failure.
Refuses to start while quiet.flag exists or with less than 35 GB of free memory.
Outputs: C:/strehl-scratch/impl/f4-proto/out/<tag>/ result.tiff, master.tiff, result.depth.tif (if the
engine writes it), cache-*warpmap*.txt, cache-listing.txt, log.txt, sha256.txt.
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
GPU, QUIET = LOCKS / 'gpu.lock', LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/f4-proto')
CLI = ROOT / 'bin' / 'strehl-cli.exe'


class MEM(ctypes.Structure):
    _fields_ = [('dwLength', ctypes.c_ulong), ('dwMemoryLoad', ctypes.c_ulong),
                ('ullTotalPhys', ctypes.c_ulonglong), ('ullAvailPhys', ctypes.c_ulonglong),
                ('ullTotalPageFile', ctypes.c_ulonglong), ('ullAvailPageFile', ctypes.c_ulonglong),
                ('ullTotalVirtual', ctypes.c_ulonglong), ('ullAvailVirtual', ctypes.c_ulonglong),
                ('ullAvailExtendedVirtual', ctypes.c_ulonglong)]


def free_gb():
    m = MEM()
    m.dwLength = ctypes.sizeof(MEM)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m))
    return m.ullAvailPhys / 2 ** 30


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


tag, capture = sys.argv[1], pathlib.Path(sys.argv[2])
out = ROOT / 'out' / tag
out.mkdir(parents=True, exist_ok=True)
cache = ROOT / 'cache' / tag
if cache.exists():
    sys.exit('stale cache folder exists: %s' % cache)
if QUIET.exists():
    sys.exit('quiet.flag exists; no render')
fg = free_gb()
print('free memory %.1f GB' % fg, flush=True)
if fg < 35.0:
    sys.exit('less than 35 GB free (%.1f); no render' % fg)
while True:
    try:
        GPU.mkdir()
        break
    except FileExistsError:
        print('gpu.lock held by', (GPU / 'owner.txt').read_text(errors='replace').strip() if (GPU / 'owner.txt').exists() else '?',
              time.strftime('%H:%M:%S'), flush=True)
        time.sleep(30)
        if QUIET.exists():
            sys.exit('quiet.flag appeared while waiting; no render')
(GPU / 'owner.txt').write_text('f4-proto %s %s\n' % (tag, time.strftime('%Y-%m-%d %H:%M:%S')))
rc = None
try:
    cache.mkdir(parents=True)
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic',
        'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused', 'STREHL_RESTORE_GLINTS': 'carry',
        'STREHL_CACHE_DIR': str(cache),
    })
    cmd = [str(CLI), 'stack', str(capture), '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(out / 'master.tiff')]
    t0 = time.time()
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        log.write('capture: %s cli: %s sha256 %s start %s free %.1f GB\nenv: %s\n' % (
            capture, CLI, sha(CLI), time.strftime('%Y-%m-%d %H:%M:%S'), fg,
            ' '.join('%s=%s' % (k, v) for k, v in sorted(env.items()) if k.startswith('STREHL_'))))
        log.flush()
        rc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT,
                              creationflags=0x00004000).wait()   # below-normal priority
        log.write('\nwall %.1f s exit %d end %s\n' % (time.time() - t0, rc, time.strftime('%H:%M:%S')))
finally:
    shutil.rmtree(GPU, ignore_errors=True)
    if cache.exists():
        listing = sorted('%s %d' % (p.relative_to(cache), p.stat().st_size) for p in cache.rglob('*') if p.is_file())
        (out / 'cache-listing.txt').write_text('\n'.join(listing) + '\n')
        for p in cache.rglob('*warpmap*.txt'):
            shutil.copy2(p, out / ('cache-' + p.name))
        shutil.rmtree(cache, ignore_errors=True)
lines = ['exit %s' % rc]
for name in ('master.tiff', 'result.tiff'):
    p = out / name
    lines.append('%s %s' % (name, sha(p) if p.exists() else 'missing'))
(out / 'sha256.txt').write_text('\n'.join(lines) + '\n')
print(tag, *lines, flush=True)
sys.exit(rc if rc is not None else 1)

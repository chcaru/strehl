"""One render for lane qh-code, at the desktop's defaults, under the round's lock and memory rules.

    python -I render.py <arm> <capture> [KEY=VALUE ...]

Adapted from experiments/frontier-impl-2026-12-10/accept/render.py (the desktop's render environment for
`RenderSettings::default()` with the master kept; four-shot keys when the manifest says four shots), plus the
round's limits (README "Limits"): STREHL_DECODE_THREADS=4, STREHL_READ_AHEAD_MB=1024, STREHL_PYRAMID_WORKERS=2,
GPU fold only (STREHL_GPU_FOLD=on), the GPU lock through the queue, start only with 27 GB available (the coordinator's floor for the night; the brief
says 33), the idle probe at 300 s or more and no Wow.exe, stop under 5 GB available or when the owner is back. A fresh STREHL_CACHE_DIR per arm. The
reference build C:/strehl-scratch/impl/integration/c19/package/strehl-cli.exe, run in place.

Writes C:/strehl-scratch/impl/qh-code/render/<arm>/: log.txt, master.tiff, result.tiff, run.json.
"""
import json
import os
import pathlib
import shutil
import subprocess
import sys
import time

import psutil

CLI = 'C:/strehl-scratch/impl/integration/c19/package/strehl-cli.exe'
LOCKS = pathlib.Path('C:/strehl-scratch/impl/locks')
LOCK = LOCKS / 'gpu.lock'
QUEUE = LOCKS / 'queue'
QUIET = LOCKS / 'quiet.flag'
ROOT = pathlib.Path('C:/strehl-scratch/impl/qh-review-code/render')
GB = 2 ** 30
# The coordinator's floors for the night of 2026-12-18 (lowered from the brief's 33 / 10 GB).
START_GB = float(os.environ.get('QH_START_GB', '27'))
STOP_GB = float(os.environ.get('QH_STOP_GB', '5'))

arm, capture = sys.argv[1], sys.argv[2]
out = ROOT / arm
if out.exists():
    shutil.rmtree(out)
out.mkdir(parents=True)
cache = ROOT / (arm + '.cache')
if cache.exists():
    shutil.rmtree(cache)
cache.mkdir()
manifest = json.loads((pathlib.Path(capture) / 'manifest.json').read_text())
four_shot = (manifest.get('pixel_shift_shots') or 0) >= 4
env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
env.update({
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'on', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache),
    'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '1024', 'STREHL_PYRAMID_WORKERS': '2',
    'LOCALAPPDATA': str(ROOT / 'localappdata'),
})
(ROOT / 'localappdata').mkdir(exist_ok=True)
if four_shot:
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
for kv in sys.argv[3:]:
    k, v = kv.split('=', 1)
    env[k] = v
cmd = [CLI, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')]


def idle_ok():
    probe = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                            'C:/strehl-scratch/impl/root/idle.ps1'], capture_output=True, text=True).stdout
    fields = dict(f.split('=', 1) for f in probe.split() if '=' in f)
    return float(fields.get('idle_s', '0').replace(',', '')) >= 300 and fields.get('wow') == '0', probe.strip()


# Keep this lane's place: a waiter restarted reuses the lane's existing ticket.
mine = sorted(QUEUE.glob('*-qh-review-code.txt'))
ticket = mine[0] if mine else QUEUE / ('%s-qh-review-code.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('qh-review-code %s\n' % arm)
last_probe, ok, probe, said = 0.0, False, '', 0.0
try:
    while True:
        now = time.time()
        os.utime(ticket)  # keep the ticket fresh: tickets over 20 minutes old are ignored
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if now - last_probe > 60:
            ok, probe = idle_ok()
            last_probe = now
        avail = psutil.virtual_memory().available / GB
        if not older and not QUIET.exists() and ok and avail >= START_GB:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        if now - said > 60:
            print('waiting: older=%d quiet=%s %s avail=%.1f GB' % (len(older), QUIET.exists(), probe, avail),
                  flush=True)
            said = now
        time.sleep(2)
finally:
    ticket.unlink(missing_ok=True)
run = {'arm': arm, 'cli': CLI, 'capture': capture, 'four_shot': four_shot, 'extra': sys.argv[3:],
       'env': {k: v for k, v in env.items() if k.startswith(('STREHL_', 'RAYON_'))}, 'cmd': cmd,
       'start_probe': probe, 'start_available_gb': round(avail, 1)}
try:
    (LOCK / 'owner.txt').write_text('qh-review-code %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        t0 = time.time()
        proc = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT)
        low = None
        child = psutil.Process(proc.pid)
        peak = {}
        while proc.poll() is None:
            try:
                mi = child.memory_info()
                peak = {'peak_wset_gb': round(mi.peak_wset / GB, 2), 'peak_pagefile_gb': round(mi.peak_pagefile / GB, 2)}
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            avail = psutil.virtual_memory().available / GB
            low = avail if low is None else min(low, avail)
            if avail < STOP_GB:
                proc.kill()
                run['killed'] = 'available memory %.1f GB' % avail
                break
            if time.time() - last_probe > 20:
                fields = dict(f.split('=', 1) for f in idle_ok()[1].split() if '=' in f)
                last_probe = time.time()
                if float(fields.get('idle_s', '0').replace(',', '')) < 60:
                    proc.kill()
                    run['killed'] = 'the owner is back (%s)' % fields
                    break
            time.sleep(0.5)
        run['exit'] = proc.wait()
        run['wall_s'] = round(time.time() - t0, 1)
        run['lowest_available_gb'] = round(low or 0, 1)
        run['peak_memory'] = peak
finally:
    shutil.rmtree(LOCK, ignore_errors=True)
(out / 'run.json').write_text(json.dumps(run, indent=1))
print(json.dumps({k: run.get(k) for k in ('arm', 'exit', 'wall_s', 'killed', 'lowest_available_gb')}))

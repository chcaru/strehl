"""One default render for the accept lane: the desktop's render command and environment at every default.

    python -I render.py <arm> <cli exe> <capture> [KEY=VALUE ...]

Adapted from integration/render.py. The environment is what `strehl-ui/src/jobs.rs` (`render_command`,
`configure_render_environment`; unchanged between fa2262834 and 71a2ada52) sets for a `RenderSettings::default()`
render with the master retained: every STREHL_* / RAYON_* of the caller removed, then STREHL_UI_PROGRESS=1,
STREHL_GPU_FOLD=auto, STREHL_TEMPORAL_ENERGY=off, STREHL_TIFF_COMPRESS=deflate, STREHL_DEPTH_MAP=on,
STREHL_HIGHLIGHT_REPORT=<out>/highlight-report.jsonl, STREHL_ALIGN_TILES=infocus, STREHL_HIGHLIGHT_SHIFT=fallback,
STREHL_TONE_GROUND=key, STREHL_GROUND_REGION=robust and, for a four-shot capture (manifest
pixel_shift_shots >= 4), STREHL_PIXEL_SHIFT=remosaic, STREHL_PIXEL_SHIFT_ASSEMBLY=refused,
STREHL_RESTORE_GLINTS=carry. Guide alignment is off by default. A fresh STREHL_CACHE_DIR per arm, so each arm
solves its own warp map there (STREHL_WARPMAP must name an existing map; it never solves). KEY=VALUE arms last.

Writes C:/strehl-scratch/impl/accept/render/<arm>/: log.txt, master.tiff, result.tiff and whatever else the
engine writes beside them, run.json (exit, wall, the child's I/O counters, the output folder's and cache's
listings), listing-before.txt / listing-after.txt of the capture folder (names, sizes, mtimes).
The GPU lock is taken through the queue for every arm (also the CPU fold's).
"""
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
QUEUE = LOCKS / 'queue'
ROOT = pathlib.Path('C:/strehl-scratch/impl/accept/render')

arm, cli, capture = sys.argv[1], sys.argv[2], sys.argv[3]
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
    'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
    'STREHL_TIFF_COMPRESS': 'deflate', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_CACHE_DIR': str(cache),
})
if four_shot:
    env.update({'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry'})
for kv in sys.argv[4:]:
    k, v = kv.split('=', 1)
    env[k] = v
cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
       '--linear-master', str(out / 'master.tiff')]


def listing(path):
    rows = []
    for p in sorted(pathlib.Path(capture).rglob('*')):
        st = p.stat()
        rows.append('%s %d %d' % (p.relative_to(capture), st.st_size, st.st_mtime_ns))
    path.write_text('\n'.join(rows) + '\n')


def tree(root):
    return {str(p.relative_to(root)).replace('\\', '/'): p.stat().st_size
            for p in sorted(pathlib.Path(root).rglob('*')) if p.is_file()}


ticket = QUEUE / ('%s-accept.txt' % time.strftime('%Y%m%d%H%M%S'))
ticket.write_text('accept %s\n' % arm)
try:
    while True:
        now = time.time()
        older = [t for t in QUEUE.glob('*.txt') if t != ticket and now - t.stat().st_mtime < 1200
                 and t.name < ticket.name]
        if not older:
            try:
                LOCK.mkdir()
                break
            except FileExistsError:
                pass
        time.sleep(30)
finally:
    ticket.unlink(missing_ok=True)
run = {'arm': arm, 'cli': cli, 'capture': capture, 'four_shot': four_shot, 'extra': sys.argv[4:],
       'env': {k: v for k, v in env.items() if k.startswith(('STREHL_', 'RAYON_'))}, 'cmd': cmd}
try:
    (LOCK / 'owner.txt').write_text('accept %s %s\n' % (arm, time.strftime('%Y-%m-%d %H:%M:%S')))
    listing(out / 'listing-before.txt')
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        t0 = time.time()
        proc = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        ps = psutil.Process(proc.pid)
        # X1's stall clock: the desktop calls a render "Stalled" after 60 s without a STREHL_UI_PROGRESS line.
        # Stamp each progress line as it arrives and keep the largest gap (from the start, between lines).
        gaps = {'last': t0, 'largest': 0.0, 'at': None, 'lines': 0}

        def pump():
            for raw in proc.stdout:
                line = raw.decode('utf-8', 'replace')
                log.write(line)
                if line.startswith('STREHL_UI_PROGRESS '):
                    now = time.time()
                    gap = now - gaps['last']
                    if gap > gaps['largest']:
                        gaps['largest'], gaps['at'] = gap, line.strip()[:200]
                    gaps['last'] = now
                    gaps['lines'] += 1

        import threading
        reader = threading.Thread(target=pump, daemon=True)
        reader.start()
        io = None
        deadline = t0 + float(os.environ.get('RENDER_TIMEOUT_S', '3600'))
        rc = None
        while rc is None:
            try:
                io = ps.io_counters()._asdict()
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
            rc = proc.poll()
            if rc is None:
                if time.time() > deadline:
                    proc.kill()
                    rc = proc.wait()
                    run['killed'] = True
                    break
                time.sleep(0.25)
        reader.join(timeout=30)
        run['wall_s'] = round(time.time() - t0, 1)
        run['exit'] = rc
        run['io_last_seen'] = io
        run['progress_lines'] = gaps['lines']
        run['largest_progress_gap_s'] = round(gaps['largest'], 1)
        run['largest_gap_ended_by'] = gaps['at']
        run['tail_after_last_progress_s'] = round(time.time() - gaps['last'], 1)
    listing(out / 'listing-after.txt')
finally:
    shutil.rmtree(LOCK, ignore_errors=True)

run['outputs'] = tree(out)
run['cache'] = tree(cache)
run['capture_unchanged'] = (out / 'listing-before.txt').read_text() == (out / 'listing-after.txt').read_text()
(out / 'run.json').write_text(json.dumps(run, indent=1) + '\n')
shutil.rmtree(cache, ignore_errors=True)
print(arm, 'exit', run['exit'], 'wall', run['wall_s'], 'capture unchanged', run['capture_unchanged'], flush=True)
sys.exit(0 if run['exit'] == 0 else 1)

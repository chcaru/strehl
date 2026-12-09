"""Rule-51 timings of STREHL_PLACEMENT_FIELD (placement lane): off against on, same build, GPU and CPU fold.

  python timing.py <subject tag> <capture> <reps> [--cli=<exe>] [--restore=on|off] [--dry]

Takes C:/strehl-scratch/sw/locks/host-quiet.lock (O_EXCL; only when render.lock and rig.lock are absent
and no Wow.exe has run for 5 minutes; the holder renders alone), then renders, interleaved,
for rep in 1..reps: for fold in (gpu, cpu): for arm in (off, on), the desktop's environment
(render.py) with STREHL_FOLD_TRACE=1, the map, field and CA measurement already cached (a warm-up
render of each arm runs first and is not timed: the field's solve runs once per stack, under its
own key). Wall time per render, the fold trace lines kept in out/timing-<tag>/<arm>-<fold>-<rep>.log.
Releases the lock when done or after 30 minutes (then stops; rerun the rest later).
Host load (other processes' CPU over each render) is recorded beside every time.
"""
import json
import os
import pathlib
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
QUIET, RENDER, RIG = LOCKS / 'host-quiet.lock', LOCKS / 'render.lock', LOCKS / 'rig.lock'
SCRATCH = pathlib.Path('C:/strehl-scratch/sw/placement')
args = [a for a in sys.argv[1:] if not a.startswith('--')]
opt = dict((a[2:].split('=', 1) + [''])[:2] for a in sys.argv[1:] if a.startswith('--'))
tag, capture, reps = args[0], args[1], int(args[2])
cli = opt.get('cli', str(SCRATCH / 'bin' / 'strehl-placement-f3.exe'))
restore = opt.get('restore', 'on')
out = SCRATCH / 'out' / f'timing-{tag}'
out.mkdir(parents=True, exist_ok=True)
cache = SCRATCH / 'cache' / pathlib.Path(capture).name


def env_for(arm, fold):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto' if fold == 'gpu' else 'off',
        'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
    })
    if restore == 'off':
        env['STREHL_OPTICAL_RESTORE'] = 'off'
    if arm == 'on':
        env['STREHL_PLACEMENT_FIELD'] = 'on'
    return env


def render(arm, fold, name):
    master = out / f'{name}.master.tiff'
    cmd = [cli, 'stack', capture, '--merge', 'pyramid', '--srgb', '--out', str(out / f'{name}.result.tiff'),
           '--linear-master', str(master)]
    me = os.getpid()
    before = {p.pid: p.cpu_times() for p in psutil.process_iter() if p.pid != me}
    t0 = time.perf_counter()
    with open(out / f'{name}.log', 'w', encoding='utf-8', errors='replace') as log:
        rc = subprocess.call(cmd, env=env_for(arm, fold), stdout=log, stderr=subprocess.STDOUT)
    wall = time.perf_counter() - t0
    other = 0.0
    for p in psutil.process_iter():
        try:
            if p.pid in before and p.pid != me and p.name().lower() not in ('strehl-placement-f3.exe',):
                c = p.cpu_times()
                other += (c.user - before[p.pid].user) + (c.system - before[p.pid].system)
        except psutil.Error:
            pass
    for f in (master, out / f'{name}.result.tiff'):
        f.unlink(missing_ok=True)
    return rc, wall, other / wall


def wow_recent():
    return any((p.info['name'] or '').lower() == 'wow.exe' for p in psutil.process_iter(['name']))


if '--dry' not in sys.argv:
    quiet_since = None
    while True:
        busy = RENDER.exists() or RIG.exists() or QUIET.exists() or wow_recent()
        if wow_recent():
            quiet_since = None
        elif quiet_since is None:
            quiet_since = time.time()
        if not busy and time.time() - quiet_since >= 300:
            try:
                fd = os.open(str(QUIET), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            except FileExistsError:
                time.sleep(30)
                continue
            os.write(fd, f'placement timing {time.strftime("%Y-%m-%d %H:%M:%S")} (at most 30 min)\n'.encode())
            os.close(fd)
            if RENDER.exists():  # raced with a render holder: give way
                QUIET.unlink(missing_ok=True)
                time.sleep(30)
                continue
            break
        time.sleep(30)
start = time.time()
rows = []
try:
    for arm in ('off', 'on'):
        rc, wall, load = render(arm, 'gpu', f'warm-{arm}')
        print('warm-up', arm, rc, '%.1f s' % wall, flush=True)
    for rep in range(1, reps + 1):
        for fold in ('gpu', 'cpu'):
            for arm in ('off', 'on'):
                if time.time() - start > 28 * 60:
                    raise TimeoutError
                rc, wall, load = render(arm, fold, f'{arm}-{fold}-{rep}')
                rows.append({'arm': arm, 'fold': fold, 'rep': rep, 'rc': rc, 'wall_s': wall, 'other_cpu_cores': load})
                print(arm, fold, rep, 'exit', rc, '%.2f s' % wall, 'other load %.2f cores' % load, flush=True)
except TimeoutError:
    print('stopped at 28 min (lock limit); rerun for the rest', flush=True)
finally:
    if '--dry' not in sys.argv:
        QUIET.unlink(missing_ok=True)
    (out / 'timings.json').write_text(json.dumps(rows, indent=1))
import statistics
for fold in ('gpu', 'cpu'):
    m = {a: statistics.median([r['wall_s'] for r in rows if r['arm'] == a and r['fold'] == fold] or [float('nan')])
         for a in ('off', 'on')}
    print(fold, 'median off %.2f s, on %.2f s, %+.1f %%' % (m['off'], m['on'], 100 * (m['on'] / m['off'] - 1)))

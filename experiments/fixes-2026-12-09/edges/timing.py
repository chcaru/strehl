# edges lane (fix round 2026-12-09): rule-51 timings of STREHL_RESTORE_NOISE_GATE, off against on,
# one build, interleaved, under host-quiet.lock.
"""python timing.py <cli> <reps> <label=capture[|KEY=VALUE...]> ...

Each arm `label=capture|K=V|K=V` renders with render.py's environment plus STREHL_FOLD_TRACE=1 and the
arm's variables; the arms run in the given order, `reps` times (interleaved: A B C D, A B C D, ...).
Before starting: no rig.lock, no Wow.exe; then host-quiet.lock taken (O_EXCL) and any running
render allowed to finish (render.lock gone). Before each render: no rustc/cargo/link or other strehl
process and CPU under 15 % (a build by another lane is not gated by render.lock; the first attempt
on 2026-12-09 02:22 was discarded for that). Stops starting renders after 27 min; releases the lock.
Per render: wall seconds, the log's `total`, the restoration's own phase seconds, CPU load sampled
over 2 s before the render and the busiest processes, all appended to
C:/strehl-scratch/sw/edges/timing/results.jsonl; logs kept, masters deleted.
"""
import json
import os
import pathlib
import re
import subprocess
import sys
import time

import psutil

LOCKS = pathlib.Path('C:/strehl-scratch/sw/locks')
RL, QUIET, RIG = LOCKS / 'render.lock', LOCKS / 'host-quiet.lock', LOCKS / 'rig.lock'
S = pathlib.Path('C:/strehl-scratch/sw/edges')
T = S / 'timing'
T.mkdir(exist_ok=True)
cli, reps = sys.argv[1], int(sys.argv[2])
arms = []
for a in sys.argv[3:]:
    label, rest = a.split('=', 1)
    parts = rest.split('|')
    arms.append((label, parts[0], [p.split('=', 1) for p in parts[1:]]))


def wow():
    return any((p.info['name'] or '').lower() == 'wow.exe' for p in psutil.process_iter(['name']))


BUSY = ('rustc.exe', 'cargo.exe', 'link.exe')


def wait_idle(limit_s):
    """Wait until no build or other strehl process runs and the CPU is under 15 % (2 s sample)."""
    t0 = time.time()
    while time.time() - t0 < limit_s:
        procs = [((p.info['name'] or '').lower(), (p.info['exe'] or '').lower())
                 for p in psutil.process_iter(['name', 'exe'])]
        # the owner's installed desktop and receiver (idle) are not renders
        busy = [n for n, e in procs if n in BUSY or (n.startswith('strehl') and n.endswith('.exe')
                                                     and 'programs\\strehl' not in e)]
        load = psutil.cpu_percent(2.0)
        if not busy and load < 15.0:
            return load
        print(f'waiting for an idle host: {sorted(set(busy))} load {load:.0f} %', flush=True)
        time.sleep(15)
    raise SystemExit('host never idle; timings not taken')


SLOT = LOCKS / 'next-slot.txt'  # lanes queue for host-quiet here, one line each, first come first


def queued_ahead():
    lines = [l for l in (SLOT.read_text().splitlines() if SLOT.exists() else []) if l.strip()]
    return bool(lines) and not lines[0].startswith('edges')


def unqueue():
    if SLOT.exists():
        rest = [l for l in SLOT.read_text().splitlines() if l.strip() and not l.startswith('edges')]
        if rest:
            SLOT.write_text('\n'.join(rest) + '\n')
        else:
            SLOT.unlink(missing_ok=True)


with open(SLOT, 'a') as f:
    f.write(f'edges (timings, ~20 min) queued {time.strftime("%H:%M:%S")}\n')
while True:
    while RIG.exists() or QUIET.exists() or RL.exists() or wow() or queued_ahead():
        time.sleep(30)
    try:
        fd = os.open(str(QUIET), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        continue
    os.write(fd, f'edges timing {time.strftime("%Y-%m-%d %H:%M:%S")} (at most 30 min)\n'.encode())
    os.close(fd)
    unqueue()
    break
t_start = time.time()
try:
    while RL.exists():
        time.sleep(5)
    for rep in range(-1, reps):  # rep -1: one warm-up render per capture (caches), not scored
        for label, cap, kv in arms:
            if rep < 0 and label != next(l for l, c, _ in arms if c == cap):
                continue
            if time.time() - t_start > 27 * 60:
                raise SystemExit('time box reached')
            if RIG.exists() or wow():
                raise SystemExit('rig.lock or Wow.exe appeared; stopping')
            out = T / f'{label}-{rep}'
            out.mkdir(exist_ok=True)
            cache = S / 'cache' / pathlib.Path(cap).name
            env = {k: v for k, v in os.environ.items()
                   if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
            env.update({
                'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': 'auto', 'STREHL_TEMPORAL_ENERGY': 'off',
                'STREHL_DEPTH_MAP': 'on', 'STREHL_ALIGN_TILES': 'infocus',
                'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
                'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
                'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
            })
            env.update(dict(kv))
            master, result = out / 'master.tiff', out / 'result.tiff'
            cmd = [cli, 'stack', cap, '--merge', 'pyramid', '--srgb', '--out', str(result),
                   '--linear-master', str(master)]
            load = wait_idle(max(0.0, 27 * 60 - (time.time() - t_start)))
            procs = sorted(((p.info['cpu_percent'] or 0.0, p.info['name']) for p in
                            psutil.process_iter(['cpu_percent', 'name'])), reverse=True)[:4]
            t0 = time.time()
            with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
                rc = subprocess.run(cmd, env=env, stdout=log, stderr=subprocess.STDOUT).returncode
            wall = time.time() - t0
            text = (out / 'log.txt').read_text(errors='replace')
            tot = re.findall(r'^total +: ([\d.]+) s', text, re.M)
            rest = re.search(r'cutoffs R/G/B.*; ([\d.]+) s$', text, re.M)
            rec = {'label': label, 'rep': rep, 'warmup': rep < 0, 'rc': rc, 'wall_s': round(wall, 2),
                   'total_s': float(tot[-1]) if tot else None,
                   'restore_s': float(rest.group(1)) if rest else None,
                   'cpu_load_before_pct': load, 'top_procs': procs, 'env': dict(kv),
                   'at': time.strftime('%H:%M:%S')}
            with open(T / 'results.jsonl', 'a') as f:
                f.write(json.dumps(rec) + '\n')
            print(json.dumps(rec), flush=True)
            master.unlink(missing_ok=True)
            result.unlink(missing_ok=True)
            for p in out.glob('master.depth*'):
                p.unlink()
finally:
    QUIET.unlink(missing_ok=True)
    print('host-quiet released after %.1f min' % ((time.time() - t_start) / 60), flush=True)

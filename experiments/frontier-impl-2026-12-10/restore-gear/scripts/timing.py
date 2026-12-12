"""Lane restore-gear, round 5: the rule 51 timing of STREHL_RESTORE_STORED_WHEN_SHORT=on, ready to start on a quiet
machine. Not run by the lane.

  python timing.py <strehl.exe> --store <optical-cutoffs.json with a screened record of this gear> [--repeats 3]
                   [--out C:/strehl-scratch/impl/restore-gear/timing]

What it runs (AGENTS.md "Shipping performance", rule 51), on the model of lane gate-windows' timing.py:
- two stacks: the product stack (typical: it passes the tile limit, so the switch adds only the screen of its fit
  and the store write) and B7, the 3.2 s stack (short: today it is not restored; with the switch it is restored on
  the stored cutoff, so the restoration itself is the feature's irreducible work, and the record file is read and
  written);
- both render passes of a render (the lateral-colour preview and the render): the whole `strehl stack` command as
  the desktop runs it, with STREHL_FOLD_TRACE=1 so the log carries each pass's fold trace and the restoration's
  trace ("restore trace");
- GPU fold (STREHL_GPU_FOLD=auto) and CPU fold (STREHL_GPU_FOLD=off);
- the same build with the switch off (A) and on (B), alternating A B A B ... within each (stack, fold) block, after
  one untimed warm-up render per arm that fills that arm's own cache (warp map, group journal; for B the store,
  copied in from --store before the warm-up, and the record of the value used), as the desktop's cache is warm on
  a second render.

It records per render: wall time, exit code, master SHA-256, the trace lines, and host load sampled every second
(whole-machine CPU %, this process tree's CPU %, the top five other processes) in `<out>/timing.jsonl`, the logs
beside it. It holds the GPU lock (C:/strehl-scratch/impl/locks/gpu.lock, ticket in queue/) for the whole run and
stops at once (killing only its own render, releasing the lock, recording `stopped`) on keyboard or mouse input,
or when Wow.exe runs, before or during a render. A render cut short is discarded.

Duration on a quiet machine (from this lane's renders under load, so an upper estimate): one repeat of all eight
(stack, fold, arm) cells is about 7 minutes (product GPU about 40 s, CPU about 90 s; B7 GPU about 20 s, CPU about
45 s), plus one warm-up per cell; three repeats about 35 minutes in all.

Quiet means: nobody at the keyboard or mouse for the whole run, Wow.exe not running, no other lane rendering or
building, the machine on mains power.
"""
import argparse
import ctypes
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
QUEUE = LOCKS / 'queue'
STACKS = {
    'product': 'C:/strehl-scratch/frontier/caps/stack-1796903300319-8919',
    'b7': 'C:/strehl-scratch/impl/rig/caps/stack-1796952883206-8919',
}
FOLDS = {'gpu': 'auto', 'cpu': 'off'}
ARMS = {'A': {}, 'B': {'STREHL_RESTORE_STORED_WHEN_SHORT': 'on'}}
STORE = None


class LASTINPUTINFO(ctypes.Structure):
    _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]


def last_input():
    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return li.dwTime


def wow_running():
    return any((p.info.get('name') or '').lower() == 'wow.exe' for p in psutil.process_iter(['name']))


class Stop(Exception):
    pass


def env_for(cache, out, fold, arm):
    env = {k: v for k, v in os.environ.items()
           if not k.upper().startswith('STREHL_') and not k.upper().startswith('RAYON_')}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': FOLDS[fold], 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust',
        'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache),
        'STREHL_FOLD_TRACE': '1',
    })
    env.update(ARMS[arm])
    return env


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def trace_lines(log):
    """Each pass's fold trace (its header and every step line under it) and the restoration's trace."""
    out, inside = [], False
    for l in open(log, encoding='utf-8', errors='replace'):
        l = l.rstrip()
        if l.startswith('fold trace') or l.startswith('restore trace'):
            out.append(l)
            inside = l.startswith('fold trace')
        elif inside and l.startswith(' ' * 18):
            out.append(l)
        else:
            inside = False
    return out


def render(exe, root, stack, fold, arm, n, baseline_input):
    if last_input() != baseline_input or wow_running():
        raise Stop('input or Wow.exe before the render')
    tag = '%s-%s-%s-%s' % (stack, fold, arm, n)
    out = root / 'out' / tag
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    cache = root / 'cache' / ('%s-%s-%s' % (stack, fold, arm))
    if not cache.exists():
        cache.mkdir(parents=True)
        if arm == 'B':
            shutil.copyfile(STORE, cache / 'optical-cutoffs.json')
    master = out / 'master.tiff'
    cmd = [exe, 'stack', STACKS[stack], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(master)]
    samples = []
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        t0 = time.time()
        p = subprocess.Popen(cmd, env=env_for(cache, out, fold, arm), stdout=log, stderr=subprocess.STDOUT,
                             creationflags=0x00004000)
        me = psutil.Process(p.pid)
        psutil.cpu_percent(None)
        while p.poll() is None:
            time.sleep(1.0)
            if last_input() != baseline_input or wow_running():
                p.kill()
                p.wait()
                raise Stop('input or Wow.exe during %s' % tag)
            try:
                tree = [me] + me.children(recursive=True)
                mine = sum(q.cpu_percent(None) for q in tree)
            except psutil.Error:
                mine = float('nan')
            total = psutil.cpu_percent(None) * psutil.cpu_count()
            others = sorted(((q.info['cpu_percent'] or 0.0, q.info['name']) for q in psutil.process_iter(
                ['name', 'cpu_percent']) if q.pid != p.pid), reverse=True)[:5]
            samples.append({'t': round(time.time() - t0, 1), 'machine_cpu_pct': total, 'render_cpu_pct': mine,
                            'top_others': others})
        wall = time.time() - t0
    rc = p.returncode
    rec = {'tag': tag, 'stack': stack, 'fold': fold, 'arm': arm, 'repeat': n, 'exit': rc, 'wall_s': round(wall, 2),
           'master_sha256': sha(master) if master.exists() else None,
           'fold_trace': trace_lines(out / 'log.txt'),
           'load': samples}
    for f in ('master.tiff', 'result.tiff'):
        (out / f).unlink(missing_ok=True)
    return rec


def take_lock():
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-rg-timing.txt')
    ticket.write_text('restore-gear timing\n')
    try:
        while True:
            older = [t for t in QUEUE.iterdir() if t.name < ticket.name and time.time() - t.stat().st_mtime < 1200]
            if not older:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('restore-gear timing %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
                    return
                except FileExistsError:
                    pass
            time.sleep(15)
    finally:
        ticket.unlink(missing_ok=True)


def release_lock():
    (LOCK / 'owner.txt').unlink(missing_ok=True)
    try:
        LOCK.rmdir()
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('exe')
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--out', default='C:/strehl-scratch/impl/restore-gear/timing')
    ap.add_argument('--store', required=True)
    a = ap.parse_args()
    global STORE
    STORE = a.store
    root = pathlib.Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    jl = open(root / 'timing.jsonl', 'a', encoding='utf-8')
    jl.write(json.dumps({'start': time.strftime('%Y-%m-%d %H:%M:%S'), 'exe': a.exe, 'exe_sha256': sha(a.exe),
                         'cpus': psutil.cpu_count(), 'repeats': a.repeats}) + '\n')
    take_lock()
    baseline = last_input()
    try:
        for stack in STACKS:
            for fold in FOLDS:
                for arm in ('A', 'B'):
                    rec = render(a.exe, root, stack, fold, arm, 'warm', baseline)
                    rec['warm_up'] = True
                    jl.write(json.dumps(rec) + '\n')
                    jl.flush()
                for n in range(a.repeats):
                    for arm in (('A', 'B') if n % 2 == 0 else ('B', 'A')):
                        rec = render(a.exe, root, stack, fold, arm, n, baseline)
                        jl.write(json.dumps(rec) + '\n')
                        jl.flush()
                        print('%s %s %s %d: %.1f s exit %d' % (stack, fold, arm, n, rec['wall_s'], rec['exit']),
                              flush=True)
    except Stop as e:
        jl.write(json.dumps({'stopped': str(e), 'at': time.strftime('%Y-%m-%d %H:%M:%S')}) + '\n')
        print('stopped:', e, flush=True)
    finally:
        release_lock()
        jl.close()
        shutil.rmtree(root / 'cache', ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main())

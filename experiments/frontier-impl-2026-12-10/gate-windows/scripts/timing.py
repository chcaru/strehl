"""Lane gate-windows: the rule 51 timing of STREHL_PIXEL_SHIFT_OFFSETS=windows-first, ready to start on a quiet machine.

  python timing.py <strehl.exe> [--repeats 3] [--out C:/strehl-scratch/impl/gate-windows/timing]

What it runs (AGENTS.md "Shipping performance", rule 51):
- two stacks: the product stack (typical: 6 of 52 groups change fate) and the rig's case g (every one of its 20
  groups changes fate: the arm everywhere);
- both render passes of a render (the lateral-colour preview and the render; round 5: no planning pass, the arm's
  member-1 plan rides in the render's own fold): the whole `strehl stack` command as the desktop runs it, with
  STREHL_FOLD_TRACE=1, so the log carries each pass's fold trace, including the member-1 plan's own steps ("member-1
  plan: member 1 kept (decoder)", "submit (fold thread)", "read + record (pool)", "CPU gather + energies (prep)");
- GPU fold (STREHL_GPU_FOLD=auto) and CPU fold (STREHL_GPU_FOLD=off);
- the same build with the arm off (A: STREHL_PIXEL_SHIFT_OFFSETS=witness, set explicitly) and on (B: the switch
  unset, which is windows-first since the flip 47650b6d8; on a build before the flip, unset is off and B equals A),
  alternating A B A B ... within each (stack, fold) block, after
  one untimed warm-up render per arm that fills that arm's own cache (warp map, group journal, and under the arm the
  windows' journal records and the kept member-1 plan), as the desktop's cache is warm on a second render;
- or, with `--cold`, every render with a fresh cache and no warm-up: each render is a capture's first, as the
  desktop's first render of a new capture is. Run both: the warm run is a later render's cost, the cold run the
  first render's.

It records per render: wall time, exit code, master SHA-256, the fold-trace lines, and host load sampled every
second during the render (whole-machine CPU %, this process tree's CPU %, other processes' CPU % and the top five
other processes by CPU), in `<out>/timing.jsonl`; the logs beside it.

It holds the round's GPU lock (C:/strehl-scratch/impl/locks/gpu.lock, ticket in queue/) for the whole run, and stops
at once (killing only the render it started, releasing the lock, recording `stopped`) when:
- keyboard or mouse input is seen (GetLastInputInfo moves), or
- Wow.exe is running,
- or before each render, if either holds. A render cut short is discarded, never counted.

Duration on a quiet machine (from this lane's round 5 renders under load, so an upper estimate): one repeat of all
eight (stack, fold, arm) cells is about 8 minutes (product GPU about 40 s in both arms, CPU about 90 s off and 110 to
120 s on; case g less), plus one warm-up of each cell; three repeats about 40 minutes in all. `--cold` has no
warm-ups and renders that each align and measure every group again: about 40 minutes as well.

Quiet means: nobody at the keyboard or mouse for the whole run (any input stops it), Wow.exe not running, no other
lane rendering or building (the script waits for the GPU lock, but a build or a CPU-heavy job outside the lock loads
the host; the load samples record it), the machine on mains power.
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
    'g': 'C:/strehl-scratch/impl/rig/caps/day2/stack-1797014497191-1156',
}
FOLDS = {'gpu': 'auto', 'cpu': 'off'}
# Since the flip (47650b6d8) unset is windows-first: A sets the off value, B leaves the switch unset (every
# STREHL_* of the caller is removed in env_for).
ARMS = {'A': {'STREHL_PIXEL_SHIFT_OFFSETS': 'witness'}, 'B': {}}


def arm_words(arm):
    return ' '.join('%s=%s' % kv for kv in ARMS[arm].items()) or 'STREHL_PIXEL_SHIFT_OFFSETS unset (the default)'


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


COLD = False


def render(exe, root, stack, fold, arm, n, baseline_input):
    if last_input() != baseline_input or wow_running():
        raise Stop('input or Wow.exe before the render')
    tag = '%s-%s-%s-%s' % (stack, fold, arm, n)
    out = root / 'out' / tag
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    cache = root / 'cache' / ('%s-%s-%s' % (stack, fold, arm))
    if COLD and cache.exists():
        # `--cold`: every render a capture's first (no warp map, journal or
        # kept plan), as the desktop's first render of a new capture is.
        shutil.rmtree(cache)
    cache.mkdir(parents=True, exist_ok=True)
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
    rec = {'tag': tag, 'stack': stack, 'fold': fold, 'arm': arm, 'repeat': n, 'cache': 'cold' if COLD else 'warm',
           'exit': rc, 'wall_s': round(wall, 2),
           'master_sha256': sha(master) if master.exists() else None,
           'fold_trace': trace_lines(out / 'log.txt'),
           # What the render read from its cache: the group journal's counts, and under the arm the kept
           # refinement and member-1 plan.
           'cache_evidence': [l.rstrip()[:160] for l in open(out / 'log.txt', encoding='utf-8', errors='replace')
                              if l.startswith('group journal') or 'KEPT from an earlier' in l
                              or 'kept from an earlier render' in l],
           'load': samples}
    for f in ('master.tiff', 'result.tiff'):
        (out / f).unlink(missing_ok=True)
    return rec


def take_lock():
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-gw-timing.txt')
    ticket.write_text('gw timing\n')
    try:
        while True:
            older = [t for t in QUEUE.iterdir() if t.name < ticket.name and time.time() - t.stat().st_mtime < 1200]
            if not older:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('gw timing %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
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
    ap.add_argument('--out', default='C:/strehl-scratch/impl/gate-windows/timing')
    ap.add_argument('--cold', action='store_true',
                    help='a fresh cache for every render (a capture\'s first render); no warm-ups')
    a = ap.parse_args()
    global COLD
    COLD = a.cold
    root = pathlib.Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    jl = open(root / 'timing.jsonl', 'a', encoding='utf-8')
    jl.write(json.dumps({'start': time.strftime('%Y-%m-%d %H:%M:%S'), 'exe': a.exe, 'exe_sha256': sha(a.exe),
                         'cpus': psutil.cpu_count(), 'repeats': a.repeats, 'cold': a.cold,
                         'arms': {k: arm_words(k) for k in ARMS}}) + '\n')
    take_lock()
    print('timing: %s caches; arm A: %s; arm B: %s -- %s' % (
        'COLD' if a.cold else 'WARM', arm_words('A'), arm_words('B'),
        'every render with a fresh cache, no warm-up (a capture\'s first render)' if a.cold else
        'one warm-up render per arm fills its cache; every timed render reads it (a later render)'), flush=True)
    baseline = last_input()
    try:
        for stack in STACKS:
            for fold in FOLDS:
                for arm in (() if a.cold else ('A', 'B')):
                    rec = render(a.exe, root, stack, fold, arm, 'warm', baseline)
                    rec['warm_up'] = True
                    jl.write(json.dumps(rec) + '\n')
                    jl.flush()
                for n in range(a.repeats):
                    for arm in (('A', 'B') if n % 2 == 0 else ('B', 'A')):
                        rec = render(a.exe, root, stack, fold, arm, n, baseline)
                        jl.write(json.dumps(rec) + '\n')
                        jl.flush()
                        print('%s %s %s %d (%s): %.1f s exit %d' % (stack, fold, arm, n, rec['cache'], rec['wall_s'],
                                                                   rec['exit']),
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

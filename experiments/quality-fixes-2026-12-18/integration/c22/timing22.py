"""Candidate 22 (a copy of timing21.py with cells c22-typical and c22-pinned: candidate 21's package c21b (A)
against candidate 22's (B), the setting unset in both). Candidate 21 (rule 51): engine timings, only on the root's word and under the root's quiet.flag. A copy of candidate
20's timing20.py with candidate 21's cells; its text below describes candidate 20's cells, which are kept.

    python -I timing20.py CELL --out DIR [--repeats N] [--cold] [--stacks product,ladder] --flag-is-mine

Adapted from lane gate-windows' timing.py (experiments/frontier-impl-2026-12-10/gate-windows/scripts/timing.py):
the whole `strehl stack` command as the desktop runs it (both of its passes: the lateral-colour preview and the
render), STREHL_FOLD_TRACE=1, the product's own defaults for decoders, read-ahead and pyramid workers (none of the
round's identity limits), a private cache per (stack, fold, arm), arms alternating A B / B A within each block.
Warm (default): one untimed warm-up render per arm fills that arm's cache, so every timed render is a later render.
`--cold`: a fresh cache for every render and no warm-up, so every render is a capture's first.
Builds: candidate 19's package CLI (`c19\\package\\strehl-cli.exe`) and candidate 20's test build
(`c20\\build\\strehl-cli.exe`, built as the package builds it; or C20_CLI).

CELL:
- `gain`: candidate 20 with STREHL_GROUP_CHECK_GAIN=off (A, set explicitly) against =on (B); stacks night 11's
  close-up `product` and the green scarab ladder; GPU fold and CPU fold (STREHL_GPU_FOLD=off).
- `gain-gpu` / `gain-cpu`: the same, one fold only.
- `preload`: candidate 19's package CLI (A) against candidate 20 (B), gain term off on both (unset; candidate 19 has
  none); night 11's `product` with the read-ahead budget unset (the product's 3072 MiB) and at 2048 MiB; GPU and
  CPU fold.
- `arw`: candidate 19 (A) against candidate 20 (B) on the preload review's plain ARW stack (12 frames, ladder
  alignment, no four-shot), GPU fold, budget unset. With `--cold` each render reads its own fresh copy of the stack
  made with unbuffered I/O (`robocopy /J`), so none of its files is in the file cache at the start; the copy is
  deleted after. Warm: every render reads the same copy, after a warm-up.

Per render (timing.jsonl): wall time, exit code, master SHA-256, the fold-trace lines, the render's peak working
set and peak private bytes (the process's own peak counters and the sampled sum over its tree: rule 53), the lowest
available memory, and host load every second (machine CPU %, the render's CPU %, the top five other processes).

Stops at once (the render it started killed by its pid, the lock released, the cell marked incomplete: rules 54 and
55) on keyboard or mouse input, Wow.exe, the quiet.flag gone, or available memory under 5 GB. A render cut short
is discarded, never counted. Each cell's `summary.json` says `complete` true only after its last render.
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
# The root's lines: 10 GB for every GPU timing cell; 5 GB only for the two typical-stack cells (night 11 product at
# the product's limits), the root's word of 2026-12-19 evening; night21b.py sets C21_TIMING_LINE_GB=5 for those two.
LINE_GB = float(os.environ.get('C21_TIMING_LINE_GB', '10'))
assert LINE_GB in (5.0, 10.0), LINE_GB
LOCK, QUEUE, QUIET = LOCKS / 'gpu.lock', LOCKS / 'queue', LOCKS / 'quiet.flag'
C19 = r'C:\strehl-scratch\impl\integration\c19\package\strehl-cli.exe'
P20 = r'C:\strehl-scratch\impl\integration\c20\package\strehl-cli.exe'
P21 = r'C:\strehl-scratch\impl\integration\c21b\package\strehl-cli.exe'  # the final package (second cut)
P22 = r'C:\strehl-scratch\impl\integration\c22b\package\strehl-cli.exe'
GGS = r'D:\StrehlCaptures\stack-1796516720085-650'
C20 = os.environ.get('C20_CLI') or r'C:\strehl-scratch\impl\integration\c20\build\strehl-cli.exe'
PRODUCT = r'C:\strehl-scratch\impl\rig\caps\night11\product\stack-1797591159745-115392'
LADDER = r'D:\StrehlCaptures\stack-1796555766941-2293'
ARW = r'D:\StrehlCaptures\stack-1794611747115-9758'
FOLDS = {'gpu': 'auto', 'cpu': 'off'}
PLAIN = {'STREHL_PIXEL_SHIFT': None, 'STREHL_PIXEL_SHIFT_ASSEMBLY': None, 'STREHL_ALIGN_TILES': 'ladder'}


def cells(name):
    """(stack tag, capture, fold, {arm: (exe, env changes)}) blocks of a cell."""
    # Candidate 21: c20 against c21 (switch unset) on a typical stack; c21 off against lift where every rung pins.
    # Candidate 22: c21 against c22, the setting unset in both (auto, the new default, in c22).
    if name == 'c22-typical':
        return [('product', PRODUCT, 'gpu', {'A': (P21, {}), 'B': (P22, {})})]
    if name == 'c22-pinned':
        return [('ggs', GGS, 'gpu', {'A': (P21, {}), 'B': (P22, {})})]
    if name == 'c21-typical':
        return [('product', PRODUCT, 'gpu', {'A': (P20, {}), 'B': (P21, {})})]
    if name == 'c21-pinned':
        return [('ggs', GGS, 'gpu', {'A': (P21, {}), 'B': (P21, {'STREHL_HIGHLIGHT_PINNED_HUE': 'lift'})})]
    gain = {'A': (C20, {'STREHL_GROUP_CHECK_GAIN': 'off'}), 'B': (C20, {'STREHL_GROUP_CHECK_GAIN': 'on'})}
    if name in ('gain', 'gain-gpu', 'gain-cpu'):
        folds = {'gain': ('gpu', 'cpu'), 'gain-gpu': ('gpu',), 'gain-cpu': ('cpu',)}[name]
        return [(s, c, f, gain) for s, c in (('product', PRODUCT), ('ladder', LADDER)) for f in folds]
    if name in ('preload', 'preload-gpu', 'preload-cpu'):
        out = []
        folds = {'preload': ('gpu', 'cpu'), 'preload-gpu': ('gpu',), 'preload-cpu': ('cpu',)}[name]
        for budget in (None, '2048'):
            arms = {'A': (C19, {'STREHL_READ_AHEAD_MB': budget}), 'B': (C20, {'STREHL_READ_AHEAD_MB': budget})}
            for f in folds:
                out.append(('product-ra%s' % (budget or 'default'), PRODUCT, f, arms))
        return out
    if name == 'arw':
        return [('arw', ARW, 'gpu', {'A': (C19, dict(PLAIN)), 'B': (C20, dict(PLAIN))})]
    raise SystemExit('unknown cell %s' % name)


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


def env_for(cache, out, fold, changes):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env.update({
        'STREHL_UI_PROGRESS': '1', 'STREHL_GPU_FOLD': FOLDS[fold], 'STREHL_TEMPORAL_ENERGY': 'off',
        'STREHL_DEPTH_MAP': 'on', 'STREHL_HIGHLIGHT_REPORT': str(out / 'highlight-report.jsonl'),
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_CACHE_DIR': str(cache), 'STREHL_FOLD_TRACE': '1',
        'LOCALAPPDATA': str(out.parent.parent / 'local'),
    })
    for k, v in changes.items():
        if v is None:
            env.pop(k, None)
        else:
            env[k] = v
    return env


def sha(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 24), b''):
            h.update(chunk)
    return h.hexdigest()


def trace_lines(log):
    out, inside = [], False
    for line in open(log, encoding='utf-8', errors='replace'):
        line = line.rstrip()
        if line.startswith('fold trace') or line.startswith('restore trace'):
            out.append(line)
            inside = line.startswith('fold trace')
        elif inside and line.startswith(' ' * 18):
            out.append(line)
        else:
            inside = False
    return out


def cold_copy(src, dst):
    """A copy whose files are not in the file cache: robocopy /J (unbuffered I/O) into a new folder."""
    if dst.exists():
        shutil.rmtree(dst)
    r = subprocess.run(['robocopy', src, str(dst), '/E', '/J', '/NP', '/NFL', '/NDL', '/R:0'],
                       capture_output=True, text=True)
    if r.returncode >= 8:
        raise SystemExit('robocopy failed: %d %s' % (r.returncode, r.stdout[-400:]))
    return str(dst)


def check_quiet(baseline, flag_mine):
    if last_input() != baseline:
        raise Stop('keyboard or mouse input')
    if wow_running():
        raise Stop('Wow.exe running')
    if flag_mine and not QUIET.exists():
        raise Stop('the quiet.flag was removed')
    if psutil.virtual_memory().available / 2 ** 30 < LINE_GB:
        raise Stop('available memory under %g GB (the root\'s line for this cell)' % LINE_GB)


def render(root, block, arm, n, baseline, cold, flag_mine):
    stack, capture, fold, arms = block
    exe, changes = arms[arm]
    check_quiet(baseline, flag_mine)
    tag = '%s-%s-%s-%s' % (stack, fold, arm, n)
    out = root / 'out' / tag
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    (root / 'local').mkdir(exist_ok=True)
    cache = root / 'cache' / ('%s-%s-%s' % (stack, fold, arm))
    if cold and cache.exists():
        shutil.rmtree(cache)
    cache.mkdir(parents=True, exist_ok=True)
    src = capture
    copy = None
    if stack == 'arw':
        copy = root / 'arwcopy' / (tag if cold else 'warm')
        if cold or not copy.exists():
            src = cold_copy(capture, copy)
        else:
            src = str(copy)
    master = out / 'master.tiff'
    cmd = [exe, 'stack', src, '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'),
           '--linear-master', str(master)]
    samples, peak_ws, peak_priv, own_peak_ws, own_peak_pf, low = [], 0, 0, 0, 0, 1e9
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        t0 = time.time()
        p = subprocess.Popen(cmd, env=env_for(cache, out, fold, changes), stdout=log, stderr=subprocess.STDOUT,
                             creationflags=0x00004000)
        me = psutil.Process(p.pid)
        psutil.cpu_percent(None)
        while p.poll() is None:
            time.sleep(1.0)
            try:
                check_quiet(baseline, flag_mine)
            except Stop:
                p.kill()
                p.wait()
                raise
            try:
                tree = [me] + me.children(recursive=True)
                mine = sum(q.cpu_percent(None) for q in tree)
                mis = [q.memory_info() for q in tree]
                peak_ws = max(peak_ws, sum(m.rss for m in mis))
                peak_priv = max(peak_priv, sum(getattr(m, 'private', 0) for m in mis))
                own = me.memory_info()
                own_peak_ws = max(own_peak_ws, getattr(own, 'peak_wset', 0))
                own_peak_pf = max(own_peak_pf, getattr(own, 'peak_pagefile', 0))
            except psutil.Error:
                mine = float('nan')
            low = min(low, psutil.virtual_memory().available / 2 ** 30)
            total = psutil.cpu_percent(None) * psutil.cpu_count()
            others = sorted(((q.info['cpu_percent'] or 0.0, q.info['name']) for q in psutil.process_iter(
                ['name', 'cpu_percent']) if q.pid != p.pid), reverse=True)[:5]
            samples.append({'t': round(time.time() - t0, 1), 'machine_cpu_pct': total, 'render_cpu_pct': mine,
                            'top_others': others})
        wall = time.time() - t0
    rec = {'tag': tag, 'stack': stack, 'fold': fold, 'arm': arm, 'exe': exe, 'changes': changes, 'repeat': n,
           'cache': 'cold' if cold else 'warm', 'exit': p.returncode, 'wall_s': round(wall, 2),
           'master_sha256': sha(master) if master.exists() else None, 'fold_trace': trace_lines(out / 'log.txt'),
           'peak_ws_gb': round(own_peak_ws / 2 ** 30, 2), 'peak_private_gb': round(own_peak_pf / 2 ** 30, 2),
           'tree_peak_ws_gb_sampled': round(peak_ws / 2 ** 30, 2),
           'tree_peak_private_gb_sampled': round(peak_priv / 2 ** 30, 2), 'lowest_available_gb': round(low, 1),
           'cache_evidence': [line.rstrip()[:160] for line in open(out / 'log.txt', encoding='utf-8', errors='replace')
                              if line.startswith('group journal') or 'KEPT from an earlier' in line
                              or 'kept from an earlier render' in line or 'read-ahead' in line.lower()][:20],
           'load': samples}
    for f in ('master.tiff', 'result.tiff'):
        (out / f).unlink(missing_ok=True)
    if copy is not None and cold:
        shutil.rmtree(copy, ignore_errors=True)
    return rec


def take_lock():
    QUEUE.mkdir(parents=True, exist_ok=True)
    ticket = QUEUE / ('%s-integration-c22-timing.txt' % time.strftime('%Y%m%dT%H%M%SZ', time.gmtime()))
    ticket.write_text('integration c22 timings\n')
    try:
        while True:
            # Under the root's flag (this script runs only with it) other lanes' tickets cannot move: they are
            # not waited for; a gpu.lock that exists (a job in flight) is.
            older = []
            if not older:
                try:
                    LOCK.mkdir()
                    (LOCK / 'owner.txt').write_text('integration c22 timings %s\n' % time.strftime('%Y-%m-%d %H:%M:%S'))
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
    ap.add_argument('cell')
    ap.add_argument('--out', required=True)
    ap.add_argument('--repeats', type=int, default=3)
    ap.add_argument('--cold', action='store_true')
    ap.add_argument('--lean', action='store_true', help='the CPU-fold limits that fit this PC: read-ahead 512 MiB, 3 decoders, 1 pyramid worker, on every arm')
    ap.add_argument('--stacks', default='', help='comma-separated stack tags to keep (default: all of the cell)')
    ap.add_argument('--flag-is-mine', action='store_true')
    a = ap.parse_args()
    if not a.flag_is_mine or not QUIET.exists():
        raise SystemExit('refused: rule 51 timings run only under the root\'s quiet.flag, with --flag-is-mine')
    if a.cell == 'coldcheck':
        # The method's control: is a robocopy /J copy cold? Read every file of a fresh copy twice; a cold first
        # read is slower than the second. Done `--repeats` times on fresh copies; the copies are deleted.
        root = pathlib.Path(a.out)
        root.mkdir(parents=True, exist_ok=True)
        out = []
        for n in range(a.repeats):
            copy = pathlib.Path(cold_copy(ARW, root / ('copy-%d' % n)))
            files = sorted(p for p in copy.iterdir() if p.is_file())
            row = {'n': n, 'files': len(files), 'bytes': sum(p.stat().st_size for p in files)}
            for k in ('first', 'second'):
                t0 = time.time()
                for p in files:
                    with open(p, 'rb') as f:
                        while f.read(1 << 24):
                            pass
                row[k + '_s'] = round(time.time() - t0, 3)
            out.append(row)
            print(json.dumps(row), flush=True)
            shutil.rmtree(copy)
        (root / 'summary.json').write_text(json.dumps({'cell': 'coldcheck', 'complete': True, 'rows': out}, indent=1))
        return 0
    blocks = cells(a.cell)
    if a.lean:
        # Step 2 (20:03): at the product's limits the four-shot CPU fold took available memory under the 5 GB
        # watchdog in 61 s. Every arm of a lean cell carries the same limits, so off against on stays fair.
        lean = {'STREHL_READ_AHEAD_MB': '512', 'STREHL_DECODE_THREADS': '3', 'STREHL_PYRAMID_WORKERS': '1'}
        blocks = [(b[0], b[1], b[2], {k: (e, dict(c, **lean)) for k, (e, c) in b[3].items()}) for b in blocks]
    if a.stacks:
        keep = set(a.stacks.split(','))
        blocks = [b for b in blocks if b[0] in keep or b[0].split('-')[0] in keep]
    root = pathlib.Path(a.out)
    root.mkdir(parents=True, exist_ok=True)
    exes = sorted({e for b in blocks for e, _ in b[3].values()})
    summary = {'cell': a.cell, 'cold': a.cold, 'repeats': a.repeats, 'complete': False,
               'start': time.strftime('%Y-%m-%d %H:%M:%S'), 'exes': {e: sha(e) for e in exes},
               'cpus': psutil.cpu_count(),
               'idle_before': subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                              r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True,
                                             text=True).stdout.strip(), 'renders': 0}
    (root / 'summary.json').write_text(json.dumps(summary, indent=1))
    jl = open(root / 'timing.jsonl', 'a', encoding='utf-8')
    take_lock()
    baseline = last_input()
    try:
        for block in blocks:
            if not a.cold:
                for arm in ('A', 'B'):
                    rec = render(root, block, arm, 'warm', baseline, False, a.flag_is_mine)
                    rec['warm_up'] = True
                    jl.write(json.dumps(rec) + '\n')
                    jl.flush()
            for n in range(a.repeats):
                for arm in (('A', 'B') if n % 2 == 0 else ('B', 'A')):
                    rec = render(root, block, arm, n, baseline, a.cold, a.flag_is_mine)
                    jl.write(json.dumps(rec) + '\n')
                    jl.flush()
                    summary['renders'] += 1
                    print('%s %s %s %d (%s): %.1f s exit %d peak ws %.2f GB private %.2f GB' % (
                        block[0], block[2], arm, n, rec['cache'], rec['wall_s'], rec['exit'], rec['peak_ws_gb'],
                        rec['peak_private_gb']), flush=True)
        summary['complete'] = True
    except Stop as e:
        summary['stopped'] = '%s at %s' % (e, time.strftime('%Y-%m-%d %H:%M:%S'))
        jl.write(json.dumps({'stopped': str(e), 'at': time.strftime('%Y-%m-%d %H:%M:%S')}) + '\n')
        print('stopped (incomplete):', e, flush=True)
    finally:
        release_lock()
        jl.close()
        shutil.rmtree(root / 'cache', ignore_errors=True)
        shutil.rmtree(root / 'arwcopy', ignore_errors=True)
        summary['end'] = time.strftime('%Y-%m-%d %H:%M:%S')
        summary['idle_after'] = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File',
                                                r'C:\strehl-scratch\impl\root\idle.ps1'], capture_output=True,
                                               text=True).stdout.strip()
        (root / 'summary.json').write_text(json.dumps(summary, indent=1))


if __name__ == '__main__':
    sys.exit(main())

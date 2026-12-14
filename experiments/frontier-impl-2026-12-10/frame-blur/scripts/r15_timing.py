"""Lane frame-blur, round 15: rule 51 (and 53 to 55) for the smear report as it would ship, in one command.

  python -I r15_timing.py [--out DIR] [--reps 3] [--c10-reps 1] [--only A,B,C,D] [--load-limit 10]

Run it only when the root says so. The root raises `locks/quiet.flag` for this window; **if the flag is absent when
the script starts, it stops with a message.** It builds nothing.

Executables (scratch copies in C:/strehl-scratch/impl/frame-blur/bin/; SHA-256 recorded):
- `strehl-cli-r15.exe`: round 15's engine. Arms `off` (`STREHL_FOLLOW_SMEAR=off`, the behaviour before round 15)
  and `auto` (the switch unset, the new default).
- `strehl-cli-c10.exe`: the packaged candidate 10 engine (copied from
  `integration/c10/package/strehl-cli.exe`), arm `c10` (its default, the report off), for rule 53's comparison with
  the build this replaces, and its masters (the review: A1 `4a6aeac4...`, S-on `ea7e9cea...` under the default).
- `strehl-desktop-r15.exe`, `strehl-desktop-c10.exe` (the packaged candidate 10 desktop), and
  `strehl-ui-tests-r15.exe` (the release test binary holding `the_checkers_end_timed`).

Stacks (read only, every listing compared before and after):
- typical: night 5's A1, `caps/night5/stack-1797245186087-52011`, 32 four-shot planes, 128 RAWs, 6.5 GB; still, the
  report silent.
- trigger: night 5's S-on, `caps/night5/stack-1797247975739-52011`, 16 planes; the furnace running, the report
  speaks (14 of 16).
These are also the largest stacks used for the CPU fold: the product stack (52 planes, 26 highlight groups) peaks
near 42 GB private on the GPU fold (rule 53's record), against 62 GB in this PC and the 35 GB free floor.

Runs:
- Per cell and stack, one **cold** run first (arm `auto`), reported apart and never counted: it reads the stack from
  the drive, the rest from the file cache.
- Then `--reps` runs of `off` and of `auto` alternated (off, auto, auto, off, ...) and `--c10-reps` of `c10`.
- **Load.** Before and after every run: CPU load over one second, free memory, Wow.exe, other Strehl processes, the
  input idle time. A run is **not counted** when Wow.exe runs, the CPU load before or after exceeds `--load-limit`
  percent (10 by default; the script's own process is idle then), a Strehl process started after the script is
  running, or the Strehl processes already running at its start (the owner's idle receiver) used more than 1 s of CPU
  during the run. Such runs are kept in results.jsonl, marked, and named in the report.
- **The owner back.** Between cells (after each stack and fold), input after the script started, or CPU over the
  limit, stops the script after the running cell; the rest are named as not run.
- Rule 54: a cell with fewer counted runs than planned is reported **INCOMPLETE**, never filled from another run.
- **GPU.** One queue ticket (`locks/queue`, as the lanes' render wrappers) is held for the whole run. Each GPU-fold
  render waits until no older ticket is waiting and takes `locks/gpu.lock`, with its owner note; a lock held more
  than 2 h is reported, never broken.
- **Peak memory** is the engine process's own (psutil: peak working set and peak pagefile, the private bytes;
  sampled every 0.2 s). The render and the checker spawn no child. Cell D (1) times a test binary calling the
  desktop's function, not the desktop process.

Cells:
- A, the checker: `strehl follow <capture>` into a fresh private cache, default workers. Wall time; per plane the
  check's `seconds` and the measure's `smear_seconds` (medians); peaks.
- B, the render: `strehl stack` under the desktop's default four-shot settings and `STREHL_FOLD_TRACE=1`, a fresh
  private cache (no stored verdict), GPU fold (`STREHL_GPU_FOLD=auto`) and CPU fold (`STREHL_GPU_FOLD=off`,
  `STREHL_RESTORE_DEVICE=off`). Both passes' `total` lines and the fold trace from the log; peaks; masters.
- C, a render with a stored verdict: the trigger stack, GPU fold, its cache a copy of a cell-A `auto` cache (the
  checker's record in it). `auto` must print the `moved` line, `off` and `c10` must not; masters equal.
- D, the desktop: (1) the work at a checker's end (`capture_checks::settle_in`, off and auto, five times each, on
  both stacks' cell-A caches); (2) the Stack station's smoothness on cell C's two saved renders (with and without the
  `Moved while shooting` row), `scripts/check-smoothness.py`, round 15's desktop off, auto, auto, off and candidate
  10's desktop once, then compared. A one-run catalogue is synthesized for it; if the desktop does not open it, the
  cell reports "not run" with the error.

Outputs: <out>/report.md (cell by cell, naming every cell not run), <out>/results.jsonl (every run, counted or not),
the render logs and fold traces.
"""
import argparse
import datetime
import hashlib
import json
import os
import pathlib
import shutil
import statistics
import subprocess
import sys
import time

import psutil

ROOT = pathlib.Path('C:/strehl-scratch/impl')
LOCKS = ROOT / 'locks'
QUEUE = LOCKS / 'queue'
WT = ROOT / 'wt' / 'frame-blur'
BIN = ROOT / 'frame-blur' / 'bin'
EXE = {'off': BIN / 'strehl-cli-r15.exe', 'auto': BIN / 'strehl-cli-r15.exe', 'c10': BIN / 'strehl-cli-c10.exe'}
DESKTOP = {'r15': BIN / 'strehl-desktop-r15.exe', 'c10': BIN / 'strehl-desktop-c10.exe'}
UI_TESTS = BIN / 'strehl-ui-tests-r15.exe'
STACKS = {
    'typical A1': pathlib.Path('C:/strehl-scratch/impl/rig/caps/night5/stack-1797245186087-52011'),
    'trigger S-on': pathlib.Path('C:/strehl-scratch/impl/rig/caps/night5/stack-1797247975739-52011'),
}
FREE_FLOOR_GB = 35
# The root's memory rule for the CPU fold: S-on (16 planes) at 30 GB available or more, A1 (32 planes) at 35; when
# A1 cannot start at 35, night 5's B1 (15 planes) is the typical stack for those cells, and the report says so.
B1 = pathlib.Path('C:/strehl-scratch/impl/rig/caps/night5/stack-1797245434719-52011')
CPU_FLOOR = {'stack-1797247975739-52011': 30, 'stack-1797245186087-52011': 35, B1.name: 30}
T0 = time.time()

ap = argparse.ArgumentParser()
ap.add_argument('--out', default=str(ROOT / 'frame-blur' / ('timing-' + time.strftime('%Y%m%d-%H%M%S'))))
ap.add_argument('--reps', type=int, default=3)
ap.add_argument('--c10-reps', type=int, default=1)
ap.add_argument('--only', default='A,B,C,D')
ap.add_argument('--load-limit', type=float, default=10.0)
args = ap.parse_args()
if not (LOCKS / 'quiet.flag').exists():
    raise SystemExit('The quiet flag (C:/strehl-scratch/impl/locks/quiet.flag) is absent: the timing window has not '
                     'been given. Nothing was run.')
OUT = pathlib.Path(args.out)
OUT.mkdir(parents=True, exist_ok=False)
ONLY = set(args.only.split(','))
RESULTS = OUT / 'results.jsonl'
REPORT = []
NOT_RUN = []
OURS = set()


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def idle_s():
    """Seconds since the last keyboard or mouse input on this PC."""
    import ctypes

    class LASTINPUTINFO(ctypes.Structure):
        _fields_ = [('cbSize', ctypes.c_uint), ('dwTime', ctypes.c_uint)]

    li = LASTINPUTINFO()
    li.cbSize = ctypes.sizeof(li)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return (ctypes.windll.kernel32.GetTickCount() - li.dwTime) / 1000.0


START_IDLE = None
STOP = []


def owner_back():
    """The owner is back when input came after the run started, or the load is over the limit with nothing of ours
    running. Checked between runs; the running cell then finishes and the script stops."""
    i = idle_s()
    elapsed = time.time() - T0
    if i < elapsed - 5:
        return 'input %.0f s ago, after the run started' % i
    load = psutil.cpu_percent(interval=1.0)
    if load > args.load_limit:
        return 'CPU %.0f %% between runs' % load
    return None


# Strehl processes already running when the script starts (the owner's receiver, idle): not ours and not load by
# themselves, so their CPU time is watched instead; a run during which they used more than BASE_CPU_S is not counted.
BASE = {p.pid: p for p in psutil.process_iter(['name']) if 'strehl' in (p.info['name'] or '').lower()}
BASE_CPU_S = 1.0


def base_cpu():
    t = 0.0
    for p in BASE.values():
        try:
            c = p.cpu_times()
            t += c.user + c.system
        except psutil.Error:
            pass
    return t


def host():
    vm = psutil.virtual_memory()
    procs = [(p.info['pid'], p.info['name'] or '') for p in psutil.process_iter(['pid', 'name'])]
    others = sorted(n for pid, n in procs if 'strehl' in n.lower() and pid not in OURS and pid not in BASE)
    return dict(at=datetime.datetime.now().isoformat(timespec='seconds'), cpu_pct=psutil.cpu_percent(interval=1.0),
                free_gb=round(vm.available / 2 ** 30, 1), wow=any(n.lower().startswith('wow') for _, n in procs),
                quiet_flag=(LOCKS / 'quiet.flag').exists(), other_strehl=others, idle_s=round(idle_s()),
                base_cpu_s=round(base_cpu(), 2))


def quiet_enough(before, after):
    why = []
    for when, h in (('before', before), ('after', after)):
        if h['wow']:
            why.append('Wow.exe %s' % when)
        if h['cpu_pct'] > args.load_limit:
            why.append('CPU %.0f %% %s' % (h['cpu_pct'], when))
        if h['other_strehl']:
            why.append('other Strehl processes %s: %s' % (when, h['other_strehl']))
    if after['base_cpu_s'] - before['base_cpu_s'] > BASE_CPU_S:
        why.append('the Strehl processes running at the start used %.1f s of CPU during the run' % (
            after['base_cpu_s'] - before['base_cpu_s']))
    return why


def record(row):
    with open(RESULTS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row) + '\n')


def say(line):
    print(line, flush=True)
    REPORT.append(line)


def base_env(cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['STREHL_CACHE_DIR'] = str(cache)
    return env


def arm_env(env, arm):
    if arm == 'off':
        env['STREHL_FOLLOW_SMEAR'] = 'off'
    return env  # auto: unset, round 15's default; c10: unset, candidate 10's default (off)


def run_measured(cmd, env, log=None):
    """Runs `cmd`, sampling its memory; returns wall seconds, exit code and the process's peaks (bytes)."""
    t0 = time.perf_counter()
    out = open(log, 'w', encoding='utf-8', errors='replace') if log else subprocess.DEVNULL
    p = subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT, creationflags=0x00004000)
    OURS.add(p.pid)
    proc = psutil.Process(p.pid)
    peak_private = peak_wset = 0
    while p.poll() is None:
        try:
            m = proc.memory_info()
            peak_private = max(peak_private, getattr(m, 'private', 0), getattr(m, 'peak_pagefile', 0))
            peak_wset = max(peak_wset, m.rss, getattr(m, 'peak_wset', 0))
        except psutil.Error:
            pass
        time.sleep(0.2)
    wall = time.perf_counter() - t0
    if log:
        out.close()
    return wall, p.returncode, peak_private, peak_wset


TICKET = None


def take_ticket():
    global TICKET
    QUEUE.mkdir(parents=True, exist_ok=True)
    TICKET = QUEUE / (time.strftime('%Y%m%d%H%M%S') + '-frame-blur-timing.txt')
    TICKET.write_text('frame-blur rule 51 timing, the whole run\n')


def gpu_lock(tag):
    told = 0.0
    while True:
        now = time.time()
        older = [t for t in QUEUE.iterdir() if t.name < TICKET.name and now - t.stat().st_mtime < 20 * 60]
        if not older:
            try:
                (LOCKS / 'gpu.lock').mkdir()
                (LOCKS / 'gpu.lock' / 'owner.txt').write_text('frame-blur timing %s %s\n' % (tag, time.ctime()))
                return
            except FileExistsError:
                pass
        lock = LOCKS / 'gpu.lock'
        if lock.exists() and now - lock.stat().st_mtime > 2 * 3600 and now - told > 300:
            say('  - the GPU lock has been held more than 2 h (%s); waiting, not breaking it' % (
                (lock / 'owner.txt').read_text(errors='replace').strip() if (lock / 'owner.txt').exists() else '?'))
            told = now
        time.sleep(15)


def gpu_unlock():
    (LOCKS / 'gpu.lock' / 'owner.txt').unlink(missing_ok=True)
    (LOCKS / 'gpu.lock').rmdir()


def wait_memory(floor=FREE_FLOOR_GB, limit_s=900):
    end = time.time() + limit_s
    while time.time() < end:
        if psutil.virtual_memory().available / 2 ** 30 >= floor:
            return True
        time.sleep(15)
    return False


def plan():
    """The cold run, then off and auto alternated, then c10."""
    seq = ['cold']
    pattern = ['off', 'auto', 'auto', 'off']
    n = {'off': 0, 'auto': 0}
    i = 0
    while n['off'] < args.reps or n['auto'] < args.reps:
        a = pattern[i % 4]
        i += 1
        if n[a] < args.reps:
            seq.append(a)
            n[a] += 1
    return seq + ['c10'] * args.c10_reps


def med(v):
    return round(statistics.median(v), 4) if v else None


def journal_of(cache):
    js = list((cache / 'follow').glob('*.jsonl'))
    return [json.loads(l) for l in js[0].open(encoding='utf-8') if l.strip()] if js else []


def summarise(name, rows, keys, fmt):
    """Report a cell's counted runs per arm, its cold run apart, and the runs not counted."""
    planned = {'off': args.reps, 'auto': args.reps, 'c10': args.c10_reps}
    for r in rows:
        if r['arm'] == 'cold':
            say('  - %s, cold run (not counted): %s' % (
                name, fmt(r) if r.get('exit') == 0 else 'exit %s %s' % (r.get('exit'), r.get('note', ''))))
    for arm in ('off', 'auto', 'c10'):
        ok = [r for r in rows if r['arm'] == arm and r.get('exit') == 0 and not r.get('not_counted')]
        flag = '' if len(ok) == planned[arm] else ' **INCOMPLETE: %d of %d counted**' % (len(ok), planned[arm])
        say('  - %s, %s: %s%s' % (name, arm, '; '.join(fmt(r) for r in ok) or '-', flag))
    for r in rows:
        if r['arm'] != 'cold' and (r.get('not_counted') or r.get('exit') != 0):
            say('  - %s, %s run %s NOT COUNTED: %s' % (name, r['arm'], r.get('rep'), r.get('not_counted') or
                                                        'exit %s %s' % (r.get('exit'), r.get('note', ''))))


# ---------------------------------------------------------------------------------------------------------- preamble
missing = [str(p) for p in [*EXE.values(), *DESKTOP.values(), UI_TESTS] if not p.exists()]
if missing:
    raise SystemExit('missing executables %s: copy them into %s first' % (missing, BIN))
take_ticket()
try:
    say('# Rule 51 timing of the smear report (lane frame-blur, round 15)')
    say('')
    for arm, exe in (('r15', EXE['auto']), ('c10', EXE['c10'])):
        v = subprocess.run([str(exe), '--version'], capture_output=True, text=True).stdout.strip()
        say('- Engine %s: `%s`, SHA-256 `%s`.' % (arm, v, sha(exe)))
    for k, d in DESKTOP.items():
        say('- Desktop %s: SHA-256 `%s`.' % (k, sha(d)))
    say('- Desktop tests: SHA-256 `%s`.' % sha(UI_TESTS))
    say('- Host at start: `%s`.' % json.dumps(host()))
    say('- Plan per cell and stack: %s. A run is not counted under load: Wow.exe, CPU over %.0f %% before or after, '
        'or a Strehl process this script did not start.' % (plan(), args.load_limit))
    before = {k: listing(v) for k, v in STACKS.items()}
    kept_cache = {}

    # ------------------------------------------------------------------------------------------------------ cell A
    if 'A' in ONLY:
        say('')
        say('## A. The checker (`strehl follow`), default workers')
        for name, cap in STACKS.items():
            if STOP:
                NOT_RUN.append('A, %s (stopped: %s)' % (name, STOP[0]))
                continue
            rows = []
            for i, arm in enumerate(plan()):
                eff = 'auto' if arm == 'cold' else arm
                cache = OUT / 'A' / ('%s-%s-%d' % (name.split()[0], arm, i))
                cache.mkdir(parents=True)
                h0 = host()
                wall, rc, pp, pw = run_measured([str(EXE[eff]), 'follow', str(cap), '--interval-ms', '50'],
                                                arm_env(base_env(cache), eff), log=cache.parent / (cache.name + '.log'))
                h1 = host()
                j = journal_of(cache)
                planes = [v for v in j if 'plane' in v and v.get('tier', 'base') == 'base']
                row = dict(cell='A', stack=name, arm=arm, rep=i, exit=rc, wall_s=round(wall, 2),
                           check_s=med([v['seconds'] for v in planes if isinstance(v.get('seconds'), (int, float))]),
                           smear_s=med([v['smear_seconds'] for v in planes if 'smear_seconds' in v]),
                           planes=len(planes), peak_private_gb=round(pp / 2 ** 30, 2),
                           peak_wset_gb=round(pw / 2 ** 30, 2), host_before=h0, host_after=h1,
                           not_counted='; '.join(quiet_enough(h0, h1)) or None)
                record(row)
                rows.append(row)
                if arm == 'auto' and rc == 0 and name not in kept_cache:
                    kept_cache[name] = cache
                else:
                    shutil.rmtree(cache, ignore_errors=True)
            summarise(name, rows, None, lambda r: 'wall %s s, check %s s a plane, measure %s s a plane, peak private '
                      '%s GB, working set %s GB' % (r['wall_s'], r['check_s'], r['smear_s'], r['peak_private_gb'],
                                                   r['peak_wset_gb']))
            why = owner_back()
            if why and not STOP:
                STOP.append(why)
                say('  - **stopping after this cell: %s**' % why)
    elif 'C' in ONLY or 'D' in ONLY:
        NOT_RUN.append('A (cells C and D need its caches)')

    # ------------------------------------------------------------------------------------------------------ renders
    DESK_ENV = {
        'STREHL_UI_PROGRESS': '1', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
        'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
        'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
        'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_FOLD_TRACE': '1',
    }

    def render(tag, cap, fold, arm, cache_from=None, keep=False):
        eff = 'auto' if arm == 'cold' else arm
        d = OUT / 'renders' / tag
        d.mkdir(parents=True)
        cache = d / 'cache'
        if cache_from:
            shutil.copytree(cache_from, cache)
        else:
            cache.mkdir()
        env = arm_env(base_env(cache), eff)
        env.update(DESK_ENV)
        env['STREHL_HIGHLIGHT_REPORT'] = str(d / 'highlight-report.jsonl')
        if fold == 'gpu':
            env['STREHL_GPU_FOLD'] = 'auto'
        else:
            env['STREHL_GPU_FOLD'] = 'off'
            env['STREHL_RESTORE_DEVICE'] = 'off'
        floor = FREE_FLOOR_GB if fold == 'gpu' else CPU_FLOOR.get(cap.name, FREE_FLOOR_GB)
        if not wait_memory(floor):
            return dict(tag=tag, arm=arm, exit=None, note='available memory under %d GB for 15 min: not run' % floor)
        cmd = [str(EXE[eff]), 'stack', str(cap), '--merge', 'pyramid', '--srgb', '--out', str(d / 'result.tiff'),
               '--linear-master', str(d / 'master.tiff')]
        if fold == 'gpu':
            gpu_lock(tag)
        try:
            h0 = host()
            wall, rc, pp, pw = run_measured(cmd, env, log=d / 'render.log')
            h1 = host()
        finally:
            if fold == 'gpu':
                gpu_unlock()
        log = (d / 'render.log').read_text(encoding='utf-8', errors='replace').splitlines()
        row = dict(tag=tag, fold=fold, arm=arm, exit=rc, wall_s=round(wall, 2),
                   pass_totals=[l.split(':', 1)[1].strip() for l in log if l.startswith('total ')],
                   folded=[l.split(':', 1)[1].strip() for l in log if l.startswith('folded ')],
                   moved_lines=sum(l.startswith('moved') for l in log),
                   master=sha(d / 'master.tiff') if rc == 0 and (d / 'master.tiff').exists() else None,
                   peak_private_gb=round(pp / 2 ** 30, 2), peak_wset_gb=round(pw / 2 ** 30, 2),
                   host_before=h0, host_after=h1, not_counted='; '.join(quiet_enough(h0, h1)) or None)
        (d / 'fold-trace.txt').write_text('\n'.join(l for l in log if 'trace' in l.lower()), encoding='utf-8')
        shutil.rmtree(cache, ignore_errors=True)
        if not keep:
            (d / 'master.tiff').unlink(missing_ok=True)
            (d / 'result.tiff').unlink(missing_ok=True)
        return row

    def render_cell(cell, stacks, folds, cache_from=None, keep=False):
        kept = {}
        for name0, cap0 in stacks.items():
            for fold in folds:
                if STOP:
                    NOT_RUN.append('%s, %s, %s fold (stopped: %s)' % (cell, name0, fold.upper(), STOP[0]))
                    continue
                name, cap = name0, cap0
                if fold == 'cpu' and name.startswith('typical') and \
                        psutil.virtual_memory().available / 2 ** 30 < CPU_FLOOR[cap.name]:
                    name, cap = 'typical B1 (A1 could not start at 35 GB)', B1
                    say('  - the CPU fold\'s typical stack is B1 (15 planes): %.1f GB available, under 35' % (
                        psutil.virtual_memory().available / 2 ** 30))
                rows = []
                for i, arm in enumerate(plan()):
                    tag = '%s-%s-%s-%s-%d' % (cell, name.split()[0], fold, arm, i)
                    want = keep and arm in ('off', 'auto') and arm not in kept
                    row = render(tag, cap, fold, arm, cache_from=cache_from.get(name) if cache_from else None,
                                 keep=want)
                    row.update(cell=cell, stack=name, rep=i)
                    record(row)
                    rows.append(row)
                    if want and row.get('exit') == 0:
                        kept[arm] = OUT / 'renders' / tag
                summarise('%s, %s fold' % (name, fold.upper()), rows, None,
                          lambda r: 'wall %s s, passes %s, peak private %s GB, working set %s GB, `moved` %s' % (
                              r['wall_s'], r['pass_totals'], r['peak_private_gb'], r['peak_wset_gb'],
                              r['moved_lines']))
                masters = {(r['arm'], r['master']) for r in rows if r.get('master')}
                say('  - masters: %s' % sorted('%s `%s`' % (a, m[:16]) for a, m in masters))
                why = owner_back()
                if why and not STOP:
                    STOP.append(why)
                    say('  - **stopping after this cell: %s**' % why)
        return kept

    if 'B' in ONLY:
        say('')
        say('## B. The render, both passes, GPU and CPU fold, no stored verdict')
        render_cell('B', STACKS, ('gpu', 'cpu'))

    saved = {}
    if 'C' in ONLY:
        say('')
        say('## C. A render with a stored verdict (trigger stack, GPU fold, the checker\'s cache)')
        if not kept_cache.get('trigger S-on'):
            say('- not run: no cell-A `auto` cache of the trigger stack')
            NOT_RUN.append('C')
        else:
            trig = {k: v for k, v in STACKS.items() if k.startswith('trigger')}
            saved = render_cell('C', trig, ('gpu',), cache_from=kept_cache, keep=True)

    if 'D' in ONLY and STOP:
        NOT_RUN.append('D (stopped: %s)' % STOP[0])
    if 'D' in ONLY and not STOP:
        say('')
        say('## D. The desktop')
        if not kept_cache:
            say('- (1) not run: no cell-A `auto` cache')
            NOT_RUN.append('D (1)')
        for name, cache in kept_cache.items():
            env = dict(os.environ, STREHL_SMEAR_TIMING_RUN=str(STACKS[name]), STREHL_SMEAR_TIMING_CACHE=str(cache),
                       STREHL_SMEAR_TIMING_STORE=str(OUT / 'D-store.json'))
            h0 = host()
            r = subprocess.run([str(UI_TESTS), '--ignored', '--nocapture', '--exact',
                                'capture_checks::tests::the_checkers_end_timed'], env=env, capture_output=True,
                               text=True)
            h1 = host()
            lines = [l for l in r.stdout.splitlines() if l.startswith('checker-end')]
            nc = '; '.join(quiet_enough(h0, h1)) or None
            record(dict(cell='D1', stack=name, exit=r.returncode, lines=lines, host_before=h0, host_after=h1,
                        not_counted=nc))
            say('- (1) the checker\'s end, %s, five times each: %s (exit %d)%s' % (
                name, '; '.join(lines), r.returncode, ' NOT COUNTED: ' + nc if nc else ''))
        if len(saved) < 2:
            say('- (2) not run: cell C kept no pair of saved renders')
            NOT_RUN.append('D (2)')
        else:
            results = {}
            for i, (desk, arm) in enumerate([('r15', 'off'), ('r15', 'auto'), ('r15', 'auto'), ('r15', 'off'),
                                             ('c10', 'off')]):
                d = saved[arm]
                catalog = OUT / ('D-catalog-%d.json' % i)
                rec = dict(directory=str(d), source=str(STACKS['trigger S-on']), output=str(d / 'result.tiff'),
                           log=str(d / 'render.log'), label='frame-blur timing %s' % arm, created=0, status='Saved',
                           frames=64, settings={}, exposure=None, gate=None, workers=0)
                catalog.write_text(json.dumps(dict(runs=[rec], nodes=[], selected=None)), encoding='utf-8')
                dest = OUT / ('D-smooth-%d-%s-%s' % (i, desk, arm))
                h0 = host()
                r = subprocess.run([sys.executable, '-I', str(WT / 'scripts' / 'check-smoothness.py'), 'run', '--exe',
                                    str(DESKTOP[desk]), '--run', str(d), '--catalog', str(catalog), '--out', str(dest),
                                    '--env', 'STREHL_FOLLOW_SMEAR=%s' % arm], capture_output=True, text=True)
                h1 = host()
                nc = '; '.join(quiet_enough(h0, h1)) or None
                record(dict(cell='D2', desktop=desk, arm=arm, rep=i, exit=r.returncode, out=str(dest),
                            stderr=r.stderr[-2000:], not_counted=nc))
                if r.returncode == 0 and not nc:
                    results.setdefault((desk, arm), []).append(dest / 'result.json')
                say('- (2) smoothness run %d (%s desktop, the saved render %s): exit %d%s' % (
                    i, desk, arm, r.returncode, ' NOT COUNTED: ' + nc if nc else ''))
            pairs = [(('r15', 'off'), ('r15', 'auto')), (('c10', 'off'), ('r15', 'auto'))]
            compared = 0
            for a, b in pairs:
                for x, y in zip(results.get(a, []), results.get(b, [])):
                    c = subprocess.run([sys.executable, '-I', str(WT / 'scripts' / 'check-smoothness.py'), 'compare',
                                        str(x), str(y)], capture_output=True, text=True)
                    compared += 1
                    say('  - compare %s against %s: exit %d (0 no regression, 1 regression, 2 not comparable)' % (
                        '/'.join(a), '/'.join(b), c.returncode))
                    (OUT / ('D-compare-%d.txt' % compared)).write_text(c.stdout + c.stderr, encoding='utf-8')
            if not compared:
                say('  - not compared: no counted pair (see results.jsonl)')
                NOT_RUN.append('D (2) comparison')

    for c in sorted(set('ABCD') - ONLY):
        NOT_RUN.append('%s (not asked for)' % c)
    after = {k: listing(v) for k, v in STACKS.items()}
    say('')
    say('- Captures unchanged: %s.' % ({k: before[k] == after[k] for k in STACKS}))
    say('- Host at end: `%s`.' % json.dumps(host()))
    say('- Cells not run: %s.' % (', '.join(NOT_RUN) or 'none'))
finally:
    if TICKET is not None:
        TICKET.unlink(missing_ok=True)
    for c in list(locals().get('kept_cache', {}).values()):
        shutil.rmtree(c, ignore_errors=True)
    for d in list(locals().get('saved', {}).values()):
        for f in ('master.tiff', 'result.tiff'):
            (d / f).unlink(missing_ok=True)
    (OUT / 'report.md').write_text('\n'.join(REPORT) + '\n', encoding='utf-8')
    print('report:', OUT / 'report.md')

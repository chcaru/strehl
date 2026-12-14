"""Lane frame-blur, round 15: rule 51 (and 53 to 55) for the smear report as it would ship, in one command.

  python -I r15_timing.py [--out DIR] [--reps 3] [--only A,B,C,D]

Run it only when the root says so (the root raises the quiet flag for this window). It does not wait for the quiet
flag; it records whether it is there, the host's load, free memory and any Wow.exe before every cell. It builds
nothing: the executables are the copies in C:/strehl-scratch/impl/frame-blur/bin/ made after the round-15 build
(the engine `strehl-cli-r15.exe`, the desktop `strehl-desktop-r15.exe` and the desktop's release test binary
`strehl-ui-tests-r15.exe`; their SHA-256 and the engine's `--version` are recorded).

The switch: `off` is the behaviour before round 15; `auto` (left unset here) is the new default.

Stacks (read only, every listing compared before and after):
- typical: night 5's A1, `caps/night5/stack-1797245186087-52011`, 32 four-shot planes, 128 RAWs, 6.5 GB; still,
  the report silent.
- trigger: night 5's S-on, `caps/night5/stack-1797247975739-52011`, 16 planes; the furnace running, the report
  speaks (14 of 16).
These are also the largest stacks used for the CPU fold: the product stack (52 planes and 26 highlight groups) peaks
near 42 GB private on the GPU fold (rule 53's record), against 62 GB in this PC and the 35 GB free floor, so it is
not rendered on the CPU fold here.

Cells (each arm `--reps` times, off and auto alternated off, auto, auto, off, off, auto; rule 54: a cell with fewer
repeats than planned is reported incomplete, never filled from another run):
- A, the checker: `strehl follow <capture>` into a fresh private cache, default workers. Wall time; per plane the
  check's `seconds` and the measure's `smear_seconds` (medians); peak private bytes and peak working set (psutil,
  sampled every 0.2 s, plus the process's own peaks at its last sample).
- B, the render: `strehl stack` under the desktop's default four-shot settings and `STREHL_FOLD_TRACE=1`, a fresh
  private cache (no stored verdict), GPU fold (`STREHL_GPU_FOLD=auto`, GPU lock taken) and CPU fold
  (`STREHL_GPU_FOLD=off`). Both passes' `total` lines and the fold trace from the log; peaks; the master's SHA-256
  (must be equal across arms).
- C, a render with a stored verdict: the trigger stack, GPU fold, its cache a copy of a cell-A `auto` cache (the
  checker's record in it). `auto` must print the `moved` line, `off` must not; masters equal.
- D, the desktop: (1) the work at a checker's end (`capture_checks::settle_in`, the ignored test
  `the_checkers_end_timed`, release, on both stacks' cell-A caches), off and auto; (2) smoothness: the desktop's Stack
  station on cell C's two saved renders (with and without the `Moved while shooting` row), `scripts/check-smoothness.py`
  run alternately off, auto, auto, off, then compared.

Outputs: <out>/report.md (cell by cell), <out>/results.jsonl (every run), the logs of every render.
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
WT = ROOT / 'wt' / 'frame-blur'
BIN = ROOT / 'frame-blur' / 'bin'
CLI = BIN / 'strehl-cli-r15.exe'
DESKTOP = BIN / 'strehl-desktop-r15.exe'
UI_TESTS = BIN / 'strehl-ui-tests-r15.exe'
STACKS = {
    'typical A1': pathlib.Path('C:/strehl-scratch/impl/rig/caps/night5/stack-1797245186087-52011'),
    'trigger S-on': pathlib.Path('C:/strehl-scratch/impl/rig/caps/night5/stack-1797247975739-52011'),
}
ARMS = ('off', 'auto')
FREE_FLOOR_GB = 35

ap = argparse.ArgumentParser()
ap.add_argument('--out', default=str(ROOT / 'frame-blur' / ('timing-' + time.strftime('%Y%m%d-%H%M%S'))))
ap.add_argument('--reps', type=int, default=3)
ap.add_argument('--only', default='A,B,C,D')
args = ap.parse_args()
OUT = pathlib.Path(args.out)
OUT.mkdir(parents=True, exist_ok=False)
ONLY = set(args.only.split(','))
RESULTS = OUT / 'results.jsonl'
REPORT = []


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 24), b''):
            h.update(c)
    return h.hexdigest()


def listing(d):
    return [(str(p.relative_to(d)), p.stat().st_size, p.stat().st_mtime_ns) for p in sorted(pathlib.Path(d).rglob('*'))]


def host():
    vm = psutil.virtual_memory()
    names = [p.info['name'] or '' for p in psutil.process_iter(['name'])]
    return dict(at=datetime.datetime.now().isoformat(timespec='seconds'), cpu_pct=psutil.cpu_percent(interval=1.0),
                free_gb=round(vm.available / 2 ** 30, 1), wow=any(n.lower().startswith('wow') for n in names),
                quiet_flag=(LOCKS / 'quiet.flag').exists(), gpu_lock=(LOCKS / 'gpu.lock').exists(),
                strehl_processes=sorted(n for n in names if 'strehl' in n.lower()))


def record(row):
    with open(RESULTS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(row) + '\n')


def base_env(cache):
    env = {k: v for k, v in os.environ.items() if not k.upper().startswith(('STREHL_', 'RAYON_'))}
    env['STREHL_CACHE_DIR'] = str(cache)
    return env


def arm_env(env, arm):
    if arm == 'off':
        env['STREHL_FOLLOW_SMEAR'] = 'off'
    return env  # auto: left unset, the default


def run_measured(cmd, env, log=None):
    """Runs `cmd`, sampling its memory; returns wall seconds, exit code and peaks (bytes)."""
    t0 = time.perf_counter()
    out = open(log, 'w', encoding='utf-8', errors='replace') if log else subprocess.DEVNULL
    p = subprocess.Popen(cmd, env=env, stdout=out, stderr=subprocess.STDOUT, creationflags=0x00004000)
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


def gpu_lock(tag):
    LOCKS.mkdir(parents=True, exist_ok=True)
    while True:
        try:
            (LOCKS / 'gpu.lock').mkdir()
            (LOCKS / 'gpu.lock' / 'owner.txt').write_text('frame-blur timing %s %s\n' % (tag, time.ctime()))
            return
        except FileExistsError:
            time.sleep(15)


def gpu_unlock():
    (LOCKS / 'gpu.lock' / 'owner.txt').unlink(missing_ok=True)
    (LOCKS / 'gpu.lock').rmdir()


def wait_memory(limit_s=900):
    end = time.time() + limit_s
    while time.time() < end:
        if psutil.virtual_memory().available / 2 ** 30 >= FREE_FLOOR_GB:
            return True
        time.sleep(15)
    return False


def order(reps):
    pattern = ['off', 'auto', 'auto', 'off']
    seq = []
    while len([a for a in seq if a == 'off']) < reps or len([a for a in seq if a == 'auto']) < reps:
        seq += pattern
    out, n = [], {'off': 0, 'auto': 0}
    for a in seq:
        if n[a] < reps:
            out.append(a)
            n[a] += 1
    return out


def med(v):
    return round(statistics.median(v), 4) if v else None


def journal_of(cache):
    js = list((cache / 'follow').glob('*.jsonl'))
    return [json.loads(l) for l in js[0].open(encoding='utf-8') if l.strip()] if js else []


def say(line):
    print(line, flush=True)
    REPORT.append(line)


# ---------------------------------------------------------------------------------------------------------- preamble
for exe in (CLI, DESKTOP, UI_TESTS):
    if not exe.exists():
        raise SystemExit('missing %s: copy the round-15 release build there first' % exe)
version = subprocess.run([str(CLI), '--version'], capture_output=True, text=True).stdout.strip()
say('# Rule 51 timing of the smear report (lane frame-blur, round 15)')
say('')
say('- Engine `%s`, SHA-256 `%s`; desktop SHA-256 `%s`; desktop tests SHA-256 `%s`.' % (
    version, sha(CLI), sha(DESKTOP), sha(UI_TESTS)))
say('- Host at start: `%s`.' % json.dumps(host()))
say('- Repeats per arm: %d; order off, auto, auto, off, ...; `auto` = the switch unset.' % args.reps)
before = {k: listing(v) for k, v in STACKS.items()}
kept_cache = {}

# ---------------------------------------------------------------------------------------------------------- cell A
if 'A' in ONLY:
    say('')
    say('## A. The checker (`strehl follow`), default workers')
    for name, cap in STACKS.items():
        rows = {a: [] for a in ARMS}
        for i, arm in enumerate(order(args.reps)):
            h = host()
            cache = OUT / 'A' / ('%s-%s-%d' % (name.split()[0], arm, i))
            cache.mkdir(parents=True)
            env = arm_env(base_env(cache), arm)
            wall, rc, pp, pw = run_measured([str(CLI), 'follow', str(cap), '--interval-ms', '50'], env,
                                            log=cache.parent / (cache.name + '.log'))
            j = journal_of(cache)
            planes = [v for v in j if 'plane' in v and v.get('tier', 'base') == 'base']
            row = dict(cell='A', stack=name, arm=arm, rep=i, exit=rc, wall_s=round(wall, 2),
                       check_s_median=med([v['seconds'] for v in planes if isinstance(v.get('seconds'), (int, float))]),
                       smear_s_median=med([v['smear_seconds'] for v in planes if 'smear_seconds' in v]),
                       planes=len(planes), record='stack_smear' in json.dumps(j[-1:]) if j else False,
                       peak_private_gb=round(pp / 2 ** 30, 2), peak_wset_gb=round(pw / 2 ** 30, 2), host=h)
            record(row)
            rows[arm].append(row)
            if arm == 'auto' and name.startswith('trigger') and rc == 0 and name not in kept_cache:
                kept_cache[name] = cache
            elif arm == 'auto' and name.startswith('typical') and rc == 0 and name not in kept_cache:
                kept_cache[name] = cache
            else:
                shutil.rmtree(cache, ignore_errors=True)
        for arm in ARMS:
            r = [x for x in rows[arm] if x['exit'] == 0]
            flag = '' if len(r) == args.reps else ' **INCOMPLETE: %d of %d**' % (len(r), args.reps)
            say('- %s, %s: wall %s s; check per plane %s s; measure per plane %s s; peak private %s GB, working set '
                '%s GB%s' % (name, arm, [x['wall_s'] for x in r], [x['check_s_median'] for x in r],
                             [x['smear_s_median'] for x in r], [x['peak_private_gb'] for x in r],
                             [x['peak_wset_gb'] for x in r], flag))

# ---------------------------------------------------------------------------------------------------------- renders
DESK_ENV = {
    'STREHL_UI_PROGRESS': '1', 'STREHL_TEMPORAL_ENERGY': 'off', 'STREHL_DEPTH_MAP': 'on',
    'STREHL_ALIGN_TILES': 'infocus', 'STREHL_HIGHLIGHT_SHIFT': 'fallback', 'STREHL_TONE_GROUND': 'key',
    'STREHL_GROUND_REGION': 'robust', 'STREHL_PIXEL_SHIFT': 'remosaic', 'STREHL_PIXEL_SHIFT_ASSEMBLY': 'refused',
    'STREHL_RESTORE_GLINTS': 'carry', 'STREHL_FOLD_TRACE': '1',
}


def render(tag, cap, fold, arm, cache_from=None, keep=False):
    d = OUT / 'renders' / tag
    d.mkdir(parents=True)
    cache = d / 'cache'
    if cache_from:
        shutil.copytree(cache_from, cache)
    else:
        cache.mkdir()
    env = arm_env(base_env(cache), arm)
    env.update(DESK_ENV)
    env['STREHL_HIGHLIGHT_REPORT'] = str(d / 'highlight-report.jsonl')
    env['STREHL_GPU_FOLD'] = 'auto' if fold == 'gpu' else 'off'
    if not wait_memory():
        return dict(tag=tag, exit=None, note='free memory stayed under %d GB for 15 min: not run' % FREE_FLOOR_GB)
    h = host()
    cmd = [str(CLI), 'stack', str(cap), '--merge', 'pyramid', '--srgb', '--out', str(d / 'result.tiff'),
           '--linear-master', str(d / 'master.tiff')]
    if fold == 'gpu':
        gpu_lock(tag)
    try:
        wall, rc, pp, pw = run_measured(cmd, env, log=d / 'render.log')
    finally:
        if fold == 'gpu':
            gpu_unlock()
    log = (d / 'render.log').read_text(encoding='utf-8', errors='replace').splitlines()
    totals = [l.split(':', 1)[1].strip() for l in log if l.startswith('total ')]
    folded = [l.split(':', 1)[1].strip() for l in log if l.startswith('folded ')]
    trace = [l for l in log if 'trace' in l.lower()][:400]
    row = dict(tag=tag, fold=fold, arm=arm, exit=rc, wall_s=round(wall, 2), pass_totals=totals, folded=folded,
               moved_lines=sum(l.startswith('moved') for l in log),
               master=sha(d / 'master.tiff') if rc == 0 and (d / 'master.tiff').exists() else None,
               peak_private_gb=round(pp / 2 ** 30, 2), peak_wset_gb=round(pw / 2 ** 30, 2), trace_lines=len(trace),
               host=h)
    (d / 'fold-trace.txt').write_text('\n'.join(trace), encoding='utf-8')
    shutil.rmtree(cache, ignore_errors=True)
    if not keep:
        (d / 'master.tiff').unlink(missing_ok=True)
        (d / 'result.tiff').unlink(missing_ok=True)
    return row


def render_cell(cell, stacks, folds, cache_from=None, keep=False):
    kept = {}
    for name, cap in stacks.items():
        for fold in folds:
            rows = {a: [] for a in ARMS}
            for i, arm in enumerate(order(args.reps)):
                tag = '%s-%s-%s-%s-%d' % (cell, name.split()[0], fold, arm, i)
                row = render(tag, cap, fold, arm, cache_from=cache_from.get(name) if cache_from else None,
                             keep=keep and i < 2)
                row.update(cell=cell, stack=name)
                record(row)
                rows[arm].append(row)
                if keep and row.get('exit') == 0:
                    kept.setdefault(arm, OUT / 'renders' / tag)
            masters = {x['master'] for a in ARMS for x in rows[a] if x.get('master')}
            for arm in ARMS:
                r = [x for x in rows[arm] if x.get('exit') == 0]
                flag = '' if len(r) == args.reps else ' **INCOMPLETE: %d of %d**' % (len(r), args.reps)
                say('- %s, %s fold, %s: wall %s s; pass totals %s; peak private %s GB, working set %s GB; '
                    '`moved` lines %s%s' % (name, fold.upper(), arm, [x['wall_s'] for x in r],
                                           [x['pass_totals'] for x in r], [x['peak_private_gb'] for x in r],
                                           [x['peak_wset_gb'] for x in r], [x['moved_lines'] for x in r], flag))
            say('  - masters across arms: %s' % ('equal `%s`' % next(iter(masters))[:16] if len(masters) == 1
                                                  else 'DIFFER %s' % sorted(m[:16] for m in masters)))
    return kept


if 'B' in ONLY:
    say('')
    say('## B. The render, both passes, GPU and CPU fold, no stored verdict')
    render_cell('B', STACKS, ('gpu', 'cpu'))

saved = {}
if 'C' in ONLY:
    say('')
    say('## C. A render with a stored verdict (trigger stack, GPU fold, the checker\'s cache)')
    trig = {k: v for k, v in STACKS.items() if k.startswith('trigger')}
    if not kept_cache.get('trigger S-on'):
        say('- not run: no cell-A `auto` cache of the trigger stack')
    else:
        saved = render_cell('C', trig, ('gpu',), cache_from=kept_cache, keep=True)

if 'D' in ONLY:
    say('')
    say('## D. The desktop')
    if not kept_cache:
        say('- (1) not run: no cell-A `auto` cache')
    for name, cache in kept_cache.items():
        store = OUT / 'D-store.json'
        env = dict(os.environ, STREHL_SMEAR_TIMING_RUN=str(STACKS[name]), STREHL_SMEAR_TIMING_CACHE=str(cache),
                   STREHL_SMEAR_TIMING_STORE=str(store))
        r = subprocess.run([str(UI_TESTS), '--ignored', '--nocapture', '--exact',
                            'capture_checks::tests::the_checkers_end_timed'], env=env, capture_output=True, text=True)
        lines = [l for l in r.stdout.splitlines() if l.startswith('checker-end')]
        record(dict(cell='D1', stack=name, exit=r.returncode, lines=lines, host=host()))
        say('- (1) the checker\'s end, %s, five times each: %s (exit %d)' % (name, '; '.join(lines), r.returncode))
    if len(saved) < 2:
        say('- (2) not run: cell C kept no pair of saved renders')
    else:
        results = {}
        for i, arm in enumerate(['off', 'auto', 'auto', 'off']):
            d = saved[arm]
            catalog = OUT / ('D-catalog-%s.json' % arm)
            rec = dict(directory=str(d), source=str(STACKS['trigger S-on']), output=str(d / 'result.tiff'),
                       log=str(d / 'render.log'), label='frame-blur timing %s' % arm, created=0, status='Saved',
                       frames=64, settings={}, exposure=None, gate=None, workers=0)
            catalog.write_text(json.dumps(dict(runs=[rec], nodes=[], selected=None)), encoding='utf-8')
            dest = OUT / ('D-smooth-%d-%s' % (i, arm))
            r = subprocess.run([sys.executable, '-I', str(WT / 'scripts' / 'check-smoothness.py'), 'run', '--exe',
                                str(DESKTOP), '--run', str(d), '--catalog', str(catalog), '--out', str(dest),
                                '--env', 'STREHL_FOLLOW_SMEAR=%s' % arm], capture_output=True, text=True)
            record(dict(cell='D2', arm=arm, rep=i, exit=r.returncode, out=str(dest), stderr=r.stderr[-2000:]))
            if r.returncode == 0:
                results.setdefault(arm, []).append(dest / 'result.json')
            say('- (2) smoothness run %d (%s): exit %d' % (i, arm, r.returncode))
        if results.get('off') and results.get('auto'):
            for a, b in zip(results['off'], results['auto']):
                c = subprocess.run([sys.executable, '-I', str(WT / 'scripts' / 'check-smoothness.py'), 'compare',
                                    str(a), str(b)], capture_output=True, text=True)
                say('  - compare off against auto: exit %d (0 no regression, 1 regression, 2 not comparable)'
                    % c.returncode)
                (OUT / 'D-compare-%s.txt' % b.parent.name).write_text(c.stdout + c.stderr, encoding='utf-8')
        else:
            say('  - not compared: a run failed (see results.jsonl)')

# ---------------------------------------------------------------------------------------------------------- close
after = {k: listing(v) for k, v in STACKS.items()}
say('')
say('- Captures unchanged: %s.' % ({k: before[k] == after[k] for k in STACKS}))
say('- Host at end: `%s`.' % json.dumps(host()))
for c in kept_cache.values():
    shutil.rmtree(c, ignore_errors=True)
for d in saved.values():
    for f in ('master.tiff', 'result.tiff'):
        (d / f).unlink(missing_ok=True)
(OUT / 'report.md').write_text('\n'.join(REPORT) + '\n', encoding='utf-8')
print('report:', OUT / 'report.md')

"""THE QUESTION OF THE LATER RENDERS: time25.py with more arms (a byte copy of candidate 24's program; a new build of its source), the
process's CPU seconds, page faults and bytes read and written, and the processor's performance (% of its base clock) 8 s into the run.
Results in timing-b/. What follows is time25.py's own text.

Candidate 25, stage 4: rule 51 timings, one run at a time, only on the root's written word and under the root's quiet flag, raised
for this lane alone. A copy of candidate 24's time24.py; changed: the arms, the stacks and their maps, and each run has a folder of its own.

    python -B time25.py <batch file> --word

Batch lines:   <cell> <arm: unset|rule|c24 (candidate 24's package, unset)> <pass: first|second|after-off|follow|after-follow> <stack> <cache> <gpu|cpu> [expected master, 8]
A first render and a follow run empty the cache folder before they start. `cache=a<b` copies folder b to a first.
The program, the desktop's settings and the round's limits are those of the proof renders (lane25.py), with STREHL_FOLD_TRACE=1.
Before each run: idle.ps1 must give idle_s >= 300 and wow=0 and 27 GB must be available; else it waits, up to WAIT_S, then the batch ends.
In a run: input younger than 60 s, or a game, marks the run "disturbed"; it finishes, does not count, and is made again at the end,
up to twice. A run stopped under 10 GB is incomplete (rule 54): it is not made again, and a later render over its cache is left out.
Started again with the same batch it goes on with what has no clean line yet. The last line says what is left.
A line of time25.jsonl a run. Wall is the process's own life; the hash is taken after it.
"""
import ctypes, json, pathlib, re, shutil, subprocess, sys, time      # noqa: E401

import psutil

import lane25 as L

S = L.S
EXE, WANT = L.EXE['pkg'], json.loads((S / 'package' / 'c25.json').read_text())['strehl-cli.exe'][:16]      # this candidate's package
C24, WANT24 = L.EXE['c24'], 'e5fea0399c65025f'      # candidate 24's package, for the cost of off
OUT = S / 'timing-b'
COPY, REBUILT = str(S / 'copy24' / 'strehl-cli.exe'), str(S / 'rebuilt24' / 'strehl-cli.exe')
CAPS = {'p1': 'C:/strehl-scratch/impl/rig/caps/javanica/stack-1797937805213-651',
        'dfly': 'D:/StrehlCaptures/stack-1795713444768-14989',
        'typ': 'C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392'}
MAPS = {'p1': 'C:/strehl-scratch/impl/qf-c25/maps/p1.warpmap.txt',
        'dfly': 'C:/strehl-scratch/impl/qf-c25/maps/dfly.warpmap.txt'}
WAIT_S = 5400
SW = {'unset': {}, 'c24': {}, 'copy': {}, 'rebuilt': {}, 'rule': {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative'}}


class LI(ctypes.Structure):
    _fields_ = [('n', ctypes.c_uint), ('t', ctypes.c_uint)]


def idle_now():
    li = LI(8, 0)
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(li))
    return ((ctypes.windll.kernel32.GetTickCount() - li.t) & 0xffffffff) / 1000


def probe():
    line = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:/strehl-scratch/impl/root/idle.ps1'],
                          capture_output=True, text=True).stdout.strip()
    g = lambda k: int(re.search(k + r'=([\d,]+)', line).group(1).replace(',', ''))      # noqa: E731
    return line, g('idle_s'), g('wow')


def trace(log):
    out, inside = [], False
    for x in open(log, encoding='utf-8', errors='replace'):
        x = x.rstrip()
        if x.startswith(('fold trace', 'restore trace')):
            out.append(x)
            inside = x.startswith('fold trace')
        elif inside and x.startswith(' ' * 18):
            out.append(x)
        else:
            inside = False
    return out


def one(cell, arm, case, stack, cache, fold, want=None):
    t0 = time.time()
    while True:
        line, idle, wow = probe()
        free = L.gb()
        if idle >= 300 and not wow and free >= 27 and L.QUIET.exists():
            break
        if time.time() - t0 > WAIT_S or not L.QUIET.exists():
            return 'not started: %s, %.1f GB, flag %s' % (line, free, L.QUIET.exists())
        time.sleep(20)
    src = None
    if '<' in cache:
        cache, src = cache.split('<')
    c = S / 'cache' / cache
    if case in ('first', 'follow') or src:
        shutil.rmtree(c, ignore_errors=True)
    if src:
        shutil.copytree(S / 'cache' / src, c)
    c.mkdir(parents=True, exist_ok=True)
    tag = '%s-%s-%s' % (cell, arm, case)
    out = OUT / tag
    out.mkdir(parents=True, exist_ok=True)
    env = L.base() | L.ENV | dict(STREHL_CACHE_DIR=str(c), STREHL_HIGHLIGHT_REPORT=str(out / 'highlight-report.jsonl'), STREHL_FOLD_TRACE='1') | SW[arm]
    exe = {'c24': C24, 'copy': COPY, 'rebuilt': REBUILT}.get(arm, EXE)
    cmd = [exe, 'stack', CAPS[stack], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(out / 'master.tiff')]
    if case == 'follow':
        cmd = [exe, 'follow', CAPS[stack], '--interval-ms', '200', '--idle-timeout-s', '60']
        env = L.base() | dict(STREHL_CACHE_DIR=str(c))
    if stack in MAPS:
        env['STREHL_WARPMAP'] = MAPS[stack]      # one path for all runs: the path is part of the kept files' keys
    if fold == 'cpu':
        env['STREHL_GPU_FOLD'] = 'off'
    before = L.listing(CAPS[stack])
    window = [p.pid for p in psutil.process_iter(['name']) if p.info['name'] == 'Strehl.exe']
    ws = priv = 0
    low, present, load, why = free, False, [], ''
    last, perf = {}, None
    with open(out / 'render.log', 'w', encoding='utf-8') as f:
        f.write('cmd: %s\nenv: %s\n' % (' '.join(cmd), ' '.join('%s=%s' % k for k in sorted(env.items()) if k[0].startswith('STREHL'))))
        f.flush()
        began, t0 = time.strftime('%Y-%m-%d %H:%M:%S'), time.perf_counter()
        p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
        me = psutil.Process(p.pid)
        psutil.cpu_percent(None)
        n = 0
        while True:
            try:
                p.wait(timeout=0.5)
                break
            except subprocess.TimeoutExpired:
                pass
            n += 1
            try:
                m = me.memory_info()
                ws, priv = max(ws, m.peak_wset), max(priv, m.peak_pagefile)
                if n % 2 == 0:
                    load.append((psutil.cpu_percent(None) * psutil.cpu_count(), me.cpu_percent(None)))
            except psutil.Error:
                pass
            low = min(low, L.gb())
            try:
                t, io = me.cpu_times(), me.io_counters()
                last = dict(user_s=round(t.user, 1), kernel_s=round(t.system, 1), page_faults=me.memory_info().num_page_faults, read_mb=round(io.read_bytes / 1e6), write_mb=round(io.write_bytes / 1e6))
            except psutil.Error:
                pass
            if n == 16:
                perf = subprocess.Popen(['typeperf', '-sc', '2', '-si', '1', r'\Processor Information(_Total)\% Processor Performance'], stdout=subprocess.PIPE, text=True, creationflags=0x4000)
            present = present or idle_now() < 60
            if low < 10:
                p.kill()
                why = 'STOPPED: under 10 GB available'
        wall = time.perf_counter() - t0
    after, _, wow = probe()
    clock = [round(float(x), 1) for x in re.findall(r'","([\d.]+)"', perf.communicate()[0])] if perf else []
    present = present or bool(wow)
    h = L.sha(out / 'master.tiff') if (out / 'master.tiff').exists() and p.returncode == 0 else None
    for x in ('master.tiff', 'result.tiff'):
        (out / x).unlink(missing_ok=True)
    others = sorted(a - b for a, b in load[1:])
    lines = [x.strip()[:300] for x in open(out / 'render.log', encoding='utf-8', errors='replace')
             if re.match(r'(coarse|relative|memory|band|group journal|member|gpu|device)', x, re.I)]
    r = dict(last, clock_pct_of_base=clock, exe=exe, exe_sha=L.sha(exe)[:16], tag=tag, cell=cell, arm=arm, case=case, stack=stack, fold=fold, start=began, wall_s=round(wall, 2), exit=p.returncode, stopped=why,
             master=h, expected=want, equal=None if want is None else bool(h and h.startswith(want)), peak_ws_gb=round(ws / 2 ** 30, 2),
             peak_private_gb=round(priv / 2 ** 30, 2), free_before_gb=round(free, 1), lowest_free_gb=round(low, 1), probe=line, probe_after=after,
             owner_window_pids=window, disturbed=present, others_cpu_pct_of_a_core=round(others[len(others) // 2]) if others else None,
             render_cpu_pct_of_a_core=round(sum(b for _, b in load[1:]) / max(1, len(load) - 1)), input_unchanged=before == L.listing(CAPS[stack]),
             trace=trace(out / 'render.log'), lines=lines)
    with open(OUT / 'time25.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(r) + '\n')
    L.note('%s %.1f s exit %d %s master %s %s ws %.1f private %.1f low %.1f GB others %s%% | %s%s' % (
        tag, wall, p.returncode, why, (h or '-')[:16], {None: 'no expected value', True: 'EQUAL', False: 'NOT EQUAL'}[r['equal']], r['peak_ws_gb'],
        r['peak_private_gb'], low, r['others_cpu_pct_of_a_core'], line, ' DISTURBED' if present else ''))
    if why:
        return 'incomplete'
    if p.returncode or r['equal'] is False:
        return 'WRONG: exit %d, master %s' % (p.returncode, r['equal'])
    return 'disturbed' if present else 'clean'


def tag_of(j):
    return '-'.join(j[:3])


def clean_before():
    """Runs that need not be made again: clean, or incomplete."""
    f = OUT / 'time25.jsonl'
    rows = [json.loads(x) for x in open(f, encoding='utf-8')] if f.exists() else []
    return {r['tag'] for r in rows if (r['exit'] == 0 and r['equal'] is not False and not r['disturbed']) or r['stopped']}


def batch(jobs, done, run):
    """Every job once, in order; the disturbed ones again at the end, twice at most. Returns (what is left, why it ended early)."""
    todo, broken = [j for j in jobs if tag_of(j) not in done], set()
    for turn in range(3):
        again = []
        for i, j in enumerate(todo):
            cache = j[4].split('<')
            if j[2] == 'first':
                broken.discard(cache[0])
            elif broken & set(cache):
                again.append(j)
                continue
            why = run(*j)
            if why == 'incomplete':
                broken.add(cache[0])
            elif why == 'disturbed':
                again.append(j)
            elif why != 'clean':
                return [tag_of(x) for x in again + todo[i:]], why
        todo = again
        if not todo:
            break
    return [tag_of(x) for x in todo], ''


if __name__ == '__main__':
    if '--word' not in sys.argv or not L.QUIET.exists():
        raise SystemExit("refused: only on the root's written word and under its quiet flag")
    assert L.sha(EXE).startswith(WANT) and L.sha(C24).startswith(WANT24), 'not the builds under test'
    jobs = [x.split('#')[0].split() for x in open(sys.argv[1], encoding='utf-8')]
    jobs = [j for j in jobs if j]
    OUT.mkdir(exist_ok=True)
    L.LOCK.mkdir()      # fails if another lane holds it
    (L.LOCK / 'owner.txt').write_text('%s timings pid %d %s\n' % (L.LANE, psutil.Process().pid, time.strftime('%Y-%m-%d %H:%M:%S')))
    try:
        left, why = batch(jobs, clean_before(), one)
        L.note('timing batch %s ends%s; left: %s' % (sys.argv[1], ' early: ' + why if why else '', left or 'nothing'))
        sys.exit(1 if left else 0)
    finally:
        (L.LOCK / 'owner.txt').unlink(missing_ok=True)
        L.LOCK.rmdir()

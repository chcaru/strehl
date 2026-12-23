"""Candidate 24, stage 4: rule 51 timings, one run at a time, on the root's written word of 2026-12-22 (evening) and under the
root's quiet flag, which is up for this lane alone.

    python -B time24.py <batch file> --word

Batch lines:   <cell> <arm: unset|specks|hot|both|c23 (candidate 23, unset)> <pass: first|second|after-off|follow|after-follow> <stack> <cache> <gpu|cpu> [expected master, 8]
A first render and a follow run empty the cache folder before they start. `cache=a<b` copies folder b to a first.
The program, the desktop's settings and the round's limits are those of the proof renders (lane24.py), with STREHL_FOLD_TRACE=1.
Before each run: idle.ps1 must give idle_s >= 300 and wow=0 (else it waits up to 10 minutes, then the batch ends).
In a run: input younger than 60 s marks the run "owner present"; it finishes and the batch ends (rule 54).
A line of time24.jsonl a run. Wall is the process's own life; the hash is taken after it.
"""
import ctypes, json, pathlib, re, shutil, subprocess, sys, time      # noqa: E401

import psutil

import lane24 as L

S = L.S
EXE, WANT = L.EXE['mine'], 'b6617acffa680d5a'
C23, WANT23 = L.EXE['c23'], '54092a1e55f27006'      # candidate 23's package, for the cost of off
OUT = S / 'timing'
CAPS = {'p2': 'C:/strehl-scratch/impl/rig/caps/javanica/stack-1797942814101-651',
        'typ': 'C:/strehl-scratch/impl/rig/caps/night11/product/stack-1797591159745-115392'}
SW = {'unset': {}, 'c23': {}, 'specks': {'STREHL_SITE_HITS': 'reject'}, 'hot': {'STREHL_HOT_SITES': 'stack'},
      'both': {'STREHL_HOT_SITES': 'stack', 'STREHL_SITE_HITS': 'reject'}}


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
        if time.time() - t0 > 600 or not L.QUIET.exists():
            return 'not started: %s, %.1f GB, flag %s' % (line, free, L.QUIET.exists())
        time.sleep(5)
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
    exe = C23 if arm == 'c23' else EXE
    cmd = [exe, 'stack', CAPS[stack], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(out / 'master.tiff')]
    if case == 'follow':
        cmd = [exe, 'follow', CAPS[stack], '--interval-ms', '200', '--idle-timeout-s', '60']
        env = L.base() | dict(STREHL_CACHE_DIR=str(c))
    if fold == 'cpu':
        env['STREHL_GPU_FOLD'] = 'off'
    before = L.listing(CAPS[stack])
    window = [p.pid for p in psutil.process_iter(['name']) if p.info['name'] == 'Strehl.exe']
    ws = priv = 0
    low, present, load, why = free, False, [], ''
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
            present = present or idle_now() < 60
            if low < 10:
                p.kill()
                why = 'STOPPED: under 10 GB available'
        wall = time.perf_counter() - t0
    h = L.sha(out / 'master.tiff') if (out / 'master.tiff').exists() and p.returncode == 0 else None
    for x in ('master.tiff', 'result.tiff'):
        (out / x).unlink(missing_ok=True)
    others = sorted(a - b for a, b in load[1:])
    lines = [x.strip()[:300] for x in open(out / 'render.log', encoding='utf-8', errors='replace')
             if re.match(r'(hot|site hits|group journal|member|gpu|device)', x, re.I)]
    r = dict(tag=tag, cell=cell, arm=arm, case=case, stack=stack, fold=fold, start=began, wall_s=round(wall, 2), exit=p.returncode, stopped=why,
             master=h, expected=want, equal=None if want is None else bool(h and h.startswith(want)), peak_ws_gb=round(ws / 2 ** 30, 2),
             peak_private_gb=round(priv / 2 ** 30, 2), free_before_gb=round(free, 1), lowest_free_gb=round(low, 1), probe=line,
             owner_window_pids=window, owner_present=present, others_cpu_pct_of_a_core=round(others[len(others) // 2]) if others else None,
             render_cpu_pct_of_a_core=round(sum(b for _, b in load[1:]) / max(1, len(load) - 1)), input_unchanged=before == L.listing(CAPS[stack]),
             trace=trace(out / 'render.log'), lines=lines)
    with open(OUT / 'time24.jsonl', 'a', encoding='utf-8') as f:
        f.write(json.dumps(r) + '\n')
    L.note('%s %.1f s exit %d %s master %s %s ws %.1f private %.1f low %.1f GB others %s%% | %s%s' % (
        tag, wall, p.returncode, why, (h or '-')[:16], {None: 'no expected value', True: 'EQUAL', False: 'NOT EQUAL'}[r['equal']], r['peak_ws_gb'],
        r['peak_private_gb'], low, r['others_cpu_pct_of_a_core'], line, ' OWNER PRESENT' if present else ''))
    if present:
        return 'the owner is back'
    if p.returncode or r['equal'] is False:
        return 'exit %d, master %s' % (p.returncode, r['equal'])


if __name__ == '__main__':
    if '--word' not in sys.argv or not L.QUIET.exists():
        raise SystemExit("refused: only on the root's written word and under its quiet flag")
    assert L.sha(EXE).startswith(WANT) and L.sha(C23).startswith(WANT23), 'not the builds under test'
    jobs = [x.split('#')[0].split() for x in open(sys.argv[1], encoding='utf-8')]
    jobs = [j for j in jobs if j]
    OUT.mkdir(exist_ok=True)
    L.LOCK.mkdir()      # fails if another lane holds it
    (L.LOCK / 'owner.txt').write_text('%s timings pid %d %s\n' % (L.LANE, psutil.Process().pid, time.strftime('%Y-%m-%d %H:%M:%S')))
    try:
        for i, j in enumerate(jobs):
            why = one(*j)
            if why:
                L.note('timing batch ends at %s: %s; not run: %s' % ('-'.join(j[:3]), why, [' '.join(x[:3]) for x in jobs[i + 1:]]))
                sys.exit(1)
        L.note('timing batch done ' + sys.argv[1])
    finally:
        (L.LOCK / 'owner.txt').unlink(missing_ok=True)
        L.LOCK.rmdir()

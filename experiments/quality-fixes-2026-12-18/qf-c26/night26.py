"""Candidate 26, the quiet slot (rule 51): candidate 24's package against candidate 26's, switches off. Only on the root's written word
and under its quiet flag.

    python -B night26.py --word [settle later export cpu]      parts, in this order when none is named
    python -B night26.py plan                                  prints the cells and an estimate; runs nothing

settle   later renders of candidate 26 on the dragonfly, sampled, until the driver's compiler is quiet (under 5 thousand million cycles);
         eight at most. If it is not quiet then, `later` still runs and the record says so.
later    later device renders: three stacks, both programs, three runs, shuffled.
export   develop to HDR and Web without a plate, both programs, three runs, and candidate 26 with a plate, three runs; shuffled.
cpu      the dragonfly on the CPU fold: 24, off, off, 24.
Before EVERY cell: the flag is up, idle_s >= 300, wow=0, 27 GB available (14 for an export). If the owner is back (input younger than 60 s,
or the game), the running cell is ended at once by its own process id, and the script stops. The flag gone: the script stops after the
cell. Started again it goes on with the cells that have no clean row. One lock for the whole slot, given back at the end.
Readings fixed before: cpu, means within 1 % = closed; off slower by over 1 % in both halves = a real cost; else drift, two more pairs.
"""
import collections, json, pathlib, random, re, shutil, subprocess, sys, time      # noqa: E401
import psutil
import lane26 as L, sample, time26 as T      # noqa: E401

S = L.S
OUT = pathlib.Path('G:/strehl-work/qf-c26/night')
ROWS = S / 'night.jsonl'
PLATE = pathlib.Path('G:/strehl-work/qf-c26/plate/runs-a/strehl-1797767951276-29528-0')      # the green-gold scarab, a scratch copy
PLAIN = 'C:/strehl-scratch/impl/qf-plates/recipes/green-gold-scarab.orig.json'
PRESETS = 'C:/strehl-scratch/impl/qf-clidevelop/settings-copy/export-presets.json'
WANT = {'typ': 'cc01f466', 'dfly': '75458842', 'p1': 'd8cc0d6c'}
EXE = {'c24': T.C24, 'c26': T.EXE}


def shuffled(cells, seed):
    random.Random(seed).shuffle(cells)
    return cells


LATER = shuffled([('later', s, a, k) for s in ('typ', 'dfly', 'p1') for a in ('c24', 'c26') for k in (1, 2, 3)], 26122301)
EXPORT = shuffled([('export', p, a, k) for p in ('HDR', 'Web') for a in ('c24', 'c26', 'c26-plate') for k in (1, 2, 3)], 26122302)
CPU = [('cpu', 'dfly', a, k) for k, a in ((1, 'c24'), (1, 'c26'), (2, 'c26'), (2, 'c24'))]
SETTLE = [('settle', 'dfly', 'c26', k) for k in range(1, 9)]
PARTS = dict(settle=SETTLE, later=LATER, export=EXPORT, cpu=CPU)
SECONDS = dict(settle=32, later=31, export=48, cpu=975)      # a cell with its probes; settle and export guessed from single runs


class Stop(Exception):
    pass


def ready(need):
    line, idle, wow = T.probe()
    if not L.QUIET.exists():
        raise Stop('the quiet flag is down')
    if idle < 300 or wow:
        raise Stop('the owner is at the PC: idle %d s, game %d' % (idle, wow))
    t0 = time.time()
    while L.gb() < need:
        if time.time() - t0 > 300:
            raise Stop('%.1f GB available, %d needed' % (L.gb(), need))
        time.sleep(5)
    return line


def command(part, what, arm, out):
    exe = EXE[arm[:3]]
    if part == 'export':
        cmd = [exe, 'develop', PLATE / 'master.tiff', '--recipe']
        cmd += [PLATE / 'result.strehl-edits.json', '--side-files'] if arm == 'c26-plate' else [PLAIN, '--without-side-files']
        cmd += ['--export-presets', PRESETS, '--preset', what, '--artist', 'x', '--copyright', 'x', '--date-time', '2026-01-01T00:00:00',
                '--out', out / 'out.avif']
        return [str(c) for c in cmd], L.base(), out / 'out.avif', 14
    a = 'c24' if arm == 'c24' else 'unset'
    cache = S / 'cache' / ('t-%s-%s' % (what, a))
    if part == 'cpu':      # a copy of the device renders' kept folder, as in candidate 25's CPU runs; made once
        cpu = S / 'cache' / ('t-%scpu-%s' % (what, a))
        if not cpu.exists():
            shutil.copytree(cache, cpu)
        cache = cpu
    if not any(cache.glob('*')):
        raise Stop('no kept folder %s: the untimed first render is missing' % cache)
    env = L.base() | L.ENV | dict(STREHL_CACHE_DIR=str(cache), STREHL_HIGHLIGHT_REPORT=str(out / 'highlight-report.jsonl'))
    if what in T.MAPS:
        env['STREHL_WARPMAP'] = T.MAPS[what]
    if part == 'cpu':
        env['STREHL_GPU_FOLD'] = 'off'
    return [exe, 'stack', T.CAPS[what], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(out / 'master.tiff')], env, out / 'master.tiff', 27


def cell(part, what, arm, k):
    tag = '-'.join(map(str, (part, what, arm, k)))
    out = OUT / tag
    out.mkdir(parents=True, exist_ok=True)
    cmd, env, made, need = command(part, what, arm, out)
    line = ready(need)
    made.unlink(missing_ok=True)
    before = L.listing(T.CAPS[what]) if part != 'export' else None
    ws = priv = n = 0
    low, load, why, last, clocks, cycles = L.gb(), [], '', {}, None, collections.Counter()
    with open(out / 'render.log', 'w', encoding='utf-8') as f:
        f.write('cmd: %s\nenv: %s\n' % (' '.join(cmd), ' '.join('%s=%s' % x for x in sorted(env.items()) if x[0].startswith('STREHL'))))
        f.flush()
        began, t0 = time.strftime('%Y-%m-%d %H:%M:%S'), time.perf_counter()
        p = subprocess.Popen(cmd, env=env, stdout=f, stderr=subprocess.STDOUT, creationflags=0x4000)
        me = psutil.Process(p.pid)
        psutil.cpu_percent(None)
        while True:
            if part == 'settle' and p.poll() is None:      # sampled, so its time does not count
                try:
                    mods = sample.modules(p.pid)
                except Exception:
                    mods = []
                end = time.time() + 1
                h, _ = sample.run(p.pid, '', .01, lambda: time.time() > end or p.poll() is not None)
                for x, c in h.items():
                    cycles[next((m[2].replace('/', '\\').split('\\')[-1].lower() for m in mods if m[0] <= x < m[1]), '?')] += c / 1e9
            try:
                p.wait(timeout=0.01 if part == 'settle' else 0.5)
                break
            except subprocess.TimeoutExpired:
                pass
            n += 1
            try:
                m, t, io = me.memory_info(), me.cpu_times(), me.io_counters()
                ws, priv = max(ws, m.peak_wset), max(priv, m.peak_pagefile)
                last = dict(user_s=round(t.user, 1), kernel_s=round(t.system, 1), page_faults=m.num_page_faults,
                            read_mb=round(io.read_bytes / 1e6), write_mb=round(io.write_bytes / 1e6))
                if n % 2 == 0:
                    load.append((psutil.cpu_percent(None) * psutil.cpu_count(), me.cpu_percent(None)))
            except psutil.Error:
                pass
            low = min(low, L.gb())
            if n == 16 and part != 'settle':
                clocks = subprocess.Popen(['typeperf', '-sc', '2', '-si', '1', r'\Processor Information(_Total)\% Processor Performance'],
                                          stdout=subprocess.PIPE, text=True, creationflags=0x4000)
            if low < 10:
                why = 'STOPPED: under 10 GB available'
            if T.idle_now() < 60:
                why = 'STOPPED: the owner is back'
            if why:
                p.kill()
                p.wait()
                break
        wall = time.perf_counter() - t0
    clock = [round(float(x), 1) for x in re.findall(r'","([\d.]+)"', clocks.communicate()[0])] if clocks else []
    after, idle, wow = T.probe()
    if not why and (idle < 60 or wow):
        why = 'DISTURBED: the owner is back'
    h = L.sha(made) if made.exists() and p.returncode == 0 else None
    size = made.stat().st_size if h else None
    for x in ('master.tiff', 'result.tiff', 'out.avif'):
        (out / x).unlink(missing_ok=True)
    others = sorted(a - b for a, b in load[1:])
    good = WANT.get(what) if part != 'export' else None
    r = dict(tag=tag, part=part, what=what, arm=arm, run=k, exe_sha=L.sha(cmd[0])[:16], start=began, wall_s=round(wall, 2), exit=p.returncode,
             stopped=why, sha=h, bytes=size, equal=None if good is None else bool(h and h.startswith(good)), peak_ws_gb=round(ws / 2 ** 30, 2),
             peak_private_gb=round(priv / 2 ** 30, 2), lowest_free_gb=round(low, 1), clock_pct_of_base=clock, probe=line, probe_after=after,
             others_cpu_pct_of_a_core=round(others[len(others) // 2]) if others else None,
             compiler_gcycles=round(cycles['nvgpucomp64.dll'], 1) if part == 'settle' else None,
             own_gcycles=round(cycles['strehl-cli.exe'], 1) if part == 'settle' else None,
             input_unchanged=None if before is None else before == L.listing(T.CAPS[what]), trace=T.trace(out / 'render.log'), **last)
    with open(ROWS, 'a', encoding='utf-8') as f:
        f.write(json.dumps(r) + '\n')
    L.note('%s %.1f s exit %s %s sha %s %s ws %.1f private %.1f low %.1f%s' % (
        tag, wall, p.returncode, why, (h or '-')[:16], {None: '', True: 'EQUAL', False: 'NOT EQUAL'}[r['equal']], r['peak_ws_gb'], r['peak_private_gb'], low,
        ' compiler %.1f own %.1f' % (r['compiler_gcycles'], r['own_gcycles']) if part == 'settle' else ''))
    if why:
        raise Stop(why)
    if p.returncode or r['equal'] is False:
        raise Stop('WRONG RESULT in ' + tag)
    return r


def rows():
    return [json.loads(x) for x in open(ROWS, encoding='utf-8')] if ROWS.exists() else []


def main():
    names = [x for x in sys.argv[1:] if x in PARTS] or list(PARTS)
    if 'plan' in sys.argv:
        for x in names:
            print(x, len(PARTS[x]), 'cells, about %.0f min' % (len(PARTS[x]) * SECONDS[x] / 60), [' '.join(map(str, c[1:])) for c in PARTS[x]])
        return 0
    if '--word' not in sys.argv or not L.QUIET.exists():
        raise SystemExit("refused: only on the root's written word and under its quiet flag")
    assert L.sha(T.EXE).startswith(T.WANT) and L.sha(T.C24).startswith(T.WANT24), 'not the programs under test'
    L.LOCK.mkdir()      # fails if another lane holds it
    (L.LOCK / 'owner.txt').write_text('%s night pid %d %s\n' % (L.LANE, psutil.Process().pid, time.strftime('%Y-%m-%d %H:%M:%S')))
    why = 'complete'
    try:
        for name in names:
            for c in PARTS[name]:
                done = {r['tag'] for r in rows() if r['exit'] == 0 and not r['stopped'] and r['equal'] is not False}
                quiet = [r for r in rows() if r['part'] == 'settle' and not r['stopped'] and r['compiler_gcycles'] < 5 and r['own_gcycles'] > 100]
                if '-'.join(map(str, c)) in done or (name == 'settle' and quiet):
                    continue
                cell(*c)
    except Stop as e:
        why = str(e)
    finally:
        (L.LOCK / 'owner.txt').unlink(missing_ok=True)
        L.LOCK.rmdir()
    L.note('night ends: ' + why)
    return 0 if why == 'complete' else 3


if __name__ == '__main__':
    sys.exit(main())

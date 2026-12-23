"""Candidate 24, rule 51: engine timings, only on the root's word and under the root's quiet.flag.

    python -B timing24.py PART --out DIR [--repeats N] --flag-is-mine
    python -B timing24.py PART --list            (prints the runs in order, starts nothing)
    python -B timing24.py --summary DIR [DIR ..]  (tables from the finished parts)

One program (candidate 24's package CLI) with four settings: U unset, S STREHL_SITE_HITS=reject, H STREHL_HOT_SITES=stack,
B both; and X = candidate 23's package CLI, unset. Every timed render is a whole `strehl stack` as the desktop runs it
(both render passes), STREHL_FOLD_TRACE=1. Chains, each on a fresh cache, so every reviewer's case is met:

    A  <arm>: first render, then second render of the same arm on that cache
    O  <arm>: a render with the switches unset (it counts as a U first), then the arm: "after an off render"
    F  <arm>: `strehl follow` on the whole capture (timed, not a render), then the arm: "after follow"

PART:
    typ-gpu, heavy-gpu   chains A (X U S H B), O (S H B), F (U S H B); the product's own limits
    typ-cpu, pin-cpu     the same with STREHL_GPU_FOLD=off and the LEAN limits of candidates 21 and 22 on every arm
                         (read-ahead 512 MiB, 3 decoders, 1 pyramid worker): the product's limits do not fit this PC
    typ-cpu-a, pin-cpu-a chain A only
    arw-gpu              chain A (U S H) on the plain single-shot stack: the switches must cost nothing there
Stacks: typ = night 11's close-up (62 planes); heavy = the jewel beetle's pass 1 (107 planes, 627,712 candidate sites);
pin = the green-gold scarab of 15 Nov (135 planes), because the CPU fold cannot hold the beetle in this machine's memory.

The order of the arms is turned round in every second repeat. A line of timing.jsonl a run: wall, exit, master hash,
fold trace, peak working set and private bytes, lowest available memory, host load each second.
Stops at once, and marks the part incomplete (rules 54 and 55), on keyboard or mouse input, Wow.exe, the quiet flag
gone, or available memory under the line (10 GB; C21_TIMING_LINE_GB=5 for the typical stack at the product's limits, only
on the root's word). A run cut short is thrown away.
The helpers are candidate 22's (timing22.py): environment, quiet check, fold-trace lines.
"""
import argparse, json, pathlib, shutil, statistics, subprocess, sys, time      # noqa: E401

import psutil

HERE = pathlib.Path(__file__).resolve().parent
for d in (HERE.parent / 'c22', pathlib.Path('C:/strehl-scratch/impl/wt/qf-c24/experiments/quality-fixes-2026-12-18/integration/c22')):
    if (d / 'timing22.py').exists():
        sys.path.insert(0, str(d))
        break
import timing22 as T      # noqa: E402

C24 = r'C:\strehl-scratch\impl\qf-c24\package\c24\strehl-cli.exe'
C23 = r'C:\strehl-scratch\impl\integration\c23\package\strehl-cli.exe'
STACKS = {'typ': T.PRODUCT, 'heavy': r'C:\strehl-scratch\impl\rig\caps\javanica\stack-1797937805213-651', 'pin': T.GGS, 'arw': T.ARW}
ARMS = {'X': (C23, {}), 'U': (C24, {}), 'S': (C24, {'STREHL_SITE_HITS': 'reject'}), 'H': (C24, {'STREHL_HOT_SITES': 'stack'}),
        'B': (C24, {'STREHL_SITE_HITS': 'reject', 'STREHL_HOT_SITES': 'stack'})}
LEAN = {'STREHL_READ_AHEAD_MB': '512', 'STREHL_DECODE_THREADS': '3', 'STREHL_PYRAMID_WORKERS': '1'}
FULL = [('A', a) for a in 'XUSHB'] + [('O', a) for a in 'SHB'] + [('F', a) for a in 'USHB']
PARTS = {'typ-gpu': FULL, 'heavy-gpu': FULL, 'typ-cpu': FULL, 'pin-cpu': FULL, 'typ-cpu-a': [c for c in FULL if c[0] == 'A'],
         'pin-cpu-a': [c for c in FULL if c[0] == 'A'], 'arw-gpu': [('A', a) for a in 'USH']}


def steps(chain, arm):
    """(arm, case) of each run of a chain, in order."""
    return {'A': [(arm, 'first'), (arm, 'second')], 'O': [('U', 'first'), (arm, 'after-off')],
            'F': [('U', 'follow'), (arm, 'after-follow')]}[chain]


def one(root, part, arm, case, tag, cache, baseline):
    stack, fold = part.split('-')[:2]
    exe, changes = ARMS[arm]
    changes = dict(changes, **(LEAN if fold == 'cpu' else {}), **(T.PLAIN if stack == 'arw' else {}))
    T.check_quiet(baseline, True)
    out = root / 'out' / tag
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    (root / 'local').mkdir(exist_ok=True)
    master = out / 'master.tiff'
    cmd = [exe, 'follow', STACKS[stack], '--interval-ms', '200', '--idle-timeout-s', '60'] if case == 'follow' else [
        exe, 'stack', STACKS[stack], '--merge', 'pyramid', '--srgb', '--out', str(out / 'result.tiff'), '--linear-master', str(master)]
    env = T.env_for(cache, out, fold, changes)
    if case == 'follow':      # as the desktop starts it: no setting but the cache
        env = {k: v for k, v in env.items() if not k.startswith('STREHL_') or k == 'STREHL_CACHE_DIR'}
    load, ws, priv, low = [], 0, 0, 1e9
    with open(out / 'log.txt', 'w', encoding='utf-8', errors='replace') as log:
        t0 = time.time()
        p = subprocess.Popen(cmd, env=env, stdout=log, stderr=subprocess.STDOUT, creationflags=0x4000)
        me = psutil.Process(p.pid)
        psutil.cpu_percent(None)
        while p.poll() is None:
            time.sleep(1.0)
            try:
                T.check_quiet(baseline, True)
            except T.Stop:
                p.kill()
                p.wait()
                raise
            mine = float('nan')
            try:
                m = me.memory_info()
                ws, priv, mine = max(ws, m.peak_wset), max(priv, m.peak_pagefile), me.cpu_percent(None)
            except psutil.Error:
                pass
            low = min(low, psutil.virtual_memory().available / 2 ** 30)
            load.append([round(psutil.cpu_percent(None) * psutil.cpu_count()), mine])
        wall = time.time() - t0
    rec = dict(tag=tag, part=part, stack=stack, fold=fold, arm=arm, case=case, exe=exe, changes=changes, exit=p.returncode,
               wall_s=round(wall, 2), master_sha256=T.sha(master) if master.exists() else None, fold_trace=T.trace_lines(out / 'log.txt'),
               peak_ws_gb=round(ws / 2 ** 30, 2), peak_private_gb=round(priv / 2 ** 30, 2), lowest_available_gb=round(low, 1), load=load)
    for f in ('master.tiff', 'result.tiff'):
        (out / f).unlink(missing_ok=True)
    return rec


def summary(dirs):
    for d in map(pathlib.Path, dirs):
        s = json.loads((d / 'summary.json').read_text())
        print('== %s complete %s %s' % (s['part'], s['complete'], s.get('stopped', '')))
        rows = {}
        for r in map(json.loads, (d / 'timing.jsonl').read_text(encoding='utf-8').splitlines()):
            if 'tag' in r:
                rows.setdefault((r['case'], r['arm']), []).append(r)
        for (case, arm), rs in sorted(rows.items(), key=lambda x: (x[0][0], 'XUSHB'.index(x[0][1]))):
            w = [r['wall_s'] for r in rs]
            o = [statistics.median(m - k for m, k in r['load'] if k == k) for r in rs if any(k == k for _, k in r['load'])]
            print('  %-12s %s n=%d wall %.1f s (%.1f..%.1f) ws %.1f private %.1f GB low %.1f GB others %s%% exits %s masters %s' % (
                case, arm, len(rs), statistics.median(w), min(w), max(w), max(r['peak_ws_gb'] for r in rs), max(r['peak_private_gb'] for r in rs),
                min(r['lowest_available_gb'] for r in rs), round(max(o)) if o else '-', sorted({r['exit'] for r in rs}),
                sorted({(r['master_sha256'] or '-')[:8] for r in rs})))


def main():
    if sys.argv[1:2] == ['--summary']:
        return summary(sys.argv[2:])
    ap = argparse.ArgumentParser()
    ap.add_argument('part', choices=PARTS)
    ap.add_argument('--out')
    ap.add_argument('--repeats', type=int, default=1)
    ap.add_argument('--list', action='store_true')
    ap.add_argument('--flag-is-mine', action='store_true')
    a = ap.parse_args()
    runs = []
    for n in range(a.repeats):
        for chain, arm in (PARTS[a.part] if n % 2 == 0 else PARTS[a.part][::-1]):
            runs += [(n, chain, arm, i, *s) for i, s in enumerate(steps(chain, arm))]
    if a.list:
        for r in runs:
            print('repeat %d chain %s%s run %d: arm %s, %s' % r)
        print('%d renders, %d follow runs' % (sum(r[5] != 'follow' for r in runs), sum(r[5] == 'follow' for r in runs)))
        return 0
    if not a.flag_is_mine or not T.QUIET.exists() or not a.out:
        raise SystemExit("refused: rule 51 timings run only under the root's quiet.flag, with --out and --flag-is-mine")
    root = pathlib.Path(a.out)
    root.mkdir(parents=True)
    info = dict(part=a.part, repeats=a.repeats, complete=False, start=time.strftime('%Y-%m-%d %H:%M:%S'),
                exes={e: T.sha(e) for e in {v[0] for v in ARMS.values()}}, line_gb=T.LINE_GB, cpus=psutil.cpu_count())
    (root / 'summary.json').write_text(json.dumps(info, indent=1))
    T.take_lock()
    baseline = T.last_input()
    try:
        with open(root / 'timing.jsonl', 'a', encoding='utf-8') as jl:
            for n, chain, arm, i, who, case in runs:
                cache = root / 'cache'
                if i == 0:
                    shutil.rmtree(cache, ignore_errors=True)
                    cache.mkdir()
                rec = one(root, a.part, who, case, '%d-%s%s-%d-%s-%s' % (n, chain, arm, i, who, case), cache, baseline)
                jl.write(json.dumps(rec) + '\n')
                jl.flush()
                print('%s %s: %.1f s exit %d low %.1f GB' % (rec['tag'], a.part, rec['wall_s'], rec['exit'], rec['lowest_available_gb']), flush=True)
                if rec['exit'] != 0:
                    raise T.Stop('exit %d of %s' % (rec['exit'], rec['tag']))
        info['complete'] = True
    except T.Stop as e:
        info['stopped'] = '%s at %s' % (e, time.strftime('%Y-%m-%d %H:%M:%S'))
        print('stopped (incomplete):', e, flush=True)
    finally:
        T.release_lock()
        shutil.rmtree(root / 'cache', ignore_errors=True)
        info['end'] = time.strftime('%Y-%m-%d %H:%M:%S')
        (root / 'summary.json').write_text(json.dumps(info, indent=1))


if __name__ == '__main__':
    sys.exit(main())

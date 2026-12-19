"""Candidate 20, step 2: a table from each timing part's timing.jsonl (timed renders only, warm-ups left out).

    python -I summarise20.py <step2 folder> [part ...]

Per (part, stack, fold, arm): n, wall median (min..max), the masters seen, peak working set and peak private
(max over renders), lowest available memory, and the host load: the median over each render's samples of the
other processes' CPU (machine CPU minus the render's), in per cent of one core, worst render shown.
"""
import json
import pathlib
import statistics
import sys

root = pathlib.Path(sys.argv[1])
parts = sys.argv[2:] or sorted(p.name for p in root.iterdir() if (p / 'timing.jsonl').exists())
for part in parts:
    f = root / part / 'timing.jsonl'
    if not f.exists():
        continue
    s = json.loads((root / part / 'summary.json').read_text())
    rows = {}
    for line in f.read_text(encoding='utf-8').splitlines():
        r = json.loads(line)
        if 'tag' not in r or r.get('warm_up') or r.get('exit') != 0:
            continue
        rows.setdefault((r['stack'], r['fold'], r['arm']), []).append(r)
    print('== %s (cache %s, complete %s%s)' % (part, 'cold' if s.get('cold') else 'warm', s.get('complete'),
                                               ', ' + s['stopped'] if s.get('stopped') else ''))
    for (stack, fold, arm), rs in sorted(rows.items()):
        walls = [r['wall_s'] for r in rs]
        others = []
        for r in rs:
            o = [x['machine_cpu_pct'] - x['render_cpu_pct'] for x in r.get('load', [])
                 if isinstance(x.get('render_cpu_pct'), (int, float)) and x['render_cpu_pct'] == x['render_cpu_pct']]
            if o:
                others.append(statistics.median(o))
        print('  %-18s %-3s %s n=%d wall %.1f s (%.1f..%.1f) ws %.2f priv %.2f GB low %.1f GB others %s masters %s' % (
            stack, fold, arm, len(rs), statistics.median(walls), min(walls), max(walls),
            max(r['peak_ws_gb'] for r in rs), max(r['peak_private_gb'] for r in rs),
            min(r['lowest_available_gb'] for r in rs),
            ('%.0f%% (worst %.0f%%)' % (statistics.median(others), max(others))) if others else '-',
            sorted({(r['master_sha256'] or '-')[:8] for r in rs})))

"""Lane relief, round 2: tables from the smoothness cells (round 1's smoothsum.py, with the worst run shown).

Per arm and phase, medians over the arm's runs of: frame time (begin to GPU done) p50 / p95 / p99, the run's
worst frame, input latency p95 / max, and the longest interval between frames (where a blocked or starved UI
thread shows); then the worst frame and the longest interval of all the arm's runs, and every run's longest
interval.

  python smoothsum2.py DIR...
"""
import json
import statistics as st
import sys
from pathlib import Path

for root in map(Path, sys.argv[1:]):
    runs = sorted(p for p in root.iterdir() if (p / 'result.json').exists())
    table = {}
    for run in runs:
        arm = run.name.split('-', 1)[1]
        r = json.loads((run / 'result.json').read_text())
        for p in r['summary']['phases']:
            ft, la, iv = p['frame_time'], p['latency'], p.get('interval') or {}
            table.setdefault((p['name'], arm), []).append(
                (ft['p50_ms'], ft['p95_ms'], ft['p99_ms'], ft['max_ms'], la.get('p95_ms'), la.get('max_ms'),
                 iv.get('max_ms'), p['valid']))
    print(f'== {root.name}: phase arm n | frame p50 / p95 / p99 | worst frame median / of all | latency p95 / '
          f'max | longest interval median / of all | every run')
    for (phase, arm), rows in sorted(table.items()):
        def med(i):
            vals = [x[i] for x in rows if x[i] is not None]
            return st.median(vals) if vals else float('nan')
        ivs = [x[6] for x in rows if x[6] is not None]
        print(f"{phase:6s} {arm:5s} {len(rows)} | {med(0):.2f} / {med(1):.2f} / {med(2):.2f} | "
              f"{med(3):.2f} / {max(x[3] for x in rows):.2f} | {med(4):.1f} / {med(5):.1f} | "
              f"{med(6):.1f} / {max(ivs) if ivs else float('nan'):.1f} | {[round(v, 1) for v in ivs]} "
              f"valid={all(x[7] for x in rows)}")

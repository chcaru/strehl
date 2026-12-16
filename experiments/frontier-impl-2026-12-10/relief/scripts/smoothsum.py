"""Lane relief: tables from the smoothness cells. Per run and phase: frame time (begin to GPU done) p50 / p95 /
p99 / max, input latency p95 / max, interval max (the longest wait between frames, where a blocked UI thread
shows), frames over 16.7 ms. Then per arm the median over its runs.

  python smoothsum.py DIR...
"""
import json
import statistics as st
import sys
from pathlib import Path

for root in map(Path, sys.argv[1:]):
    runs = sorted(p for p in root.iterdir() if (p / 'result.json').exists())
    table = {}
    print(f'== {root.name}')
    for run in runs:
        arm = run.name.split('-', 1)[1]
        r = json.loads((run / 'result.json').read_text())
        for p in r['summary']['phases']:
            ft, la, iv = p['frame_time'], p['latency'], p.get('interval') or {}
            row = (ft['p50_ms'], ft['p95_ms'], ft['p99_ms'], ft['max_ms'], la.get('p95_ms'), la.get('max_ms'),
                   iv.get('max_ms'), ft['over_16_7ms'] + 0)
            table.setdefault((arm, p['name']), []).append(row)
            print(f"{run.name:8s} {p['name']:6s} valid={p['valid']} frame p50 {row[0]:.2f} p95 {row[1]:.2f} "
                  f"p99 {row[2]:.2f} max {row[3]:.2f} | latency p95 {row[4]} max {row[5]} | interval max "
                  f"{row[6]} | frames>16.7 {row[7]}")
    print('-- medians over runs')
    for (arm, phase), rows in sorted(table.items(), key=lambda k: (k[0][1], k[0][0])):
        med = [st.median([x[i] for x in rows if x[i] is not None] or [float("nan")]) for i in range(8)]
        worst = max(x[3] for x in rows)
        print(f'{phase:6s} {arm:3s} n={len(rows)} frame p50 {med[0]:.2f} p95 {med[1]:.2f} p99 {med[2]:.2f} '
              f'max(median) {med[3]:.2f} worst {worst:.2f} | latency p95 {med[4]:.2f} max {med[5]:.2f} | '
              f'interval max {med[6]:.2f}')

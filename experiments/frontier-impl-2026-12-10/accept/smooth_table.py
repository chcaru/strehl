"""Part B smoothness: one row per traced run and phase (p95 ms; update stage p50/p95; frames over 16.7 ms).

    python -I smooth_table.py <smooth dir>
"""
import json
import pathlib
import statistics
import sys
from collections import defaultdict

root = pathlib.Path(sys.argv[1])
agg = defaultdict(list)
print('| Run | Phase | latency p95 | frame p95 | interval p95 | update p50 / p95 | frames > 16.7 ms | valid |')
print('| --- | --- | --- | --- | --- | --- | --- | --- |')
for d in sorted(p for p in root.iterdir() if (p / 'result.json').exists()):
    s = json.loads((d / 'result.json').read_text())['summary']
    arm = d.name.split('-')[-1]
    fixture = d.name.split('-')[0]
    for ph in s['phases']:
        u = ph['stages'].get('update', {})
        row = (ph['latency'].get('p95_ms'), ph['frame_time'].get('p95_ms'), ph['interval'].get('p95_ms'),
               u.get('p50_ms'), u.get('p95_ms'), ph['frame_time'].get('over_16_7ms'))
        agg[(fixture, ph['name'], arm)].append(row)
        f = lambda v: '-' if v is None else '%.2f' % v
        print('| %s | %s | %s | %s | %s | %s / %s | %s | %s |' % (d.name, ph['name'], *[f(v) for v in row[:5]], row[5], ph['valid']))
print()
print('Means by arm (A = before, B = after):')
for key in sorted({(k[0], k[1]) for k in agg}):
    for arm in ('A', 'B'):
        rows = agg.get((key[0], key[1], arm), [])
        if rows:
            m = [statistics.mean([r[i] for r in rows if r[i] is not None] or [float('nan')]) for i in range(5)]
            print('  %-7s %-6s %s: latency %.2f, frame %.2f, interval %.2f, update %.2f / %.2f (n=%d)' % (
                key[0], key[1], arm, *m, len(rows)))

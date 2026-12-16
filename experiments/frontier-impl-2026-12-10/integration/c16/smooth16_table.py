"""Candidate 16, check 7: the median (and range) over the five runs per arm of p95 / p99, per phase and metric,
from smooth16.py's result.json files.   python -I smooth16_table.py <smooth folder>"""
import glob
import json
import statistics
import sys

root = sys.argv[1]
for cell in ('capture', 'develop'):
    data = {}
    for d in sorted(glob.glob(f'{root}/{cell}/[0-9][0-9]-*')):
        arm = d[-1]
        for p in json.load(open(d + '/result.json'))['summary']['phases']:
            for metric in ('frame_time', 'interval', 'latency'):
                m = p.get(metric) or {}
                if m.get('n'):
                    data.setdefault((p['name'], metric), {}).setdefault(arm, []).append((m['p95_ms'], m['p99_ms']))
    print(f'== {cell}')
    for (phase, metric), arms in data.items():
        line = f'{phase:6} {metric:11}'
        for arm in ('B', 'N'):
            v = arms.get(arm, [])
            if not v:
                continue
            p95 = [x[0] for x in v]
            p99 = [x[1] for x in v]
            line += (f' | {arm} {statistics.median(p95):.2f} / {statistics.median(p99):.2f}'
                     f' ({min(p95):.2f}-{max(p95):.2f} / {min(p99):.2f}-{max(p99):.2f}) n={len(v)}')
        print(line)

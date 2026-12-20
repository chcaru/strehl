"""Candidate 21: the smoothness cells' figures (capture, develop): per arm the build, the median p99 of scrub latency,
zoom frame time and pan latency over the arm's runs (range), the compared pairs' exits, and the memory runs.

    python -I smoothsum21.py <units dir> [cell ...]
"""
import json
import pathlib
import statistics
import sys

U = pathlib.Path(sys.argv[1])
CELLS = sys.argv[2:] or ['capture', 'develop']
FIG = [('scrub', 'latency'), ('zoom', 'frame_time'), ('pan', 'latency'), ('scrub', 'frame_time')]

for cell in CELLS:
    root = U / ('smooth-' + cell)
    runs = {'B': [], 'N': []}
    builds = {'B': set(), 'N': set()}
    for d in sorted((root / cell).glob('[0-9][0-9]-[BN]')):
        r = json.loads((d / 'result.json').read_text())['summary']
        arm = d.name[-1]
        builds[arm].add(r.get('build'))
        ph = {p['name']: p for p in r['phases']}
        runs[arm].append({'%s %s' % f: ph[f[0]][f[1]]['p99_ms'] for f in FIG if f[0] in ph})
    print('== %s' % cell)
    for arm in 'BN':
        print('  %s builds %s, %d runs' % (arm, sorted(builds[arm]), len(runs[arm])))
        for f in FIG:
            k = '%s %s' % f
            v = [x[k] for x in runs[arm] if k in x]
            if v:
                print('    %-18s p99 median %.2f (%.2f..%.2f)' % (k, statistics.median(v), min(v), max(v)))
    s = json.loads((root / cell / 'summary.json').read_text())[cell]
    bn = {k: v for k, v in s['compares'].items() if k.count('-B') == 1}
    aa = {k: v for k, v in s['compares'].items() if k.count('-B') == 2}
    print('  B against N pass %d of %d %s; A/A %s' % (sum(1 for v in bn.values() if v == 0), len(bn),
                                                      {k: v for k, v in bn.items() if v}, aa))
    print('  memory %s' % s.get('memory'))
    for k, v in s['compares'].items():
        if v:
            for line in (root / k).read_text().splitlines():
                if line.startswith('REGRESSED'):
                    print('    %s: %s' % (k, line))

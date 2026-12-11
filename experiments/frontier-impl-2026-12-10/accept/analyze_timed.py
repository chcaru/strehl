"""Summarise part B's timed runs: per stack and fold, before against after.

    python -I analyze_timed.py <runs.jsonl>

For each arm: the wall time, the two fold passes (the lateral-colour preview pass first, then the render: the
`fold trace : X s of fold` lines in order) and the engine's `total` lines (one per pass), each as the runs' values,
mean and spread (largest minus smallest). The difference after - before of the means, against the larger spread.
"""
import collections
import json
import re
import statistics
import sys

runs = [json.loads(l) for l in open(sys.argv[1])]
arms = collections.defaultdict(list)
for r in runs:
    stack, fold = r['name'].split('-')[0], r['name'].split('-')[1]
    totals = [float(m.group(1)) for t in r['total_lines'] for m in [re.match(r'\s*([0-9.]+) s', t)] if m]
    arms[(stack, fold, r['side'])].append({'wall': r['wall_s'], 'fold': r['fold_trace_s'], 'total': totals,
                                          'others': r['load']['others_cpu_s'], 'exit': r['exit']})


def stats(v):
    return (round(statistics.mean(v), 2), round(max(v) - min(v), 2), [round(x, 1) for x in v]) if v else None


for stack, fold in sorted({(k[0], k[1]) for k in arms}):
    print('==', stack, fold)
    rows = {}
    for side in ('before', 'after'):
        a = arms.get((stack, fold, side), [])
        rows[side] = {
            'wall': stats([x['wall'] for x in a]),
            'fold pass 1': stats([x['fold'][0] for x in a if len(x['fold']) > 1]),
            'fold pass 2': stats([x['fold'][-1] for x in a if x['fold']]),
            'total pass 1': stats([x['total'][0] for x in a if len(x['total']) > 1]),
            'total pass 2': stats([x['total'][-1] for x in a if x['total']]),
            'others cpu s': stats([x['others'] for x in a]),
            'exits': [x['exit'] for x in a]}
    for key in ('wall', 'fold pass 1', 'fold pass 2', 'total pass 1', 'total pass 2', 'others cpu s'):
        b, f = rows['before'][key], rows['after'][key]
        if b and f:
            print('  %-13s before %6.2f (spread %5.2f) %s | after %6.2f (spread %5.2f) %s | diff %+6.2f s (%+.1f %%)' % (
                key, b[0], b[1], b[2], f[0], f[1], f[2], f[0] - b[0], 100 * (f[0] - b[0]) / b[0]))
    print('  exits', rows['before']['exits'], rows['after']['exits'])

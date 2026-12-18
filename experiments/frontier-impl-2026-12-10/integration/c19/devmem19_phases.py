"""Candidate 19: private bytes through develop runs (devmem19.py's memory-samples.json), at fixed times, and each
arm's medians and ranges of the peaks.   python -I devmem19_phases.py <last-devmem folder>"""
import json
import os
import statistics
import sys

root = sys.argv[1]
summary = json.load(open(os.path.join(root, 'devmem-summary.json'), encoding='utf-8'))
by = {}
for name, r in summary['runs'].items():
    by.setdefault(r['arm'], []).append((name, r['peak_wset_mb'], r['peak_private_mb']))
for arm, runs in by.items():
    w = [x[1] for x in runs]
    p = [x[2] for x in runs]
    print(f'{arm}: n={len(runs)} private median {statistics.median(p):.1f} ({min(p):.1f}..{max(p):.1f}); '
          f'working set median {statistics.median(w):.1f} ({min(w):.1f}..{max(w):.1f})')
    print('   private per run:', ', '.join(f'{x[0]} {x[2]:.1f}' for x in runs))
print('private MB at fixed seconds from the process start (median over each arm\'s runs):')
marks = [0.5, 1, 2, 3, 4, 5, 6, 7, 8]
rows = {}
for name, r in summary['runs'].items():
    s = json.load(open(os.path.join(root, 'devmem', name, 'memory-samples.json'), encoding='utf-8'))['samples']
    vals = []
    for m in marks:
        near = [x for x in s if x[0] <= m]
        vals.append(near[-1][1] if near else None)
    peak_t = max(s, key=lambda x: x[1])[0] if s else None
    rows.setdefault(r['arm'], []).append((vals, peak_t, s[-1][0] if s else None))
for arm, rs in rows.items():
    med = []
    for i in range(len(marks)):
        v = [x[0][i] for x in rs if x[0][i] is not None]
        med.append(f'{statistics.median(v):.0f}' if v else '-')
    print(f'  {arm}: ' + '  '.join(f't{m}s {v}' for m, v in zip(marks, med))
          + f'  | peak at {statistics.median([x[1] for x in rs]):.1f} s, run {statistics.median([x[2] for x in rs]):.1f} s')

"""Compare the row lists of a `members` / `byshutter` run of filled_sites.py with the profile map.

    python -I compare_sets.py <map json> <run json> [<run json> ...]

Per set: rows in common with the map inside the set's measured range, rows the set finds that the map does not
list, rows the map lists that the set does not find, for the `rel` and the `relz` statistic; and the blue level.
"""
import json
import sys

mp = json.load(open(sys.argv[1], encoding='utf-8'))['filled_sites']
rows = set(mp['rows'])
out = []
for path in sys.argv[2:]:
    d = json.load(open(path, encoding='utf-8'))
    for s in d['sets']:
        lo, hi = s['measured sensor rows (blue)']
        want = {r for r in rows if lo <= r <= hi}
        o = {'run': path.replace('\\', '/').split('/')[-1], 'set': s['label'], 'blue level DN': s['blue level DN']}
        for key in ('rel', 'relz'):
            got = set(s['filled sensor rows (%s)' % key])
            o[key] = {'both': len(got & want), 'set only': len(got - want), 'map only': len(want - got)}
        o['relz filled p5 p50 p95'] = s['relz of filled rows, percentiles 5 50 95']
        o['relz other p5 p50 p95 min'] = s['relz of other rows, percentiles 5 50 95 (and min)']
        o['variance factor (rel, relz)'] = s.get('variance factor (rel, relz)')
        print(o)
        out.append(o)

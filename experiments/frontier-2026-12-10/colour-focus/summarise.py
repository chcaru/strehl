"""Colour-focus lane: Markdown rows from analyse_rgb.py's JSON files.

  python summarise.py <results json> [...]

One row per stack, band and colour: offset in lens units and planes (median, 16-84 %), widths, and
the share of the colour's band power kept at green's focus (fit and data).
"""
import json
import sys

print('| Stack | Band | Colour | Tiles | d, units (16-84 %) | d, planes | W_G | W_c | d / W_c | Kept, fit | Kept, data |')
print('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for path in sys.argv[1:]:
    s = json.load(open(path))['summary']
    for bn in ('B1', 'B2', 'B3'):
        b = s['bands'].get(bn)
        if not b:
            continue
        for c in ('Ga', 'R', 'B', 'Ro', 'Bo'):
            e = b.get(c)
            if not e or not e.get('d_units'):
                continue
            d = e['d_units']
            kd = e.get('kept_data')
            print('| %s | %s | %s | %d | %+.1f (%+.1f..%+.1f) | %+.2f | %.0f | %.0f | %.2f | %.3f | %s |' % (
                s['label'], bn, {'Ga': 'Ga - Gb', 'Ro': 'R own band', 'Bo': 'B own band'}.get(c, c), d['n'], d['median'], d['p16'], d['p84'],
                e['d_planes']['median'], b['W_G']['median'], e['W']['median'], abs(d['median']) / e['W']['median'],
                e['kept_fit']['median'], ('%.3f' % kd['median']) if kd else 'n/a'))

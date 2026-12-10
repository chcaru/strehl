"""Colour-focus lane: the lens table, one row per stack, from analyse_rgb.py's JSON files.

  python lens_table.py <f-number>:<results json> [...]

Focus position is the median of green's fitted peaks over the subject tiles (lens units). Offsets are
B1 and B2 medians in lens units; d / W uses the colour's own B2 width. ``kept`` is the share of the
colour's B2 band power left at green's focus (fit).
"""
import json
import sys

import numpy as np

print('| Stack | f-number | Focus position | Step | d_R B1 / B2, units | d_R, planes | d_B B1 / B2, units | d_B, planes | W_G B1 / B2 / B3 | Red kept B1 / B2 | Blue kept B1 / B2 | Red own band d B1 / B2 | Blue own band d B1 / B2 |')
print('| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for arg in sys.argv[1:]:
    fn, path = arg.split(':', 1)
    J = json.load(open(path))
    s = J['summary']
    zg = [t['bands']['B1']['G']['z0'] for t in J['tiles'] if 'B1' in t['bands']]

    def g(bn, c, key, sub='median'):
        e = s['bands'].get(bn, {}).get(c)
        if not e or not e.get(key):
            return None
        return e[key][sub]

    def pair(c, key, fmt='%+.1f'):
        a, b = g('B1', c, key), g('B2', c, key)
        return ' / '.join((fmt % v) if v is not None else 'n/a' for v in (a, b))

    w = ' / '.join('%.0f' % s['bands'][bn]['W_G']['median'] if s['bands'][bn]['W_G'] else 'n/a' for bn in ('B1', 'B2', 'B3'))
    print('| %s | %s | %.0f (%.0f..%.0f) | %.0f | %s | %s | %s | %s | %s | %s | %s | %s | %s |' % (
        s['label'], fn, np.median(zg), np.percentile(zg, 5), np.percentile(zg, 95), s['step'],
        pair('R', 'd_units'), ('%+.2f' % g('B1', 'R', 'd_planes')) if g('B1', 'R', 'd_planes') is not None else 'n/a',
        pair('B', 'd_units'), ('%+.2f' % g('B1', 'B', 'd_planes')) if g('B1', 'B', 'd_planes') is not None else 'n/a',
        w, pair('R', 'kept_fit', '%.2f'), pair('B', 'kept_fit', '%.2f'),
        pair('Ro', 'd_units'), pair('Bo', 'd_units')))

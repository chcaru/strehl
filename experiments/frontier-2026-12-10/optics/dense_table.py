"""Optics lane: Markdown tables from dense_analyse.py's JSON, with R1's ratios beside them.

  python dense_table.py <dense json> <reference label> [<r1-area-ratio.json>]

Per ring and arm against the reference: peak ratio, area ratio (A W), and both per second of
capture (x level ratio x the reference's measured plane time over the arm's). "Peak per second" is
what one plane gets; "area per second" is what a stack gets when the plane spacing follows each
aperture's own through-focus width (the planner's rule), because a narrower curve needs more planes.
"""
import json
import sys

import numpy as np


def main():
    D = json.load(open(sys.argv[1]))
    ref = sys.argv[2]
    R1 = json.load(open(sys.argv[3])) if len(sys.argv) > 3 else {}
    c = np.array(D['centres'])
    arms = D['arms']
    half = 240 if D['tile'] == 64 else 480
    ok = lambda x: bool(x.get('A')) and x['A'] > 0 and x['rms'] < 0.15 * x['A'] and 20 < x['W'] < 2 * half * 0.9
    others = [l for l in arms if l != ref]
    r1name = {'f71': 'f71', 'f56': 'f56a', 'f63': 'f63'}
    print('tiles', D['tiles'], 'tile', D['tile'])
    for l, a in arms.items():
        print('%s: level %.0f DN, shutter %.3g s, plane time %.2f s, median B2 best focus %.0f, median tile B2 width %.0f' % (
            l, a['level'], a['shutter'], a['plane'], a['zB2'], a['wB2']))
    for l in others:
        a, r = arms[l], arms[ref]
        credit = a['level'] / r['level'] * r['plane'] / a['plane']
        print('\n%s against %s: level x plane-time credit x%.3f (level %.3f, plane time %.3f)' % (l, ref, credit, a['level'] / r['level'], r['plane'] / a['plane']))
        print('| cycles/px | peak | area | peak per second | area per second | R1 peak | R1 area |')
        print('| --- | --- | --- | --- | --- | --- | --- |')
        for i in range(len(c)):
            if not 0.08 < c[i] < 0.46:
                continue
            x, y = a['rings'][i], r['rings'][i]
            k = '%s_%.2f' % (r1name.get(l, l), c[i])
            r1 = R1.get(k)
            r1s = ('%.2f | %.2f' % (r1[0], r1[1])) if r1 and r1[0] is not None and np.isfinite(r1[0]) else ' | '
            if ok(x) and ok(y):
                q = x['A'] / y['A']
                ar = q * x['W'] / y['W']
                print('| %.2f | %.2f | %.2f | %.2f | %.2f | %s |' % (c[i], q, ar, q * credit, ar * credit, r1s))
            elif ok(x):
                print('| %.2f | %s has none | | | | %s |' % (c[i], ref, r1s))
    print('\nRing best focus against B2 / width, by arm')
    print('| cycles/px | ' + ' | '.join(arms) + ' |')
    print('| --- |' + ' --- |' * len(arms))
    for i in range(len(c)):
        if not 0.08 < c[i] < 0.46:
            continue
        print('| %.2f | ' % c[i] + ' | '.join(('%+.0f / %.0f' % (arms[l]['rings'][i]['z0'], arms[l]['rings'][i]['W'])) if ok(arms[l]['rings'][i]) else '-' for l in arms) + ' |')


if __name__ == '__main__':
    main()

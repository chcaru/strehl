"""Lane step-gap: worst-phase loss per step (bracketed phases only) and loss against distance to the nearest plane.

  python -I summary.py <analysis.json>

Bracketed: the arm has a plane at or below z* and one at or above it (a gap, not past the slab's end). Per step: for
each structure its worst bracketed phase; then the largest and the median over structures, the number over 5 %, and
the null (k2p1 over k2p0) beside it. End phases (z* past the arm's first or last plane) are listed apart.
Loss against d: every (structure, bracketed arm) pair of steps 40, 60 and 80, binned by d; per step and bin the
median loss, so equal d can be compared across steps (nearest plane only: loss depends on d alone; a blend with the
farther plane: loss at equal d grows with the step).
"""
import json
import sys

import numpy as np

A = json.loads(open(sys.argv[1]).read())
STEPS = {2: 8, 5: 20, 10: 40, 15: 60, 20: 80}
print('null (k2p1 over k2p0), per structure: ' + ' '.join('%s %.3f' % (n, o['null']['dev']) for n, o in A.items()))
nulls = [o['null']['dev'] for o in A.values()]
print('null: median %.3f, largest %.3f' % (np.median(nulls), max(nulls)))
print()
print('step | worst bracketed phase per structure (loss, d) | largest | median | over 5 % | end phases with loss over 5 %')
for k, step in STEPS.items():
    worst, ends = [], []
    for n, o in A.items():
        br = [(t, r) for t, r in o['arms'].items() if t.startswith('k%dp' % k) and r['first'] <= o['z'] <= r['last']]
        en = [(t, r) for t, r in o['arms'].items() if t.startswith('k%dp' % k) and not (r['first'] <= o['z'] <= r['last'])]
        if br:
            t, r = max(br, key=lambda x: x[1]['loss'])
            worst.append((r['loss'], n, t, r['d']))
        for t, r in en:
            if r['loss'] > 0.05:
                ends.append('%s %s %.3f' % (n, t.split('-')[0], r['loss']))
    L = [w[0] for w in worst]
    print('%3d | %s | %.3f | %.3f | %d of %d | %s' % (
        step, ' '.join('%s %.3f d%.0f' % (n, l, d) for l, n, t, d in sorted(worst, key=lambda x: x[1])),
        max(L), float(np.median(L)), sum(l > 0.05 for l in L), len(L), '; '.join(ends) or '-'))
print()
bins = [(0, 5), (5, 10), (10, 15), (15, 20), (20, 30), (30, 45)]
print('median loss (n) by distance to the nearest plane, bracketed phases:')
print('step | ' + ' | '.join('d %d-%d' % b for b in bins))
for k, step in STEPS.items():
    cells = []
    for lo, hi in bins:
        v = [r['loss'] for o in A.values() for t, r in o['arms'].items()
             if t.startswith('k%dp' % k) and r['first'] <= o['z'] <= r['last'] and lo <= r['d'] < hi]
        cells.append('%.3f (%d)' % (np.median(v), len(v)) if v else '-')
    print('%3d | %s' % (step, ' | '.join(cells)))

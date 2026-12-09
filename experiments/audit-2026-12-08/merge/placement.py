"""Summarise a Q6 placement report (STREHL_PLACEMENT_CHECK=on) for the loss budget.

  python placement.py <result.placement.json> <planted frame> <plant dx> <plant dy>

Units: plane px (2 master px under four-shot assembly). Rows (frame, in_focus, x, y, dx, dy, ...).
In-focus tiles read a frame against a result that holds much of that frame (self-inclusion, Q6:
reads short); near-focus tiles read it against the frames the merge took there: the relative
disagreement the blend of neighbouring planes suffers. Reported per class over frames other than the
planted one: median |d|, 90th percentile, and the robust rms per axis (1.4826 x MAD about the median);
then the planted frame's mean (dx, dy) against the plant (the control that must read it back) and the
same frame's unplanted neighbours.
"""
import json
import math
import sys

import numpy as np

r = json.load(open(sys.argv[1]))
pk, px, py = int(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4])
rows = np.array([row[:6] for row in r['tile_records']['rows']], float)
f, inf, d = rows[:, 0].astype(int), rows[:, 1].astype(bool), rows[:, 4:6]
for cls, sel in (('in focus', inf), ('near focus', ~inf)):
    s = sel & (f != pk)
    a = np.hypot(d[s, 0], d[s, 1])
    mad = [1.4826 * np.median(np.abs(d[s, i] - np.median(d[s, i]))) for i in (0, 1)]
    print('%-10s tiles %6d frames %3d | |d| median %.3f p90 %.3f | robust rms x %.3f y %.3f plane px' % (
        cls, s.sum(), len(set(f[s])), np.median(a), np.percentile(a, 90), mad[0], mad[1]))
for cls, sel in (('in focus', inf), ('near focus', ~inf)):
    s = sel & (f == pk)
    if s.sum():
        print('plant frame %d (%+.2f, %+.2f) %-10s tiles %4d: median (%+.3f, %+.3f)' % (
            pk, px, py, cls, s.sum(), np.median(d[s, 0]), np.median(d[s, 1])))
    for k in (pk - 1, pk + 1):
        s2 = sel & (f == k)
        if s2.sum():
            print('   neighbour %d %-10s tiles %4d: median (%+.3f, %+.3f)' % (k, cls, s2.sum(), np.median(d[s2, 0]), np.median(d[s2, 1])))
print('summary', json.dumps(r.get('summary', {}))[:600])

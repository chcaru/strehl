"""The engine's whole-frame placement of each short member against the glints' own displacement.

  python engine-vs-glints.py <index.json> <pixel-shift.json> <glints.npz>

The engine places member k at offset + residual (`measured_assembly::place`; the passing groups'
compensation uses the same residual): its photosite x + shift sees what member 1's x sees. The
glints' displacement c_k - c_1 is that shift at each glint. Prints, per member, the engine's shift
minus the glints' median displacement (the translation's own error at the glints the merge
consumes), and the glints' spread about their median.
"""
import json
import sys

import numpy as np

idx = json.load(open(sys.argv[1]))
by_first = {g['members'][0]: g for g in idx}
rep = {g['group_id']: g for g in json.load(open(sys.argv[2]))['groups']}
z = np.load(sys.argv[3])
errs = []
for j in range(int(z['n'])):
    names = json.loads(str(z['%03d_names' % j]))
    g = rep.get(by_first[names[0]]['group'])
    if g is None:
        continue
    cen, ok = z['%03d_cen' % j], z['%03d_ok' % j]
    for k in (1, 2, 3):
        m = ok[0] & ok[k]
        if m.sum() < 60:
            continue
        d = cen[k][m] - cen[0][m]
        med = np.median(d, 0)          # (y, x)
        shift = np.array(g['offsets'][k], float) + np.array(g['residual_px'][k], float)   # (x, y)
        e = shift[::-1] - med
        errs.append(e)
        print('%s m%d glints %4d engine (x %+.3f, y %+.3f) glints (x %+.3f, y %+.3f) error (x %+.3f, y %+.3f) %s'
              % (names[0], k + 1, m.sum(), shift[0], shift[1], med[1], med[0], e[1], e[0], g['verdict'][:40]))
e = np.array(errs)
print('members', len(e), 'engine minus glints, rms y %.3f x %.3f, median |e| %.3f' % (
    np.sqrt((e[:, 0] ** 2).mean()), np.sqrt((e[:, 1] ** 2).mean()), np.median(np.hypot(e[:, 0], e[:, 1]))))

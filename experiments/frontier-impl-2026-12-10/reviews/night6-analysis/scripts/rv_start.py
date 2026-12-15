"""Review of the night 6 analysis: night 5's ordinary Start, plane 1's first group against its retake 17 s later at
the same focus (the cleanest reference on record for it: same session, same focus, lamp on 74 min).

  python rv_start.py > results/start.txt

Per member: Q and level over all super-tiles with detail at least 3 x noise (as rv_where), and the direction.
Null: the retake's members against the retake's other three.
"""
import numpy as np

import rv_common as R
from rv_where import tile_stats, usable

fr = [f for f in R.frames('Start') if f['tier'] == 'base']
p1 = [f for f in fr if f['focus'] == 62599]
gs = {}
for f in p1:
    gs.setdefault(f['group'], []).append(f)
first, retake = [sorted(v, key=lambda f: f['member']) for k, v in sorted(gs.items(), key=lambda kv: kv[1][0]['t'])]
print('plane 1 groups:', [g[0]['group'] for g in (first, retake)], 'times', [g[0]['t'] for g in (first, retake)],
      'focus', first[0]['focus'], retake[0]['focus'])
ref = R.mean_maps(retake)
ok = usable(ref) >= 3.0
print('usable super-tiles', int(ok.sum()))
for lab, grp, refg in (('first group', first, retake),):
    for f in grp:
        q, l = tile_stats(R.maps(f), ref)
        th, amp = R.direction(R.maps(f), ref, np.nonzero(ok), 0)
        print('  %s member %d: Q median %.4f  level median %.4f  direction %.0f (amplitude %.3f)' % (
            lab, f['member'], np.nanmedian(q[ok]), np.nanmedian(l[ok]), th, amp))
for f in retake:
    others = R.mean_maps([g for g in retake if g is not f])
    q, l = tile_stats(R.maps(f), others)
    print('  null: retake member %d against the other three: Q %.4f level %.4f' % (
        f['member'], np.nanmedian(q[ok]), np.nanmedian(l[ok])))

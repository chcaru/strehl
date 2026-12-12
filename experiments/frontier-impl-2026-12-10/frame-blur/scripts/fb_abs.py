"""Lane frame-blur: each beetle frame against the still stack's frames at the same plane (absolute, not in-group).

  python fb_abs.py <rows-a.jsonl.gz> <members-a.jsonl> --tau <tau>

The four beetle stacks share their 32 focus positions (62599..62878, step 9) and the scene. For each member of n2-n4
(and of n1, against its own other members, as the null): on the tiles in focus at that plane (best plane by n1's
member 1 full-resolution ring 2, within one plane), the y over x power in band H (0.15-0.45 cycles per plane pixel,
half-resolution green) over the same ratio in n1's frames at that plane (median of n1's four members), median over
tiles, square root: `A` = 1 for a frame as sharp along y as n1's, lower for a frame smeared along y. Isotropic
changes (exposure, noise power on strong tiles, focus) cancel in the ratio.

Printed: per stack the distribution of A, the share of frames under 0.90, and for the groups the detector passes
(no member under tau) the share with all four members under 0.90 absolute (the input that fools an in-group detector).
"""
import collections
import json
import sys

import numpy as np

import fb_detect as fd

args = sys.argv[1:]
tau = float(args[args.index('--tau') + 1])
rows = fd.load([args[0]])
det = {(r['tag'], r['frame']): r for r in (json.loads(l) for l in open(args[1]))}
for r in rows:
    r['tier'] = 'base'
best = fd.reviewer_best(rows)
n1 = [r for r in rows if r['tag'] == 'n1']
ords, b = best[('n1', n1[0]['stack'])]
ref = collections.defaultdict(list)
for r in n1:
    ref[r['ordinal']].append(np.array(r['sec'], float))
refyx = {o: np.median(np.array([p[:, 2] / p[:, 0] for p in v]), axis=0) for o, v in ref.items()}
out = {}
for tag in ('n1', 'n2', 'n3', 'n4'):
    rs = [r for r in rows if r['tag'] == tag]
    vals = []
    for r in rs:
        o = r['ordinal']
        tiles = np.where(np.abs(ords[b] - o) <= 1)[0]
        if len(tiles) < 3 or o not in refyx:
            continue
        p = np.array(r['sec'], float)
        a = np.sqrt(np.median((p[tiles, 2] / p[tiles, 0]) / refyx[o][tiles]))
        d = det.get((tag, r['frame']))
        vals.append((o, r['group'], r['member'], float(a), None if d is None else d['s']))
    A = np.array([v[3] for v in vals])
    g = collections.defaultdict(list)
    for v in vals:
        g[(v[0], v[1])].append(v)
    passed = [m for m in g.values() if all(x[4] is not None and x[4] >= tau for x in m)]
    all_soft = [m for m in passed if all(x[3] < 0.90 for x in m)]
    flagged = [v for v in vals if v[4] is not None and v[4] < tau]
    unflag = [v for v in vals if v[4] is not None and v[4] >= tau]
    print('%s: %d frames; A median %.3f, quartiles %.3f / %.3f; under 0.90 %.2f, under 0.80 %.2f; flagged frames A median '
          '%s, unflagged %s; groups passed by the detector %d, of them all four members under 0.90 absolute: %d' % (
              tag, len(A), np.median(A), np.percentile(A, 25), np.percentile(A, 75), (A < 0.9).mean(), (A < 0.8).mean(),
              '%.3f' % np.median([v[3] for v in flagged]) if flagged else '-',
              '%.3f' % np.median([v[3] for v in unflag]) if unflag else '-', len(passed), len(all_soft)))
    out[tag] = vals
json.dump(out, open('C:/strehl-scratch/impl/frame-blur/abs.json', 'w'))

"""Item 4, read off hot.py's lists: python hotcompare.py HOT.npz OUT.json

Map: the sites that stand out in five or more of a pass's eight groups (the rule of `STREHL_HOT_SITES`; the program's own count is in its log).
Truth: the dark set's groups. A site is `there` in a dark set when it stands out in at least half of the set's 25 s groups. Strong: mean excess over 60 DN.
The excess of a dark group is scaled to 2.5 s by the time (2.5 / 6, 2.5 / 25). Placebo: the same map moved by (10, 6) sites."""
import json
import sys

import numpy as np

z = np.load(sys.argv[1])
W = 9504
key = lambda r: r[:, 3].astype(np.int64) * W + r[:, 2].astype(np.int64)      # noqa: E731
o = {}


def recur(r, least):
    u, i, n = np.unique(key(r), return_inverse=True, return_counts=True)
    ex = np.zeros(len(u))
    np.add.at(ex, i, r[:, 5])
    return {int(k): float(e / c) for k, e, c in zip(u, ex, n) if c >= least}


for p, d in (('B', 'dark2'), ('A', 'dark1'), ('A', 'dark2')):
    r, t = z[p], z[d]
    m = recur(r, 5)
    t25, t6 = t[t[:, 1] > 10], t[t[:, 1] < 10]
    there = recur(t25, 2)
    first25 = {int(k): float(v) for k, v in zip(key(t25[t25[:, 0] == t25[:, 0].min()]), t25[t25[:, 0] == t25[:, 0].min()][:, 5])}
    s6 = recur(t6, 2)
    truth60at6 = {k for k, v in s6.items() if v > 60}
    truth60at2 = {k for k, v in s6.items() if v * 2.5 / 6 > 60}
    truth20at2 = {k for k, v in s6.items() if v * 2.5 / 6 > 20}
    truth60at25 = {k for k, v in first25.items() if v > 60}
    ms = set(m)
    pl = {k + 6 * W + 10 for k in ms}
    q = {'map sites': len(ms), 'of them over 20 DN, over 60 DN': [sum(v > 20 for v in m.values()), sum(v > 60 for v in m.values())],
         'map sites there in the dark set': len(ms & (set(there) | set(s6))), 'placebo': len(pl & (set(there) | set(s6))),
         'false (not in the dark set), and of them over 20 DN': [len(ms - set(there) - set(s6)), sum(m[k] > 20 for k in ms - set(there) - set(s6))]}
    for n, s in (('over 60 DN at 6 s', truth60at6), ('over 60 DN scaled to 2.5 s', truth60at2), ('over 20 DN scaled to 2.5 s', truth20at2), ('over 60 DN in the first 25 s group', truth60at25)):
        q['dark sites ' + n] = {'number': len(s), 'found': len(s & ms), 'missed': len(s - ms)}
    c = [(m[k], s6[k]) for k in ms & set(s6) if s6[k] > 20]
    if c:
        c = np.array(c)
        q['excess in the pass over the dark set at 6 s, median (2.5 / 6 = 0.42)'] = round(float(np.median(c[:, 0] / c[:, 1])), 3)
    o['%s against %s' % (p, d)] = q
    miss = sorted(((s6[k], k % W, k // W) for k in truth60at6 - ms), reverse=True)
    q['missed, strongest: dark DN at 6 s, x, y'] = [[round(a), int(x), int(y)] for a, x, y in miss[:12]]
    q['false, strongest: DN, x, y'] = [[round(a), int(k % W), int(k // W)] for a, k in sorted(((m[k], k) for k in ms - set(there) - set(s6)), reverse=True)[:10]]
print(json.dumps(o, indent=1))
json.dump(o, open(sys.argv[2], 'w'), indent=1)

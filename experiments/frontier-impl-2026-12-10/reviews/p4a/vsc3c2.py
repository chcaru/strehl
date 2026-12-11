"""Review of lane p4a: the lane's window positions (probe text, block estimator) against lane c3c2's
group_placement on the same groups (out/c3c2/<capture>/p<plane>.json).

  python vsc3c2.py <capture name> <block probe.txt> [<binned probe.txt>]
"""
import json
import pathlib
import re
import sys

import numpy as np

cap, block = sys.argv[1], sys.argv[2]
pat = re.compile(r'\(([+-]?\d+\.\d+), ([+-]?\d+\.\d+)\) \+- \(([\d.]+), ([\d.]+)\)( NOT accepted)?')


def probe(path):
    rows = {}
    for line in open(path):
        m = re.match(r'group\s+\d+ plane\s+(\d+):', line)
        if m:
            rows[int(m.group(1))] = [(float(a), float(b), float(c), float(d), not n)
                                     for a, b, c, d, n in pat.findall(line.split('; windows ', 1)[1])]
    return rows


lane = probe(block)
d, s_l, s_c, worst = [], [], [], []
for f in sorted(pathlib.Path('C:/strehl-scratch/impl/p4a-review/out/c3c2', cap).glob('p*.json')):
    plane = int(f.stem[1:])
    if plane not in lane:
        continue
    p = json.load(open(f))['long_placement']
    w = 0.0
    for k, m in enumerate(p['members'][1:]):
        mine = lane[plane][k]
        for a in range(2):
            v = mine[a] - m['offset'][a]
            d.append(v)
            s_l.append(mine[2 + a])
            s_c.append(m['spread'][a])
            w = max(w, abs(v))
    worst.append((w, plane))
d = np.array(d)
print('%s: %d groups, %d values: difference lane - c3c2 rms %.4f, 90th pct %.4f, largest %.4f, over 0.02: %.1f %%, '
      'over 0.05: %.1f %%' % (cap, len(worst), len(d), np.sqrt((d ** 2).mean()), np.percentile(np.abs(d), 90),
                              np.abs(d).max(), 100 * (np.abs(d) > 0.02).mean(), 100 * (np.abs(d) > 0.05).mean()))
print('  spreads: lane (1.4826 MAD) median %.4f, c3c2 (SD) median %.4f' % (np.median(s_l), np.median(s_c)))
print('  largest per group:', ' '.join('p%d %.3f' % (p, w) for w, p in sorted(worst, reverse=True)[:8]))

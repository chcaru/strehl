"""Summary of `truth.py old` logs against the first arm: python truthsum.py <log> [...]   (error power over default's; 1 is as today)"""
import math
import re
import sys
from collections import defaultdict

D, cur = defaultdict(dict), None
for f in sys.argv[1:]:
    for q in open(f):
        m = re.match(r'(c=\S+) scene (\S+) N (\d+)', q)
        if m:
            cur = ' '.join(m.groups())
            continue
        if 'fine ' not in q or 'plain' in q or 'oracle' in q:
            continue
        a = q.split('fine ')[0].strip()
        for part in ('fine ' + q.split('fine ', 1)[1]).split('|'):
            b = part.split()[0]
            for k, v in re.findall(r'(\w+)=\s*([\d.]+)', part):
                D[a][cur, b, k] = float(v)
for a in D:
    for t in ('skin', 'soft'):
        R = {c: D[a][c] / max(D['default=1'][c], 1e-6) for c in D[a] if t in c[0]}
        w = sorted(R.items(), key=lambda q: -q[1])
        print('%-44s %s: %3d cells, worse by over 2 %% in %3d, better by over 2 %% in %3d, geometric mean %.3f | worst %s' % (
            a, t, len(R), sum(v > 1.02 for v in R.values()), sum(v < .98 for v in R.values()), math.exp(sum(map(math.log, R.values())) / len(R)),
            ' ; '.join('%.2f %s' % (v, ' '.join(c)) for c, v in w[:3])))

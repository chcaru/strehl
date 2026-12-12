"""Compare two STREHL_FUSION_EU_DUMP files of one stack frame by frame (diagnostic 1).

    python -I eu_compare.py <dump A> <dump B> <label>

Frames numbered across the fold's chunks as eu.py does. "In focus" frames: A's 90th percentile of e / u above 3
(the tail that holds detail); "defocused": below 1.5. Per level and class: the median over frames of B's
p50 and p90 over A's. How it can be fooled: a frame's class is A's; the percentiles are of every 7th
coefficient; the two renders must fold the same frames (same stack, same parity).
"""
import re
import sys
from collections import defaultdict

import numpy as np


def load(path):
    rows = defaultdict(dict)
    count = defaultdict(int)
    for line in open(path):
        m = re.match(r'merge (\d+) frame (\d+) level (\d+) mean (\S+) p10 (\S+) p50 (\S+) p90 (\S+) dark_p50 (\S+)', line)
        if m:
            mid, fr, lv = int(m.group(1)), int(m.group(2)), int(m.group(3))
            rows[mid][(fr, lv)] = [float(m.group(i)) for i in range(4, 9)]
            count[mid] = max(count[mid], fr + 1)
    R, n = {}, 0
    for mid in sorted(x for x in count if count[x] >= 20):
        for (f, lv), v in rows[mid].items():
            R[(n + f, lv)] = v
        n += count[mid]
    return R, n


A, na = load(sys.argv[1])
B, nb = load(sys.argv[2])
print('%s: %d and %d frames' % (sys.argv[3], na, nb))
for lv in (0, 1):
    for name, sel in (('in focus (A p90 > 3)', lambda v: v[3] > 3), ('defocused (A p90 < 1.5)', lambda v: v[3] < 1.5)):
        fs = [f for f in range(min(na, nb)) if (f, lv) in A and (f, lv) in B and sel(A[(f, lv)])]
        if not fs:
            print('  level %d %s: none' % (lv, name))
            continue
        r50 = np.median([B[(f, lv)][2] / A[(f, lv)][2] for f in fs])
        r90 = np.median([B[(f, lv)][3] / A[(f, lv)][3] for f in fs])
        a90 = np.median([A[(f, lv)][3] for f in fs])
        print('  level %d %-24s %3d frames: A p90 %.2f; B over A: p50 %.3f, p90 %.3f' % (lv, name, len(fs), a90, r50, r90))

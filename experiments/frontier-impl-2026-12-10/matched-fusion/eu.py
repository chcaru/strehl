"""What the lifted planes' pooled energy is made of, from STREHL_FUSION_EU_DUMP (F-A's noise unit, per frame).

    python -I eu.py <dump> <render log> [<label>]

Joins the merges of the fold's chunks (20 frames or more each; the lateral-colour preview's merge has a
handful), in order.
Per level: over frames, the median of each frame's 10th, 50th and 90th percentiles of e / u and of its
darkest tenth (by modelled variance; the keyed black ground on a stack that has one); the same split by the
frame's group as the render log names it (refused and rebuilt from measured positions, demoted to one shot,
else assembled); and the frames with the lowest median (the planes furthest from any detail).
How it can be fooled: the percentiles are over every 7th coefficient of the frame, ground included; "dark"
is the lowest modelled variance, which is the ground only where a stack has one.
"""
import re
import sys
from collections import defaultdict

import numpy as np

dump, log = sys.argv[1], sys.argv[2]
label = sys.argv[3] if len(sys.argv) > 3 else ''
rows = defaultdict(dict)
count = defaultdict(int)
for line in open(dump):
    m = re.match(r'merge (\d+) frame (\d+) level (\d+) mean (\S+) p10 (\S+) p50 (\S+) p90 (\S+) dark_p50 (\S+)', line)
    if not m:
        continue
    mid, fr, lv = int(m.group(1)), int(m.group(2)), int(m.group(3))
    rows[mid][(fr, lv)] = [float(m.group(i)) for i in range(4, 9)]
    count[mid] = max(count[mid], fr + 1)
# The fold runs in chunks (one merge each, absorbed in order): join the merges that hold a chunk (20 frames
# or more), in the order they were made, numbering frames across them.
chunks = sorted(m for m in count if count[m] >= 20)
R = {}
nfr = 0
for m in chunks:
    for (f, lv), v in rows[m].items():
        R[(nfr + f, lv)] = v
    nfr += count[m]
main = chunks
kind = {}
for line in open(log, encoding='utf-8', errors='replace'):
    m = re.search(r'pixel shift\s*: frame (\d+) (demoted to member 1|assembled from measured positions)', line)
    if m:
        f = int(m.group(1))
        k = 'rebuilt' if 'measured' in m.group(2) else 'one shot'
        if kind.get(f) != 'rebuilt':
            kind[f] = k
print('%s: merges %s, %d frames; rebuilt %d, one shot %d (render log)' % (
    label, main, nfr, sum(1 for v in kind.values() if v == 'rebuilt'),
    sum(1 for v in kind.values() if v == 'one shot')))
for lv in (0, 1):
    a = np.array([R[(f, lv)] for f in range(nfr) if (f, lv) in R])
    print('  level %d: median over frames of mean %.2f, p10 %.2f, p50 %.2f, p90 %.2f, dark p50 %.2f' % (
        lv, *np.median(a, axis=0)))
    for k in ('assembled', 'rebuilt', 'one shot'):
        fs = [f for f in range(nfr) if (f, lv) in R and kind.get(f, 'assembled') == k]
        if fs:
            b = np.array([R[(f, lv)] for f in fs])
            print('    %-9s %3d frames: p10 %.2f, p50 %.2f, p90 %.2f, dark p50 %.2f' % (
                k, len(fs), *np.median(b[:, 1:], axis=0)))
    order = sorted(range(nfr), key=lambda f: R.get((f, lv), [0, 0, 1e9])[2])[:5]
    print('    lowest-median frames: %s' % ', '.join('%d (p10 %.2f p50 %.2f)' % (f, R[(f, lv)][1], R[(f, lv)][2])
                                                     for f in order))

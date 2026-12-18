"""Lane qf-gate, controls 5 and 6: read qf_device_matches_cpu_on_captures' QFDEV lines.

    python -I devcap.py <devcap.txt>

Each line holds one group's witness measurement (the group check alone, no windows) in both arms, device and CPU
already found equal bit for bit by the test. Prints per capture: witness verdicts off and on, the groups whose
witness verdict changed, the change of members' structure on groups the witness passes in both arms, and for the
groups refused in both arms (the ones the measured assembly may rebuild) how many members are placeable
(structure over 0.8, `measured_assembly::MEASURED`) and over 0.9 in each arm.
"""
import re
import sys
from collections import Counter, defaultdict

ARM = re.compile(r"\| (off|ON) (.*?) structure \[([^\]]*)\] gains \[([^\]]*)\] offsets (\[.*?\])(?= \||$)")
rows = defaultdict(list)
for line in open(sys.argv[1], encoding='utf-8', errors='replace'):
    if not line.startswith('QFDEV ') or 'compared' in line:
        continue
    head = line.split(' | ', 1)[0].split()
    cap, plane = head[1], int(head[3])
    arms = {}
    for m in ARM.finditer(line.rstrip('\n')):
        arms[m.group(1)] = (m.group(2), [float(x) for x in m.group(3).split(',')], m.group(5))
    rows[cap].append((plane, arms))


def kind(v):
    for k in ('unmeasurable', 'do not cover', 'misregistered', 'disagree locally', 'leave the sensor', 'black or white'):
        if k in v:
            return k
    return v


for cap, groups in rows.items():
    off = Counter(kind(a['off'][0]) for _, a in groups)
    on = Counter(kind(a['ON'][0]) for _, a in groups)
    print('== %s: %d groups; witness off %s; on %s' % (cap, len(groups), dict(off), dict(on)))
    for p, a in groups:
        if a['off'][0] != a['ON'][0]:
            print('  plane %d: %s -> %s | structure %s -> %s | offsets %s -> %s' % (
                p, a['off'][0], a['ON'][0], a['off'][1], a['ON'][1], a['off'][2], a['ON'][2]))
    d = [y - x for _, a in groups if a['off'][0] == 'pass' and a['ON'][0] == 'pass'
         for x, y in zip(a['off'][1], a['ON'][1])]
    if d:
        d.sort()
        print('  structure on - off, witness passes in both: members %d, min %+.3f median %+.3f max %+.3f' % (
            len(d), d[0], d[len(d) // 2], d[-1]))
    both = [(p, a) for p, a in groups if a['off'][0] != 'pass' and a['ON'][0] != 'pass']
    for arm in ('off', 'ON'):
        s = [x for _, a in both for x in a[arm][1]]
        print('  refused in both (%d groups), %s: members over 0.8 %d of %d, over 0.9 %d' % (
            len(both), arm, sum(x > 0.8 for x in s), len(s), sum(x > 0.9 for x in s)))
    changed = [(p, a) for p, a in both if any((x > 0.8) != (y > 0.8) for x, y in zip(a['off'][1], a['ON'][1]))]
    for p, a in changed:
        print('  refused in both, placeable members change: plane %d %s -> %s (%s / %s)' % (
            p, a['off'][1], a['ON'][1], kind(a['off'][0]), kind(a['ON'][0])))

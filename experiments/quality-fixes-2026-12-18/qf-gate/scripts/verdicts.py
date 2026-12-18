"""Lane qf-gate, control 5: compare the gate's verdict per group between the switch off and on.

    python -I verdicts.py <off.json> <on.json>

Reads `strehl pixel-shift --json` reports. Prints each group whose verdict changed, the counts of pass and each
refusal kind in both arms, and the change of the members' structure on groups that pass in both.
"""
import json
import sys
from collections import Counter


def kind(v):
    if v == 'pass':
        return 'pass'
    for k in ('unmeasurable', 'do not cover', 'misregistered', 'disagree locally', 'leave the sensor',
              'black or white', 'incomplete'):
        if k in v:
            return k
    return v[:40]


def load(p):
    d = json.load(open(p, encoding='utf-8'))
    return {g['plane']: g for g in d['groups']}


off, on = load(sys.argv[1]), load(sys.argv[2])
assert off.keys() == on.keys()
ch = []
for p in sorted(off):
    a, b = off[p].get('verdict', '?'), on[p].get('verdict', '?')
    if a != b:
        ch.append((p, a, b))
print('groups %d; verdict changed %d' % (len(off), len(ch)))
for p, a, b in ch:
    print('  plane %s: %s -> %s | structure %s -> %s | gains %s' % (
        p, a, b, off[p].get('structure'), on[p].get('structure'),
        [round(x, 4) for x in (on[p].get('gains') or [])]))
print('off', dict(Counter(kind(g.get('verdict', '?')) for g in off.values())))
print('on ', dict(Counter(kind(g.get('verdict', '?')) for g in on.values())))
moves = Counter()
for p in off:
    a, b = kind(off[p].get('verdict', '?')), kind(on[p].get('verdict', '?'))
    if a != b:
        moves['%s -> %s' % (a, b)] += 1
print('moves', dict(moves))
d = []
for p in off:
    if off[p].get('verdict') == 'pass' and on[p].get('verdict') == 'pass':
        for x, y in zip(off[p].get('structure') or [], on[p].get('structure') or []):
            d.append(y - x)
if d:
    d.sort()
    print('structure on - off, groups passing in both: n %d min %.4f median %.4f max %.4f; under 0.9 off %d on %d' % (
        len(d), d[0], d[len(d) // 2], d[-1],
        sum(1 for p in off if off[p].get('verdict') == 'pass' and on[p].get('verdict') == 'pass'
            for x in off[p]['structure'] if x <= 0.9),
        sum(1 for p in off if off[p].get('verdict') == 'pass' and on[p].get('verdict') == 'pass'
            for x in on[p]['structure'] if x <= 0.9)))

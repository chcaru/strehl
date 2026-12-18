"""Reviewer qf-review-gate, attack 7: every group whose verdict or rebuilt path differs between the switch off and on.

    python -I compare.py <off.json> <on.json>

Reads `strehl pixel-shift --json` reports. For each group: the verdict in each arm; for a group refused in both arms
and measured by the witness (the windows did not place it), the members the measured assembly would place
(structure over 0.8, `measured_assembly::placeable`) in each arm. Prints every change, with gains, structure and
local p99, then counts, then the five passing groups (on) closest to the local limit (0.51) and every group whose
largest gain departure from 1 is 3 % or more, with its verdict in both arms.
"""
import json
import sys
from collections import Counter


def load(p):
    d = json.load(open(p, encoding='utf-8'))
    return {(g['plane'], g.get('group_id')): g for g in d['groups']}


def kind(v):
    if v == 'pass':
        return 'pass'
    for k in ('unmeasurable', 'do not cover', 'misregistered', 'disagree locally', 'leave the sensor',
              'black or white', 'incomplete', 'differ in light'):
        if k in v:
            return k
    return v[:40]


def placed(g):
    if g.get('measured_by') == 'windows':
        return 'windows'
    s = g.get('structure') or []
    return ''.join('1' if x > 0.8 else '0' for x in s)


def local(g):
    v = g.get('local_px')
    if v is None and isinstance(g.get('gate'), dict):
        v = g['gate'].get('local_px')
    return v


off, on = load(sys.argv[1]), load(sys.argv[2])
assert off.keys() == on.keys(), 'groups differ'
changed = 0
for k in sorted(off, key=lambda t: (t[0], str(t[1]))):
    a, b = off[k], on[k]
    va, vb = a.get('verdict', '?'), b.get('verdict', '?')
    pa, pb = placed(a), placed(b)
    path = va != 'pass' and vb != 'pass' and pa != pb
    if va != vb or path:
        changed += 1
        print('plane %s group %s: %s -> %s | placed %s -> %s | gains %s | structure %s -> %s | local %s -> %s' % (
            k[0], k[1], va, vb, pa, pb, [round(x, 4) for x in (b.get('gains') or [])],
            [round(x, 3) for x in (a.get('structure') or [])], [round(x, 3) for x in (b.get('structure') or [])],
            local(a), local(b)))
print('groups %d; changed %d' % (len(off), changed))
print('off', dict(Counter(kind(g.get('verdict', '?')) for g in off.values())))
print('on ', dict(Counter(kind(g.get('verdict', '?')) for g in on.values())))
near = sorted((local(g), k) for k, g in on.items() if g.get('verdict') == 'pass' and local(g) is not None)
print('passing (on) closest to the local limit:', [(k[0], round(v, 4)) for v, k in near[-5:]])
refl = sorted((local(g), k) for k, g in on.items() if 'disagree locally' in g.get('verdict', '') and local(g) is not None)
print('local refusals (on) closest to the limit:', [(k[0], round(v, 4)) for v, k in refl[:5]])
print('groups with a gain 3 % or more off 1:')
for k in sorted(on, key=lambda t: (t[0], str(t[1]))):
    gs = on[k].get('gains') or []
    if gs and max(abs(x - 1) for x in gs) >= 0.03:
        print('  plane %s group %s gains %s | off %s | on %s' % (k[0], k[1], [round(x, 4) for x in gs],
              kind(off[k].get('verdict', '?')), kind(on[k].get('verdict', '?'))))

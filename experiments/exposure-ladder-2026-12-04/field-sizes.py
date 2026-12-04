"""The measured placement fields' size (survey N11's open item: a plausibility cap).

  python field-sizes.py FIELDS_JSONL

Each journaled member field (hex f64 bits): its displacement at the active area's four
corners (offset + a (corner - centre)); per member its largest; per group whether one member's
field stands out from the others' (rigid sway moves every member alike: a shared scale and
rotation). Prints the distribution and the largest members with their group's others.
"""
import json
import struct
import sys


def f(h):
    return struct.unpack('>d', bytes.fromhex(h))[0]


def corner_max(field):
    c = [f(v) for v in field['centre']]
    a = [[f(v) for v in row] for row in field['a']]
    o = [f(v) for v in field['offset']]
    w, h = 2 * c[0], 2 * c[1]
    best = 0.0
    for x, y in ((0, 0), (w, 0), (0, h), (w, h)):
        dx, dy = x - c[0], y - c[1]
        d = (o[0] + a[0][0] * dx + a[0][1] * dy, o[1] + a[1][0] * dx + a[1][1] * dy)
        best = max(best, (d[0] ** 2 + d[1] ** 2) ** 0.5)
    return best


tier_of = {}
if len(sys.argv) > 2:
    # The capture's journal: each file's sha256 and its group's tier.
    for line in open(sys.argv[2], encoding='utf-8'):
        e = json.loads(line)
        d = e.get('data') or {}
        for fi in ((d.get('response') or {}).get('files') or []):
            if fi.get('sha256'):
                tier_of[fi['sha256']] = fi.get('tier') or d.get('tier') or 'base'
want = sys.argv[3] if len(sys.argv) > 3 else None
rows = []
for line in open(sys.argv[1]):
    r = json.loads(line)
    tier = tier_of.get((r.get('sha256') or [''])[0], '?')
    if want and tier != want:
        continue
    sizes = [corner_max(fl) if fl else 0.0 for fl in r['fields']]
    rows.append((f"{r.get('plane')} {tier}", sizes))
members = sorted(s for _, ss in rows for s in ss if s > 0)
q = lambda p: members[int(p * (len(members) - 1))]
print(f'{len(rows)} groups, {len(members)} members with a field; corner displacement px: '
      f'median {q(0.5):.3f}, p90 {q(0.9):.3f}, p99 {q(0.99):.3f}, max {members[-1]:.3f}')
for cut in (0.6, 0.8, 1.0, 1.5, 2.0):
    print(f'  over {cut} px: {sum(1 for s in members if s > cut)} members')
print('largest, with their group\'s other members:')
big = sorted(((max(ss), p, ss) for p, ss in rows), reverse=True)[:12]
for m, p, ss in big:
    others = sorted(ss)[:-1]
    print(f'  plane {p}: {m:.3f} px; others {[round(s, 3) for s in others]}')

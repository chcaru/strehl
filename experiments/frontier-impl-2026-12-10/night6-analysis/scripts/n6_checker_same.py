"""Night 6 analysis: is the checker's smear measure the same in candidate 10 and candidate 14?

  python n6_checker_same.py <name>=<journal A>,<journal B> [...]

Compares two replays' plane journals group by group (matched on group_id and tier): every member's smear score,
anisotropy, axis and flag, the plane's verdict, and the witness pair shifts. Prints the largest differences.
"""
import json
import sys


def load(p):
    out = {}
    for l in open(p, encoding='utf-8-sig'):
        if not l.strip():
            continue
        r = json.loads(l)
        if 'group_id' in r:
            out[(r['group_id'], r.get('tier'))] = r
    return out


for arg in sys.argv[1:]:
    name, pair = arg.split('=', 1)
    a, b = (load(p) for p in pair.split(','))
    keys = sorted(set(a) & set(b))
    ds = dw = 0.0
    axis = flag = verdict = members = 0
    for k in keys:
        sa, sb = (a[k].get('smear') or {}).get('members') or [], (b[k].get('smear') or {}).get('members') or []
        members += len(sa)
        if len(sa) != len(sb):
            flag += 1000
            continue
        for x, y in zip(sa, sb):
            ds = max(ds, abs(x['score'] - y['score']), abs(x['anisotropy'] - y['anisotropy']))
            axis += x['axis'] != y['axis']
            flag += x['flagged'] != y['flagged']
        verdict += a[k].get('verdict') != b[k].get('verdict')
        for u, v in zip(a[k].get('witness_pair_shift_px') or [], b[k].get('witness_pair_shift_px') or []):
            dw = max(dw, abs(u[0] - v[0]), abs(u[1] - v[1]))
    print('%-8s groups A %d B %d common %d | members %d: max |score or anisotropy diff| %.6f, axis differ %d, '
          'flag differ %d | verdict differ %d | max witness shift diff %.6f px' % (
              name, len(a), len(b), len(keys), members, ds, axis, flag, verdict, dw))

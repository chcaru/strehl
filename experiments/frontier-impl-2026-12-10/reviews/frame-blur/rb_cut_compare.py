"""Review of lane frame-blur, third pass: this review's replay (the merged head, the cut transform) against the lane's
round 5 replay (the plain transform), plane by plane and member by member.

  python rb_cut_compare.py <review journal.jsonl> <lane round 5 journal.jsonl.gz> <tag>

Matched by group id. Prints the members compared, flags equal, the largest score and anisotropy differences, planes
judged and flagged in each, and any line whose smear field differs in kind.
"""
import gzip
import json
import sys


def load(p):
    op = gzip.open if p.endswith('.gz') else open
    out = {}
    with op(p, 'rt', encoding='utf-8') as f:
        for l in f:
            if l.strip():
                v = json.loads(l)
                if 'group_id' in v:
                    out[v['group_id']] = v
    return out


a, b, tag = load(sys.argv[1]), load(sys.argv[2]), sys.argv[3]
n = eq = 0
ds = da = 0.0
kind = []
judged = [0, 0]
flagged = [0, 0]
for g in sorted(set(a) | set(b)):
    va, vb = a.get(g), b.get(g)
    if va is None or vb is None:
        kind.append((g, 'only in one'))
        continue
    sa, sb = va.get('smear'), vb.get('smear')
    if (sa is None) != (sb is None) or (sa and sb and ('flagged' in sa) != ('flagged' in sb)):
        kind.append((g, sa and list(sa), sb and list(sb)))
        continue
    for k, s in enumerate((sa, sb)):
        if s and 'flagged' in s and va.get('members') == 4:
            judged[k] += 1
            flagged[k] += bool(s['flagged'])
    if not sa or 'members' not in sa:
        continue
    for ma, mb in zip(sa['members'], sb['members']):
        n += 1
        eq += ma['flagged'] == mb['flagged']
        ds = max(ds, abs(ma['score'] - mb['score']))
        da = max(da, abs(ma['anisotropy'] - mb['anisotropy']))
print('%s: members %d, same flag %d, largest score difference %.4f, anisotropy %.4f; judged/flagged planes review %d/%d,'
      ' lane round 5 %d/%d; lines differing in kind %s' % (tag, n, eq, ds, da, judged[0], flagged[0], judged[1],
                                                            flagged[1], kind))

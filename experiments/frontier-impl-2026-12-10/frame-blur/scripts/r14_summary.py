"""Lane frame-blur, round 14: every replayed stack's counts under candidate 10's report rule, and the margins.

  python r14_summary.py <out.json> <tag>=<journal path or replay dir> ...

Per stack (each plane's last base line): judged planes, planes with a flagged member, flagged members, the share
the rule reads (planes from 16 judged, members of 4 x judged from 8 to 15), the line it gives, and the largest such
share over any run of 16 or more planes (long band) and of 8 to 15 planes (short band).
"""
import collections
import gzip
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))


def journal(path):
    p = pathlib.Path(path)
    if p.is_dir():
        p = p / 'journal.jsonl'
    op = gzip.open if str(p).endswith('.gz') else open
    with op(p, 'rt', encoding='utf-8') as f:
        lines = [json.loads(l) for l in f if l.strip()]
    last = collections.OrderedDict()
    for v in lines:
        if 'plane' in v and v.get('tier', 'base') == 'base':
            last[v['plane']] = v
    out = []
    for p_ in sorted(last):
        v = last[p_]
        s = v.get('smear')
        if v.get('members') == 4 and isinstance(s, dict) and 'flagged' in s:
            out.append(sum(bool(m.get('flagged')) for m in s.get('members') or []))
    return out


def speaks(f):
    j = len(f)
    if j >= 16:
        return 2 * sum(x > 0 for x in f) >= j
    return j >= 8 and sum(f) >= j


res = {}
for spec in sys.argv[2:]:
    tag, path = spec.split('=', 1)
    f = journal(path)
    j = len(f)
    long_best = max((sum(x > 0 for x in f[i:i + k]) / k for k in range(16, j + 1) for i in range(j - k + 1)),
                    default=None)
    short_best = max((sum(f[i:i + k]) / (4 * k) for k in range(8, min(15, j) + 1) for i in range(j - k + 1)),
                     default=None)
    res[tag] = dict(judged=j, planes=sum(x > 0 for x in f), members=sum(f), speaks=speaks(f),
                    plane_share=None if j == 0 else sum(x > 0 for x in f) / j,
                    member_share=None if j == 0 else sum(f) / (4 * j),
                    long_best=long_best, short_best=short_best, flags=''.join(map(str, f)))
    r = res[tag]
    print('%-26s judged %3d planes %3d members %3d | plane share %s member share %s | best 16+ %s best 8-15 %s | %s' % (
        tag, j, r['planes'], r['members'], '%.3f' % r['plane_share'] if j else '-',
        '%.3f' % r['member_share'] if j else '-', '%.3f' % long_best if long_best is not None else '-',
        '%.3f' % short_best if short_best is not None else '-', 'SPEAKS' if r['speaks'] else 'silent'))
json.dump(res, open(sys.argv[1], 'w'), indent=1)

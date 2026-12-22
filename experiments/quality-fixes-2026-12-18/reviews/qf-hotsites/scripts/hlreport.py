"""Two renders' highlight reports, plane by plane: which planes' shift or ratio differ, and by how much.

    python -B hlreport.py <highlight-report.jsonl a> <highlight-report.jsonl b>"""
import json
import sys


def flat(v, k=''):
    if isinstance(v, dict):
        for q, w in v.items():
            yield from flat(w, k + '.' + q)
    elif isinstance(v, list):
        for i, w in enumerate(v):
            yield from flat(w, k + '[%d]' % i)
    else:
        yield k[1:], v


def read(p):
    d = {}
    for line in open(p, encoding='utf-8'):
        r = json.loads(line)
        if r.get('partial'):                             # some rows read again after the fold
            continue
        q = dict(flat(r))
        n = next((q[k] for k in ('plane', 'frame', 'index') if k in q), None)
        d[(q.get('pass'), n)] = q
    return d


a, b = read(sys.argv[1]), read(sys.argv[2])
print('planes', len(a), len(b), 'same set', a.keys() == b.keys())
skip = ('seconds', 'ms', 'time', 'path')
worst, planes = {}, {}
for n in a:
    for k in a[n]:
        x, y = a[n][k], b.get(n, {}).get(k)
        if x != y and not any(s in k for s in skip):
            planes.setdefault(n[1], []).append(k)
            if isinstance(x, (int, float)) and isinstance(y, (int, float)):
                worst[k] = max(worst.get(k, 0), abs(x - y))
print('planes that differ', len(planes), sorted(planes, key=lambda q: (q is None, q)))
for k, v in sorted(worst.items(), key=lambda q: -q[1])[:20]:
    print('  %-28s largest difference %.3g in %d planes' % (k, v, sum(k in p for p in planes.values())))

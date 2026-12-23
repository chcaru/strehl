"""What the checker wrote while it shot: verdicts and slips, from its own journal (small text; no capture file is opened).

    python -B checker.py OUT.json NAME=JOURNAL [NAME=JOURNAL ...]

A group is slipped when its measured offsets are not (0,0) (0,-1) (1,-1) (1,0). Highlight groups are told apart by their place in the
plane: the first is 1/3 s, the second 1/30 s.
"""
import collections
import json
import pathlib
import sys

NOMINAL = [[0, 0], [0, -1], [1, -1], [1, 0]]
out = {}
for a in sys.argv[2:]:
    name, p = a.split('=', 1)
    base, high, last, seen = [], [], None, collections.Counter()
    for x in pathlib.Path(p).read_text(encoding='utf-8').splitlines():
        e = json.loads(x)
        if e.get('tier') == 'base':
            base.append(e)
        elif 'group_verdict' in e:
            seen[e['plane']] += 1
            high.append((seen[e['plane']], e))
    ratio = [k[1] if isinstance(k, list) and len(k) > 1 else k for e in base for k in e['light']['links']]
    r = {'base groups': len(base), 'base verdicts': dict(collections.Counter(e['verdict'] for e in base)),
         'base slipped': [[e['plane'], e['offsets']] for e in base if e['offsets'] != NOMINAL],
         'retake asked': [[e['plane'], e['reason']] for e in base if e['retake']],
         'member light, largest step from the first': max(abs(g - 1) for e in base for g in e['gains']),
         'smear flagged': sum(e['smear']['flagged'] for e in base)}
    for k, t in ((1, '1/3 s'), (2, '1/30 s')):
        g = [e for i, e in high if i == k]
        r[t] = {'groups': len(g), 'verdicts': dict(collections.Counter(e['group_verdict'] for e in g)),
                'reasons': dict(collections.Counter(''.join(c for c in (e['reason'] or 'none').split(' by ')[0].split(' [')[0]) for e in g)),
                'offsets not nominal': sum(e['offsets'] != NOMINAL for e in g), 'pinned most': max(e['pinned'] for e in g)}
    out[name] = r
    print(name, json.dumps({k: (v if k != 'base slipped' else len(v)) for k, v in r.items()}, indent=1))
    print('  a light link looks like', base[5]['light']['links'][:2], '| slipped planes', [x[0] for x in r['base slipped']], r['base slipped'][:3])
pathlib.Path(sys.argv[1]).write_text(json.dumps(out, indent=1))

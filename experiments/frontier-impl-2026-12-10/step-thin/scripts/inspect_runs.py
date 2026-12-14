"""Per capture: planes, focus, step, groups per plane by tier and shutter, duplicates (retakes), highlight plan.

  python -I inspect_runs.py <capture dir> ...
"""
import collections
import json
import pathlib
import sys


def sec(c):
    n, d = c >> 16, c & 0xFFFF
    return n / d if d else None


for d in sys.argv[1:]:
    d = pathlib.Path(d)
    m = json.loads((d / 'manifest.json').read_text(encoding='utf-8'))
    ev = [json.loads(l) for l in open(d / 'events.jsonl', encoding='utf-8')]
    kinds = collections.Counter(e['event'] for e in ev)
    per = collections.defaultdict(list)
    for e in ev:
        if e['event'] not in ('capture_buffered', 'capture_complete'):
            continue
        x = e['data']
        files = x['response']['files']
        planes = {f.get('plane') for f in files}
        tiers = {f.get('tier', x.get('tier', 'base')) for f in files}
        assert len(planes) == 1 and len(tiers) == 1, (planes, tiers)
        sh = sec(x['exposure']['shutter']) if 'exposure' in x else None
        per[planes.pop()].append((tiers.pop(), sh, x['target'], len(files),
                                  files[0]['group_id'], e['event']))
    p = m['plan']
    print('==', d.name, 'kind', m.get('capture_kind'), 'start', p.get('start'), 'end', p.get('end'), 'step',
          p.get('step'), 'planned', m.get('planned_planes'), 'raws', m.get('planned_raws'),
          'shots', m.get('pixel_shift_shots'))
    print('   highlight', json.dumps(p.get('highlight')))
    print('   events', dict(kinds))
    pat = collections.Counter()
    dup = []
    for pl in sorted(per):
        g = per[pl]
        key = tuple(sorted((t, s) for t, s, *_ in g))
        pat[key] += 1
        c = collections.Counter((t, s) for t, s, *_ in g)
        if any(v > 1 for v in c.values()) or any(n != 4 for *_, n, _, _ in g):
            dup.append((pl, g))
    print('   planes', len(per), 'first', min(per), 'last', max(per))
    for k, v in pat.most_common():
        print('   pattern', v, k)
    for pl, g in dup[:10]:
        print('   DUP/INCOMPLETE plane', pl, g)
    rungs = [pl for pl in sorted(per) if any(t != 'base' for t, *_ in per[pl])]
    print('   rung planes', rungs[:12], '...', len(rungs))
    tg = [per[pl][0][2] for pl in sorted(per)]
    print('   targets', tg[:5], '...', tg[-3:])

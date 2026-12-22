"""Review, delta: red and blue against green in the dumped readings of all captures (the checker's own Tracker lines).

python -I colour.py <dump dir> [...]   For each capture: the largest neighbour step, over 16 planes (links of one and of
four planes, the smaller, same sign), and over the whole capture, percent; whether the luminance warns; lens and rungs.
"""
import collections, json, math, pathlib, sys
rows = []
for d in map(pathlib.Path, sys.argv[1:]):
    for s in map(json.loads, open(d / 'summary.jsonl', encoding='utf-8')):
        key = s['key']
        group, by = {}, {}
        lines = [json.loads(x) for x in open(d / (key + '.reading.jsonl'), encoding='utf-8')]
        for l in lines:
            group[l['plane']] = l['group_id']
        for l in lines:
            for q, g, j, sites, n in (l['light'] or {}).get('links', []):
                if q < l['plane'] and group.get(q) == g and None not in sites[1:3]:
                    gr = (sites[1] + sites[2]) / 2
                    by[(q, l['plane'])] = (j, *[None if sites[i] is None else sites[i] - gr for i in (0, 3)])
        planes = sorted(group)
        used = [json.loads(x) for x in open(d / (key + '.jsonl'), encoding='utf-8')]
        shutters = {f.get('shutter') for f in used if f.get('used')}
        out = {}
        for c, name in ((1, 'red'), (2, 'blue')):
            step = max([abs(math.expm1(v[c])) for (a, b), v in by.items() if b == a + 1 and v[c] is not None], default=0)
            lev, x = {}, 0.0
            for i, p in enumerate(planes):
                v = by.get((planes[i - 1], p)) if i else None
                x = x + v[c] if v and p == planes[i - 1] + 1 and v[c] is not None else (0.0 if not i else x)
                lev[p] = x
            win = 0.0
            for a in planes:
                for b in range(a + 4, a + 17, 4):
                    four = [by.get((q, q + 4)) for q in range(a, b, 4)]
                    if b in lev and all(f and f[c] is not None for f in four):
                        o, f = lev[b] - lev[a], sum(f[c] for f in four)
                        if o * f > 0:
                            win = max(win, abs(math.expm1(min(abs(o), abs(f)))))
            span = math.expm1(max(lev.values()) - min(lev.values()))
            out[name] = (100 * step, 100 * win, 100 * span)
        rows.append((key, len(planes), bool(s['words']), len(shutters), out))
quiet = [r for r in rows if not r[2]]
for what, rs in (('all', rows), ('no luminance warning', quiet), ('no luminance warning, 30 planes or more', [r for r in quiet if r[1] >= 30])):
    print(what, len(rs), 'captures')
    for i, n in enumerate(('neighbour step', 'within 16 planes', 'over the capture')):
        for c in ('red', 'blue'):
            v = sorted(r[4][c][i] for r in rs)
            print('   %-18s %-5s median %.2f  largest five %s' % (n, c, v[len(v) // 2], ' '.join('%.2f' % x for x in v[-5:])))
print('\nlargest within 16 planes on captures without a luminance warning')
for r in sorted(quiet, key=lambda r: -max(r[4]['red'][1], r[4]['blue'][1]))[:14]:
    print('  %-34s %4d planes  red %s  blue %s' % (r[0], r[1], ' / '.join('%.2f' % x for x in r[4]['red']), ' / '.join('%.2f' % x for x in r[4]['blue'])))

"""Review, delta: the journal's own direct links of 16 planes read for colour. python -I colour16.py <dump dir> [...]"""
import json, math, sys
hits, n, caps, best = [], 0, 0, []
for d in sys.argv[1:]:
    for s in map(json.loads, open(d + '/summary.jsonl', encoding='utf-8')):
        group, lines = {}, [json.loads(x) for x in open(f"{d}/{s['key']}.reading.jsonl", encoding='utf-8')]
        for l in lines: group[l['plane']] = l['group_id']
        top = (0, '')
        for l in lines:
            for q, g, j, st, k in (l['light'] or {}).get('links', []):
                if l['plane'] - q == 16 and group.get(q) == g and None not in st[1:3]:
                    n += 1
                    gr = (st[1] + st[2]) / 2
                    for i, c in ((0, 'red'), (3, 'blue')):
                        if st[i] is not None:
                            v = 100 * math.expm1(st[i] - gr)
                            top = max(top, (abs(v), f"{c} {v:+.2f} % planes {q} to {l['plane']}"))
        if top[1]:
            caps += 1; best.append((top[0], bool(s['words']), s['key'], top[1]))
print(n, 'links of 16 planes on', caps, 'captures')
for w in (False, True):
    print('light warned' if w else 'light did not warn')
    for b in sorted([b for b in best if b[1] == w], reverse=True)[:6]: print('   %-34s %s' % b[2:])

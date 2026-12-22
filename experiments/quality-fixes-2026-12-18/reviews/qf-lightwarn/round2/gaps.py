"""Review, delta: changes across a gap of missing planes that a longer link read and no line says. python -I gaps.py <dump dir> [...]"""
import json, math, sys
for d in sys.argv[1:]:
    for s in map(json.loads, open(d + '/summary.jsonl', encoding='utf-8')):
        g, L = {}, [json.loads(x) for x in open(f"{d}/{s['key']}.reading.jsonl", encoding='utf-8')]
        for l in L: g[l['plane']] = l['group_id']
        P = sorted(g); by = {(q, l['plane']): j for l in L for q, k, j, *_ in (l['light'] or {}).get('links', []) if q < l['plane'] and g.get(q) == k}
        top = max(((100 * abs(math.expm1(by[(a, b)])), a, b) for a, b in by if b - a > 1 and not any(a < p < b for p in P)), default=None)
        if top: print(f"{s['key']:<36} {len(P)} planes, widest-changing gap link {top[0]:.1f} % planes {top[1]} to {top[2]}, warns {bool(s['words'])}")
